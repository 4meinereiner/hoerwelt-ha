"""Configure one explicitly selected Hörwelt device."""

import voluptuous as vol

from homeassistant import config_entries

from .protocol import device_id


class HoerweltConfigFlow(config_entries.ConfigFlow, domain="hoerwelt"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            prefix = user_input["prefix"].strip().strip("/")
            try:
                identifier = device_id(prefix)
            except ValueError:
                errors["prefix"] = "invalid_prefix"
            else:
                await self.async_set_unique_id(identifier)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input["name"].strip() or "Hörwelt",
                    data={"prefix": prefix},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("name", default="Hörwelt"): str, vol.Required("prefix"): str}),
            errors=errors,
        )
