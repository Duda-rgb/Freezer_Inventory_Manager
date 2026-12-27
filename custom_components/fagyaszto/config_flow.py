"""Config flow for Freezer Inventory Manager."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, TITLE

CONF_GEMINI_API_KEY = "gemini_api_key"


class FagyasztoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up the integration once from the UI."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Create the single configuration entry."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(title=TITLE, data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow for Gemini credentials."""
        return FagyasztoOptionsFlow(config_entry)


class FagyasztoOptionsFlow(config_entries.OptionsFlow):
    """Configure the optional Gemini API key."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        """Save or clear the Gemini API key."""
        if user_input is not None:
            api_key = user_input.get(CONF_GEMINI_API_KEY, "").strip()
            return self.async_create_entry(
                title="",
                data={CONF_GEMINI_API_KEY: api_key} if api_key else {},
            )

        current_key = self.config_entry.options.get(CONF_GEMINI_API_KEY, "")
        schema = vol.Schema({
            vol.Optional(
                CONF_GEMINI_API_KEY,
                default=current_key,
            ): selector.TextSelector(
                selector.TextSelectorConfig(
                    type=selector.TextSelectorType.PASSWORD
                )
            )
        })
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "help": "A Gemini API-kulcsot a Google AI Studio felületén tudod létrehozni."
            },
        )
