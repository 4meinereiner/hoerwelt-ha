from .entities import ControlText, TEXTS


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    add(ControlText(entry.runtime_data, key, *info) for key, info in TEXTS.items())
