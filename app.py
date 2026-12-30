"""WearQuery AI: a Streamlit presentation layer for the existing search engine."""
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from fashion.catalog import load_catalog
from fashion.plans import Plan
from fashion.provider import create_client, plan_question
from fashion.retrieval import DenseScorer, CrossEncoderScorer
from fashion.session import Session

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="WearQuery AI", page_icon="W", layout="wide")
load_dotenv(ROOT / ".env")
state = st.session_state

if "engine" not in state:
    state["engine"] = Session(load_catalog(ROOT / "examples/synthetic_catalog.json"))
    state["dense_scorer"] = None
    state["cross_encoder"] = None
    state["last_result"] = None
    state["last_question"] = ""
    state["last_origin"] = ""
    state["last_ranking"] = ""
    state["demo_active"] = False

engine = state["engine"]
provider = os.getenv("LLM_PROVIDER", "gemini")
model = (os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
         if provider == "gemini" else os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
key_name = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}.get(provider)
configured = bool(key_name and os.getenv(key_name))

with st.sidebar:
    st.header("Search settings")
    ranking = st.radio("Retrieval", ["Lexical", "Hybrid"], key="ranking_mode")
    rerank = st.checkbox("Cross-encoder reranking", key="rerank_mode")
    st.caption("Hybrid and reranking use optional local models. First use may download weights.")
    st.divider()
    st.caption("Live planning")
    if configured:
        st.success(f"{provider.title()} configured")
        st.caption(model)
    else:
        st.info("Offline demos available. Configure a provider in .env for live questions.")
    st.divider()
    if st.button("Reset conversation", key="reset"):
        engine.reset()
        state["last_result"] = None
        state["last_question"] = ""
        state["last_origin"] = ""
        state["last_ranking"] = ""
        state["demo_active"] = False

st.title("WearQuery AI")
st.caption("Conversational product discovery · Constraint-aware retrieval")
st.info(f"Demo catalogue · {len(engine.catalog)} fictional products · Prices in AED. No real offers or stock data.")

def configure_engine():
    """Keep models and conversation state private to this browser session."""
    if ranking == "Hybrid" and state["dense_scorer"] is None:
        state["dense_scorer"] = DenseScorer()
    if rerank and state["cross_encoder"] is None:
        state["cross_encoder"] = CrossEncoderScorer()
    engine.dense = state["dense_scorer"] if ranking == "Hybrid" else None
    engine.reranker = state["cross_encoder"] if rerank else None


def execute(question, *, plan=None, demo_active=False):
    # Do not render raw exception messages, provider payloads or credentials.
    try:
        with st.spinner("Finding relevant products..."):
            if plan is None:
                if not configured:
                    st.warning("Configure a valid provider key in .env, or use an offline demo.")
                    return
                plan = plan_question(create_client(provider), model, question, engine.requests)
                origin = "Live LLM plan"
            else:
                origin = "Offline JSON plan"
            configure_engine()
            result = engine.run(plan)
    except Exception as exc:
        st.error(f"Request could not be completed ({type(exc).__name__}). "
                 "Check model dependencies, provider quota, credentials or inputs.")
        return
    state["last_result"] = result
    state["last_question"] = question
    state["last_origin"] = origin
    state["last_ranking"] = ranking + (" + reranking" if rerank else "")
    state["demo_active"] = demo_active and result["status"] != "unsupported"
    st.rerun()


st.subheader("Try an example")
st.caption("These buttons use validated local plans, with no LLM API calls.")
demo, refine, no_match = st.columns(3)
with demo:
    if st.button("Work shirts & sneakers", key="demo_search"):
        plans = json.loads((ROOT / "examples/session_plan.json").read_text(encoding="utf-8"))
        execute(
            "Women's work shirts up to AED 130 and walking sneakers up to AED 100",
            plan=Plan.model_validate(plans[0]),
            demo_active=True,
        )
with refine:
    if st.button("Reduce shirt budget to AED 90", key="demo_refine",
                 disabled=not state["demo_active"]):
        plans = json.loads((ROOT / "examples/session_plan.json").read_text(encoding="utf-8"))
        execute("Reduce only the shirt budget to AED 90",
                plan=Plan.model_validate(plans[1]), demo_active=True)
with no_match:
    if st.button("Blazers up to AED 30", key="demo_no_match"):
        raw = json.loads((ROOT / "examples/no_match_plan.json").read_text(encoding="utf-8"))
        execute("Blazers up to AED 30", plan=Plan.model_validate(raw))

with st.form("search_form", clear_on_submit=True):
    question = st.text_input(
        "Ask for products or refine your previous search",
        placeholder="Find white rayon kurtas for women at most 100 AED",
        max_chars=1000,
    )
    submitted = st.form_submit_button("Search", type="primary")
if submitted:
    if question.strip():
        execute(question.strip())
    else:
        st.warning("Enter a product search or refinement.")

result = state["last_result"]
if result is None:
    st.markdown("### Your results will appear here")
    st.caption("Use an offline example or submit a live search.")
else:
    st.divider()
    st.subheader(state["last_question"])
    st.caption(f'{state["last_origin"]} · {state["last_ranking"]}')
    if result["status"] == "unsupported":
        st.warning(result["reason"])
    else:
        for group in result["results"]:
            r = group["request"]
            category = (r["category"] or "Products").title()
            st.markdown(f"### {category}")
            filters = []
            for field in ("audience", "color"):
                if r[field]:
                    filters.append(r[field].title())
            if r["min_price_aed"] is not None:
                filters.append(f'Min AED {r["min_price_aed"]}')
            if r["max_price_aed"] is not None:
                filters.append(f'Max AED {r["max_price_aed"]}')
            if r["query"]:
                filters.append(f'Query: {r["query"]}')
            st.caption(" · ".join(filters) or "No additional filters")
            st.caption(f'{group["eligible_count"]} eligible · {len(group["products"])} returned')
            if group["status"] == "no_match":
                st.info("No matching products under these constraints.")
                continue
            columns = st.columns(min(3, len(group["products"])))
            for i, product in enumerate(group["products"]):
                with columns[i % len(columns)]:
                    with st.container(border=True):
                        st.caption(f'{product["id"]} · {product["color"].title()}')
                        st.subheader(product["name"])
                        st.markdown(f'**AED {product["price_aed"]}**')
                        st.caption(f'{product["material"].title()} · {product["audience"].title()}')
                        st.write(product["description"])
                        st.caption(" · ".join(product["tags"]))
    with st.expander("Inspect executed constraints and returned records"):
        st.json(result)

with st.expander("Current conversation constraints"):
    st.json([request.model_dump() for request in engine.requests])
