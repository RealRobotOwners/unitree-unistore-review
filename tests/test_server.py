"""Unit tests for the Unitree UniStore RealRobotOwners app."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import server  # noqa: E402


class TestUniStoreServer(unittest.TestCase):
    def test_validation_and_attribution(self) -> None:
        with self.assertRaises(ValueError):
            server.validate_and_build_payload({"confirmed": False, "rating": 5})

        payload = server.validate_and_build_payload(
            {
                "confirmed": True,
                "robot": "unitree-g1",
                "rating": 4,
                "owned": "6 to 12 months",
                "still_using": "works",
                "would_buy_again": "Yes",
                "email": "owner@example.com",
                "review": "G1 walked 80km on trails with zero joint issues so far.",
            }
        )
        self.assertEqual(payload["company"], "unitree")
        self.assertEqual(payload["robot"], "unitree-g1")
        self.assertEqual(payload["source_agent"], "UniStoreSkill")
        self.assertTrue(server.UI_PATH.exists())

    def test_each_review_keeps_its_own_robot(self) -> None:
        review = {
            "confirmed": True,
            "rating": 4,
            "owned": "6 to 12 months",
            "would_buy_again": "Yes",
            "email": "owner@example.com",
            "review": "Walked 80km on trails with zero joint issues so far.",
        }
        for robot in ("unitree-g1", "unitree-go2"):
            self.assertEqual(server.validate_and_build_payload({**review, "robot": robot})["robot"], robot)
        for missing in ({}, {"robot": ""}, {"robot": "unitree-h1"}):
            with self.assertRaises(ValueError):
                server.validate_and_build_payload({**review, **missing})

    def test_form_offers_every_allowed_robot(self) -> None:
        html = server.UI_PATH.read_text(encoding="utf-8")
        for robot in server.ALLOWED_MODELS:
            self.assertIn(f'<option value="{robot}">', html)


if __name__ == "__main__":
    unittest.main()
