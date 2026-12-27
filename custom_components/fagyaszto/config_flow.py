"""Config flow for Freezer Inventory Manager."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries

from .const import DOMAIN, TITLE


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
