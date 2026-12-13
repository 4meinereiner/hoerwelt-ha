"""Admin options-flow support for reversible retirement of known MQTT entities."""

import asyncio
from collections import Counter
from dataclasses import asdict, dataclass

from homeassistant.components.automation import automations_with_device, automations_with_entity
from homeassistant.components.mqtt.const import CONF_CERTIFICATE, CONF_TLS_INSECURE
from homeassistant.components.homeassistant.exposed_entities import async_expose_entity
from homeassistant.components.homeassistant.scene import scenes_with_entity
from homeassistant.components.script import scripts_with_device, scripts_with_entity
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util.dt import utcnow

from .discovery import mqtt_device
from .entities import scope_key
from .legacy_catalog import APP, PACKAGE, ROOT, Function
from .protocol import device_id

UNKNOWN = Function("unknown")
ASSIST = "conversation"
DEPENDENCIES = (automations_with_entity, scripts_with_entity, scenes_with_entity)


@dataclass(frozen=True)
class Candidate:
    registry_id: str
    entity_id: str
    unique_id: str
    device_id: str | None
    mqtt_entry_id: str
    package: str | None
    category: str
    replacement: str
    disabled_by: str | None
    exposure: dict[str, bool]
    dependencies: tuple[str, ...]

    @property
    def assistants_to_disable(self):
        return {key for key, value in self.exposure.items() if value} | (
            {ASSIST} if self.exposure.get(ASSIST) is not False else set()
        )

    @property
    def change(self):
        return self.category not in ("unknown", "status") and (
            self.disabled_by is None or bool(self.assistants_to_disable)
        )


def resolve_function(entity, registered_device, root, ident):
    """Match both the registered device and a known platform/unique-ID pair."""
    root_name = f"freekiosk_{ident}"
    app_base = f"hoerwelt_{ident}_"
    if root and entity.device_id == root.id and ("mqtt", root_name) in root.identifiers:
        if entity.unique_id.startswith(root_name + "_"):
            suffix = entity.unique_id[len(root_name) + 1:]
            return ROOT.get((entity.domain, suffix), UNKNOWN), None
        return UNKNOWN, None
    if root and registered_device and registered_device.via_device_id == root.id:
        for domain, name in sorted(registered_device.identifiers):
            package = name.removeprefix(app_base)
            if domain != "mqtt" or not name.startswith(app_base) or not PACKAGE.fullmatch(package):
                continue
            if entity.unique_id.startswith(name + "_"):
                suffix = entity.unique_id[len(name) + 1:]
                return APP.get((entity.domain, suffix), UNKNOWN), package
    same_family = entity.unique_id.startswith((root_name + "_", app_base))
    if same_family:
        return UNKNOWN, None
    return None, None


def replacement_id(runtime, replacement, package):
    if not runtime or not replacement:
        return ""
    if replacement == "player":
        return runtime.player.entity_id if runtime.player else ""
    if replacement == "announce":
        return "hoerwelt.announce"
    if replacement.startswith("manage:"):
        action = replacement.partition(":")[2]
        return f"hoerwelt.manage · {action}"
    scope = scope_key(package) if package else "device"
    key = scope if replacement == "snapshot" else replacement
    entity = runtime.entities.get(key)
    return entity.entity_id if entity else ""


@callback
def inventory(hass, config_entry):
    ident = device_id(config_entry.data["prefix"])
    root = mqtt_device(hass, ident)
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    runtime = hass.data.get("hoerwelt_h11", {}).get(config_entry.entry_id)
    candidates = []
    for mqtt_entry in hass.config_entries.async_entries("mqtt"):
        # A name collision in another broker entry cannot be proof of identity.
        scoped_root = root if root and root.config_entry_id == mqtt_entry.entry_id else None
        for entity in er.async_entries_for_config_entry(entities, mqtt_entry.entry_id):
            if entity.platform != "mqtt":
                continue
            device = devices.async_get(entity.device_id) if entity.device_id else None
            function, package = resolve_function(entity, device, scoped_root, ident)
            if function is None:
                continue
            exposure = {
                assistant: settings["should_expose"]
                for assistant, settings in entity.options.items()
                if isinstance(settings.get("should_expose"), bool)
            }
            dependencies = {
                ref for lookup in DEPENDENCIES for ref in lookup(hass, entity.entity_id)
            }
            if entity.device_id:
                dependencies.update(automations_with_device(hass, entity.device_id))
                dependencies.update(scripts_with_device(hass, entity.device_id))
            candidates.append(Candidate(
                entity.id, entity.entity_id, entity.unique_id, entity.device_id, mqtt_entry.entry_id,
                package, function.category, replacement_id(runtime, function.replacement, package),
                entity.disabled_by, exposure, tuple(sorted(dependencies)),
            ))
    return sorted(candidates, key=lambda row: row.entity_id)


def journal(hass, entry_id):
    return Store(hass, 1, f"hoerwelt.legacy-migration.{entry_id}")


def locks(hass):
    return hass.data.setdefault("hoerwelt_legacy_migration_lock", asyncio.Lock())


async def apply(hass, config_entry, approved):
    """Disable only unchanged, reviewed IDs and leave a write-ahead record."""
    async with locks(hass):
        return await _apply_locked(hass, config_entry, approved)


async def _apply_locked(hass, config_entry, approved):
    if inventory(hass, config_entry) != approved:
        return "stale"
    changes = [row for row in approved if row.change]
    if not hass.is_running:
        return "incomplete"
    storage = journal(hass, config_entry.entry_id)
    record = await storage.async_load() or {}
    # Loading storage yielded to other registry or configuration updates.
    if inventory(hass, config_entry) != approved:
        return "stale"
    if not changes:
        if record.get("status") not in ("in_progress", "incomplete"):
            return "unchanged"
        rows = {row.registry_id: row for row in approved}
        still_open = [
            entry_id for entry_id in record["pending"]
            if (row := rows.get(entry_id)) is None or row.disabled_by is None
            or row.assistants_to_disable or hass.states.get(row.entity_id)
        ]
        if still_open:
            return "incomplete"
        record.update(status="completed", pending=[], errors={}, updated=utcnow().isoformat())
        await storage.async_save(record)
        return "completed"
    originals = record.get("originals", {})
    if record.get("status") in ("in_progress", "incomplete"):
        unresolved = set(record.get("pending", ()))
    else:
        unresolved = set()
    for row in changes:
        snapshot = asdict(row)
        snapshot["dependencies"] = list(row.dependencies)
        originals.setdefault(row.registry_id, snapshot)
    record = {
        "contract": 1, "status": "in_progress", "updated": utcnow().isoformat(),
        "originals": originals, "pending": sorted(unresolved | {row.registry_id for row in changes}),
        "changed": [], "errors": {},
    }
    await storage.async_save(record)
    registry = er.async_get(hass)
    # No await between revalidation of the reviewed plan and registry updates.
    if not hass.is_running or inventory(hass, config_entry) != approved:
        record["errors"]["plan"] = "stale_or_stopping"
    else:
        for row in changes:
            try:
                if row.disabled_by is None:
                    registry.async_update_entity(row.entity_id, disabled_by=er.RegistryEntryDisabler.USER)
                for assistant in sorted(row.assistants_to_disable):
                    async_expose_entity(hass, assistant, row.entity_id, False)
            except (KeyError, ValueError):
                record["errors"][row.registry_id] = "registry_update"
            else:
                record["changed"].append(row.registry_id)

    for _ in range(20):
        if not any(hass.states.get(row.entity_id) for row in changes):
            break
        await asyncio.sleep(0.1)
    current = {row.registry_id: row for row in inventory(hass, config_entry)}
    for entry_id in tuple(record["pending"]):
        row = current.get(entry_id)
        if row and row.disabled_by is not None and not row.assistants_to_disable and not hass.states.get(row.entity_id):
            record["pending"].remove(entry_id)
        elif row and hass.states.get(row.entity_id):
            record["errors"].setdefault(entry_id, "entity_still_loaded")
    record["status"] = "incomplete" if record["pending"] or record["errors"] else "completed"
    await storage.async_save(record)
    return record["status"]


def describe(rows, previous, hass):
    german = hass.config.language == "de"
    totals = Counter(row.category for row in rows)
    changes = sum(row.change for row in rows)
    admin = sum(totals[key] for key in ("admin", "retired", "privacy"))
    explicit = sum(any(row.exposure.values()) for row in rows)
    lines = [
        f"**Altbestand:** {len(rows)} · **Verwaltung/Datenschutz:** {admin} · **Status verbleibt:** {totals['status']} · "
        f"**Änderungen:** {changes} · **Unklar:** {totals['unknown']} · **Explizit für Assist freigegeben:** {explicit}"
        if german else
        f"**Legacy:** {len(rows)} · **Admin/privacy:** {admin} · **Status retained:** {totals['status']} · "
        f"**Changes:** {changes} · **Unclear:** {totals['unknown']} · **Explicitly exposed:** {explicit}"
    ]
    for entry in hass.config_entries.async_entries("mqtt"):
        settings = entry.data | entry.options
        if settings.get(CONF_TLS_INSECURE) is True:
            lines.append("MQTT: Zertifikatsprüfung ist gelockert." if german else "MQTT: certificate verification is relaxed.")
        elif not settings.get(CONF_CERTIFICATE):
            lines.append("MQTT: In HA ist keine Broker-CA ausgewählt." if german else "MQTT: no broker CA is selected in HA.")
    lines.append("Broker-ACL und Herkunft der Discovery-Konfiguration separat prüfen."
                 if german else "Verify the broker ACL and Discovery provisioning separately.")
    if previous:
        lines.append(
            f"Letzter Lauf / Last run: `{previous['status']}` · {previous['updated']} · "
            f"{len(previous['pending'])} ausstehend / pending"
        )
    for row in rows:
        decision = ("deaktivieren" if german else "disable") if row.change else row.category
        exposure = ", ".join(sorted(key for key, value in row.exposure.items() if value))
        detail = " · ".join(filter(None, (row.package, row.replacement, ", ".join(row.dependencies), exposure)))
        lines.append(f"- `{row.entity_id}` · {decision} · {detail}".rstrip(" ·"))
    return "\n\n".join(lines)
