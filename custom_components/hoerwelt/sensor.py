from .entities import GROUPS, Snapshot, scope_sensors


PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, add):
    device = entry.runtime_data
    add([Snapshot(device, "online", "Hörwelt-Status"),
         Snapshot(device, "diag", GROUPS["diag"]), Snapshot(device, "teams", GROUPS["teams"]),
         Snapshot(device, "result", GROUPS["result"])] +
        scope_sensors(device, "device", GROUPS["device"]) +
        scope_sensors(device, "screen", GROUPS["screen"]))
    known = set()

    def update_apps():
        new = set(device.apps) - known
        if new:
            known.update(new)
            add(entity for scope in sorted(new) for entity in scope_sensors(device, scope, device.apps[scope]))

    update_apps()
    device.listeners.add(update_apps)
    entry.async_on_unload(lambda: device.listeners.discard(update_apps))
