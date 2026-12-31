"""Build requests for Urban Company discovery data."""

from __future__ import annotations

from typing import Any


def build_discovery_headers(device_id: str, session_id: str) -> dict[str, str]:
    """Build the browser headers bound to the user's signed-in session."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-brand-key": "urbanCompany",
        "x-device-id": device_id,
        "x-device-os": "desktop_web",
        "x-preferred-language": "english",
        "x-session-id": session_id,
        "x-version-code": "4.273.58",
        "x-version-name": "web_v4.273.58",
        "react-bundle-version": "1025",
    }


def build_discovery_payload(
    city_key: str,
    latitude: float,
    longitude: float,
    place_id: str,
    formatted_address: str,
) -> dict[str, Any]:
    """Build the store homescreen request that includes the Native lock card."""
    return {
        "city_key": None,
        "cityKey": city_key,
        "countryKey": "IND",
        "discoveryPage": "store_homescreen",
        "locationDetails": {
            "lat": latitude,
            "long": longitude,
        },
        "homescreenAddress": {
            "ucAddress": {},
            "placeId": place_id,
            "formattedAddress": formatted_address,
        },
        "visibleBottomTabs": ["homescreen", "rewards", "store_homescreen"],
    }
