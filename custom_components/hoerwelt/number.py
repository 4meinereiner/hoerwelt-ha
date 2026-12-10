from .entities import ControlNumber, NUMBERS


async def async_setup_entry(hass, entry, add):
    add(ControlNumber(entry.runtime_data, key, *info) for key, info in NUMBERS.items())
