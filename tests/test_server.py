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
                "review": "Go2 Pro walked 80km on trails with zero joint faults so far.",
            }
        )
        self.assertEqual(payload["company"], "unitree")
        self.assertEqual(payload["robot"], "unitree-g1")
        self.assertEqual(payload["source_agent"], "UniStoreSkill")
        self.assertTrue(server.UI_PATH.exists())


if __name__ == "__main__":
    unittest.main()
