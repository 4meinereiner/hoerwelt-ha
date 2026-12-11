"""Select an existing MQTT Hörwelt device and configure announcements in HA."""

import probatio
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict, SelectSelector, SelectSelectorConfig, TextSelector,
    TextSelectorConfig, TextSelectorType,
)

from .announcement import KEY
from .discovery import scan
from .migration import apply, describe, inventory, journal
from .protocol import device_id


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
                    return self.async_update_reload_and_abort(entry, data_updates={"announcement_key": None})
                if key:
                    return self.async_update_reload_and_abort(entry, data_updates={"announcement_key": key})
                return self.async_update_reload_and_abort(entry)
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            vol.Optional("announcement_key"): key_selector(),
            vol.Optional("clear_key", default=False): bool,
        }), errors=errors)


class LegacyMigrationFlow(config_entries.OptionsFlow):
    """Expose the migration only through Core's administrator-only options flow."""

    def __init__(self):
        self._approved = None

    async def async_step_init(self, user_input=None):
        return self.async_show_menu(step_id="init", menu_options=["preview", "protocol"])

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
