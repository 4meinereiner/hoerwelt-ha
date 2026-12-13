"""Read existing Hörwelt MQTT discovery, without claiming external entities."""

import asyncio

from homeassistant.components import mqtt
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr

from .protocol import decode, device_id


def candidate(payload):
    item = decode(payload)
    topic = item.get("state_topic", item.get("stat_t"))
    if not isinstance(topic, str) or not topic.endswith("/media/device/state"):
        return None
    prefix = topic.removesuffix("/media/device/state")
    try:
        ident = device_id(prefix)
    except ValueError:
        return None
    device = item.get("device", item.get("dev", {}))
    if not isinstance(device, dict):
        return None
    ids = device.get("identifiers", device.get("ids", []))
    if not isinstance(ids, (str, list)) or (ids != "freekiosk_" + ident and "freekiosk_" + ident not in (ids if isinstance(ids, list) else [])):
        return None
    proposed = device.get("name", device.get("name_by_user"))
    return prefix, ident, proposed if isinstance(proposed, str) else None


def mqtt_device(hass, ident):
    registry = dr.async_get(hass)
    identifier = ("mqtt", "freekiosk_" + ident)
    for entry in hass.config_entries.async_entries(mqtt.DOMAIN):
        if (device := registry.async_get_device_by_identifier(identifier, entry.entry_id)) is not None:
            return device
    return None


def shared_device_info(hass, ident, name):
    """Use the MQTT device name if already registered, including after reload."""
    identifiers = {("mqtt", "freekiosk_" + ident)}
    if mqtt_device(hass, ident):
        return dr.DeviceInfo(identifiers=identifiers)
    return dr.DeviceInfo(identifiers=identifiers, name=name)


async def scan(hass):
    """Match retained announcements against MQTT's actual device registry."""
    found = {}

    @callback
    def on_discovery(message):
        item = candidate(message.payload)
        if item is not None:
            prefix, ident, proposed = item
            device = mqtt_device(hass, ident)
            if device:
                found[prefix] = device.name_by_user or device.name or proposed or ident

    if not await mqtt.async_wait_for_mqtt_client(hass):
        return found
    cancel = await mqtt.async_subscribe(hass, "homeassistant/#", on_discovery)
    try:
        await asyncio.sleep(1.5)
    finally:
        cancel()
    return found
