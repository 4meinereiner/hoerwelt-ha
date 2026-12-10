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
    return prefix, ident, device.get("name", device.get("name_by_user"))


async def scan(hass):
    """Match retained announcements against MQTT's actual device registry."""
    found = {}

    @callback
    def on_discovery(message):
        item = candidate(message.payload)
        if item is not None:
            prefix, ident, proposed = item
            device = dr.async_get(hass).async_get_device(identifiers={("mqtt", "freekiosk_" + ident)})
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
