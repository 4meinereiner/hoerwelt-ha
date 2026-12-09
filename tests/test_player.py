"""Exercise two actual adapters against an isolated in-memory MQTT fixture."""

from collections import defaultdict
from datetime import datetime, timezone
from enum import Enum, IntFlag, auto
import importlib.util
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


class PlayerEntity:
    async def async_added_to_hass(self):
        pass

    def async_on_remove(self, remove):
        self.removers.append(remove)

    def async_write_ha_state(self):
        pass


class Feature(IntFlag):
    PLAY = auto()
    PAUSE = auto()
    STOP = auto()
    NEXT_TRACK = auto()
    PREVIOUS_TRACK = auto()
    SEEK = auto()
    VOLUME_SET = auto()
    PLAY_MEDIA = auto()


class State(Enum):
    PLAYING = auto()
    PAUSED = auto()
    IDLE = auto()
    BUFFERING = auto()


class AdapterError(Exception):
    pass


class Broker:
    def __init__(self):
        self.subscribers = defaultdict(list)
        self.connection = []
        self.sent = []
        self.timers = []

    async def subscribe(self, hass, topic, handler, **kwargs):
        self.subscribers[topic].append(handler)
        return lambda: self.subscribers[topic].remove(handler)

    def subscribe_connection(self, hass, handler):
        self.connection.append(handler)
        return lambda: self.connection.remove(handler)

    async def publish(self, hass, topic, payload, **flags):
        self.sent.append((topic, payload, flags))

    def receive(self, prefix, suffix, payload):
        for handler in self.subscribers[f"{prefix}/{suffix}"]:
            handler(SimpleNamespace(payload=payload))

    def timer(self, hass, delay, handler):
        self.timers.append(handler)
        return lambda: self.timers.remove(handler)

    def expire(self):
        for handler in list(self.timers):
            self.timers.remove(handler)
            handler(None)


def load_player(broker):
    modules = {}

    def add(name, **members):
        module = modules[name] = ModuleType(name)
        module.__dict__.update(members)
        return module

    mqtt = add("homeassistant.components.mqtt", async_subscribe=broker.subscribe,
               async_publish=broker.publish, async_subscribe_connection_status=broker.subscribe_connection)
    add("homeassistant")
    add("homeassistant.components", mqtt=mqtt)
    add("homeassistant.components.media_player", MediaPlayerEntity=PlayerEntity,
        MediaPlayerEntityFeature=Feature, MediaPlayerState=State)
    add("homeassistant.core", callback=lambda f: f)
    add("homeassistant.exceptions", HomeAssistantError=AdapterError)
    add("homeassistant.helpers")
    add("homeassistant.helpers.device_registry", DeviceInfo=lambda **kwargs: kwargs)
    add("homeassistant.helpers.event", async_call_later=broker.timer)
    add("homeassistant.util", dt=SimpleNamespace(utcnow=lambda: datetime.now(timezone.utc)))
    folder = Path(__file__).parents[1] / "custom_components" / "hoerwelt"
    add("b2_fixture", __path__=[str(folder)])
    spec = importlib.util.spec_from_file_location("b2_fixture.media_player", folder / "media_player.py")
    player = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(player)
    return player.HoerweltPlayer


class PlayerTest(unittest.IsolatedAsyncioTestCase):
    async def test_two_devices_blocked_play_disconnect_and_fresh_reconnect(self):
        broker = Broker()
        player = load_player(broker)
        first = "freekiosk/hoerwelt-0123456789abcdef_hw03"
        second = "freekiosk/hoerwelt-fedcba9876543210_hw03"
        one, two = player(first, "Hörwelt 1"), player(second, "Hörwelt 2")
        for entity in (one, two):
            entity.hass = object()
            entity.removers = []
            await entity.async_added_to_hass()
        self.assertNotEqual(one._attr_unique_id, two._attr_unique_id)
        self.assertEqual(one._attr_device_info["identifiers"], {("mqtt", "freekiosk_0123456789abcdef_hw03")})
        snapshot = {"allow_control": True, "play_allowed": False, "playback": "playing",
                    "supported_actions": 6, "estimated_position_ms": 1500, "title": "Buch 1"}
        broker.receive(first, "availability", "online")
        broker.receive(first, "media/player/state", json.dumps(snapshot))
        self.assertEqual(one.media_position, 1.5)
        self.assertEqual(one.media_title, "Buch 1")
        self.assertFalse(two.available)
        with self.assertRaises(AdapterError):
            await one.async_media_play()
        await one.async_media_pause()
        self.assertEqual(broker.sent, [(f"{first}/set/player", "pause", {"qos": 0, "retain": False})])
        broker.receive(second, "availability", "online")
        broker.receive(second, "media/player/state", json.dumps(dict(snapshot, play_allowed=True, title="Buch 2")))
        await two.async_media_play()
        self.assertEqual(broker.sent[-1][0], f"{second}/set/player")
        self.assertEqual(one.media_title, "Buch 1")
        broker.receive(first, "availability", "offline")
        self.assertFalse(one.available)
        self.assertTrue(two.available)
        for handler in broker.connection:
            handler(False)
            handler(True)
        broker.receive(second, "availability", "online")
        self.assertFalse(two.available)
        broker.receive(second, "media/player/state", json.dumps(snapshot))
        self.assertTrue(two.available)
        broker.expire()
        self.assertFalse(two.available)

class AnnouncementAdapterTest(unittest.IsolatedAsyncioTestCase):
    async def test_device_isolation_status_timeout_and_disconnect(self):
        broker = Broker()
        player = load_player(broker)
        first = "freekiosk/hoerwelt-0123456789abcdef_hw03"
        second = "freekiosk/hoerwelt-fedcba9876543210_hw03"
        one, two = player(first, "Hörwelt 1"), player(second, "Hörwelt 2")
        hass = SimpleNamespace(data={"hoerwelt_announcement_keys": {first: "01" * 32, second: "02" * 32}})
        for prefix, entity in ((first, one), (second, two)):
            entity.hass = hass
            entity.removers = []
            await entity.async_added_to_hass()
            broker.receive(prefix, "availability", "online")
        await one.async_announce("Essen", volume=55, beep=True)
        topic, payload, flags = broker.sent[-1]
        request = json.loads(payload)
        self.assertEqual(topic, first + "/set/announcement/speak")
        self.assertEqual(flags, {"qos": 1, "retain": False})
        self.assertEqual(one.extra_state_attributes["hoerwelt_announcement"]["status"], "sent")
        self.assertIsNone(two.extra_state_attributes["hoerwelt_announcement"])
        started = json.dumps({"id": request["id"], "status": "started"})
        broker.receive(second, "announcement/status", started)
        self.assertEqual(one.extra_state_attributes["hoerwelt_announcement"]["status"], "sent")
        broker.receive(first, "announcement/status", started)
        self.assertEqual(one.extra_state_attributes["hoerwelt_announcement"]["status"], "started")
        broker.receive(first, "availability", "offline")
        self.assertEqual(one.extra_state_attributes["hoerwelt_announcement"]["error"], "connection_lost")
        with self.assertRaises(AdapterError):
            await one.async_announce("Offline")
        self.assertEqual(one.extra_state_attributes["hoerwelt_announcement"]["error"], "offline")
        await two.async_stop_announcement()
        self.assertEqual(broker.sent[-1][0], second + "/set/announcement/stop")
        broker.expire()
        self.assertEqual(two.extra_state_attributes["hoerwelt_announcement"]["error"], "device_timeout")
