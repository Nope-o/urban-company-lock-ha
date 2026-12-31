"""Small async client for the Urban Company discovery endpoint."""

from __future__ import annotations

import logging

import aiohttp

from .const import API_URL
from .parsing import LockCard, parse_lock_cards
from .payload import build_discovery_headers, build_discovery_payload

_LOGGER = logging.getLogger(__name__)


class UrbanCompanyApiError(Exception):
    """Base error for an unsuccessful Urban Company API call."""


class UrbanCompanyAuthError(UrbanCompanyApiError):
    """The supplied browser session identifiers were rejected."""


class UrbanCompanyClient:
    """Read lock cards using IDs from the user's active website session."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        city_key: str,
        device_id: str,
        session_id: str,
        latitude: float,
        longitude: float,
        place_id: str,
        formatted_address: str,
    ) -> None:
        self._session = session
        self._city_key = city_key
        self._device_id = device_id
        self._session_id = session_id
        self._latitude = latitude
        self._longitude = longitude
        self._place_id = place_id
        self._formatted_address = formatted_address

    @property
    def _headers(self) -> dict[str, str]:
        return build_discovery_headers(self._device_id, self._session_id)

    async def async_get_locks(self) -> list[LockCard]:
        """Fetch the store homescreen and return the Native lock cards."""
        try:
            async with self._session.post(
                API_URL,
                headers=self._headers,
                json=build_discovery_payload(
                    self._city_key,
                    self._latitude,
                    self._longitude,
                    self._place_id,
                    self._formatted_address,
                ),
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                if response.status in (401, 403):
                    raise UrbanCompanyAuthError("The Urban Company session was rejected")
                if response.status != 200:
                    _LOGGER.warning(
                        "Urban Company discovery request returned HTTP %s",
                        response.status,
                    )
                    raise UrbanCompanyApiError(
                        f"Urban Company returned HTTP {response.status}"
                    )
                body = await response.json(content_type=None)
        except (UrbanCompanyAuthError, UrbanCompanyApiError):
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UrbanCompanyApiError("Could not read the Urban Company response") from err

        if not isinstance(body, dict) or body.get("isError") is True:
            raise UrbanCompanyApiError("Urban Company returned an error response")
        locks = parse_lock_cards(body)
        if not locks:
            success = body.get("success")
            data = success.get("data") if isinstance(success, dict) else None
            keys = sorted(str(key) for key in body.keys())
            data_keys = (
                sorted(str(key) for key in data.keys())
                if isinstance(data, dict)
                else []
            )
            _LOGGER.warning(
                "Urban Company discovery returned no Native lock card "
                "(response_keys=%s, success_data_keys=%s, data_type=%s)",
                keys,
                data_keys,
                type(data).__name__,
            )
        return locks
