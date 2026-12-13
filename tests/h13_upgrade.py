"""Boot released 0.3.1, update to the candidate, then restore the cold backup."""

import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components import mqtt
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from h12_lab import A, B, CA, PORT, Client, discovery, until

KEYS = {A: "a1" * 32, B: "b2" * 32}


def snapshot(hass):
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    rows = {}
    for entry in hass.config_entries.async_entries("hoerwelt"):
        entities = er.async_entries_for_config_entry(registry, entry.entry_id)
        assert entities
        rows[entry.data["prefix"]] = {
            "entry": entry.entry_id, "unique": entry.unique_id,
            "entities": {str(row.unique_id): {
                "entity": row.entity_id, "registry": row.id, "device": row.device_id,
                "identifiers": sorted([list(identity) for identity in devices.async_get(row.device_id).identifiers]),
            } for row in entities},
        }
    assert set(rows) == {A, B}
    return rows


async def stage(config, mode):
    current = json.loads((config / "custom_components/hoerwelt/manifest.json").read_text())
    candidate = Path("/project/custom_components/hoerwelt/manifest.json")
    expected_version = {"seed": "0.3.1", "restore": "0.3.1", "intermediate": "0.3.3",
                        "update": json.loads(candidate.read_text())["version"]}
    assert current["version"] == expected_version[mode]
    clients = (Client("player_a", "HW_LAB_A"), Client("player_b", "HW_LAB_B"))
    hass = HomeAssistant(str(config))
    loader.async_setup(hass)
    try:
        assert await bootstrap.async_from_config_dict({"homeassistant": {}, "mqtt": {}}, hass) is hass
        await hass.async_start()
        if mode == "seed":
            entry = config_entries.ConfigEntry(
                domain="mqtt", title="Local fixture", source="user", version=mqtt.CONFIG_ENTRY_VERSION,
                minor_version=mqtt.CONFIG_ENTRY_MINOR_VERSION, options={}, unique_id=None,
                discovery_keys={}, subentries_data=(),
                data={"broker": "127.0.0.1", "port": PORT, "protocol": "5", "username": "ha",
                      "password": os.environ["HW_LAB_HA"], "certificate": Path(CA).read_text()},
            )
            await hass.config_entries.async_add(entry)
        assert await mqtt.async_wait_for_mqtt_client(hass)
        for client, prefix in zip(clients, (A, B), strict=True):
            client.connect(prefix + "/set/#")
            discovery(client, prefix, "sensor", "upgrade_fixture", state_topic=prefix + "/media/device/state")
            client.publish(prefix + "/availability", "online", retain=True)
            if mode == "seed":
                flow = await hass.config_entries.flow.async_init("hoerwelt", context={"source": "user"})
                result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"device": prefix})
                assert result["type"] == "create_entry"
                entry = hass.config_entries.async_get_entry(result["result"].entry_id)
                assert entry.minor_version == 1
                hass.config_entries.async_update_entry(entry, options={"announcement_key": KEYS[prefix]})
        await until(lambda: len(hass.data.get("hoerwelt_h11", {})) == 2
                    and all(d.player is not None for d in hass.data["hoerwelt_h11"].values()))
        await hass.async_block_till_done()
        if mode == "seed":
            registry = er.async_get(hass)
            first = next(d for d in hass.data["hoerwelt_h11"].values() if d.prefix == A)
            registry.async_update_entity(first.player.entity_id, new_entity_id="media_player.hoerwelt_upgrade_custom")
            await hass.async_block_till_done()
            (config.parent / "expected.json").write_text(json.dumps(snapshot(hass)))
        else:
            expected = json.loads((config.parent / "expected.json").read_text())
            actual = snapshot(hass)
            for prefix, previous in expected.items():
                assert actual[prefix]["entry"] == previous["entry"]
                assert actual[prefix]["unique"] == previous["unique"]
                for unique, row in previous["entities"].items():
                    assert actual[prefix]["entities"].get(unique) == row, (prefix, unique)
        for entry in hass.config_entries.async_entries("hoerwelt"):
            prefix = entry.data["prefix"]
            if mode in {"intermediate", "update"}:
                assert entry.minor_version == 2
                assert entry.data.get("announcement_key") == KEYS[prefix]
                assert "announcement_key" not in entry.options
                if mode == "intermediate":
                    hass.config_entries.async_update_entry(entry, data={**entry.data, "announcement_verified": True})
                if mode == "update" and (config.parent / "verified").is_file():
                    assert entry.data["announcement_verified"] is True
            else:
                assert entry.minor_version == 1
                assert entry.options.get("announcement_key") == KEYS[prefix]
        assert all(client.messages.empty() for client in clients), "Unexpected device command"
        print(f"PASS {mode}: version {current['version']}, two devices, credential placement and entity identity")
    finally:
        await hass.async_stop(force=True)
        for client in clients:
            client.close()


def sequence(root):
    config = root / "config"
    component = config / "custom_components/hoerwelt"
    shutil.copytree("/baseline", component, ignore=shutil.ignore_patterns("__pycache__"))
    (config / "configuration.yaml").write_text("{}\n")

    def boot(mode):
        subprocess.run([sys.executable, __file__, str(config), mode], check=True)

    boot("seed")
    shutil.copytree(config, root / "backup")
    shutil.rmtree(component)
    shutil.copytree("/project/custom_components/hoerwelt", component, ignore=shutil.ignore_patterns("__pycache__"))
    boot("update")
    intermediate = Path("/intermediate")
    if intermediate.is_dir():
        shutil.rmtree(config)
        shutil.copytree(root / "backup", config)
        shutil.rmtree(component)
        shutil.copytree(intermediate, component, ignore=shutil.ignore_patterns("__pycache__"))
        boot("intermediate")
        (root / "verified").touch()
        shutil.rmtree(component)
        shutil.copytree("/project/custom_components/hoerwelt", component, ignore=shutil.ignore_patterns("__pycache__"))
        boot("update")
    shutil.rmtree(config)
    shutil.copytree(root / "backup", config)
    boot("restore")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        config_path = Path(sys.argv[1])
        sys.path.insert(0, str(config_path))
        asyncio.run(stage(config_path, sys.argv[2]))
    else:
        with tempfile.TemporaryDirectory() as temporary:
            sequence(Path(temporary))
