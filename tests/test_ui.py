"""Optional UI smoke tests, skipped when Streamlit is not installed."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Install requirements-ui.txt")
class UITests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.app = AppTest.from_file(str(ROOT / "app.py")).run()
        self.assertFalse(self.app.exception)

    def click(self, key):
        self.app.button(key=key).click().run()
        self.assertFalse(self.app.exception)

    def test_demo_search(self):
        self.click("demo_search")
        groups = self.app.session_state["last_result"]["results"]
        self.assertEqual(len(groups), 2)
        self.assertEqual({p["id"] for p in groups[0]["products"]}, {"F01", "F02"})
        self.assertEqual({p["id"] for p in groups[1]["products"]}, {"F13", "F15", "F16"})

    def test_refine_preserves_sneakers(self):
        self.click("demo_search")
        self.click("demo_refine")
        groups = self.app.session_state["last_result"]["results"]
        self.assertEqual([p["id"] for p in groups[0]["products"]], ["F01"])
        self.assertEqual(groups[0]["request"]["max_price_aed"], 90)
        self.assertEqual(groups[1]["request"]["max_price_aed"], 100)
        self.assertEqual({p["id"] for p in groups[1]["products"]}, {"F13", "F15", "F16"})

    def test_no_match(self):
        self.click("demo_search")
        self.click("demo_no_match")
        self.assertEqual(self.app.session_state["last_result"]["status"], "no_match")
        self.assertTrue(self.app.button(key="demo_refine").disabled)

    def test_reset(self):
        self.click("demo_search")
        self.click("reset")
        self.assertIsNone(self.app.session_state["last_result"])
        self.assertEqual(self.app.session_state["engine"].requests, [])
        self.assertFalse(self.app.session_state["demo_active"])

    def test_live_submission_mocked(self):
        from fashion.plans import Plan, SearchRequest
        self.click("demo_search")
        plan = Plan(action="search", requests=[
            SearchRequest(category="kurta", color="white", audience="women",
                          query="rayon", max_price_aed=100)
        ])
        with patch.dict("os.environ", {"LLM_PROVIDER": "gemini",
                                        "GEMINI_API_KEY": "mock-key"}), \
             patch("fashion.provider.create_client") as client, \
             patch("fashion.provider.plan_question", return_value=plan) as planner:
            self.app.text_input[0].set_value("Find white rayon kurtas up to 100 AED.")
            next(button for button in self.app.button if button.label == "Search").click()
            self.app.run()
            self.assertFalse(self.app.exception)
            self.assertEqual(client.call_count, 1)
            self.assertEqual(planner.call_count, 1)
            result = self.app.session_state["last_result"]
            self.assertEqual(result["results"][0]["products"][0]["id"], "F10")
            self.assertEqual(self.app.session_state["last_origin"], "Live LLM plan")
            self.assertTrue(self.app.button(key="demo_refine").disabled)


if __name__ == "__main__":
    unittest.main()
