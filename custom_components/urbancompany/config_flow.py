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
    CONF_CITY_KEY,
    CONF_DEVICE_ID,
    CONF_FORMATTED_ADDRESS,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_PLACE_ID,
    CONF_SESSION_ID,
    DEFAULT_CITY_KEY,
    DOMAIN,
)


def _context_from_entry(entry, hass) -> dict[str, Any]:
    """Return previously saved discovery context, with HA-safe defaults."""
    values = {**entry.data, **entry.options}
    return {
        CONF_CITY_KEY: values.get(CONF_CITY_KEY, DEFAULT_CITY_KEY),
        CONF_PLACE_ID: values.get(CONF_PLACE_ID, ""),
        CONF_FORMATTED_ADDRESS: values.get(CONF_FORMATTED_ADDRESS, ""),
        CONF_LATITUDE: values.get(CONF_LATITUDE, hass.config.latitude),
        CONF_LONGITUDE: values.get(CONF_LONGITUDE, hass.config.longitude),
    }


def _create_client(hass, device_id: str, session_id: str, context: dict[str, Any]):
    """Create a client with the supplied browser IDs and optional page context."""
    return UrbanCompanyClient(
        async_get_clientsession(hass),
        context.get(CONF_CITY_KEY, DEFAULT_CITY_KEY),
        device_id,
        session_id,
        context.get(CONF_LATITUDE, hass.config.latitude),
        context.get(CONF_LONGITUDE, hass.config.longitude),
        context.get(CONF_PLACE_ID, ""),
        context.get(CONF_FORMATTED_ADDRESS, ""),
    )


def _context_schema(context: dict[str, Any]) -> vol.Schema:
    """Ask for the saved-address fields only after the ID-only request fails."""
    return vol.Schema(
        {
            vol.Required(
                CONF_CITY_KEY,
                default=context.get(CONF_CITY_KEY, DEFAULT_CITY_KEY),
            ): str,
            vol.Required(
                CONF_PLACE_ID,
                default=context.get(CONF_PLACE_ID, ""),
            ): str,
            vol.Required(
                CONF_FORMATTED_ADDRESS,
                default=context.get(CONF_FORMATTED_ADDRESS, ""),
            ): str,
            vol.Required(
                CONF_LATITUDE,
                default=context.get(CONF_LATITUDE),
            ): vol.Coerce(float),
            vol.Required(
                CONF_LONGITUDE,
                default=context.get(CONF_LONGITUDE),
            ): vol.Coerce(float),
        }
    )


class UrbanCompanyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Add a lock using the active website browser session."""

    VERSION = 1

    def __init__(self) -> None:
        self._device_id = ""
        self._session_id = ""
        self._context: dict[str, Any] = {
            CONF_CITY_KEY: DEFAULT_CITY_KEY,
            CONF_PLACE_ID: "",
            CONF_FORMATTED_ADDRESS: "",
        }

    async def _async_get_locks(self, context: dict[str, Any] | None = None):
        """Validate the IDs and, when supplied, saved-address context."""
        return await _create_client(
            self.hass,
            self._device_id,
            self._session_id,
            context or self._context,
        ).async_get_locks()

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Collect only the browser session headers first."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._device_id = user_input[CONF_DEVICE_ID].strip()
            self._session_id = user_input[CONF_SESSION_ID].strip()
            if not all((self._device_id, self._session_id)):
                errors["base"] = "fields_required"
            else:
                try:
                    locks = await self._async_get_locks()
                except UrbanCompanyAuthError:
                    errors["base"] = "invalid_auth"
                except UrbanCompanyApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if locks:
                        await self.async_set_unique_id(DOMAIN)
                        self._abort_if_unique_id_configured()
                        return self.async_create_entry(
                            title=locks[0].name,
                            data={
                                CONF_DEVICE_ID: self._device_id,
                                CONF_SESSION_ID: self._session_id,
                            },
                        )
                    return await self.async_step_context()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_ID): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Required(CONF_SESSION_ID): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_context(self, user_input: dict[str, Any] | None = None):
        """Ask for exact page context only if the minimal request found no lock."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._context = {
                CONF_CITY_KEY: user_input[CONF_CITY_KEY].strip(),
                CONF_PLACE_ID: user_input[CONF_PLACE_ID].strip(),
                CONF_FORMATTED_ADDRESS: user_input[CONF_FORMATTED_ADDRESS].strip(),
                CONF_LATITUDE: user_input[CONF_LATITUDE],
                CONF_LONGITUDE: user_input[CONF_LONGITUDE],
            }
            if not all(
                (
                    self._context[CONF_CITY_KEY],
                    self._context[CONF_PLACE_ID],
                    self._context[CONF_FORMATTED_ADDRESS],
                )
            ):
                errors["base"] = "context_required"
            else:
                try:
                    locks = await self._async_get_locks(self._context)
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
                                CONF_DEVICE_ID: self._device_id,
                                CONF_SESSION_ID: self._session_id,
                                **self._context,
                            },
                        )

        return self.async_show_form(
            step_id="context",
            data_schema=_context_schema(
                self._context
                | {
                    CONF_LATITUDE: self._context.get(
                        CONF_LATITUDE, self.hass.config.latitude
                    ),
                    CONF_LONGITUDE: self._context.get(
                        CONF_LONGITUDE, self.hass.config.longitude
                    ),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow for refreshing website session values."""
        return UrbanCompanyOptionsFlow()


class UrbanCompanyOptionsFlow(config_entries.OptionsFlow):
    """Allow the user to replace browser session values and discovery context."""

    def __init__(self) -> None:
        self._device_id = ""
        self._session_id = ""
        self._context: dict[str, Any] = {}

    def _saved_context(self) -> dict[str, Any]:
        return _context_from_entry(self.config_entry, self.hass)

    async def _async_get_locks(self, context: dict[str, Any]):
        return await _create_client(
            self.hass, self._device_id, self._session_id, context
        ).async_get_locks()

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Validate refreshed browser headers before saving the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._device_id = user_input[CONF_DEVICE_ID].strip()
            self._session_id = user_input[CONF_SESSION_ID].strip()
            if not all((self._device_id, self._session_id)):
                errors["base"] = "fields_required"
            else:
                self._context = self._saved_context()
                try:
                    locks = await self._async_get_locks(self._context)
                except UrbanCompanyAuthError:
                    errors["base"] = "invalid_auth"
                except UrbanCompanyApiError:
                    errors["base"] = "cannot_connect"
                else:
                    if locks:
                        return self.async_create_entry(
                            title="",
                            data={
                                CONF_DEVICE_ID: self._device_id,
                                CONF_SESSION_ID: self._session_id,
                                **self._context,
                            },
                        )
                    return await self.async_step_context()

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_DEVICE_ID,
                        default=self.config_entry.options.get(
                            CONF_DEVICE_ID,
                            self.config_entry.data.get(CONF_DEVICE_ID, ""),
                        ),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                    vol.Required(
                        CONF_SESSION_ID,
                        default=self.config_entry.options.get(
                            CONF_SESSION_ID,
                            self.config_entry.data.get(CONF_SESSION_ID, ""),
                        ),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD
                        )
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_context(self, user_input: dict[str, Any] | None = None):
        """Ask for exact website address values only when IDs alone fail."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._context = {
                CONF_CITY_KEY: user_input[CONF_CITY_KEY].strip(),
                CONF_PLACE_ID: user_input[CONF_PLACE_ID].strip(),
                CONF_FORMATTED_ADDRESS: user_input[CONF_FORMATTED_ADDRESS].strip(),
                CONF_LATITUDE: user_input[CONF_LATITUDE],
                CONF_LONGITUDE: user_input[CONF_LONGITUDE],
            }
            if not all(
                (
                    self._context[CONF_CITY_KEY],
                    self._context[CONF_PLACE_ID],
                    self._context[CONF_FORMATTED_ADDRESS],
                )
            ):
                errors["base"] = "context_required"
            else:
                try:
                    locks = await self._async_get_locks(self._context)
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
                                CONF_DEVICE_ID: self._device_id,
                                CONF_SESSION_ID: self._session_id,
                                **self._context,
                            },
                        )

        if not self._context:
            self._context = self._saved_context()
        return self.async_show_form(
            step_id="context",
            data_schema=_context_schema(self._context),
            errors=errors,
        )
