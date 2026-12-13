"""Select an existing MQTT Hörwelt device and configure announcements in HA."""

import json
from secrets import token_hex

import probatio
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    QrCodeSelector, SelectOptionDict, SelectSelector, SelectSelectorConfig, TextSelector,
    TextSelectorConfig, TextSelectorType,
)

from .announcement import KEY, verify_pairing
from .discovery import scan
from .migration import apply, describe, inventory, journal
from .protocol import device_id
from .runtime import announcement_key


def key_selector():
    return TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class HoerweltConfigFlow(config_entries.ConfigFlow, domain="hoerwelt"):
    VERSION = 1
    MINOR_VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return LegacyMigrationFlow()

    def __init__(self):
        self._devices = None

    async def async_step_user(self, user_input=None):
        if self._devices is None:
            self._devices = await scan(self.hass)
            in_use = {entry.data.get("prefix") for entry in self._async_current_entries()}
            self._devices = {k: v for k, v in self._devices.items() if k not in in_use}
        if user_input is not None:
            if user_input["device"] == "manual":
                return await self.async_step_manual()
            if user_input["device"] in self._devices:
                return await self._create(user_input["device"], self._devices[user_input["device"]])
        options = [SelectOptionDict(value=prefix, label=f"{name} · {prefix.split('/')[-1]}")
                   for prefix, name in sorted(self._devices.items())]
        options.append(SelectOptionDict(value="manual", label="MQTT-Präfix manuell eingeben"))
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("device", default=options[0]["value"]): SelectSelector(SelectSelectorConfig(options=options)),
        }))

    async def _create(self, prefix, name):
        await self.async_set_unique_id(device_id(prefix))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=name, data={"prefix": prefix})

    async def async_step_manual(self, user_input=None):
        errors = {}
        if user_input is not None:
            prefix = user_input["prefix"].strip().strip("/")
            try:
                device_id(prefix)
            except ValueError:
                errors["prefix"] = "invalid_prefix"
            else:
                return await self._create(prefix, user_input["name"].strip() or "Hörwelt")
        return self.async_show_form(step_id="manual", data_schema=vol.Schema({
            vol.Required("name", default="Hörwelt"): str, vol.Required("prefix"): str,
        }), errors=errors)


    async def async_step_reconfigure(self, user_input=None):
        errors = {}
        if user_input is not None:
            key = user_input.get("announcement_key", "").strip()
            if key and not KEY.fullmatch(key):
                errors["announcement_key"] = "invalid_key"
            else:
                entry = self._get_reconfigure_entry()
                if user_input.get("clear_key"):
                    return self.async_update_reload_and_abort(entry, data_updates={"announcement_key": None, "announcement_verified": False})
                if key:
                    return self.async_update_reload_and_abort(entry, data_updates={"announcement_key": key, "announcement_verified": False})
                return self.async_update_reload_and_abort(entry)
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            vol.Optional("announcement_key"): key_selector(),
            vol.Optional("clear_key", default=False): bool,
        }), errors=errors)


class LegacyMigrationFlow(config_entries.OptionsFlow):
    """Expose the migration only through Core's administrator-only options flow."""

    def __init__(self):
        self._approved = None
        self._new_key = None

    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        record = await journal(self.hass, entry.entry_id).async_load()
        menu = ["pairing"]
        if any(row.change or row.category == "unknown" for row in inventory(self.hass, entry)) or (
            record and record["status"] != "completed"
        ):
            menu.append("preview")
        if record:
            menu.append("protocol")
        return self.async_show_menu(step_id="init", menu_options=menu)

    async def async_step_pairing(self, user_input=None):
        return self.async_show_menu(step_id="pairing", menu_options=["pairing_status", "generate_key",
                                                                   "test_key", "revoke_key"])

    async def async_step_pairing_status(self, user_input=None):
        entry = self.config_entry
        if not announcement_key(self.hass, entry):
            return self.async_abort(reason="pairing_disabled")
        return self.async_abort(reason="pairing_verified" if entry.data.get("announcement_verified")
                                else "pairing_unverified")

    def _save_key(self, key):
        entry = self.config_entry
        self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, "announcement_key": key, "announcement_verified": False},
        )

    def _confirmation(self, step_id):
        return self.async_show_form(
            step_id=step_id, last_step=True,
            data_schema=probatio.Schema({probatio.Required("confirm", default=False): bool}),
        )

    async def async_step_generate_key(self, user_input=None):
        if user_input is None or user_input.get("confirm") is not True:
            return self._confirmation("generate_key")
        self._new_key = token_hex(32)
        self._save_key(self._new_key)
        return await self.async_step_transfer_key()

    async def async_step_transfer_key(self, user_input=None):
        key = self._new_key
        if key is None or announcement_key(self.hass, self.config_entry) != key:
            return self.async_abort(reason="pairing_no_reply")
        if user_input is not None and user_input.get("confirm") is True:
            self._new_key = None
            return await self.async_step_test_key(user_input)
        return self.async_show_form(
            step_id="transfer_key", last_step=True,
            data_schema=probatio.Schema({
                probatio.Optional("pairing_qr"): QrCodeSelector({
                    "data": json.dumps({
                        "kind": "hoerwelt-announcement-v1",
                        "prefix": self.config_entry.data["prefix"],
                        "key": key,
                    }, separators=(",", ":")),
                }),
                probatio.Required("confirm", default=False): bool,
            }),
            description_placeholders={"key": key},
        )

    async def async_step_test_key(self, user_input=None):
        entry = self.config_entry
        key = announcement_key(self.hass, entry)
        if not isinstance(key, str) or not KEY.fullmatch(key):
            return self.async_abort(reason="pairing_disabled")
        if user_input is None or user_input.get("confirm") is not True:
            return self._confirmation("test_key")
        try:
            await verify_pairing(self.hass, entry.data["prefix"], key)
        except (HomeAssistantError, TimeoutError):
            device = getattr(entry, "runtime_data", None)
            if device is not None and not device.online:
                return self.async_abort(reason="pairing_offline")
            return self.async_abort(reason="pairing_no_reply")
        if announcement_key(self.hass, entry) != key:
            return self.async_abort(reason="pairing_no_reply")
        self.hass.config_entries.async_update_entry(entry, data={**entry.data, "announcement_verified": True})
        return self.async_abort(reason="pairing_verified")

    async def async_step_revoke_key(self, user_input=None):
        if user_input is None or user_input.get("confirm") is not True:
            return self._confirmation("revoke_key")
        self._save_key(None)
        return self.async_abort(reason="pairing_revoked")

    async def async_step_preview(self, user_input=None):
        if self._approved is None:
            self._approved = inventory(self.hass, self.config_entry)
        previous = await journal(self.hass, self.config_entry.entry_id).async_load()
        if user_input is not None and user_input.get("confirm") is True:
            result = await apply(self.hass, self.config_entry, self._approved)
            return self.async_abort(reason=result)
        return self.async_show_form(
            step_id="preview",
            data_schema=probatio.Schema({probatio.Required("confirm", default=False): bool}),
            last_step=True,
            description_placeholders={"report": describe(self._approved, previous, self.hass)},
        )

    async def async_step_protocol(self, user_input=None):
        record = await journal(self.hass, self.config_entry.entry_id).async_load()
        if not record:
            return self.async_abort(reason="no_protocol")
        rows = [f"**{record['status']}** · {record['updated']}"]
        rows.extend(
            f"- `{row['entity_id']}`  · device `{row['device_id']}` · "
            f"{row['disabled_by'] or 'enabled'} · Assist "
            f"{', '.join(f'{key}={value}' for key, value in sorted(row['exposure'].items())) or 'default'} · "
            f"{'pending' if registry_id in record['pending'] else 'original saved'}"
            for registry_id, row in record["originals"].items()
        )
        rows.append(f"Pending: {len(record['pending'])} · Errors: {', '.join(record['errors'].values()) or '0'}")
        return self.async_abort(reason="protocol", description_placeholders={"report": "\n\n".join(rows)})
