from .catalog import Product
from .plans import Plan, SearchRequest
from .retrieval import recommend

class Session:
    """Explicit state: accepted search constraints, not accumulated model responses."""
    def __init__(self, catalog: list[Product], dense=None, reranker=None):
        self.catalog = catalog
        self.dense = dense
        self.reranker = reranker
        self.requests: list[SearchRequest] = []

    def reset(self):
        self.requests = []

    def run(self, plan: Plan) -> dict:
        if plan.action == "unsupported":
            return {"status": "unsupported", "reason": plan.reason, "results": []}
        if plan.action == "search":
            proposed = list(plan.requests)
        else:
            if plan.target is None or plan.target >= len(self.requests) or plan.changes is None:
                raise ValueError("Choose an existing search group before refining.")
            proposed = list(self.requests)
            fields = proposed[plan.target].model_dump()
            fields.update(plan.changes.model_dump(exclude_unset=True))
            proposed[plan.target] = SearchRequest.model_validate(fields)
        # Commit only after all validation and retrieval succeed.
        results = [{"request": r.model_dump(), **recommend(self.catalog, r, self.dense, self.reranker)}
                   for r in proposed]
        self.requests = proposed
        return {"status":"ok" if any(x["status"] == "ok" for x in results) else "no_match", "results":results}
