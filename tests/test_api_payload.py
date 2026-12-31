"""Tests for the Urban Company discovery request payload."""

import importlib.util
import sys
import unittest
from pathlib import Path


PAYLOAD_PATH = Path(__file__).parents[1] / "custom_components" / "urbancompany" / "payload.py"
PAYLOAD_SPEC = importlib.util.spec_from_file_location("urbancompany_test_payload", PAYLOAD_PATH)
if PAYLOAD_SPEC is None or PAYLOAD_SPEC.loader is None:
    raise RuntimeError("Could not load the Urban Company payload builder")
PAYLOAD_MODULE = importlib.util.module_from_spec(PAYLOAD_SPEC)
sys.modules[PAYLOAD_SPEC.name] = PAYLOAD_MODULE
PAYLOAD_SPEC.loader.exec_module(PAYLOAD_MODULE)


class DiscoveryPayloadTests(unittest.TestCase):
    """Verify minimal request variants and browser session headers."""

    def test_tries_headers_only_request_before_page_context(self):
        variants = PAYLOAD_MODULE.build_discovery_payloads(
            "city_example_v2", 27.2, 78.0, "place-id", "Formatted address"
        )

        self.assertEqual(variants[0], ("minimal", {"discoveryPage": "store_homescreen"}))
        self.assertEqual(
            variants[1][1],
            {
                "cityKey": "city_example_v2",
                "countryKey": "IND",
                "discoveryPage": "store_homescreen",
            },
        )
        self.assertEqual(
            variants[2][1]["locationDetails"],
            {"lat": 27.2, "long": 78.0},
        )
        self.assertEqual(
            variants[2][1]["homescreenAddress"],
            {
                "ucAddress": {},
                "placeId": "place-id",
                "formattedAddress": "Formatted address",
            },
        )

    def test_headers_use_browser_session_ids_without_bearer_token(self):
        headers = PAYLOAD_MODULE.build_discovery_headers("device-value", "session-value")

        self.assertEqual(headers["x-device-id"], "device-value")
        self.assertEqual(headers["x-session-id"], "session-value")
        self.assertNotIn("Authorization", headers)


if __name__ == "__main__":
    unittest.main()
