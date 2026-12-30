"""Console prototype: offline catalog plans or live natural-language discovery."""
import argparse
import json
import os
from pathlib import Path
import sys

from fashion.catalog import load_catalog
from fashion.plans import Plan
from fashion.provider import plan_question, create_client
from fashion.retrieval import DenseScorer, CrossEncoderScorer
from fashion.session import Session

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT/"examples/synthetic_catalog.json")
    parser.add_argument("--plan", type=Path, help="Execute a local JSON plan or ordered list of plans without an API.")
    parser.add_argument("--question", help="Ask a fresh natural-language product question.")
    parser.add_argument("--provider", choices=("gemini","openai"))
    parser.add_argument("--model")
    parser.add_argument("--ranking", choices=("lexical","hybrid"), default="lexical")
    parser.add_argument("--rerank", action="store_true", help="Enable optional local cross-encoder.")
    args = parser.parse_args()
    if args.plan and args.question:
        parser.error("Choose --plan or --question, not both.")
    try:
        catalog = load_catalog(args.catalog)
        dense = DenseScorer() if args.ranking=="hybrid" else None
        reranker = CrossEncoderScorer() if args.rerank else None
        session = Session(catalog,dense,reranker)
        def show(result):
            print(json.dumps(result,ensure_ascii=False,indent=2))
        if args.plan:
            if args.plan.stat().st_size>40000: raise ValueError("Plan file too large.")
            raw=json.loads(args.plan.read_text(encoding="utf-8-sig"))
            plans=raw if isinstance(raw,list) else [raw]
            if not 1<=len(plans)<=10: raise ValueError("Supply 1–10 session plans.")
            for raw_plan in plans: show(session.run(Plan.model_validate(raw_plan)))
            return 0
        from dotenv import load_dotenv
        load_dotenv(ROOT/".env")
        provider=args.provider or os.getenv("LLM_PROVIDER","gemini")
        if provider not in ("gemini","openai"): raise ValueError("Unknown provider.")
        model=args.model or (os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite") if provider=="gemini" else os.getenv("OPENAI_MODEL","gpt-4o-mini"))
        client=create_client(provider)
        if args.question:
            show(session.run(plan_question(client,model,args.question,session.requests)))
            return 0
        print("Catalogue discovery. Type new to reset context or quit to exit.")
        while True:
            try: question=input("Search: ").strip()
            except (EOFError,KeyboardInterrupt): break
            if question.lower()=="quit": break
            if question.lower()=="new":
                session.reset()
                print("Search context reset.")
                continue
            if not question: continue
            try: show(session.run(plan_question(client,model,question,session.requests)))
            except Exception as exc: print(f"Request rejected or failed ({type(exc).__name__}). Try a supported question or check credentials/quota.",file=sys.stderr)
        return 0
    except Exception as exc:
        # Do not print provider errors, raw catalogue rows or credentials.
        print(f"Unable to complete request ({type(exc).__name__}). Check catalogue, plan, dependencies and provider settings.",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
