"""Select an existing MQTT Hörwelt device and configure announcements in HA."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict, SelectSelector, SelectSelectorConfig, TextSelector,
    TextSelectorConfig, TextSelectorType,
)

from .announcement import KEY
from .discovery import scan
from .protocol import device_id


def key_selector():
    return TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class HoerweltConfigFlow(config_entries.ConfigFlow, domain="hoerwelt"):
    VERSION = 1

    def __init__(self):
        self._devices = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return HoerweltOptions()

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


class HoerweltOptions(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            new_key = user_input.get("announcement_key", "").strip()
            options = dict(self.config_entry.options)
            if new_key and not KEY.fullmatch(new_key):
                errors["announcement_key"] = "invalid_key"
            else:
                if user_input.get("clear_key"):
                    options.pop("announcement_key", None)
                elif new_key:
                    options["announcement_key"] = new_key
                return self.async_create_entry(title="", data=options)
        return self.async_show_form(step_id="init", data_schema=vol.Schema({
            vol.Optional("announcement_key"): key_selector(),
            vol.Optional("clear_key", default=False): bool,
        }), errors=errors)
