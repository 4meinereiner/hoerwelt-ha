from .entities import ControlNumber, NUMBERS


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    add(ControlNumber(entry.runtime_data, key, *info) for key, info in NUMBERS.items())
