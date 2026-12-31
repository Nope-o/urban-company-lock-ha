"""Build requests for Urban Company discovery data."""

from __future__ import annotations

from typing import Any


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
