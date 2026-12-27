"""Live H1 contract. Android remains the authority for every rule."""

import asyncio
import json
from collections import defaultdict
from datetime import timedelta
import re
from time import time
from uuid import uuid4

from homeassistant.components import mqtt
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .discovery import shared_device_info
from .protocol import decode, device_id, number

DOMAIN = "hoerwelt"
APP = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+")
TEAMS = "com.microsoft.teams"
ACTIONS = {"device_lock", "bonus_subtract", "limit_minutes", "bonus_add", "blocked", "limits_enabled", "week_profile", "travel_until", "category"}
QUICK = ("Das Essen ist fertig.", "Bitte Zähne putzen.", "Zeit zum Schlafen.",
         "Bitte nach unten kommen.", "Noch zehn Minuten.", "Bitte das Hörspiel beenden.")
NOTICES = {
    "hearing_low": ("Hörzeit wird knapp", "device", "remaining_seconds"),
    "screen_low": ("Bildschirmzeit wird knapp", "screen", "remaining_seconds"),
    "hearing_done": ("Die Hörzeit ist aufgebraucht", "device", "remaining_seconds"),
    "screen_done": ("Die Bildschirmzeit ist aufgebraucht", "screen", "remaining_seconds"),
    "bonus": ("Zusatzzeit wurde freigegeben", "device", "total_bonus_minutes"),
    "schedule": ("Die Sperrzeit beginnt", "device", "block_reasons"),
    "battery": ("Der Akku ist fast leer", "diag", "percent"),
}


def announcement_key(hass, entry):
    """Use legacy YAML only until a key has been explicitly configured or cleared."""
    if "announcement_key" in entry.data:
        return entry.data["announcement_key"]
    return hass.data.get(DOMAIN + "_announcement_keys", {}).get(entry.data["prefix"])


async def require_parent(hass, context):
    user = await hass.auth.async_get_user(context.user_id) if context and context.user_id else None
    if user is None or not user.is_active or not user.is_admin:
        raise Unauthorized()


NO_TARGET = "Bitte wählen"


def target_options(devices):
    ordered = sorted(devices, key=lambda d: (d.entry.title.casefold(), d.entry.entry_id))
    options = {NO_TARGET: ()}
    for index, device in enumerate(ordered, 1):
        options[f"Handy {index} · {device.entry.title}"] = (device.entry.entry_id,)
    if len(ordered) > 1:
        options["Beide" if len(ordered) == 2 else "Alle"] = tuple(d.entry.entry_id for d in ordered)
    return options


def copy_day(limits, windows, source, target):
    days = limits.split(",")
    if len(days) != 7 or not 1 <= source <= 7 or not 1 <= target <= 7:
        raise HomeAssistantError("Sieben Wochentage erforderlich.")
    slots = [] if windows == "off" else windows.split(";")
    if any(not re.fullmatch(r"[1-7]@\d\d:\d\d-\d\d:\d\d", slot) for slot in slots):
        raise HomeAssistantError("Ungültiges Zeitfenster.")
    copied = [str(target) + slot[1:] for slot in slots if slot[0] == str(source)]
    slots = [slot for slot in slots if slot[0] != str(target)] + copied
    days[target - 1] = days[source - 1]
    result = ";".join(slots) or "off"
    if len(result) > 255:
        raise HomeAssistantError("Der Wochenplan ist zu lang.")
    return ",".join(days), result


class Device:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.prefix = entry.data["prefix"]
        self.ident = device_id(self.prefix)
        self.device_info = shared_device_info(hass, self.ident, entry.title)
        self.store = Store(hass, 1, f"hoerwelt.h11.{self.ident}")
        self.drafts = {}
        self.quick_targets = ()
        self.baseline = None
        self.last_notice = {}
        self.states = {}
        self.received = {}
        self.apps = {}
        self.online = False
        self.entities = {}
        self.player = None
        self.listeners = set()
        self.pending = {}
        self.locks = defaultdict(asyncio.Lock)
        self.cancels = []

    async def start(self):
        saved = await self.store.async_load() or {}
        self.drafts = saved.get("drafts", {})
        self.last_notice = saved.get("notices", {})
        # Keep legacy quick texts as defaults when migrating a package installation.
        changed = False
        for index, default in enumerate(QUICK, 1):
            old = self.hass.states.get(f"input_text.h1_quick_{index}")
            if old and old.state not in ("", "unknown", "unavailable"):
                default = old.state[:200]
            key = f"quick_{index}"
            if key not in self.drafts:
                self.drafts[key] = default
                changed = True
        if changed:
            await self.flush()
        for suffix, handler in (
            ("availability", self.availability), ("state", self.diagnostics),
            ("media/device/state", self.hearing), ("media/screen/state", self.screen),
            ("media/app/+/state", self.app), ("family/teams/state", self.teams),
            ("policy_result", self.ack),
        ):
            self.cancels.append(await mqtt.async_subscribe(self.hass, f"{self.prefix}/{suffix}", handler))
        self.cancels.append(mqtt.async_subscribe_connection_status(self.hass, self.broker))
        self.cancels.append(async_track_time_interval(self.hass, self.expire, timedelta(seconds=5)))

    def stop(self):
        for cancel in reversed(self.cancels):
            cancel()
        self.cancels.clear()
        for request in self.pending.values():
            if not request.done():
                request.cancel()

    def store_data(self):
        return {"drafts": dict(self.drafts), "notices": dict(self.last_notice)}

    def save(self):
        self.store.async_delay_save(self.store_data, 1)

    async def flush(self):
        await self.store.async_save(self.store_data())

    def set_draft(self, key, value):
        self.drafts[key] = value
        self.save()
        self.changed()

    @callback
    def changed(self):
        for listener in tuple(self.listeners):
            listener()

    @callback
    def expire(self, _now):
        expired = [scope for scope, received in self.received.items()
                   if time() - received > (90 if scope == "diag" else 30)]
        for scope in expired:
            self.received.pop(scope)
        if expired:
            self.changed()

    def get(self, scope):
        if not self.online or time() - self.received.get(scope, 0) > (90 if scope == "diag" else 30):
            return {}
        return self.states.get(scope, {})

    def update(self, scope, data):
        before = self.get(scope)
        self.states[scope] = data
        self.received[scope] = time()
        if data != before:
            self.changed()
            if before and self.online:
                self.notice(scope, before, data)

    @callback
    def availability(self, message):
        self.online = message.payload == "online"
        self.broker(self.online)

    @callback
    def broker(self, connected):
        if not connected:
            self.online = False
            self.received.clear()
        self.changed()

    @callback
    def diagnostics(self, message):
        data = decode(message.payload)
        stamp = number(data.get("reported_at_ms"))
        if stamp is None or not -5 <= time() - stamp / 1000 <= 90:
            return
        battery, screen, audio, wifi, device = [data.get(k, {}) for k in ("battery", "screen", "audio", "wifi", "device")]
        if not all(isinstance(part, dict) for part in (battery, screen, audio, wifi, device)):
            return
        self.update("diag", {
            "percent": battery.get("level"), "charging": battery.get("charging"), "screen": screen.get("on"),
            "brightness": screen.get("brightness"), "volume": audio.get("volume"),
            "wifi": wifi.get("connected"), "version": device.get("version"),
        })

    @callback
    def hearing(self, message):
        if not message.retain and (data := decode(message.payload)):
            self.update("device", data)

    @callback
    def screen(self, message):
        if not message.retain and (data := decode(message.payload)):
            self.update("screen", data)

    @callback
    def teams(self, message):
        if not message.retain and (data := decode(message.payload)):
            self.update("teams", data)

    @callback
    def app(self, message):
        scope = message.topic.split("/")[-2]
        data = decode(message.payload)
        if message.retain or not APP.fullmatch(scope) or data.get("package") != scope:
            return
        if data.get("installed") is False:
            self.apps.pop(scope, None)
        elif data.get("installed") is True or (data.get("installed") is None and type(data.get("revision")) is int):
            self.apps[scope] = str(data.get("app") or scope)[:80]
        self.update(scope, data)

    @callback
    def ack(self, message):
        data = decode(message.payload)
        request_id = data.get("request_id")
        if message.retain or data.get("protocol") != "h1" or not isinstance(request_id, str):
            return
        future = self.pending.get(request_id)
        if future and not future.done():
            future.set_result(data)

    async def send_policy(self, scope, action, value, baseline=None):
        if action not in ACTIONS or scope not in ("device", "screen") and scope not in self.apps:
            raise HomeAssistantError("Regelbereich oder Aktion unbekannt.")
        if action == "category" and scope == TEAMS and value == "hearing":
            raise HomeAssistantError("Teams ist keine Hör-App.")
        async with self.locks[scope]:
            state = self.get(scope)
            if action == "device_lock" and (scope != "device" or type(state.get("device_locked")) is not bool):
                raise HomeAssistantError("Komplettsperre benötigt Android Build 87 oder neuer.")
            if action == "bonus_subtract" and type(state.get("deducted_seconds")) is not int:
                raise HomeAssistantError("Zeitabzug benötigt Android Build 87 oder neuer.")
            rev = state.get("revision")
            day = state.get("day")
            if type(rev) is not int or not isinstance(day, str):
                raise HomeAssistantError("Kein aktueller Regelstand. Gerät offline oder App nicht freigegeben.")
            if baseline is not None and baseline != rev:
                raise HomeAssistantError("Wochenplan hat sich geändert. Aktuellen Stand laden.")
            request_id = uuid4().hex
            future = asyncio.get_running_loop().create_future()
            self.pending[request_id] = future
            payload = {"v": 1, "scope": scope if scope in ("device", "screen") else "app",
                       "package": scope if scope in self.apps else "", "action": action,
                       "value": str(value), "revision": rev, "day": day,
                       "request_id": request_id, "issued_ms": int(time() * 1000)}
            try:
                await mqtt.async_publish(self.hass, self.prefix + "/set/policy", json.dumps(payload), qos=1, retain=False)
                ack = await asyncio.wait_for(future, 12)
            except TimeoutError as error:
                raise HomeAssistantError("Keine Bestätigung. Vor Wiederholung den Iststand prüfen.") from error
            finally:
                self.pending.pop(request_id, None)
            self.update("result", {key: ack.get(key) for key in ("action", "confirmed", "revision", "error")})
            if ack.get("confirmed") is not True:
                raise HomeAssistantError("Gerät hat den Auftrag abgelehnt: " + str(ack.get("error"))[:110])
            applied = ack.get("applied")
            if isinstance(applied, dict) and applied.get("revision") == ack.get("revision"):
                self.update(scope, applied)
            return ack.get("revision")

    def notice(self, scope, old, new):
        if not self.player or (day := self.get("device").get("day")) is None:
            return
        for key, (label, tracked, field) in NOTICES.items():
            if tracked != scope and not (key in ("bonus", "schedule") and scope == "screen"):
                continue
            if not self.drafts.get("notify_" + key) or self.last_notice.get(key) == day:
                continue
            before, after = old.get(field), new.get(field)
            if key.startswith("hearing") and new.get("native_voice_warnings") is not False:
                continue
            if key == "schedule":
                triggered = isinstance(before, list) and isinstance(after, list) and "schedule" not in before and "schedule" in after
            elif number(before) is None or number(after) is None:
                continue
            elif key.endswith("_low"):
                triggered = before > int(self.drafts.get("warn", 3)) * 60 >= after > 0
            elif key.endswith("_done"):
                reasons = new.get("block_reasons")
                triggered = before > 0 == after and isinstance(reasons, list) and "daily_limit" in reasons
            elif key == "bonus":
                triggered = after > before and old.get("day") == day
            else:
                triggered = before > 15 >= after >= 0
            if triggered:
                self.last_notice[key] = day
                self.save()
                self.entry.async_create_background_task(
                    self.hass,
                    self.player.async_announce(
                        self.drafts.get("message_" + key) or label + ".",
                        int(self.drafts.get("announce_volume", 60)), False),
                    "Hörwelt automatic announcement",
                )
