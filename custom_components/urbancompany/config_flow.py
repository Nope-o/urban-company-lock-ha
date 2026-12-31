"""Config flow for the Urban Company lock integration."""

from __future__ import annotations

import secrets
import uuid
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import UrbanCompanyApiError, UrbanCompanyAuthError, UrbanCompanyClient
from .const import (
    CONF_ACCESS_TOKEN,
    CONF_CITY_KEY,
    CONF_DEVICE_ID,
    CONF_FORMATTED_ADDRESS,
    CONF_PLACE_ID,
    CONF_SESSION_ID,
    DEFAULT_CITY_KEY,
    DOMAIN,
)


class UrbanCompanyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Add a lock using a session token from a completed website login."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Collect a session token and verify that the API returns a lock."""
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_ACCESS_TOKEN].strip()
            city_key = user_input[CONF_CITY_KEY].strip()
            place_id = user_input[CONF_PLACE_ID].strip()
            formatted_address = user_input[CONF_FORMATTED_ADDRESS].strip()
            if not place_id or not formatted_address:
                errors["base"] = "address_required"
            else:
                device_id = secrets.token_hex(16)
                session_id = uuid.uuid4().hex
                client = UrbanCompanyClient(
                    async_get_clientsession(self.hass),
                    token,
                    city_key,
                    device_id,
                    session_id,
                    self.hass.config.latitude,
                    self.hass.config.longitude,
                    place_id,
                    formatted_address,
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
                                CONF_ACCESS_TOKEN: token,
                                CONF_CITY_KEY: city_key,
                                CONF_PLACE_ID: place_id,
                                CONF_FORMATTED_ADDRESS: formatted_address,
                                CONF_DEVICE_ID: device_id,
                                CONF_SESSION_ID: session_id,
                            },
                        )

        schema = vol.Schema(
            {
                vol.Required(CONF_ACCESS_TOKEN): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(CONF_CITY_KEY, default=DEFAULT_CITY_KEY): str,
                vol.Required(CONF_PLACE_ID): str,
                vol.Required(CONF_FORMATTED_ADDRESS): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow for refreshing the website session token."""
        return UrbanCompanyOptionsFlow()


class UrbanCompanyOptionsFlow(config_entries.OptionsFlow):
    """Allow the user to replace an expired session token."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Update token and city settings after validating them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_ACCESS_TOKEN].strip()
            city_key = user_input[CONF_CITY_KEY].strip()
            place_id = user_input[CONF_PLACE_ID].strip()
            formatted_address = user_input[CONF_FORMATTED_ADDRESS].strip()
            if not place_id or not formatted_address:
                errors["base"] = "address_required"
            else:
                client = UrbanCompanyClient(
                    async_get_clientsession(self.hass),
                    token,
                    city_key,
                    self.config_entry.data[CONF_DEVICE_ID],
                    self.config_entry.data[CONF_SESSION_ID],
                    self.hass.config.latitude,
                    self.hass.config.longitude,
                    place_id,
                    formatted_address,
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
                                CONF_ACCESS_TOKEN: token,
                                CONF_CITY_KEY: city_key,
                                CONF_PLACE_ID: place_id,
                                CONF_FORMATTED_ADDRESS: formatted_address,
                            },
                        )

        schema = vol.Schema(
            {
                vol.Required(CONF_ACCESS_TOKEN): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_CITY_KEY,
                    default=self.config_entry.options.get(
                        CONF_CITY_KEY,
                        self.config_entry.data.get(CONF_CITY_KEY, DEFAULT_CITY_KEY),
                    ),
                ): str,
                vol.Required(
                    CONF_PLACE_ID,
                    default=self.config_entry.options.get(
                        CONF_PLACE_ID,
                        self.config_entry.data.get(CONF_PLACE_ID, ""),
                    ),
                ): str,
                vol.Required(
                    CONF_FORMATTED_ADDRESS,
                    default=self.config_entry.options.get(
                        CONF_FORMATTED_ADDRESS,
                        self.config_entry.data.get(CONF_FORMATTED_ADDRESS, ""),
                    ),
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
