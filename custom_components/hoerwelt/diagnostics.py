"""Export only the two status flags needed for troubleshooting."""

from .runtime import announcement_key


async def async_get_config_entry_diagnostics(hass, entry):
    device = getattr(entry, "runtime_data", None)
    return {
        "mqtt_online": bool(device and device.online),
        "announcement_configured": bool(announcement_key(hass, entry)),
    }
