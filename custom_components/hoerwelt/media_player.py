"""One non-polling media player for each configured Hörwelt MQTT prefix."""

import json

from homeassistant.components import mqtt
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .protocol import can_dispatch, decode, device_id, number, seconds

FEATURES = {
    "play": MediaPlayerEntityFeature.PLAY,
    "pause": MediaPlayerEntityFeature.PAUSE,
    "stop": MediaPlayerEntityFeature.STOP,
    "next": MediaPlayerEntityFeature.NEXT_TRACK,
    "previous": MediaPlayerEntityFeature.PREVIOUS_TRACK,
    "seek": MediaPlayerEntityFeature.SEEK,
}
STATES = {
    "playing": MediaPlayerState.PLAYING,
    "paused": MediaPlayerState.PAUSED,
    "buffering": MediaPlayerState.BUFFERING,
    "seeking": MediaPlayerState.BUFFERING,
    "stopped": MediaPlayerState.IDLE,
    "idle": MediaPlayerState.IDLE,
}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([HoerweltPlayer(entry.data["prefix"], entry.title)])


class HoerweltPlayer(MediaPlayerEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_name = "Mediaplayer"

    def __init__(self, prefix, name):
        self._prefix = prefix
        identifier = device_id(prefix)
        self._attr_unique_id = f"hoerwelt_{identifier}_player"
        self._attr_device_info = DeviceInfo(identifiers={("mqtt", f"freekiosk_{identifier}")}, default_name=name)
        self._online = False
        self._snapshot = {}
        self._volume = None
        self._position_timestamp = None
        self._cancel_expiry = None

    @property
    def available(self):
        return self._online and bool(self._snapshot)

    @property
    def state(self):
        return STATES.get(self._snapshot.get("playback", ""))

    @property
    def supported_features(self):
        if not self.available or self._snapshot.get("allow_control") is not True:
            return MediaPlayerEntityFeature(0)
        features = MediaPlayerEntityFeature.VOLUME_SET
        for action, feature in FEATURES.items():
            if can_dispatch(self._snapshot, action):
                features |= feature
        return features

    @property
    def media_title(self):
        return self._snapshot.get("title")

    @property
    def app_name(self):
        return self._snapshot.get("app")

    @property
    def app_id(self):
        return self._snapshot.get("package")

    @property
    def media_position(self):
        return seconds(self._snapshot.get("estimated_position_ms"))

    @property
    def media_position_updated_at(self):
        return self._position_timestamp

    @property
    def media_duration(self):
        return seconds(self._snapshot.get("duration_ms"))

    @property
    def volume_level(self):
        return self._volume

    @property
    def extra_state_attributes(self):
        return {"hoerwelt_status": self._snapshot.get("playback")}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        for suffix, handler in (("availability", self._availability), ("state", self._device_state),
                                ("media/player/state", self._player_state)):
            self.async_on_remove(await mqtt.async_subscribe(self.hass, f"{self._prefix}/{suffix}", handler))
        self.async_on_remove(self._clear_snapshot)
        self.async_on_remove(mqtt.async_subscribe_connection_status(self.hass, self._broker_connection))

    @callback
    def _broker_connection(self, connected):
        if not connected:
            self._online = False
            self._clear_snapshot()
            self._volume = None
            self.async_write_ha_state()

    @callback
    def _availability(self, message):
        self._online = message.payload == "online"
        if not self._online:
            self._clear_snapshot()
            self._volume = None
        self.async_write_ha_state()

    @callback
    def _device_state(self, message):
        audio = decode(message.payload).get("audio")
        value = number(audio.get("volume"), upper=100) if isinstance(audio, dict) else None
        self._volume = value / 100 if value is not None else None
        self.async_write_ha_state()

    @callback
    def _player_state(self, message):
        data = decode(message.payload)
        if not self._online or not isinstance(data.get("playback"), str):
            return
        self._clear_snapshot()
        self._snapshot = data
        self._position_timestamp = dt_util.utcnow() if self.media_position is not None else None
        self._cancel_expiry = async_call_later(self.hass, 20, self._expire_snapshot)
        self.async_write_ha_state()

    def _clear_snapshot(self):
        if self._cancel_expiry:
            self._cancel_expiry()
            self._cancel_expiry = None
        self._snapshot = {}
        self._position_timestamp = None

    @callback
    def _expire_snapshot(self, _now):
        self._cancel_expiry = None
        self._clear_snapshot()
        self.async_write_ha_state()

    async def _transport(self, action):
        if not self.available or not can_dispatch(self._snapshot, action):
            raise HomeAssistantError("Hörwelt cannot run this action in the current state")
        await mqtt.async_publish(self.hass, f"{self._prefix}/set/player", action, qos=0, retain=False)

    async def async_media_play(self):
        await self._transport("play")

    async def async_media_pause(self):
        await self._transport("pause")

    async def async_media_stop(self):
        await self._transport("stop")

    async def async_media_next_track(self):
        await self._transport("next")

    async def async_media_previous_track(self):
        await self._transport("previous")

    async def async_media_seek(self, position):
        if not self.available or not can_dispatch(self._snapshot, "seek") or number(position, upper=604800) is None:
            raise HomeAssistantError("Hörwelt cannot seek in the current state")
        pkg = self.app_id
        if not isinstance(pkg, str) or not pkg:
            raise HomeAssistantError("Hörwelt has no selected app")
        await mqtt.async_publish(
            self.hass, f"{self._prefix}/set/player",
            json.dumps({"package": pkg, "action": "seek", "position_ms": round(position * 1000)}),
            qos=0, retain=False,
        )

    async def async_set_volume_level(self, volume):
        if not self.available or self._snapshot.get("allow_control") is not True or number(volume, upper=1) is None:
            raise HomeAssistantError("Hörwelt volume control is unavailable")
        await mqtt.async_publish(self.hass, f"{self._prefix}/set/volume", str(round(volume * 100)), qos=0, retain=False)
