"""Admin-bound H1 actions. No generic MQTT service gets exposed by this adapter."""

import asyncio
from datetime import date

import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service

from .dashboard import render
from .runtime import ACTIONS, DOMAIN, QUICK, TEAMS, copy_day, require_parent

OTHER = {"quick_adjust", "lock_device", "unlock_device", "app_block", "app_unblock", "week_load", "week_copy", "open", "brightness", "volume", "speak", "stop", "pause_all", "quick_bonus", "block_budgets", "unblock_budgets"}
MANAGE = vol.Schema({
    vol.Required("device"): str,
    vol.Required("operation"): vol.In((ACTIONS - {"device_lock"}) | OTHER),
    vol.Optional("targets"): [str],
    vol.Optional("source"): str,
    vol.Optional("package"): str,
    vol.Optional("quick"): vol.All(vol.Coerce(int), vol.Range(min=1, max=6)),
    vol.Optional("budget"): vol.In(("device", "screen")),
    vol.Optional("minutes"): vol.All(int, vol.Range(min=-1440, max=1440)),
    vol.Optional("text"): vol.All(str, vol.Length(min=1, max=200)),
})
SPEAK = vol.Schema({
    vol.Required("entity_id"): cv.entity_ids,
    vol.Required("text"): vol.All(str, vol.Length(min=1, max=420)),
    vol.Optional("volume", default=60): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
    vol.Optional("beep", default=False): bool,
})
STOP = vol.Schema({vol.Required("entity_id"): cv.entity_ids})


def register_actions(hass):
    devices = hass.data[DOMAIN + "_h11"]

    async def dashboard(call):
        await require_parent(hass, call.context)
        if not devices:
            raise HomeAssistantError("Zuerst mindestens ein Hörwelt-Gerät einrichten.")
        return render(list(devices.values()), custom_cards=call.data.get("custom_cards", True))

    async def manage(call):
        await require_parent(hass, call.context)
        data = call.data
        origin = devices.get(data["device"])
        targets = list(dict.fromkeys(data.get("targets") or (data["device"],)))
        if not origin or any(key not in devices for key in targets):
            raise HomeAssistantError("Unbekanntes Hörwelt-Gerät.")
        draft = dict(origin.drafts)
        replies = await asyncio.gather(*[
            execute(origin, devices[key], data, draft, devices) for key in targets
        ], return_exceptions=True)
        errors = [f"{devices[key].entry.title}: {result}" for key, result in zip(targets, replies)
                  if isinstance(result, Exception)]
        if errors:
            raise HomeAssistantError("; ".join(errors))

    async def announcements(call):
        await require_parent(hass, call.context)
        lookup = {dev.player.entity_id: dev.player for dev in devices.values() if dev.player}
        ids = call.data["entity_id"]
        if any(entity not in lookup for entity in ids):
            raise HomeAssistantError("Eine ausgewählte Entität gehört aktuell zu keiner Hörwelt.")
        for entity in ids:
            if call.service == "announce":
                await lookup[entity].async_announce(call.data["text"], call.data["volume"], call.data["beep"])
            else:
                await lookup[entity].async_stop_announcement()

    async_register_admin_service(hass, DOMAIN, "dashboard", dashboard, schema=vol.Schema({vol.Optional("custom_cards", default=True): bool}),
                                 supports_response=SupportsResponse.ONLY)
    async_register_admin_service(hass, DOMAIN, "manage", manage, schema=MANAGE)
    async_register_admin_service(hass, DOMAIN, "announce", announcements, schema=SPEAK)
    async_register_admin_service(hass, DOMAIN, "stop_announcement", announcements, schema=STOP)


async def execute(origin, target, request, draft, devices):
    operation = request["operation"]
    scope = draft.get("scope", "device")
    if operation == "week_load":
        source = devices.get(request.get("source", origin.entry.entry_id))
        data = source.get(scope) if source else {}
        if type(data.get("revision")) is not int:
            raise HomeAssistantError("Kein aktueller Wochenplan am Quellgerät.")
        origin.baseline = (source.entry.entry_id, scope, data["revision"])
        for key, field, default in (("week", "weekly_limits", "-,-,-,-,-,-,-"),
                                    ("windows", "schedule", "off"), ("travel", "travel_until", "off")):
            origin.set_draft(key, data.get(field, default))
        return
    if operation == "week_copy":
        limits, windows = copy_day(draft.get("week", "-,-,-,-,-,-,-"), draft.get("windows", "off"),
                                   draft.get("source_day", 1), draft.get("target_day", 2))
        origin.set_draft("week", limits)
        origin.set_draft("windows", windows)
        return
    if operation in ("lock_device", "unlock_device"):
        await target.send_policy("device", "device_lock", "ON" if operation == "lock_device" else "OFF")
        return
    if operation in ("quick_adjust", "app_block", "app_unblock"):
        package, budget = request.get("package"), request.get("budget")
        if package and budget or not package and not budget:
            raise HomeAssistantError("Genau einen Regelbereich angeben.")
        scope = package or budget
        if package and (target is not origin or package not in target.apps):
            raise HomeAssistantError("App ist nicht für dieses Gerät freigegeben.")
        if operation == "quick_adjust":
            minutes = request.get("minutes")
            if type(minutes) is not int or minutes == 0 or abs(minutes) > 1440:
                raise HomeAssistantError("Ganze Minuten ungleich null erforderlich.")
            await target.send_policy(scope, "bonus_add" if minutes > 0 else "bonus_subtract", abs(minutes))
        else:
            if not package:
                raise HomeAssistantError("Eine App auswählen.")
            await target.send_policy(scope, "blocked", "ON" if operation == "app_block" else "OFF")
        return
    if operation == "quick_bonus":
        budget = request.get("budget")
        if budget not in ("device", "screen"):
            raise HomeAssistantError("Zeitbudget fehlt.")
        await target.send_policy(budget, "bonus_add", 15)
        return
    if operation in ("block_budgets", "unblock_budgets"):
        # Only the two explicit manual budget flags; app rules, schedules and limits are untouched.
        value = "ON" if operation == "block_budgets" else "OFF"
        results = await asyncio.gather(*(target.send_policy(budget, "blocked", value)
                                        for budget in ("device", "screen")), return_exceptions=True)
        errors = [f"{budget}: {result}" for budget, result in zip(("Hörzeit", "Bildschirmzeit"), results)
                  if isinstance(result, Exception)]
        if errors:
            raise HomeAssistantError("Änderung der Budgetsperre nicht vollständig bestätigt: " + "; ".join(errors))
        return
    if operation in ACTIONS:
        if operation == "limits_enabled":
            scope = "device"
        value = {
            "limit_minutes": draft.get("limit", 60), "bonus_add": draft.get("bonus", 10),
            "bonus_subtract": draft.get("bonus", 10),
            "blocked": "ON" if draft.get("blocked") else "OFF",
            "limits_enabled": "ON" if draft.get("enabled", True) else "OFF",
            "category": draft.get("category", "screen"),
            "week_profile": draft.get("week", "-,-,-,-,-,-,-") + "|" + draft.get("windows", "off"),
            "travel_until": draft.get("travel", "off"),
        }[operation]
        if operation == "travel_until" and value == "heute":
            value = target.get(scope).get("day") or date.today().isoformat()
        baseline = origin.baseline
        if operation != "week_profile" or not baseline or baseline[:2] != (target.entry.entry_id, scope):
            baseline = None
        revision = await target.send_policy(scope, operation, value, baseline[2] if baseline else None)
        if baseline:
            origin.baseline = (target.entry.entry_id, scope, revision)
        return
    if operation in ("speak", "stop", "pause_all"):
        if not target.player:
            raise HomeAssistantError("Mediaplayer noch nicht eingerichtet.")
        if operation == "pause_all":
            await target.player.async_media_pause()
        elif operation == "stop":
            await target.player.async_stop_announcement()
        else:
            index = request.get("quick")
            message = request.get("text")
            if message is None:
                message = draft.get(f"quick_{index}", QUICK[index - 1]) if index else draft.get("message", "")
            if not message.strip():
                raise HomeAssistantError("Gib zuerst einen Durchsagetext ein.")
            await target.player.async_announce(message, int(draft.get("announce_volume", 60)), bool(draft.get("beep")))
        return
    if not target.online:
        raise HomeAssistantError("Hörwelt ist offline.")
    if operation == "open":
        package = request.get("package")
        if package not in target.apps or not target.get(package) or package == TEAMS:
            raise HomeAssistantError("App ist nicht aktuell freigegeben oder startet nur am Gerät.")
        suffix, payload = "app/" + package + "/open", "PRESS"
    else:
        suffix, payload = operation, str(draft.get("level", 55))
    await mqtt.async_publish(target.hass, f"{target.prefix}/set/{suffix}", payload, qos=0, retain=False)
