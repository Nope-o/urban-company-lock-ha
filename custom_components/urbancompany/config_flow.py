"""Config flow for the Urban Company lock integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import UrbanCompanyApiError, UrbanCompanyAuthError, UrbanCompanyClient
from .const import (
    CONF_DEVICE_ID,
    CONF_SESSION_ID,
    DEFAULT_CITY_KEY,
    DOMAIN,
)


class UrbanCompanyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Add a lock using the active website browser session."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Collect the two browser session headers and try discovery requests."""
        errors: dict[str, str] = {}
        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()
            session_id = user_input[CONF_SESSION_ID].strip()
            if not all((device_id, session_id)):
                errors["base"] = "fields_required"
            else:
                client = UrbanCompanyClient(
                    async_get_clientsession(self.hass),
                    DEFAULT_CITY_KEY,
                    device_id,
                    session_id,
                    self.hass.config.latitude,
                    self.hass.config.longitude,
                )
                try:
                    locks = await client.async_get_locks()
                except UrbanCompanyAuthError:
                    errors["base"] = "invalid_auth"
                except UrbanCompanyApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if not locks:
                        errors["base"] = "no_lock"
                    else:
                        await self.async_set_unique_id(DOMAIN)
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(
                            title=locks[0].name,
                            data={
                                CONF_DEVICE_ID: device_id,
                                CONF_SESSION_ID: session_id,
                            },
                        )

        schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE_ID): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(CONF_SESSION_ID): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow for refreshing website session values."""
        return UrbanCompanyOptionsFlow()


class UrbanCompanyOptionsFlow(config_entries.OptionsFlow):
    """Allow the user to replace expired browser session values."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Update browser session headers after validating them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()
            session_id = user_input[CONF_SESSION_ID].strip()
            if not all((device_id, session_id)):
                errors["base"] = "fields_required"
            else:
                client = UrbanCompanyClient(
                    async_get_clientsession(self.hass),
                    DEFAULT_CITY_KEY,
                    device_id,
                    session_id,
                    self.hass.config.latitude,
                    self.hass.config.longitude,
                )
                try:
                    locks = await client.async_get_locks()
                except UrbanCompanyAuthError:
                    errors["base"] = "invalid_auth"
                except UrbanCompanyApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if not locks:
                        errors["base"] = "no_lock"
                    else:
                        return self.async_create_entry(
                            title="",
                            data={
                                CONF_DEVICE_ID: device_id,
                                CONF_SESSION_ID: session_id,
                            },
                        )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DEVICE_ID,
                    default=self.config_entry.options.get(
                        CONF_DEVICE_ID,
                        self.config_entry.data.get(CONF_DEVICE_ID, ""),
                    ),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_SESSION_ID,
                    default=self.config_entry.options.get(
                        CONF_SESSION_ID,
                        self.config_entry.data.get(CONF_SESSION_ID, ""),
                    ),
                ): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
