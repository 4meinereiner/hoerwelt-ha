from .entities import ControlSelect


async def async_setup_entry(hass, entry, add):
    add([ControlSelect(entry.runtime_data, "scope", "Regelbereich"),
         ControlSelect(entry.runtime_data, "category", "Zeitkategorie")])
