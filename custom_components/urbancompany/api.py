"""Small async client for the Urban Company discovery endpoint."""

from __future__ import annotations

import logging

import aiohttp

from .const import API_URL
from .parsing import LockCard, parse_lock_cards
from .payload import build_discovery_headers, build_discovery_payloads

_LOGGER = logging.getLogger(__name__)


def _count_lock_markers(value: object) -> int:
    """Count lock-like action payloads without logging their values."""
    if isinstance(value, dict):
        count = 0
        action_data = value.get("actionData")
        details = action_data.get("data") if isinstance(action_data, dict) else None
        if isinstance(details, dict):
            device_type = details.get("deviceType")
            appliance_type = details.get("applianceType")
            if (
                isinstance(device_type, str)
                and device_type.upper() == "LOCK"
            ) or (
                isinstance(appliance_type, str)
                and appliance_type.upper().startswith("SMART_LOCK")
            ):
                count += 1
        return count + sum(_count_lock_markers(child) for child in value.values())
    if isinstance(value, list):
        return sum(_count_lock_markers(child) for child in value)
    return 0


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
        place_id: str = "",
        formatted_address: str = "",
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
        """Try minimal and web-shaped requests, returning the first lock card."""
        attempts: list[str] = []
        successful_http_response = False
        last_status: int | None = None

        for variant, payload in build_discovery_payloads(
            self._city_key,
            self._latitude,
            self._longitude,
            self._place_id,
            self._formatted_address,
        ):
            try:
                async with self._session.post(
                    API_URL,
                    headers=self._headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    last_status = response.status
                    if response.status in (401, 403):
                        raise UrbanCompanyAuthError(
                            "The Urban Company session was rejected"
                        )
                    if response.status != 200:
                        attempts.append(f"{variant}:HTTP {response.status}")
                        continue
                    successful_http_response = True
                    body = await response.json(content_type=None)
            except (UrbanCompanyAuthError, UrbanCompanyApiError):
                raise
            except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                raise UrbanCompanyApiError(
                    "Could not read the Urban Company response"
                ) from err

            locks = parse_lock_cards(body)
            if locks:
                _LOGGER.debug(
                    "Urban Company returned a Native lock using the %s request",
                    variant,
                )
                return locks

            if isinstance(body, dict):
                success = body.get("success")
                data = success.get("data") if isinstance(success, dict) else None
                keys = sorted(str(key) for key in body.keys())
                data_keys = (
                    sorted(str(key) for key in data.keys())
                    if isinstance(data, dict)
                    else []
                )
                items = data.get("items") if isinstance(data, dict) else None
                item_count: int | str = (
                    len(items) if isinstance(items, list) else "unknown"
                )
                attempts.append(
                    f"{variant}:HTTP 200 response_keys={keys} "
                    f"success_data_keys={data_keys} "
                    f"is_error={body.get('isError') is True} "
                    f"items_count={item_count} "
                    f"lock_markers={_count_lock_markers(body)}"
                )
            else:
                attempts.append(
                    f"{variant}:HTTP 200 body_type={type(body).__name__}"
                )

        if not successful_http_response:
            raise UrbanCompanyApiError(
                f"Urban Company returned HTTP {last_status} for all request variants"
            )

        log_method = (
            _LOGGER.warning
            if self._place_id and self._formatted_address
            else _LOGGER.info
        )
        log_method(
            "Urban Company returned no Native lock card after request fallbacks "
            "(place_id_present=%s, formatted_address_present=%s, coordinates_present=%s): %s",
            bool(self._place_id),
            bool(self._formatted_address),
            isinstance(self._latitude, (int, float))
            and isinstance(self._longitude, (int, float)),
            "; ".join(attempts),
        )
        return []
