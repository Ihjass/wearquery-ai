from pathlib import Path
import json
import tempfile
import unittest
from types import SimpleNamespace
from pydantic import ValidationError

from fashion.catalog import load_catalog
from fashion.plans import Plan, SearchRequest
from fashion.provider import build_messages, parse_plan, plan_question
from fashion.retrieval import recommend
from fashion.session import Session

ROOT=Path(__file__).resolve().parents[1]
CATALOG=ROOT/"examples/synthetic_catalog.json"

class CatalogueTests(unittest.TestCase):
    def setUp(self): self.catalog=load_catalog(CATALOG)
    def test_synthetic_catalogue(self):
        self.assertEqual(len(self.catalog),24)
        self.assertEqual(len({p.id for p in self.catalog}),24)
        self.assertTrue(all(p.brand=="Fictional Demo Label" for p in self.catalog))
    def test_duplicate_ids_rejected(self):
        data=json.loads(CATALOG.read_text())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"catalog.json"
            p.write_text(json.dumps([data[0],data[0]]))
            with self.assertRaises(ValueError): load_catalog(p)
    def test_unknown_product_fields_rejected(self):
        data=json.loads(CATALOG.read_text())
        data[0]["private_address"]="fictional"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"catalog.json"
            p.write_text(json.dumps(data))
            with self.assertRaises(ValidationError): load_catalog(p)

class PlanTests(unittest.TestCase):
    def test_invalid_price_bounds(self):
        with self.assertRaises(ValidationError): SearchRequest(min_price_aed=100,max_price_aed=20)
    def test_unknown_category(self):
        with self.assertRaises(ValidationError): SearchRequest(category="computer")
    def test_generated_code_rejected(self):
        with self.assertRaises(ValidationError): parse_plan('{"action":"search","requests":[{"query":"shirt","code":"delete()"}]}')
    def test_empty_request(self):
        with self.assertRaises(ValidationError): SearchRequest()
    def test_string_price_rejected(self):
        with self.assertRaises(ValidationError): SearchRequest(category="shirt",max_price_aed="100")
    def test_unbounded_search_rejected(self):
        with self.assertRaises(ValidationError): SearchRequest(query="shirt",limit=999)
    def test_multiple_groups_bounded(self):
        with self.assertRaises(ValidationError): Plan(action="search",requests=[SearchRequest(query="shirt")]*4)
    def test_unsupported_cannot_contain_actions(self):
        with self.assertRaises(ValidationError): Plan(action="unsupported",reason="outside scope",requests=[SearchRequest(query="shirt")])
    def test_refine_requires_patch(self):
        with self.assertRaises(ValidationError): Plan.model_validate({"action":"refine","target":0,"changes":{}})
    def test_invalid_refine_target(self):
        s=Session(load_catalog(CATALOG))
        with self.assertRaises(ValueError): s.run(Plan.model_validate({"action":"refine","target":0,"changes":{"max_price_aed":60}}))

class FakeScorer:
    def __init__(self, preferred): self.preferred=preferred
    def score(self,q,products): return [10 if p.id==self.preferred else 1 for p in products]

class RetrievalTests(unittest.TestCase):
    def setUp(self): self.catalog=load_catalog(CATALOG)
    def test_budget_and_category(self):
        r=SearchRequest(query="work modest",category="shirt",audience="women",max_price_aed=100)
        result=recommend(self.catalog,r)
        self.assertEqual([p["id"] for p in result["products"]],["F01"])
    def test_color_filter(self):
        r=SearchRequest(category="kurta",color="white",max_price_aed=100)
        self.assertEqual([p["id"] for p in recommend(self.catalog,r)["products"]],["F10"])
    def test_price_inclusive(self):
        r=SearchRequest(category="shirt",min_price_aed=79,max_price_aed=79)
        self.assertEqual([p["id"] for p in recommend(self.catalog,r)["products"]],["F01"])
    def test_filter_no_match(self):
        r=SearchRequest(category="blazer",max_price_aed=30)
        self.assertEqual(recommend(self.catalog,r)["status"],"no_match")
    def test_lexical_unrelated_search_no_match(self):
        self.assertEqual(recommend(self.catalog,SearchRequest(query="astronomy") )["products"],[])
    def test_synonym(self):
        r=SearchRequest(query="kurtha",color="white")
        self.assertEqual([p["id"] for p in recommend(self.catalog,r)["products"]],["F10"])
    def test_unisex_in_audience(self):
        r=SearchRequest(category="sneakers",audience="women",max_price_aed=90)
        self.assertEqual([p["id"] for p in recommend(self.catalog,r)["products"]],["F16","F13"])
    def test_hybrid_keeps_hard_constraints(self):
        r=SearchRequest(query="work",category="shirt",audience="women",max_price_aed=100)
        self.assertEqual([p["id"] for p in recommend(self.catalog,r,dense=FakeScorer("F22"))["products"]],["F01"])
    def test_cross_encoder_reranks(self):
        r=SearchRequest(query="walking",category="sneakers",max_price_aed=100)
        self.assertEqual(recommend(self.catalog,r,dense=FakeScorer("F15"),reranker=FakeScorer("F16"))["products"][0]["id"],"F16")
    def test_bad_model_scores_rejected(self):
        class Bad:
            def score(self,q,products): return [float("nan")]*len(products)
        with self.assertRaises(ValueError): recommend(self.catalog,SearchRequest(query="shirt"),dense=Bad())
    def test_exact_catalogue_metadata(self):
        r=SearchRequest(category="shirt",color="white")
        product=recommend(self.catalog,r)["products"][0]
        self.assertEqual(product,next(p for p in self.catalog if p.id=="F01").model_dump(mode="json"))

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.s=Session(load_catalog(CATALOG))
        self.plans=[Plan.model_validate(p) for p in json.loads((ROOT/"examples/session_plan.json").read_text())]
    def test_multi_group(self):
        result=self.s.run(self.plans[0])
        self.assertEqual(len(result["results"]),2)
        self.assertEqual({p["id"] for p in result["results"][0]["products"]},{"F01","F02"})
        self.assertEqual({p["id"] for p in result["results"][1]["products"]},{"F13","F15","F16"})
    def test_refinement_preserves_other_constraints(self):
        self.s.run(self.plans[0])
        result=self.s.run(self.plans[1])
        self.assertEqual([p["id"] for p in result["results"][0]["products"]],["F01"])
        self.assertEqual(self.s.requests[0].audience,"women")
        self.assertEqual(self.s.requests[0].category,"shirt")
        self.assertEqual(self.s.requests[1].category,"sneakers")
    def test_explicit_clear_budget(self):
        self.s.run(self.plans[0]); self.s.run(self.plans[1])
        self.s.run(Plan.model_validate({"action":"refine","target":0,"changes":{"max_price_aed":None}}))
        self.assertIsNone(self.s.requests[0].max_price_aed)
    def test_unsupported_leaves_state(self):
        self.s.run(self.plans[0])
        before=list(self.s.requests)
        result=self.s.run(self.plans[2])
        self.assertEqual(result["status"],"unsupported")
        self.assertEqual(self.s.requests,before)
    def test_invalid_refinement_preserves_state(self):
        self.s.run(self.plans[0])
        before=list(self.s.requests)
        with self.assertRaises(ValidationError):
            self.s.run(Plan.model_validate({"action":"refine","target":0,"changes":{"min_price_aed":200}}))
        self.assertEqual(self.s.requests,before)
    def test_reset(self):
        self.s.run(self.plans[0])
        self.s.reset()
        self.assertEqual(self.s.requests,[])

class ProviderTests(unittest.TestCase):
    def test_only_question_and_previous_requests_sent(self):
        messages=build_messages("white shirt",[SearchRequest(category="shirt",max_price_aed=80)])
        payload=json.loads(messages[-1]["content"])
        self.assertEqual(set(payload),{"question","previous_requests"})
        self.assertNotIn("F01",messages[-1]["content"])
    def test_mock_live_plan(self):
        calls=[]
        def create(**kwargs):
            calls.append(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"action":"search","requests":[{"category":"shirt","color":"white","max_price_aed":100}]}'))])
        client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        plan=plan_question(client,"fake","white shirt",[])
        self.assertEqual(plan.requests[0].color,"white")
        self.assertEqual(len(calls),1)
    def test_malformed_json_rejected(self):
        with self.assertRaises(ValidationError): parse_plan("here are products")

if __name__=="__main__":
    unittest.main()
