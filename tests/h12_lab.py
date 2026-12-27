"""Run against the loopback Mosquitto fixture and unpatched Home Assistant Core."""

import asyncio
from collections import Counter
import json
import logging
import os
from pathlib import Path
from unittest.mock import patch
import queue
import resource
import sqlite3
import shutil
import socket
import sys
import tempfile
from threading import Event
from time import monotonic, process_time

import aiohttp
from paho.mqtt import client as paho

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components import conversation, mqtt
from homeassistant.components.homeassistant.exposed_entities import async_expose_entity, async_should_expose
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import entity_registry as er

PORT = int(os.environ["HW_LAB_PORT"])
CA = "/fixture-ca.pem"
A = "freekiosk/hoerwelt-0123456789abcdef_hw03"
B = "freekiosk/hoerwelt-1123456789abcdef_hw03"
BRIEF = {"day": "2026-12-11", "revision": 0, "remaining_seconds": 900,
         "combined_remaining_seconds": 900, "total_used_seconds": 90}


class Client:
    def __init__(self, account, env):
        self.ready = Event()
        self.subscribed = Event()
        self.messages = queue.Queue()
        self.acks = queue.Queue()
        self.client = paho.Client(paho.CallbackAPIVersion.VERSION2, protocol=paho.MQTTv5,
                                  reconnect_on_failure=False)
        self.client.username_pw_set(account, os.environ[env])
        self.client.tls_set(CA)
        self.client.on_connect = self.on_connect
        self.client.on_subscribe = lambda *_: self.subscribed.set()
        self.client.on_message = lambda _c, _u, message: self.messages.put(message)
        self.client.on_publish = lambda _c, _u, mid, reason, _p: self.acks.put((mid, reason))

    def on_connect(self, _client, _userdata, _flags, reason, _properties):
        assert not reason.is_failure, reason
        self.ready.set()

    def connect(self, topic, will=None):
        self.ready.clear()
        if will:
            self.client.will_set(will, "offline", qos=1, retain=True)
        self.client.connect("127.0.0.1", PORT, 15)
        self.client.loop_start()
        assert self.ready.wait(5)
        self.subscribed.clear()
        self.client.subscribe(topic, qos=1)
        assert self.subscribed.wait(5)

    def publish(self, topic, value, *, retain=False, permitted=True):
        payload = json.dumps(value) if isinstance(value, dict) else value
        sent = self.client.publish(topic, payload, qos=1, retain=retain)
        mid, reason = self.acks.get(timeout=5)
        assert mid == sent.mid and reason.is_failure is not permitted, (topic, reason)

    def drop_transport(self):
        self.client.socket().shutdown(socket.SHUT_RDWR)
        self.client.loop_stop()

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()


async def until(predicate, seconds=12):
    until_time = monotonic() + seconds
    while not predicate():
        assert monotonic() < until_time, "Condition not reached"
        await asyncio.sleep(0.05)


async def denied(call):
    try:
        await call
    except Unauthorized:
        return
    raise AssertionError("Expected Home Assistant to reject the request")


def discovery(client, prefix, component, name, **details):
    ident = prefix.split("hoerwelt-", 1)[1]
    client.publish(f"homeassistant/{component}/freekiosk_{ident}/{name}/config", {
        "name": name, "unique_id": f"fixture_{ident}_{name}",
        "device": {"identifiers": [f"freekiosk_{ident}"], "name": ident},
        "availability_topic": prefix + "/availability", **details,
    }, retain=True)


def publish_migration_discovery(first, second):
    a_id = A.split("hoerwelt-", 1)[1]
    b_id = B.split("hoerwelt-", 1)[1]
    root_a, root_b = f"freekiosk_{a_id}", f"freekiosk_{b_id}"
    uid = f"{root_a}_bonus"
    app_root = f"hoerwelt_{a_id}_de.ph1b.audiobook"
    for client, prefix, root in ((first, A, root_a), (second, B, root_b)):
        state_topic = prefix + "/media/fixture/history"
        client.publish(state_topic, "900", retain=True)
        discovery(client, prefix, "number", "migration_bonus", unique_id=f"{root}_bonus",
                  command_topic=prefix + "/set/device/bonus_minutes", min=0, max=1440,
                  state_topic=state_topic)
    discovery(first, A, "select", "migration_app", unique_id=f"{app_root}_time_category",
              device={"identifiers": [app_root], "name": "Fixture app", "via_device": root_a},
              command_topic=A + "/set/app/de.ph1b.audiobook/category",
              options=["hearing", "screen", "exempt"])
    discovery(first, A, "button", "migration_open", unique_id=f"{app_root}_open",
              device={"identifiers": [app_root], "name": "Fixture app", "via_device": root_a},
              command_topic=A + "/set/app/de.ph1b.audiobook/open")
    return uid, f"{root_b}_bonus", f"{app_root}_time_category", f"{app_root}_open"


async def migration_trial(hass, config, first, second, mqtt_entry, dev_a, dev_b, parent, child):
    from custom_components.hoerwelt.announcement import pairing_proof
    from custom_components.hoerwelt.migration import apply, inventory, journal

    registry = er.async_get(hass)
    assert not any(row.change for row in inventory(hass, dev_b.entry))
    uid, uid_b, app_uid, open_uid = publish_migration_discovery(first, second)
    lookup = registry.async_get_entity_id
    await until(lambda: lookup("number", "mqtt", uid) and lookup("number", "mqtt", uid_b)
                and lookup("select", "mqtt", app_uid) and lookup("button", "mqtt", open_uid))
    entity_a = lookup("number", "mqtt", uid)
    entity_b = lookup("number", "mqtt", uid_b)
    app = lookup("select", "mqtt", app_uid)
    old_open = lookup("button", "mqtt", open_uid)
    unrelated = registry.async_get_or_create("number", "mqtt", "another_free_kiosk_bonus",
                                             config_entry=mqtt_entry)
    unknown = lookup("button", "mqtt", "fixture_0123456789abcdef_hw03_disabled_legacy_control")
    await until(lambda: hass.states.get(entity_a) and hass.states.get(app) and hass.states.get(old_open))
    assert next(row for row in inventory(hass, dev_a.entry) if row.entity_id == app).change
    async_expose_entity(hass, "conversation", entity_a, True)
    await until(lambda: hass.states.get(entity_a).state in {"900", "900.0"})
    (config / "configuration.yaml").write_text(json.dumps({"automation": [{
        "id": "h13_fixture_reference", "alias": "H13 fixture reference",
        "triggers": [{"trigger": "event", "event_type": "h13_reference_only"}],
        "actions": [{"action": "number.set_value", "target": {"entity_id": entity_a},
                     "data": {"value": 20}}],
    }]}))
    await hass.services.async_call("automation", "reload", {}, blocking=True,
                                   context=Context(user_id=parent.id))
    await until(lambda: hass.states.get("automation.h13_fixture_reference"))
    old_registry_id = registry.async_get(entity_a).id
    baseline = hass.states.get(entity_a).state
    plan = inventory(hass, dev_a.entry)
    # Simulate interruption after the durable write-ahead record.
    original_save = type(journal(hass, dev_a.entry.entry_id)).async_save

    async def interrupted(self, payload):
        await original_save(self, payload)
        raise OSError("fixture interruption")

    with patch.object(type(journal(hass, dev_a.entry.entry_id)), "async_save", new=interrupted):
        try:
            await apply(hass, dev_a.entry, plan)
        except OSError:
            pass
        else:
            raise AssertionError("Expected fixture interruption")
    assert registry.async_get(entity_a).disabled_by is None
    assert (await journal(hass, dev_a.entry.entry_id).async_load())["status"] == "in_progress"

    base_url = "http://127.0.0.1:8123"
    endpoint = base_url + "/api/config/config_entries/options/flow"
    async with aiohttp.ClientSession() as session:
        headers = []
        for user in (parent, child):
            refresh = await hass.auth.async_create_refresh_token(user, client_id=base_url + "/")
            access = hass.auth.async_create_access_token(refresh)
            headers.append({"Authorization": f"Bearer {access}"})

        async def post(url, data, header):
            async with session.post(url, json=data, headers=header) as response:
                return response.status, await response.json() if response.status == 200 else None

        request = {"handler": dev_a.entry.entry_id}
        assert (await post(endpoint, request, {}))[0] == 401
        assert (await post(endpoint, request, headers[1]))[0] == 401

        async def pairing_step(entry, step):
            code, menu = await post(endpoint, {"handler": entry.entry_id}, headers[0])
            assert code == 200
            target = f"{endpoint}/{menu['flow_id']}"
            assert (await post(target, {"next_step_id": "pairing"}, headers[0]))[1]["type"] == "menu"
            assert (await post(target, {"next_step_id": step}, headers[0]))[1]["type"] == "form"
            return target

        previous_data = [dict(device.entry.data) for device in (dev_a, dev_b)]
        transfer = {}
        for device in (dev_a, dev_b):
            target = await pairing_step(device.entry, "generate_key")
            before = dict(device.entry.data)
            assert (await post(target, {"confirm": True}, headers[1]))[0] == 401
            assert (await post(target, {"confirm": False}, headers[0]))[1]["type"] == "form"
            assert device.entry.data == before
            code, result = await post(target, {"confirm": True}, headers[0])
            assert code == 200 and result["step_id"] == "transfer_key"
            transfer[device.prefix] = target
            assert result["description_placeholders"]["key"] == device.entry.data["announcement_key"]
            assert len(bytes.fromhex(device.entry.data["announcement_key"])) == 32
            field = next(field for field in result["data_schema"] if field["name"] == "pairing_qr")
            assert json.loads(field["selector"]["qr_code"]["data"]) == {
                "kind": "hoerwelt-announcement-v1",
                "prefix": device.prefix,
                "key": device.entry.data["announcement_key"],
            }

        assert dev_a.entry.data["announcement_key"] != dev_b.entry.data["announcement_key"]
        target = transfer[A]
        assert (await post(target, {"confirm": True}, headers[1]))[0] == 401
        async with asyncio.TaskGroup() as group:
            attempt = group.create_task(post(target, {"confirm": True}, headers[0]))
            await until(lambda: not first.messages.empty())
            message = first.messages.get_nowait()
            assert message.topic == A + "/set/announcement/speak" and not message.retain
            request_id = json.loads(message.payload)["id"]
            proof = pairing_proof(A, dev_a.entry.data["announcement_key"], request_id)
            response = {"id": request_id, "status": "received", "pairing_proof": proof}
            second.publish(A + "/announcement/status", response, permitted=False)
            second.publish(B + "/announcement/status", response)
            first.publish(A + "/announcement/status", dict(response, pairing_proof="00" * 32))
            assert not attempt.done()
            first.publish(A + "/announcement/status", response)
        assert attempt.result()[1]["reason"] == "pairing_verified"
        assert dev_a.entry.data["announcement_verified"] is True
        assert not dev_b.entry.data["announcement_verified"]

        target = await pairing_step(dev_b.entry, "revoke_key")
        assert (await post(target, {"confirm": True}, headers[0]))[1]["reason"] == "pairing_revoked"
        assert dev_b.entry.data["announcement_key"] is None
        for device, previous in zip((dev_a, dev_b), previous_data, strict=True):
            hass.config_entries.async_update_entry(device.entry, data=previous)
        print("PASS administrator-only key generation, per-device isolation and revocation")

        async def preview():
            code, menu = await post(endpoint, request, headers[0])
            assert code == 200 and menu["type"] == "menu", (code, menu)
            target = f"{endpoint}/{menu['flow_id']}"
            code, form = await post(target, {"next_step_id": "preview"}, headers[0])
            assert code == 200 and form["type"] == "form", (code, form)
            return target, form

        target, form = await preview()
        assert entity_a in form["description_placeholders"]["report"]
        assert app in form["description_placeholders"]["report"]
        assert "automation.h13_fixture_reference" in form["description_placeholders"]["report"]
        assert unknown in form["description_placeholders"]["report"]
        assert entity_b not in form["description_placeholders"]["report"]
        assert registry.async_get(entity_a).disabled_by is None
        assert hass.states.get(entity_a).state == baseline
        assert (await post(target, {"confirm": True}, headers[1]))[0] == 401
        assert registry.async_get(entity_a).disabled_by is None
        async_expose_entity(hass, "conversation", entity_a, False)
        assert (await post(target, {"confirm": True}, headers[0]))[1]["reason"] == "stale"
        assert registry.async_get(entity_a).disabled_by is None
        async_expose_entity(hass, "conversation", entity_a, True)

        target, _ = await preview()
        assert (await post(target, {"confirm": False}, headers[0]))[1]["type"] == "form"
        status, result = await post(target, {"confirm": True}, headers[0])
        assert status == 200 and result["reason"] == "completed", (status, result)
        assert registry.async_get(entity_a).disabled_by is er.RegistryEntryDisabler.USER
        assert registry.async_get(entity_a).id == old_registry_id
        assert not async_should_expose(hass, "conversation", entity_a)
        assert not hass.states.get(entity_a) and not hass.states.get(app)
        assert not registry.async_get(entity_b).disabled_by
        assert not registry.async_get(unrelated.entity_id).disabled_by
        assert not registry.async_get(unknown).disabled_by
        assert first.messages.empty()
        saved = await journal(hass, dev_a.entry.entry_id).async_load()
        assert saved["status"] == "completed" and not saved["pending"]
        assert saved["originals"][old_registry_id]["exposure"]["conversation"]
        assert len(saved["originals"]) == 3
        assert hass.states.get(old_open) is None
        try:
            await hass.services.async_call("button", "press", {"entity_id": old_open},
                                           blocking=True, context=Context(user_id=child.id))
        except ServiceValidationError:
            pass
        await asyncio.sleep(0.1)
        assert first.messages.empty(), "Retired button reached an overlapping, permitted topic"

        status, menu = await post(endpoint, request, headers[0])
        assert status == 200 and menu["type"] == "menu"
        log_url = f"{endpoint}/{menu['flow_id']}"
        status, result = await post(log_url, {"next_step_id": "protocol"}, headers[0])
        assert status == 200 and result["reason"] == "protocol"
        assert old_open in result["description_placeholders"]["report"]
        assert hass.states.get(old_open) is None

        target, _ = await preview()
        assert (await post(target, {"confirm": True}, headers[0]))[1]["reason"] == "unchanged"

    first.close()
    first.connect(A + "/set/#")
    publish_migration_discovery(first, second)
    await asyncio.sleep(0.5)
    assert not hass.states.get(entity_a) and not hass.states.get(app)
    assert registry.async_get(entity_a).disabled_by is er.RegistryEntryDisabler.USER
    assert registry.async_get(entity_b).disabled_by is None
    assert first.messages.empty()
    print("PASS H1.3: live admin UI, denied roles, preview and stale plan, interrupted journal, reversible registry identity,"
          " two devices, Assist, foreign/unknown preserved, MQTT reconnect, no device commands on overlapping topic")


async def check(hass, config, first, second, observer):
    entry = config_entries.ConfigEntry(
        domain="mqtt", title="Loopback TLS",
        data={"broker": "127.0.0.1", "port": PORT, "protocol": "5", "username": "ha",
              "password": os.environ["HW_LAB_HA"], "certificate": Path(CA).read_text()},
        source="user", version=mqtt.CONFIG_ENTRY_VERSION, minor_version=mqtt.CONFIG_ENTRY_MINOR_VERSION,
        options={}, unique_id=None,
        discovery_keys={}, subentries_data=(),
    )
    await hass.config_entries.async_add(entry)
    assert entry.state is config_entries.ConfigEntryState.LOADED, entry.state
    assert await mqtt.async_wait_for_mqtt_client(hass), entry.state
    for client, prefix in ((first, A), (second, B)):
        discovery(client, prefix, "sensor", "policy_state", state_topic=prefix + "/media/device/state")
        client.publish(prefix + "/availability", "online", retain=True)
    discovery(first, A, "button", "disabled_legacy_control", command_topic=A + "/set/reboot")
    registry = er.async_get(hass)
    discovery(first, A, "number", "disabled_legacy_bonus", command_topic=A + "/set/device/bonus_minutes",
              min=0, max=1440)
    legacy = registry.async_get_entity_id
    await until(lambda: legacy("button", "mqtt", "fixture_0123456789abcdef_hw03_disabled_legacy_control")
                and legacy("number", "mqtt", "fixture_0123456789abcdef_hw03_disabled_legacy_bonus"))

    first.publish(A + "/media/device/state", dict(BRIEF, remaining_seconds=41), retain=True)
    for prefix in (A, B):
        flow = await hass.config_entries.flow.async_init("hoerwelt", context={"source": "user"})
        created = await hass.config_entries.flow.async_configure(flow["flow_id"], {"device": prefix})
        assert created["type"] == "create_entry", created

    devices = hass.data["hoerwelt_h11"]
    dev_a = next(dev for dev in devices.values() if dev.prefix == A)
    dev_b = next(dev for dev in devices.values() if dev.prefix == B)
    await until(lambda: dev_a.online and dev_b.online and "bonus" in dev_a.entities)
    assert not dev_a.get("device"), "Retained time state should not be used by Hörwelt"
    first.publish(A + "/media/device/state", BRIEF)
    second.publish(B + "/media/device/state", dict(BRIEF, remaining_seconds=180))
    await until(lambda: dev_a.get("device").get("remaining_seconds") == 900
                and dev_b.get("device").get("remaining_seconds") == 180)
    for payload in ("not json", "[]", '{"revision":NaN}'):
        first.publish(A + "/media/device/state", payload)
    await asyncio.sleep(0.3)
    assert dev_a.get("device") == BRIEF, "Invalid JSON modified the last valid time state"
    assert dev_b.get("device").get("remaining_seconds") == 180

    parent = await hass.auth.async_create_user("Fixture parents", group_ids=["system-admin"])
    child = await hass.auth.async_create_user("Fixture users", group_ids=["system-users"])
    admin, normal = Context(user_id=parent.id), Context(user_id=child.id)

    async def call(domain, action, data, context, response=False):
        return await hass.services.async_call(domain, action, data, blocking=True, context=context,
                                               return_response=response)

    bonus = {"entity_id": dev_a.entities["bonus"].entity_id, "value": 15}
    for context in (normal, Context()):
        await denied(call("hoerwelt", "dashboard", {}, context, response=True))
        await denied(call("hoerwelt", "manage", {"device": dev_a.entry.entry_id, "operation": "bonus_add"}, context))
        await denied(call("number", "set_value", bonus, context))
    lock_draft = dev_a.entities["blocked"].entity_id
    assert not async_should_expose(hass, "conversation", lock_draft)
    assert not async_should_expose(hass, "conversation", dev_a.entities["device_live_limit"].entity_id)
    await denied(call("switch", "turn_on", {"entity_id": lock_draft}, Context()))
    registry.async_update_entity(lock_draft, aliases={"Hörwelt fixture switch"})
    shared_result = await conversation.async_converse(
        hass, "Turn on Hörwelt fixture switch", None, Context(), language="en"
    )
    assert shared_result.response.error_code
    assert not dev_a.drafts.get("blocked")
    hass.bus.async_fire("h12_unattended_trial", {"entity_id": lock_draft})
    automation = "automation.h12_unattended_fixture"
    await until(lambda: hass.states.get(automation).attributes.get("last_triggered"))
    await hass.async_block_till_done()
    assert not dev_a.drafts.get("blocked"), "An unattended automation changed a parental control"
    print("PASS automation: the real event-triggered automation could not change a parental switch")
    print("PASS Assist: protected switch is excluded from default exposure and a shared text request cannot change it")
    await denied(call("mqtt", "publish", {"topic": "fixture/disabled", "payload": "probe"}, normal))
    result = await call("hoerwelt", "dashboard", {}, admin, response=True)
    assert len(result["views"]) == 5 + len(hass.data["hoerwelt_h11"])
    await call("number", "set_value", bonus, admin)
    assert dev_a.drafts["bonus"] == 15
    async with aiohttp.ClientSession() as session:
        base_url = "http://127.0.0.1:8123"
        async with session.post(base_url + "/api/services/hoerwelt/manage", json={}) as response:
            assert response.status == 401, response.status
        for role, expected in ((parent, True), (child, False)):
            # Use Core-issued tokens against the live WebSocket API.
            refresh = await hass.auth.async_create_refresh_token(role, client_id=base_url + "/")
            access = hass.auth.async_create_access_token(refresh)
            async with session.ws_connect(base_url + "/api/websocket") as ws:
                assert (await ws.receive_json())["type"] == "auth_required"
                await ws.send_json({"type": "auth", "access_token": access})
                assert (await ws.receive_json())["type"] == "auth_ok"
                await ws.send_json({"id": 1, "type": "call_service", "domain": "hoerwelt",
                                    "service": "dashboard", "return_response": True})
                result = await ws.receive_json()
                assert result["type"] == "result" and result["id"] == 1
                assert result["success"] is expected, "Unexpected WebSocket access result"

    legacy_id = legacy("button", "mqtt", "fixture_0123456789abcdef_hw03_disabled_legacy_control")
    await call("button", "press", {"entity_id": legacy_id}, normal)
    legacy_bonus = legacy("number", "mqtt", "fixture_0123456789abcdef_hw03_disabled_legacy_bonus")
    await call("number", "set_value", {"entity_id": legacy_bonus, "value": 20}, normal)
    await asyncio.sleep(0.5)
    assert first.messages.empty(), "Legacy action unexpectedly reached device"
    print("PASS HA: core users, action permissions, no user context, WebSocket roles and anonymous HTTP")
    print("PASS legacy discovery: normal user can call legacy button and bonus rule; broker blocks both commands")

    order = {"device": dev_a.entry.entry_id, "operation": "bonus_add"}
    task = asyncio.create_task(call("hoerwelt", "manage", order, admin))
    message = await asyncio.to_thread(first.messages.get, True, 5)
    assert message.topic == A + "/set/policy" and not message.retain
    data = json.loads(message.payload)
    assert data["value"] == "15" and data["revision"] == 0
    reply = {"protocol": "h1", "request_id": data["request_id"], "confirmed": True,
             "revision": 1, "applied": dict(BRIEF, revision=1)}
    first.publish(A + "/policy_result", reply)
    first.publish(A + "/policy_result", reply)
    await task
    assert not dev_a.pending and second.messages.empty()
    print("PASS policy: correct recipient, non-retained request, duplicate confirmation ignored")

    for _ in range(3):
        old = dev_a
        assert await hass.config_entries.async_reload(old.entry.entry_id)
        dev_a = devices[old.entry.entry_id]
        assert dev_a is not old and not old.cancels and not old.listeners and not old.pending
    second.drop_transport()
    await until(lambda: not dev_b.online and not dev_b.get("device"))
    second.connect("freekiosk/#", will=B + "/availability")
    second.publish(B + "/availability", "online", retain=True)
    await until(lambda: dev_b.online)
    await asyncio.sleep(0.25)
    assert not dev_b.get("device")
    second.publish(B + "/media/device/state", BRIEF)
    await until(lambda: bool(dev_b.get("device")))
    print("PASS lifecycle: three reloads, listener cleanup, broker last will on transport loss and fresh state after reconnect")

    await migration_trial(hass, config, first, second, entry, dev_a, dev_b, parent, child)

    counts = Counter()
    db = config / "home-assistant_v2.db"

    def recorder_counts():
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as conn:
            return dict(conn.execute(
                "SELECT states_meta.entity_id, COUNT(*) FROM states JOIN states_meta USING (metadata_id) "
                "WHERE states_meta.entity_id LIKE 'sensor.%' GROUP BY states_meta.entity_id"
            ))

    first.publish(A + "/media/device/state", BRIEF)
    second.publish(B + "/media/device/state", BRIEF)
    await until(lambda: dev_a.get("device") == BRIEF and dev_b.get("device") == BRIEF)
    await asyncio.sleep(2)
    before = recorder_counts()
    while not observer.messages.empty():
        observer.messages.get_nowait()
    wall, cpu = monotonic(), process_time()
    cycles = int(os.environ.get("HW_LAB_SOAK_SECONDS", "60"))
    for _ in range(cycles):
        first.publish(A + "/media/device/state", BRIEF)
        second.publish(B + "/media/device/state", BRIEF)
        await asyncio.sleep(1)
    while not observer.messages.empty():
        counts[observer.messages.get_nowait().topic.rsplit("/", 1)[-1]] += 1
    after = recorder_counts()
    assert sum(counts.values()) >= 2 * cycles, counts
    print(json.dumps({"steady_fixture_wall_s": round(monotonic()-wall, 2),
                      "ha_process_cpu_s": round(process_time()-cpu, 3),
                      "ha_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      "broker_messages_observed_by_suffix": dict(counts),
                      "sensor_rows_added": sum(after.values()) - sum(before.values()),
                      "recorder_file_bytes": db.stat().st_size}))
    for cycle in range(3):
        removed = await hass.config_entries.async_remove(dev_b.entry.entry_id)
        assert not removed["require_restart"]
        assert not dev_b.cancels and not dev_b.listeners and not dev_b.pending
        if cycle < 2:
            flow = await hass.config_entries.flow.async_init("hoerwelt", context={"source": "user"})
            created = await hass.config_entries.flow.async_configure(flow["flow_id"], {"device": B})
            assert created["type"] == "create_entry", created
            dev_b = next(dev for dev in devices.values() if dev.prefix == B)
    print("PASS lifecycle: remove, re-add and remove the second device with no live listeners")


async def restart_and_verify(config):
    hass = HomeAssistant(str(config))
    loader.async_setup(hass)
    assert await bootstrap.async_from_config_dict({"homeassistant": {}, "mqtt": {}}, hass) is hass
    await hass.async_start()
    try:
        assert await mqtt.async_wait_for_mqtt_client(hass)
        registry = er.async_get(hass)
        uid = "freekiosk_0123456789abcdef_hw03_bonus"
        entity_id = registry.async_get_entity_id("number", "mqtt", uid)
        assert entity_id and registry.async_get(entity_id).disabled_by is er.RegistryEntryDisabler.USER
        await asyncio.sleep(0.5)
        assert hass.states.get(entity_id) is None
        with sqlite3.connect(f"file:{config / 'home-assistant_v2.db'}?mode=ro", uri=True) as db:
            total, = db.execute(
                "SELECT COUNT(*) FROM states JOIN states_meta USING (metadata_id) "
                "WHERE states_meta.entity_id = ?", (entity_id,)
            ).fetchone()
        assert total > 0, "Previous Recorder rows did not survive the migration"
        print("PASS H1.3: real HA restart preserves the disabled registry entry and previous Recorder rows")
    finally:
        await hass.async_stop(force=True)


async def run(config, first, second, observer):
    hass = HomeAssistant(str(config))
    loader.async_setup(hass)
    assert await bootstrap.async_from_config_dict({
        "homeassistant": {}, "http": {"server_host": "127.0.0.1"},
        "api": {}, "config": {}, "websocket_api": {}, "conversation": {}, "recorder": {"commit_interval": 1},
        "automation": [{
            "id": "h12_unattended_fixture", "alias": "H12 unattended fixture",
            "triggers": [{"trigger": "event", "event_type": "h12_unattended_trial"}],
            "actions": [{"action": "switch.turn_on",
                         "target": {"entity_id": "{{ trigger.event.data.entity_id }}"}}],
        }],
    }, hass) is hass
    await hass.async_start()
    try:
        await check(hass, config, first, second, observer)
    finally:
        await hass.async_stop(force=True)


def main():
    logging.basicConfig(level=logging.WARNING)
    first = Client("player_a", "HW_LAB_A")
    second = Client("player_b", "HW_LAB_B")
    observer = Client("ha", "HW_LAB_HA")
    try:
        first.connect(A + "/set/#")
        second.connect("freekiosk/#", will=B + "/availability")
        observer.connect("freekiosk/#")
        first.publish(A + "/set/policy", "fixture", permitted=False)
        first.publish(B + "/availability", "fixture", permitted=False)
        second.publish(A + "/media/device/state", "fixture", permitted=False)
        first.publish("homeassistant/sensor/freekiosk_1123456789abcdef_hw03/fixture/config", "", permitted=False)
        observer.publish(A + "/media/device/state", "fixture", permitted=False)
        print("PASS ACL: per-device state and discovery, device cannot write commands, HA cannot write device state")
        with tempfile.TemporaryDirectory() as temporary:
            config = Path(temporary)
            (config / "configuration.yaml").write_text("{}\n")
            shutil.copytree(Path("/project/custom_components"), config / "custom_components")
            sys.path.insert(0, temporary)
            async def boot_twice():
                await run(config, first, second, observer)
                await restart_and_verify(config)

            asyncio.run(boot_twice())
    finally:
        for client in (first, second, observer):
            client.close()


if __name__ == "__main__":
    main()
