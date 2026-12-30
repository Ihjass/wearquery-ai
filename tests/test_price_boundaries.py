import unittest
from pathlib import Path
from types import SimpleNamespace

from fashion.catalog import load_catalog
from fashion.plans import Plan, SearchRequest
from fashion.provider import enforce_explicit_price, plan_question
from fashion.session import Session


class PriceBoundaryTests(unittest.TestCase):

    def setUp(self):
        self.catalog = load_catalog(
            Path(__file__).resolve().parents[1]
            / "examples"
            / "synthetic_catalog.json"
        )

        self.plan = Plan(
            action="search",
            requests=[
                SearchRequest(
                    category="sneakers",
                    color="pink",
                    audience="women",
                    max_price_aed=99,
                )
            ],
        )

    def mock_search(self, question):
        def create(**kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=self.plan.model_dump_json()
                        )
                    )
                ]
            )

        client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(create=create)
            )
        )

        plan = plan_question(client, "mock", question, [])

        return Session(self.catalog).run(plan)

    def test_at_most_includes_boundary(self):
        result = self.mock_search(
            "Find pink sneakers at most 99 AED."
        )

        self.assertEqual(
            result["results"][0]["request"]["max_price_aed"],
            99,
        )

        self.assertEqual(
            result["results"][0]["products"][0]["id"],
            "F15",
        )

    def test_under_excludes_boundary(self):
        result = self.mock_search(
            "Find pink sneakers under 99 AED."
        )

        self.assertEqual(
            result["results"][0]["request"]["max_price_aed"],
            98,
        )

        self.assertEqual(result["status"], "no_match")

    def test_inclusive_corrects_model(self):
        plan = enforce_explicit_price(
            "Find sneakers at most 100 AED.",
            self.plan,
        )

        self.assertEqual(plan.requests[0].max_price_aed, 100)
        self.assertEqual(plan.requests[0].color, "pink")

    def test_less_than(self):
        plan = enforce_explicit_price(
            "Find sneakers less than 99 AED.",
            self.plan,
        )

        self.assertEqual(plan.requests[0].max_price_aed, 98)

    def test_lower_bounds(self):
        for phrase, expected in [
            ("at least", 79),
            ("above", 80),
        ]:
            with self.subTest(phrase=phrase):
                plan = enforce_explicit_price(
                    f"Find sneakers {phrase} 79 AED.",
                    self.plan,
                )

                self.assertEqual(
                    plan.requests[0].min_price_aed,
                    expected,
                )

    def test_multi_group_unchanged(self):
        plan = Plan(
            action="search",
            requests=[
                self.plan.requests[0],
                SearchRequest(
                    category="shirt",
                    max_price_aed=130,
                ),
            ],
        )

        self.assertEqual(
            enforce_explicit_price(
                "Find sneakers at most 100 AED "
                "and shirts at most 130 AED.",
                plan,
            ),
            plan,
        )

    def test_unsupported_unchanged(self):
        plan = Plan(
            action="unsupported",
            reason="Not supported",
        )

        self.assertEqual(
            enforce_explicit_price(
                "Find sneakers under 99 AED.",
                plan,
            ),
            plan,
        )

    def test_no_negative_boundary(self):
        plan = enforce_explicit_price(
            "Find sneakers under 0 AED.",
            self.plan,
        )

        self.assertEqual(plan.action, "unsupported")

    def test_ambiguous_request_unchanged(self):
        self.assertEqual(
            enforce_explicit_price(
                "Find sneakers not under 99 AED.",
                self.plan,
            ),
            self.plan,
        )


if __name__ == "__main__":
    unittest.main()