from .entities import ControlSelect, LiveCategory, TargetSelect


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    device = entry.runtime_data
    add([ControlSelect(device, "scope", "Regelbereich"),
         ControlSelect(device, "category", "Zeitkategorie"), TargetSelect(device)])
    known = set()

    def update_apps():
        new = set(device.apps) - known
        if new:
            known.update(new)
            add(LiveCategory(device, scope, device.apps[scope]) for scope in sorted(new))

    update_apps()
    device.listeners.add(update_apps)
    entry.async_on_unload(lambda: device.listeners.discard(update_apps))
