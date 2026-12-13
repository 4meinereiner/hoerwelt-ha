from .entities import ControlSwitch, SWITCHES


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    add(ControlSwitch(entry.runtime_data, key, label) for key, label in SWITCHES.items())
