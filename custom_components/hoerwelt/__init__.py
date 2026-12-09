"""Connect Hörwelt players through the existing Home Assistant MQTT client."""

import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .announcement import KEY

DOMAIN = "hoerwelt"
CONFIG_SCHEMA = vol.Schema({vol.Optional(DOMAIN): {vol.Optional("announcement_keys", default={}):
                            {str: vol.Match(r"^[0-9a-f]{64}$")}}}, extra=vol.ALLOW_EXTRA)


async def async_setup(hass, config):
    entry = config.get(DOMAIN) or {}
    keys = entry.get("announcement_keys", {}) if isinstance(entry, dict) else {}
    hass.data[DOMAIN + "_announcement_keys"] = {
        prefix: key for prefix, key in keys.items() if isinstance(key, str) and KEY.fullmatch(key)
    } if isinstance(keys, dict) else {}
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("Waiting for the Home Assistant MQTT client")
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.MEDIA_PLAYER])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, [Platform.MEDIA_PLAYER])
