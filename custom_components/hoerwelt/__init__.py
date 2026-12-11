"""Connect Hörwelt players through the existing Home Assistant MQTT client."""

import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .announcement import KEY
from .control import register_actions
from .runtime import Device

DOMAIN = "hoerwelt"
PLATFORMS = [Platform.MEDIA_PLAYER, Platform.NUMBER, Platform.SELECT, Platform.SENSOR, Platform.SWITCH, Platform.TEXT]
CONFIG_SCHEMA = vol.Schema({vol.Optional(DOMAIN): {vol.Optional("announcement_keys", default={}):
                            {str: vol.Match(r"^[0-9a-f]{64}$")}}}, extra=vol.ALLOW_EXTRA)


async def async_setup(hass, config):
    entry = config.get(DOMAIN) or {}
    keys = entry.get("announcement_keys", {}) if isinstance(entry, dict) else {}
    hass.data[DOMAIN + "_announcement_keys"] = {
        prefix: key for prefix, key in keys.items() if isinstance(key, str) and KEY.fullmatch(key)
    } if isinstance(keys, dict) else {}
    hass.data.setdefault(DOMAIN + "_h11", {})
    register_actions(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("Waiting for the Home Assistant MQTT client")
    device = Device(hass, entry)
    entry.runtime_data = device
    hass.data[DOMAIN + "_h11"][entry.entry_id] = device
    try:
        await device.start()
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        device.stop()
        hass.data[DOMAIN + "_h11"].pop(entry.entry_id, None)
        raise
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    entry.runtime_data.stop()
    await entry.runtime_data.flush()
    hass.data[DOMAIN + "_h11"].pop(entry.entry_id, None)
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Preserve device, entity and key identity while moving the credential."""
    if entry.version != 1 or entry.minor_version > 2:
        return False
    if entry.minor_version < 2:
        data, options = dict(entry.data), dict(entry.options)
        old = options.pop("announcement_key", None)
        if isinstance(old, str) and KEY.fullmatch(old):
            data.setdefault("announcement_key", old)
        hass.config_entries.async_update_entry(entry, data=data, options=options, minor_version=2)
    return True
