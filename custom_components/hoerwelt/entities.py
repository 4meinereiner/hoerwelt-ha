"""HA-managed controls and snapshots, with stable IDs per Hörwelt."""

from hashlib import sha256

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.select import SelectEntity
from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.components.switch import SwitchEntity
from homeassistant.components.text import TextEntity
from homeassistant.helpers.entity import Entity, EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .runtime import DOMAIN, NOTICES, NO_TARGET, TEAMS, announcement_key, require_parent, target_options

NUMBERS = {
    "limit": ("Tageslimit (0 = unbegrenzt)", 0, 1440, 60), "bonus": ("Zusatzzeit (Min.)", 1, 1440, 10),
    "level": ("Helligkeit oder Lautstärke (%)", 0, 100, 55),
    "announce_volume": ("Durchsagelautstärke (%)", 0, 100, 60),
    "source_day": ("Quelltag (1 = Mo)", 1, 7, 1), "target_day": ("Zieltag (1 = Mo)", 1, 7, 2),
    "warn": ("Vorwarnung (Min.)", 1, 60, 3),
}
TEXTS = {
    "week": ("Tageslimits Mo–So", 70, "-,-,-,-,-,-,-"), "windows": ("Wochenfenster", 255, "off"),
    "travel": ("Reiseausnahme bis", 10, "off"), "message": ("Durchsagetext", 200, ""),
    **{f"quick_{i}": (f"Schnelltext {i}", 200, "") for i in range(1, 7)},
    **{"message_" + key: (label + " · Text", 200, "") for key, (label, _, _) in NOTICES.items()},
}
SWITCHES = {
    "blocked": "Manuelle Sperre (Entwurf)", "enabled": "Tageslimits aktiv (Entwurf)",
    "beep": "Signalton vor Durchsage",
    **{"notify_" + key: label for key, (label, _, _) in NOTICES.items()},
}
GROUPS = {"device": "Hörzeit", "screen": "Bildschirmzeit",
          "diag": "Gerätewerte", "teams": "Teams", "result": "Regelauftrag"}
STAT_FIELDS = {"total_used_seconds": ("Nutzung gesamt", "s"), "total_bonus_minutes": ("Zusatzzeit gesamt", "min")}


class H1Entity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, device, key, label):
        self.device = device
        self.key = key
        self._attr_name = label
        self._attr_unique_id = f"{device.ident}_h11_{key}"
        self._attr_device_info = device.device_info

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.device.entities[self.key] = self
        self.device.listeners.add(self.async_write_ha_state)
        self.async_on_remove(self._remove)

    def _remove(self):
        self.device.listeners.discard(self.async_write_ha_state)
        self.device.entities.pop(self.key, None)


class ParentControl(H1Entity):
    _attr_entity_category = EntityCategory.CONFIG
    _parent_context = None

    def async_set_context(self, context):
        super().async_set_context(context)
        self._parent_context = context

    async def put(self, value):
        context = self._parent_context
        self._parent_context = None
        await require_parent(self.hass, context)
        self.device.set_draft(self.key, value)


class ControlText(ParentControl, TextEntity):
    def __init__(self, device, key, label, maximum, default):
        super().__init__(device, key, label)
        self._attr_native_max = maximum
        self.default = default

    @property
    def native_value(self):
        return self.device.drafts.get(self.key, self.default)

    async def async_set_value(self, value):
        await self.put(value)


class ControlNumber(ParentControl, NumberEntity):
    _attr_mode = NumberMode.BOX
    _attr_native_step = 1

    def __init__(self, device, key, label, minimum, maximum, default):
        super().__init__(device, key, label)
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self.default = default

    @property
    def native_value(self):
        return self.device.drafts.get(self.key, self.default)

    async def async_set_native_value(self, value):
        await self.put(int(value))


class LiveLimit(ParentControl, NumberEntity):
    """Actual device standard limit, never an unrelated shared draft."""

    _attr_mode = NumberMode.BOX
    _attr_native_step = 1
    _attr_native_min_value = 0
    _attr_native_max_value = 1440
    _attr_native_unit_of_measurement = "min"

    def __init__(self, device, scope, label):
        super().__init__(device, scope_key(scope) + "_live_limit", label + " · Standardlimit")
        self.scope = scope

    @property
    def available(self):
        state = self.device.get(self.scope)
        return (self.scope in ("device", "screen") or self.scope in self.device.apps) and (
            type(state.get("revision")) is int and type(state.get("limit_minutes")) is int
            and 0 <= state["limit_minutes"] <= 1440)

    @property
    def native_value(self):
        return self.device.get(self.scope).get("limit_minutes") if self.available else None

    async def async_set_native_value(self, value):
        context = self._parent_context
        self._parent_context = None
        await require_parent(self.hass, context)
        if not self.available or type(value) not in (int, float) or not 0 <= value <= 1440 or value != int(value):
            raise HomeAssistantError("Aktueller Regelstand und ganze Minuten von 0 bis 1440 erforderlich.")
        if value != self.native_value:
            await self.device.send_policy(self.scope, "limit_minutes", int(value))


class ControlSwitch(ParentControl, SwitchEntity):
    @property
    def is_on(self):
        return self.device.drafts.get(self.key, self.key == "enabled")

    async def async_turn_on(self, **kwargs):
        await self.put(True)

    async def async_turn_off(self, **kwargs):
        await self.put(False)


class ControlSelect(ParentControl, SelectEntity):
    @property
    def options(self):
        if self.key == "scope":
            return ["device", "screen", *sorted(self.device.apps)]
        return ["hearing", "screen", "exempt"]

    @property
    def current_option(self):
        value = self.device.drafts.get(self.key, "screen" if self.key == "category" else "device")
        return value if value in self.options else self.options[0]

    async def async_select_option(self, option):
        await self.put(option)


class TargetSelect(ParentControl, SelectEntity):
    """Ephemeral dashboard selection. Actual actions carry explicit target IDs."""

    def __init__(self, device):
        super().__init__(device, "quick_target", "Schnellsteuerung · Ziel")

    def mapping(self):
        return target_options(self.device.hass.data[DOMAIN + "_h11"].values())

    @property
    def options(self):
        return list(self.mapping())

    @property
    def current_option(self):
        return next((label for label, ids in self.mapping().items()
                     if ids == self.device.quick_targets), NO_TARGET)

    async def async_select_option(self, option):
        context = self._parent_context
        self._parent_context = None
        await require_parent(self.hass, context)
        mapping = self.mapping()
        if option not in mapping:
            raise HomeAssistantError("Unbekanntes Ziel.")
        self.device.quick_targets = mapping[option]
        self.device.changed()


class LiveCategory(ParentControl, SelectEntity):
    values = {"Hörzeit": "hearing", "Bildschirmzeit": "screen", "Ausgenommen": "exempt"}

    def __init__(self, device, scope, label):
        super().__init__(device, scope_key(scope) + "_live_category", label + " · Zeitkategorie")
        self.scope = scope

    @property
    def options(self):
        return [label for label in self.values if self.scope != TEAMS or label != "Hörzeit"]

    @property
    def available(self):
        state = self.device.get(self.scope)
        return self.scope in self.device.apps and type(state.get("revision")) is int and state.get("category") in self.values.values()

    @property
    def current_option(self):
        if not self.available:
            return None
        category = self.device.get(self.scope).get("category")
        return next((label for label in self.options if self.values[label] == category), None)

    async def async_select_option(self, option):
        context = self._parent_context
        self._parent_context = None
        await require_parent(self.hass, context)
        if not self.available or option not in self.options:
            raise HomeAssistantError("Kein aktueller App-Regelstand oder ungültige Kategorie.")
        if option != self.current_option:
            await self.device.send_policy(self.scope, "category", self.values[option])


def scope_key(scope):
    if scope in GROUPS:
        return scope
    return "app_" + sha256(scope.encode()).hexdigest()[:20]


class Snapshot(H1Entity, SensorEntity):
    def __init__(self, device, scope, label, field=None):
        key = scope_key(scope) + ("_" + field if field else "")
        super().__init__(device, key, label)
        self.scope = scope
        self.field = field
        if scope in ("diag", "result", "online"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if field in STAT_FIELDS:
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            self._attr_native_unit_of_measurement = STAT_FIELDS[field][1]

    @property
    def available(self):
        return self.scope == "online" or bool(self.device.get(self.scope))

    @property
    def native_value(self):
        data = self.device.get(self.scope)
        if self.field:
            return data.get(self.field)
        if self.scope == "online":
            return "online" if self.device.online else "offline"
        if self.scope == "diag":
            return data.get("version")
        if self.scope == "teams":
            return "Installiert" if data.get("installed") else "Nicht installiert"
        if self.scope == "result":
            return "Bestätigt" if data.get("confirmed") else "Abgelehnt"
        reasons = data.get("combined_block_reasons", data.get("block_reasons"))
        if reasons:
            return "Gesperrt"
        key = "combined_remaining_seconds" if self.scope not in GROUPS else "remaining_seconds"
        value = data.get(key)
        return f"{value} s" if type(value) is int else "Unbegrenzt" if key in data else None

    @property
    def extra_state_attributes(self):
        if self.scope == "online":
            return {"apps": dict(self.device.apps), "announcement_pairing": bool(announcement_key(self.hass, self.device.entry))}
        if self.field:
            return None
        data = self.device.get(self.scope)
        allow = {
            "app", "category", "device_locked", "device_lock_status", "deducted_seconds", "combined_remaining_seconds", "combined_block_reasons", "remaining_seconds",
            "block_reasons", "used_seconds", "grant_seconds", "bonus_minutes", "weekly_limits", "schedule",
            "travel_until", "limit_minutes", "active_base_minutes", "limits_enabled", "blocked", "installed",
            "day", "revision", "device_owner", "kiosk_locked", "accessibility", "permission", "foreground_reliable",
            "snapshot_ms", "percent", "charging", "screen", "brightness", "volume", "wifi", "version",
            "prepared", "supervised", "screen_exempt", "microphone", "camera", "notifications", "confirmed", "error", "action",
        }
        attributes = {key: value for key, value in data.items() if key in allow}
        if self.scope not in GROUPS and type(data.get("usage_active")) is bool:
            attributes["usage_active"] = data["usage_active"]
        if self.scope in ("device", "screen") or self.scope not in GROUPS and self.scope != "online":
            for source, output in (("used_seconds", "used_minutes"), ("grant_seconds", "grant_minutes")):
                value = data.get(source)
                if type(value) is int and value >= 0:
                    attributes[output] = round(value / 60, 1)
            if type(data.get("device_locked")) is bool:
                attributes["device_lock_display"] = ({
                    "parent_mode": "Sperre aktiv · Elternmodus",
                    "android_block_failed": "Sperre aktiv · Android-Fehler",
                    "active": "Gesperrt",
                }.get(data.get("device_lock_status"), "Sperre aktiv") if data["device_locked"] else "Freigegeben")
            else:
                attributes["device_lock_display"] = "Nicht unterstützt / unbekannt"
            if type(data.get("deducted_seconds")) is int:
                attributes["deducted_minutes_display"] = round(data["deducted_seconds"] / 60, 1)
            if type(data.get("blocked")) is bool:
                attributes["manual_block_display"] = "Aktiv" if data["blocked"] else "Aus"
            remaining_key = "combined_remaining_seconds" if self.scope not in GROUPS else "remaining_seconds"
            remaining = data.get(remaining_key)
            if data.get("combined_block_reasons", data.get("block_reasons")):
                attributes["remaining_minutes_display"] = "Gesperrt"
            elif type(remaining) is int and remaining >= 0:
                attributes["remaining_minutes_display"] = f"{remaining / 60:.1f}".replace(".", ",") + " Min."
            elif remaining_key in data and remaining is None:
                attributes["remaining_minutes_display"] = "Unbegrenzt"
        return attributes


def scope_sensors(device, scope, name):
    return [Snapshot(device, scope, name)] + [
        Snapshot(device, scope, f"{name} · {stat}", field)
        for field, (stat, _) in STAT_FIELDS.items()
    ]
