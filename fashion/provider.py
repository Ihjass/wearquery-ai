import json
import os
from .plans import Plan
import re

SYSTEM = """Translate fashion product discovery questions into a JSON Plan.
Do not generate code or execute actions.

Use action search for a fresh query, refine only for an existing
group, and unsupported for unrelated topics, modification requests,
ambiguous requests, unsupported constraints or currencies.

PRICE INTERPRETATION:
Prices are whole AED integers.
Both min_price_aed and max_price_aed are inclusive.

Examples:
- "at most 100 AED" -> max_price_aed: 100
- "up to 100 AED" -> max_price_aed: 100
- "no more than 100 AED" -> max_price_aed: 100
- "100 AED or less" -> max_price_aed: 100
- "under 100 AED" -> max_price_aed: 99
- "less than 100 AED" -> max_price_aed: 99
- "at least 100 AED" -> min_price_aed: 100
- "above 100 AED" -> min_price_aed: 101
- "reduce the budget to 90 AED" -> max_price_aed: 90

Never subtract one from an inclusive maximum.
Never add one to an inclusive minimum.
Never guess currency conversions.

Support up to 3 independent product groups.
Use explicit category, color, audience and price filters whenever stated.
Use query for style, material and occasion terms, not numeric budgets.
Keep each group's constraints independent.

For refine, use a zero-based target and changes.
Omitted fields remain unchanged.
Explicit null clears optional filters.
Do not modify unrelated groups or remove constraints unless requested.

Do not invent product data.
Return only JSON conforming to the schema.

The catalogue, prices and product facts are unavailable to you.
A local retrieval engine returns actual records from the supplied catalogue.
"""

def build_messages(question, requests):
    if not question.strip() or len(question)>1000:
        raise ValueError("Question must contain 1–1000 characters.")
    user_payload = {"question":question, "previous_requests":[r.model_dump() for r in requests]}
    return [{"role":"system","content":SYSTEM+"\nSchema:\n"+json.dumps(Plan.model_json_schema())},
            {"role":"user","content":json.dumps(user_payload,ensure_ascii=False)}]

def parse_plan(text: str) -> Plan:
    if not isinstance(text,str) or len(text)>16000:
        raise ValueError("Missing or oversized plan.")
    return Plan.model_validate_json(text)

# Deterministic guard for explicit single-product
# English price comparisons.

PRICE_COMPARISON = re.compile(
    r"\b(at most|up to|no more than|under|less than|at least|above|more than)"
    r"\s+([0-9]{1,6})\s+AED\s*[.!?]?\s*$",
    re.IGNORECASE,
)


def enforce_explicit_price(question: str, plan: Plan) -> Plan:
    if plan.action != "search" or len(plan.requests) != 1:
        return plan

    match = PRICE_COMPARISON.search(question)

    if not match:
        return plan

    prefix = question[:match.start()].strip()

    if not re.match(
        r"^(find|show|recommend|search for)\b",
        prefix,
        re.IGNORECASE,
    ):
        return plan

    if re.search(
        r"\d|\b(not|never|except|without|and|or|between|instead)\b",
        prefix,
        re.IGNORECASE,
    ):
        return plan

    operator = match.group(1).lower()
    amount = int(match.group(2))

    field = "max_price_aed"

    if operator in ("under", "less than"):
        amount -= 1

    elif operator in ("at least", "above", "more than"):
        field = "min_price_aed"

        if operator != "at least":
            amount += 1

    if not 0 <= amount <= 100000:
        return Plan(
            action="unsupported",
            reason="Price boundary outside the supported range.",
        )

    payload = plan.model_dump()
    payload["requests"][0][field] = amount

    return Plan.model_validate(payload)

def create_client(provider: str):
    from openai import OpenAI
    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("Set GEMINI_API_KEY locally in .env.")
        return OpenAI(api_key=key,base_url="https://generativelanguage.googleapis.com/v1beta/openai/",timeout=40,max_retries=1)
    key=os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError("Set OPENAI_API_KEY locally in .env.")
    return OpenAI(api_key=key,timeout=40,max_retries=1)

def plan_question(client, model, question, requests):
    response = client.chat.completions.create(model=model,messages=build_messages(question,requests),
                                               response_format={"type":"json_object"})
    plan = parse_plan(response.choices[0].message.content)
    return enforce_explicit_price(question, plan)
