from .entities import ControlNumber, LiveLimit, NUMBERS


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    device = entry.runtime_data
    add([ControlNumber(device, key, *info) for key, info in NUMBERS.items()] +
        [LiveLimit(device, "device", "Hörzeit"), LiveLimit(device, "screen", "Bildschirmzeit")])
    known = set()

    def update_apps():
        new = set(device.apps) - known
        if new:
            known.update(new)
            add(LiveLimit(device, scope, device.apps[scope]) for scope in sorted(new))

    update_apps()
    device.listeners.add(update_apps)
    entry.async_on_unload(lambda: device.listeners.discard(update_apps))
