"""One non-polling media player for each configured Hörwelt MQTT prefix."""

import json

from homeassistant.components import mqtt
from homeassistant.components.media_player import MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .announcement import STATES as ANNOUNCEMENT_STATES, signed_order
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
    import voluptuous as vol
    from homeassistant.helpers import entity_platform

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        "announce", {vol.Required("text"): str, vol.Optional("volume", default=60): vol.All(int, vol.Range(min=0, max=100)),
                     vol.Optional("beep", default=False): bool}, "async_announce",
    )
    platform.async_register_entity_service("stop_announcement", {}, "async_stop_announcement")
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
        self._network_audio = False
        self._network_playing = False
        self._job = None
        self._cancel_job = None

    @property
    def available(self):
        return self._online and bool(self._snapshot)

    @property
    def state(self):
        return MediaPlayerState.PLAYING if self._network_playing else STATES.get(self._snapshot.get("playback", ""))

    @property
    def supported_features(self):
        if not self.available or self._snapshot.get("allow_control") is not True:
            return MediaPlayerEntityFeature(0)
        features = MediaPlayerEntityFeature.VOLUME_SET
        if self._network_audio:
            features |= MediaPlayerEntityFeature.PLAY_MEDIA
        if self._network_playing:
            features |= MediaPlayerEntityFeature.STOP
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
        return {"hoerwelt_status": self._snapshot.get("playback"),
                "hoerwelt_announcement": self._job,
                "hoerwelt_network_playing": self._network_playing}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        for suffix, handler in (("availability", self._availability), ("state", self._device_state),
                                ("media/player/state", self._player_state),
                                ("announcement/status", self._announcement_status), ("audio_result", self._audio_status)):
            qos = 1 if suffix == "announcement/status" else 0
            self.async_on_remove(await mqtt.async_subscribe(self.hass, f"{self._prefix}/{suffix}", handler, qos=qos))
        self.async_on_remove(self._clear_snapshot)
        self.async_on_remove(self._clear_job_timer)
        self.async_on_remove(mqtt.async_subscribe_connection_status(self.hass, self._broker_connection))

    @callback
    def _broker_connection(self, connected):
        if not connected:
            self._online = False
            self._lost_announcement()
            self._network_playing = False
            self._clear_snapshot()
            self._volume = None
            self.async_write_ha_state()

    @callback
    def _availability(self, message):
        self._online = message.payload == "online"
        if not self._online:
            self._lost_announcement()
            self._network_playing = False
            self._clear_snapshot()
            self._volume = None
        self.async_write_ha_state()

    @callback
    def _device_state(self, message):
        audio = decode(message.payload).get("audio")
        value = number(audio.get("volume"), upper=100) if isinstance(audio, dict) else None
        self._volume = value / 100 if value is not None else None
        self._network_audio = isinstance(audio, dict) and audio.get("networkPlayback") is True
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
        if self._network_playing:
            await mqtt.async_publish(self.hass, f"{self._prefix}/set/audio_stop", "PRESS", qos=0, retain=False)
            return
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

    @callback
    def _audio_status(self, message):
        data = decode(message.payload)
        if data.get("action") == "audioPlay":
            self._network_playing = data.get("status") == "started"
            self.async_write_ha_state()

    async def async_play_media(self, media_type, media_id, **kwargs):
        """HA-generated TTS URLs and ordinary audio share the normal Android budget."""
        if not self.available or not self._network_audio or self._snapshot.get("allow_control") is not True:
            raise HomeAssistantError("Hörwelt network audio is unavailable")
        if media_type not in ("music", "audio", "url") and not str(media_type).startswith("audio/"):
            raise HomeAssistantError("Hörwelt accepts audio only")
        from homeassistant.components import media_source
        from homeassistant.components.media_player import async_process_play_media_url

        if media_source.is_media_source_id(media_id):
            media_id = (await media_source.async_resolve_media(self.hass, media_id, self.entity_id)).url
        url = async_process_play_media_url(self.hass, media_id)
        if not url.startswith(("https://", "http://")):
            raise HomeAssistantError("An HTTP(S) audio URL is required")
        await mqtt.async_publish(self.hass, f"{self._prefix}/set/audio_play",
                                 json.dumps({"url": url, "loop": False, "volume": 100}), qos=0, retain=False)

    def _clear_job_timer(self):
        if self._cancel_job is not None:
            self._cancel_job()
            self._cancel_job = None

    def _lost_announcement(self):
        if self._job and self._job["status"] in {"sent", "received", "started"}:
            self._clear_job_timer()
            self._job = dict(self._job, status="failed", error="connection_lost")

    @callback
    def _announcement_timeout(self, _now):
        self._cancel_job = None
        self._job = dict(self._job, status="failed", error="device_timeout")
        self.async_write_ha_state()

    @callback
    def _announcement_status(self, message):
        data = decode(message.payload)
        status = data.get("status")
        if not self._job or data.get("id") != self._job["id"] or not isinstance(status, str) or status not in ANNOUNCEMENT_STATES:
            return
        if self._job["status"] in {"completed", "cancelled", "failed"}:
            return
        if status == "received" and self._job["status"] == "started":
            return
        self._clear_job_timer()
        error = data.get("error")
        self._job = {"id": self._job["id"], "status": status, "error": error if isinstance(error, str) else None}
        if status in {"received", "started"}:
            self._cancel_job = async_call_later(self.hass, 45, self._announcement_timeout)
        self.async_write_ha_state()

    async def _send_announcement(self, action, **data):
        if not self._online:
            self._clear_job_timer()
            self._job = {"id": None, "status": "failed", "error": "offline"}
            self.async_write_ha_state()
            raise HomeAssistantError("Hörwelt is offline")
        key = self.hass.data.get("hoerwelt_announcement_keys", {}).get(self._prefix)
        try:
            order = signed_order(self._prefix, action, key, **data)
        except ValueError as exc:
            self._clear_job_timer()
            self._job = {"id": None, "status": "failed", "error": "missing_key" if not key else "invalid_request"}
            self.async_write_ha_state()
            raise HomeAssistantError(str(exc)) from exc
        self._clear_job_timer()
        self._job = {"id": order["id"], "status": "sent", "error": None}
        self._cancel_job = async_call_later(self.hass, 30, self._announcement_timeout)
        self.async_write_ha_state()
        try:
            await mqtt.async_publish(self.hass, f"{self._prefix}/set/announcement/{action}",
                                     json.dumps(order), qos=1, retain=False)
        except Exception:
            self._clear_job_timer()
            self._job = dict(self._job, status="failed", error="publish_failed")
            self.async_write_ha_state()
            raise

    async def async_announce(self, text, volume=60, beep=False):
        await self._send_announcement("speak", text=text, volume=volume, beep=beep)

    async def async_stop_announcement(self):
        await self._send_announcement("stop")
