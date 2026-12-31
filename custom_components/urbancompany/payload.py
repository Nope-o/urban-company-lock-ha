"""Build requests for Urban Company discovery data."""

from __future__ import annotations

from typing import Any


def build_discovery_payload(
    city_key: str,
    latitude: float,
    longitude: float,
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
            "placeId": "",
            "formattedAddress": "",
        },
        "visibleBottomTabs": ["homescreen", "rewards", "store_homescreen"],
    }
