"""Exercise real Home Assistant Core with a deterministic MQTT broker fixture."""

import asyncio
from collections import defaultdict
from fnmatch import fnmatchcase
import json
from pathlib import Path
import shutil
import sys
import tempfile
from time import time
from types import SimpleNamespace
from unittest.mock import patch

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components import mqtt
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

A = "freekiosk/hoerwelt-0123456789abcdef_hw03"
B = "freekiosk/hoerwelt-1123456789abcdef_hw03"
VIEW_COUNT = 7


class Broker:
    def __init__(self):
        self.listeners = defaultdict(list)
        self.retained = {}
        self.messages = []
        self.revision = defaultdict(int)
        self.limits = defaultdict(lambda: 60)
        self.blocked = defaultdict(bool)
        self.device_locked = defaultdict(bool)
        self.deducted = defaultdict(int)
        self.categories = defaultdict(lambda: "hearing")

    async def subscribed(self, hass, topic, handler, *args, **kwargs):
        self.listeners[topic].append(handler)
        for key, data in self.retained.items():
            if self.matches(topic, key):
                handler(SimpleNamespace(topic=key, payload=json.dumps(data) if isinstance(data, dict) else data,
                                        retain=True))
        return lambda: self.listeners[topic].remove(handler)

    def connected(self, hass, handler):
        return lambda: None

    @staticmethod
    def matches(pattern, topic):
        return fnmatchcase(topic, pattern.replace("+", "*").replace("#", "*"))

    def send(self, topic, data):
        payload = json.dumps(data) if isinstance(data, dict) else data
        for pattern, listeners in list(self.listeners.items()):
            if self.matches(pattern, topic):
                for handler in list(listeners):
                    handler(SimpleNamespace(topic=topic, payload=payload, retain=False))

    def scope(self, prefix, scope):
        return {
            "day": "2026-12-10", "revision": self.revision[prefix, scope], "remaining_seconds": 900,
            "combined_remaining_seconds": 900, "weekly_limits": "-,-,-,-,-,-,-",
            "total_used_seconds": 91, "total_bonus_minutes": 5, "schedule": "off", "travel_until": "off",
            "limit_minutes": self.limits[prefix, scope], "active_base_minutes": self.limits[prefix, scope],
            "blocked": self.blocked[prefix, scope],
            "device_locked": self.device_locked[prefix], "deducted_seconds": self.deducted[prefix, scope],
            "category": self.categories[prefix, scope],
            "block_reasons": ["manual"] if self.blocked[prefix, scope] else [], "native_voice_warnings": False,
        }

    def live(self, prefix):
        self.send(prefix + "/availability", "online")
        self.send(prefix + "/media/device/state", self.scope(prefix, "device"))
        self.send(prefix + "/media/screen/state", self.scope(prefix, "screen"))
        self.send(prefix + "/media/app/de.ph1b.audiobook/state", dict(self.scope(prefix, "de.ph1b.audiobook"),
                  package="de.ph1b.audiobook", app="Voice", installed=True, category="hearing"))
        self.send(prefix + "/media/player/state", {"playback": "playing", "allow_control": True,
                  "supported_actions": 7, "play_allowed": True, "title": "Hörprobe"})
        self.send(prefix + "/state", {"reported_at_ms": int(time() * 1000), "battery": {"level": 55},
                  "audio": {"volume": 42}, "device": {"version": "2.0.0-hoerwelt.13-h1"}})

    async def publish(self, hass, topic, payload, qos, retain):
        assert not retain
        self.messages.append((topic, payload))
        if topic.endswith("/set/policy"):
            req = json.loads(payload)
            prefix = topic.removesuffix("/set/policy")
            scope = req["package"] if req["scope"] == "app" else req["scope"]
            key = prefix, scope
            assert req["v"] == 1 and req["revision"] == self.revision[key]
            self.revision[key] += 1
            if req["action"] == "limit_minutes":
                self.limits[key] = int(req["value"])
            if req["action"] == "blocked":
                self.blocked[key] = req["value"] == "ON"
            if req["action"] == "device_lock":
                self.device_locked[prefix] = req["value"] == "ON"
            if req["action"] == "bonus_subtract":
                self.deducted[key] += 60 * int(req["value"])
            if req["action"] == "category":
                self.categories[key] = req["value"]
            self.send(prefix + "/policy_result", {"protocol": "h1", "request_id": req["request_id"],
                      "confirmed": True, "revision": self.revision[key],
                      "applied": self.scope(prefix, scope)})


async def ready(_hass):
    return True


async def rejects(async_call):
    try:
        await async_call
    except Unauthorized:
        return
    raise AssertionError("A non-administrator changed a Hörwelt control")


async def test(config):
    hass = HomeAssistant(str(config))
    loader.async_setup(hass)
    started = await bootstrap.async_from_config_dict({"homeassistant": {}, "lovelace": {}}, hass)
    assert started is hass
    assert await async_setup_component(hass, "mqtt", {})
    await hass.async_start()
    broker = Broker()
    try:
        parent = await hass.auth.async_create_user("Parents", group_ids=["system-admin"])
        child = await hass.auth.async_create_user("Children", group_ids=["system-users"])
        admin = Context(user_id=parent.id)
        restricted = Context(user_id=child.id)
        hass.states.async_set("input_text.h1_quick_1", "Ein vertrauter Familien-Schnelltext.")
        registry = dr.async_get(hass)
        mqtt_entry = config_entries.ConfigEntry(
            domain="mqtt", title="Fixture Broker", data={}, source="user", version=1, minor_version=1,
            options={}, unique_id="fixture", discovery_keys={}, subentries_data=(),
        )
        from unittest.mock import AsyncMock
        with patch.object(hass.config_entries, "async_setup", new=AsyncMock(return_value=True)):
            await hass.config_entries.async_add(mqtt_entry)
        for number, prefix in enumerate((A, B), 1):
            ident = prefix.split("hoerwelt-", 1)[1]
            registry.async_get_or_create(config_entry_id=mqtt_entry.entry_id,
                                         identifiers={("mqtt", "freekiosk_" + ident)}, name=f"Hörwelt {number}")
            broker.retained[f"homeassistant/sensor/device{number}/config"] = {
                "state_topic": prefix + "/media/device/state",
                "device": {"identifiers": ["freekiosk_" + ident], "name": f"Hörwelt {number}"},
            }
            broker.retained[prefix + "/availability"] = "online"

        # Real HA config flow, entities, service registry, authorization and storage.
        with patch.object(mqtt, "async_subscribe", broker.subscribed), \
             patch.object(mqtt, "async_subscribe_connection_status", broker.connected), \
             patch.object(mqtt, "async_wait_for_mqtt_client", ready), \
             patch.object(mqtt, "async_publish", broker.publish):
            for prefix in (A, B):
                flow = await hass.config_entries.flow.async_init("hoerwelt", context={"source": "user"})
                assert flow["step_id"] == "user", flow
                assert next(iter(flow["data_schema"].schema)).default() == prefix, flow
                created = await hass.config_entries.flow.async_configure(flow["flow_id"], {"device": prefix})
                assert created["type"] == "create_entry", created
                broker.live(prefix)
                await hass.async_block_till_done()

            devices = list(hass.data["hoerwelt_h11"].values())
            first, second = devices
            assert len(devices) == 2 and "de.ph1b.audiobook" in first.apps
            assert first.drafts["quick_1"] == "Ein vertrauter Familien-Schnelltext."
            hass.states.async_remove("input_text.h1_quick_1")

            async def call(service, data, context=admin, response=False):
                return await hass.services.async_call("hoerwelt", service, data, blocking=True,
                                                       context=context, return_response=response)

            dashboard = await call("dashboard", {}, response=True)
            assert len(dashboard["views"]) == VIEW_COUNT
            assert first.player.entity_id in str(dashboard)
            assert second.player.entity_id in str(dashboard)
            await rejects(call("dashboard", {}, context=restricted, response=True))

            # The export must render live activity separately for each device,
            # including games without a media session. Older/missing data is unknown.
            from homeassistant.helpers.template import Template

            def activity(prefix, package, name, active=None):
                data = dict(broker.scope(prefix, package), package=package, app=name, installed=True,
                            category="hearing" if name == "Voice" else "screen")
                if active is not None:
                    data["usage_active"] = active
                broker.send(prefix + "/media/app/" + package + "/state", data)

            def activity_text(export, index):
                cards = export["views"][0]["sections"][index]["cards"]
                card = next(card for card in cards if card.get("title") == "Aktive Apps")
                return Template(card["content"], hass).async_render(parse_result=False)

            assert "Keine aktuellen Nutzungsdaten" in activity_text(dashboard, 0)
            activity(A, "com.example.huehnerhockey", "Hühnerhockey", True)
            activity(A, "de.ph1b.audiobook", "Voice", True)
            activity(B, "com.example.hedgewars", "Hedgewars", True)
            activity(B, "de.ph1b.audiobook", "Voice", False)
            await hass.async_block_till_done()
            activity_export = await call("dashboard", {}, response=True)
            a_text = activity_text(activity_export, 0)
            b_text = activity_text(activity_export, 1)
            stat_view = next(v for v in activity_export["views"] if v["path"] == "h1-8")
            stats = [c for sec in stat_view["sections"] for c in sec["cards"]]
            assert sum(c["type"] == "custom:statistics-graph-chart-controller" for c in stats) == 1
            pies = [c for c in stats if c.get("chart_mode") == "pie"]
            assert len(pies) == 4
            assert all(e["aggregate_func"] == "change" and e["unit"] == "min" for c in pies for e in c["entities"])
            assert all(c["sync_group"] == "hoerwelt-statistik" for c in pies)
            assert all(len(c["entities"]) == 1 for c in pies)
            native = await call("dashboard", {"custom_cards": False}, response=True)
            assert "custom:" not in str(native)
            first_view = next(v for v in activity_export["views"] if v["path"] == "geraet-" + first.entry.entry_id)
            overview_cards = first_view["sections"][0]["cards"]
            assert any(c.get("type") == "media-control" and c.get("entity") == first.player.entity_id for c in overview_cards)
            assert any(c.get("type") == "custom:super-text-input" for c in overview_cards)
            assert "Öffnen:" not in str(activity_export)
            from custom_components.hoerwelt.entities import scope_key
            voice_key = scope_key("de.ph1b.audiobook") + "_live_limit"
            game_key = scope_key("com.example.huehnerhockey") + "_live_limit"
            assert first.entities["device_live_limit"].entity_id in str(overview_cards)
            assert first.entities["screen_live_limit"].entity_id in str(overview_cards)
            apps_view = first_view
            assert first.entities[voice_key].entity_id in str(apps_view)
            assert first.entities[game_key].entity_id in str(apps_view)
            assert first.entities[scope_key("de.ph1b.audiobook") + "_live_category"].entity_id in str(apps_view)
            assert second.entities[voice_key].entity_id not in str(apps_view)
            quick_cards = activity_export["views"][0]["sections"][2]["cards"]
            assert sum(c.get("type") == "conditional" for c in quick_cards) == 3
            assert "Beide" in str(quick_cards) and "lock_device" in str(quick_cards)
            assert first.entities[voice_key].native_value == 60
            assert first.entities["device"].extra_state_attributes["remaining_minutes_display"] == "15,0 Min."
            assert "Hühnerhockey" in a_text and "Voice" in a_text and "Hedgewars" not in a_text, a_text
            assert "Hedgewars" in b_text and "Hühnerhockey" not in b_text and "Voice" not in b_text, b_text
            activity(B, "com.example.hedgewars", "Hedgewars", False)
            await hass.async_block_till_done()
            assert "Keine aktive App erkannt." in activity_text(activity_export, 1)
            activity(B, "com.example.hedgewars", "Hedgewars")
            await hass.async_block_till_done()
            assert "Daten unvollständig" in activity_text(activity_export, 1)
            broker.send(A + "/availability", "offline")
            await hass.async_block_till_done()
            a_text = activity_text(activity_export, 0)
            assert "Gerät offline." in a_text and "Hühnerhockey" not in a_text, a_text
            broker.live(A)
            await hass.async_block_till_done()

            change = {"device": first.entry.entry_id, "operation": "bonus_add"}
            await rejects(call("manage", change, restricted))
            await rejects(call("manage", change, Context()))
            assert not broker.messages

            draft = first.entities["bonus"].entity_id
            await rejects(hass.services.async_call("number", "set_value", {"entity_id": draft, "value": 40},
                                                   blocking=True, context=restricted))
            await hass.services.async_call("number", "set_value", {"entity_id": draft, "value": 15},
                                           blocking=True, context=admin)
            await call("manage", dict(change, targets=[first.entry.entry_id, second.entry.entry_id]))
            targets = {topic for topic, data in broker.messages if json.loads(data)["value"] == "15"}
            assert targets == {A + "/set/policy", B + "/set/policy"}

            quick = {"device": first.entry.entry_id, "operation": "quick_bonus", "budget": "screen"}
            lock = {"device": first.entry.entry_id, "operation": "block_budgets"}
            count = len(broker.messages)
            await rejects(call("manage", quick, restricted))
            await rejects(call("manage", lock, restricted))
            assert len(broker.messages) == count
            await call("manage", quick)
            req = json.loads(broker.messages[-1][1])
            assert req["scope"] == "screen" and req["value"] == "15"
            assert first.drafts["bonus"] == 15
            await call("manage", lock)
            requests = [json.loads(payload) for _, payload in broker.messages[-2:]]
            assert {r["scope"] for r in requests} == {"device", "screen"}
            assert all(r["value"] == "ON" for r in requests)
            assert first.get("device")["blocked"] and first.get("screen")["blocked"]

            unlock = dict(lock, operation="unblock_budgets")
            count = len(broker.messages)
            await rejects(call("manage", unlock, restricted))
            await rejects(call("manage", unlock, Context()))
            assert len(broker.messages) == count
            broker.blocked[A, "de.ph1b.audiobook"] = True
            activity(A, "de.ph1b.audiobook", "Voice", False)
            await hass.async_block_till_done()
            await call("manage", unlock)
            assert not first.get("device")["blocked"] and not first.get("screen")["blocked"]
            assert first.get("de.ph1b.audiobook")["blocked"]
            assert {json.loads(p)["scope"] for _, p in broker.messages[-2:]} == {"device", "screen"}
            assert all(json.loads(p)["value"] == "OFF" for _, p in broker.messages[-2:])

            # New operations use the existing administrator/revision contract and exact target IDs.
            both = [first.entry.entry_id, second.entry.entry_id]
            target_select = first.entities["quick_target"]
            assert target_select.current_option == "Bitte wählen"
            select_args = {"entity_id": target_select.entity_id, "option": "Beide"}
            await rejects(hass.services.async_call("select", "select_option", select_args, blocking=True, context=restricted))
            await hass.services.async_call("select", "select_option", select_args, blocking=True, context=admin)
            assert target_select.current_option == "Beide"
            locked = {"device": first.entry.entry_id, "operation": "lock_device", "targets": both}
            count = len(broker.messages)
            await rejects(call("manage", locked, restricted))
            assert len(broker.messages) == count
            await call("manage", locked)
            assert broker.device_locked[A] and broker.device_locked[B]
            await call("manage", dict(locked, operation="unlock_device", targets=[second.entry.entry_id]))
            assert broker.device_locked[A] and not broker.device_locked[B]
            await call("manage", dict(locked, operation="unlock_device", targets=[first.entry.entry_id]))
            assert broker.blocked[A, "de.ph1b.audiobook"]
            adjust = {"device": first.entry.entry_id, "operation": "quick_adjust", "budget": "device",
                      "minutes": -5, "targets": both}
            await rejects(call("manage", adjust, restricted))
            await call("manage", adjust)
            assert broker.deducted[A, "device"] == broker.deducted[B, "device"] == 300
            await call("manage", {"device": first.entry.entry_id, "operation": "quick_adjust",
                                  "package": "de.ph1b.audiobook", "minutes": -15})
            assert broker.deducted[A, "de.ph1b.audiobook"] == 900
            assert broker.deducted[B, "de.ph1b.audiobook"] == 0
            category = first.entities[scope_key("de.ph1b.audiobook") + "_live_category"]
            args = {"entity_id": category.entity_id, "option": "Ausgenommen"}
            await rejects(hass.services.async_call("select", "select_option", args, blocking=True, context=restricted))
            await hass.services.async_call("select", "select_option", args, blocking=True, context=admin)
            assert category.current_option == "Ausgenommen"
            assert broker.categories[B, "de.ph1b.audiobook"] == "hearing"
            # Old Android builds remain usable but must not receive unsupported actions.
            old = broker.scope(B, "device")
            old.pop("device_locked")
            old.pop("deducted_seconds")
            broker.send(B + "/media/device/state", old)
            before_messages = len(broker.messages)
            try:
                await call("manage", dict(locked, targets=[second.entry.entry_id]))
            except HomeAssistantError:
                pass
            else:
                raise AssertionError("Old Android accepted new device lock")
            assert len(broker.messages) == before_messages
            broker.live(B)
            await hass.async_block_till_done()

            # Direct fields are bound to an exact scope, not the shared draft.
            before = dict(first.drafts)
            for key, scope, minutes in (("device_live_limit", "device", 90),
                                        ("screen_live_limit", "screen", 25),
                                        (voice_key, "de.ph1b.audiobook", 45)):
                entity = first.entities[key]
                data = {"entity_id": entity.entity_id, "value": minutes}
                count = len(broker.messages)
                for context in (restricted, Context()):
                    await rejects(hass.services.async_call("number", "set_value", data,
                                                           blocking=True, context=context))
                assert len(broker.messages) == count
                await hass.services.async_call("number", "set_value", data, blocking=True, context=admin)
                topic, payload = broker.messages[-1]
                req = json.loads(payload)
                assert topic == A + "/set/policy" and req["action"] == "limit_minutes"
                assert req["scope"] == (scope if scope in ("device", "screen") else "app")
                assert req["package"] == ("" if scope in ("device", "screen") else scope)
                assert entity.native_value == minutes
                assert first.get(scope)["weekly_limits"] == "-,-,-,-,-,-,-"
                assert second.get(scope)["limit_minutes"] == 60
            assert first.drafts == before
            assert first.get("de.ph1b.audiobook")["blocked"]
            broker.send(A + "/availability", "offline")
            await hass.async_block_till_done()
            assert not first.entities["device_live_limit"].available
            broker.live(A)
            await hass.async_block_till_done()

            from custom_components.hoerwelt import async_migrate_entry
            from custom_components.hoerwelt.protocol import decode
            assert decode("[" * 15000 + "]" * 15000) == {}
            assert decode(" " * 33000) == {}
            assert decode('{"online":true}') == {"online": True}
            from custom_components.hoerwelt.diagnostics import async_get_config_entry_diagnostics
            hass.config_entries.async_update_entry(first.entry, minor_version=1,
                                                   options={"announcement_key": "bb" * 32})
            assert await async_migrate_entry(hass, first.entry)
            assert first.entry.data["announcement_key"] == "bb" * 32
            assert "announcement_key" not in first.entry.options
            await hass.async_block_till_done()
            first = hass.data["hoerwelt_h11"][first.entry.entry_id]
            flow = await hass.config_entries.flow.async_init("hoerwelt", context={
                "source": "reconfigure", "entry_id": first.entry.entry_id})
            assert flow["step_id"] == "reconfigure"
            old_id = first.player.entity_id
            await hass.config_entries.flow.async_configure(flow["flow_id"], {"announcement_key": "aa" * 32})
            await hass.async_block_till_done()
            first = hass.data["hoerwelt_h11"][first.entry.entry_id]
            broker.live(A)
            await hass.async_block_till_done()
            assert first.player.entity_id == old_id
            assert first.drafts["bonus"] == 15
            assert first.drafts["quick_1"] == "Ein vertrauter Familien-Schnelltext."
            report = await async_get_config_entry_diagnostics(hass, first.entry)
            assert report == {"mqtt_online": True, "announcement_configured": True}
            assert first.entry.data["announcement_key"] == "aa" * 32
            first.player.async_set_context(restricted)
            await rejects(first.player.async_play_media("music", "https://example.invalid/audio"))
            pairing = {"entity_id": [first.player.entity_id], "text": "Test"}
            await rejects(call("announce", pairing, restricted))
            await call("announce", pairing)
            signed = json.loads(broker.messages[-1][1])
            assert broker.messages[-1][0] == A + "/set/announcement/speak"

            from custom_components.hoerwelt.announcement import pairing_proof, verify_pairing
            assert pairing_proof(A, "0b" * 32, "0123456789abcdef" * 2) == (
                "05ddff22b94fda091a8e380ecb6789b01b65ab238dff7d47c5eaf3dd3c4617e4"
            )
            original_publish = broker.publish

            async def test_publish(hass, topic, payload, qos, retain, *, valid):
                await original_publish(hass, topic, payload, qos, retain)
                request = json.loads(payload)
                status = {"id": request["id"], "status": "received"}
                broker.send(A + "/announcement/status", status)
                proof = pairing_proof(A, "aa" * 32, request["id"])
                retained = SimpleNamespace(payload=json.dumps(dict(status, pairing_proof=proof)), retain=True)
                for listener in broker.listeners[A + "/announcement/status"]:
                    listener(retained)
                broker.send(B + "/announcement/status", dict(status, pairing_proof=proof))
                broker.send(A + "/announcement/status", dict(status, pairing_proof="00" * 32))
                if valid:
                    broker.send(A + "/announcement/status", dict(status, pairing_proof=proof))

            async def pair_with_response(valid):
                async def publish(hass, topic, payload, qos, retain):
                    await test_publish(hass, topic, payload, qos, retain, valid=valid)
                with patch.object(mqtt, "async_publish", new=publish):
                    await verify_pairing(hass, A, "aa" * 32)

            await pair_with_response(True)
            try:
                await asyncio.wait_for(pair_with_response(False), 0.1)
            except TimeoutError:
                pass
            else:
                raise AssertionError("An unsigned, retained or wrong-device response verified pairing")
            print("PASS authenticated pairing response, rejected invalid acknowledgements")
            assert signed["text"] == "Test" and ("sig" in signed or "signature" in signed), signed

            # Reload and removal merely unsubscribe; no Android time change is sent.
            count = len(broker.messages)
            await hass.config_entries.async_reload(second.entry.entry_id)
            await hass.config_entries.async_remove(second.entry.entry_id)
            assert len(hass.data["hoerwelt_h11"]) == 1
            assert len(broker.messages) == count
    finally:
        await hass.async_stop(force=True)


with tempfile.TemporaryDirectory() as temporary:
    directory = Path(temporary)
    shutil.copytree(Path("/project/custom_components"), directory / "custom_components")
    sys.path.insert(0, str(directory))
    asyncio.run(test(directory))
print("PASS: H1.1 config flow, two MQTT devices, six views, permission checks, policy ACK, announcements, reload and removal")
