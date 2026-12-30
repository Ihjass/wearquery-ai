import math
import re
from collections import Counter
from typing import Protocol
from .catalog import Product
from .plans import SearchRequest

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = {"a","an","the","for","me","some","please","find","show","suggest","with","and","of","in","i","want","looking"}
_ALIASES = {"kurtha":"kurta","kurtas":"kurta","shirts":"shirt","sneaker":"sneakers","shoes":"sneakers",
            "hoodies":"hoodie","blazers":"blazer","bags":"bag","dresses":"dress","pants":"trousers",
            "gray":"grey","office":"work","workwear":"work"}

def tokens(text: str) -> list[str]:
    return [_ALIASES.get(t,t) for t in _TOKEN.findall(text.casefold()) if t not in _STOP]

def eligible(product: Product, r: SearchRequest) -> bool:
    return (
        (r.category is None or product.category == r.category)
        and (r.audience is None or product.audience == r.audience or product.audience == "unisex")
        and (r.color is None or product.color == r.color)
        and (r.min_price_aed is None or product.price_aed >= r.min_price_aed)
        and (r.max_price_aed is None or product.price_aed <= r.max_price_aed)
    )

class SemanticScorer(Protocol):
    def score(self, query: str, products: list[Product]) -> list[float]: ...

class DenseScorer:
    """Lazy local embeddings; cache product vectors for this process only."""
    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model)
        self.cache = {}

    def score(self, query: str, products: list[Product]) -> list[float]:
        import numpy as np
        missing = [p for p in products if p.search_text() not in self.cache]
        if missing:
            vectors = self.model.encode([p.search_text() for p in missing], normalize_embeddings=True)
            self.cache.update(zip([p.search_text() for p in missing], vectors))
        q = self.model.encode([query], normalize_embeddings=True)[0]
        return [float(np.dot(q, self.cache[p.search_text()])) for p in products]

class CrossEncoderScorer:
    def __init__(self, model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model)

    def score(self, query: str, products: list[Product]) -> list[float]:
        return [float(s) for s in self.model.predict([(query, p.search_text()) for p in products])]

def _checked_scores(scorer, query, products):
    scores = list(scorer.score(query, products))
    if len(scores) != len(products) or not all(math.isfinite(float(s)) for s in scores):
        raise ValueError("Invalid model score vector.")
    return [float(x) for x in scores]

def _lexical(query: str, products: list[Product]) -> list[float]:
    query_terms = set(tokens(query))
    docs = [Counter(tokens(p.search_text())) for p in products]
    if not query_terms:
        return [0.0] * len(products)
    return [sum((1 + math.log((1 + len(docs))/(1 + sum(t in d for d in docs)))) *
                min(2, doc.get(t, 0)) for t in query_terms) for doc in docs]

def recommend(catalog: list[Product], r: SearchRequest, dense: SemanticScorer | None = None,
              reranker: SemanticScorer | None = None) -> dict:
    pool = [p for p in catalog if eligible(p, r)]
    if not pool:
        return {"status":"no_match","eligible_count":0,"products":[]}
    q = r.query.strip()
    if not q:
        ranked = sorted(pool, key=lambda p: (p.price_aed, p.id))
    else:
        lex_scores = _lexical(q, pool)
        lex = sorted((i for i,s in enumerate(lex_scores) if s > 0), key=lambda i:(-lex_scores[i],pool[i].id))
        if dense is None:
            ranked = [pool[i] for i in lex]
        else:
            scores = _checked_scores(dense, q, pool)
            sem = sorted(range(len(pool)), key=lambda i:(-scores[i],pool[i].id))
            # Reciprocal rank fusion: do not compare incompatible raw scores.
            fused = Counter()
            for ranking in (lex[:50], sem[:50]):
                for rank, idx in enumerate(ranking,1):
                    fused[idx] += 1/(60 + rank)
            ranked = [pool[i] for i in sorted(fused, key=lambda i:(-fused[i],pool[i].id))]
        if reranker and ranked:
            candidates = ranked[:max(20,r.limit)]
            scores = _checked_scores(reranker,q,candidates)
            ranked = [p for _,p in sorted(zip(scores,candidates), key=lambda pair:(-pair[0],pair[1].id))]
    chosen = ranked[:r.limit]
    return {"status":"ok" if chosen else "no_match", "eligible_count":len(pool),
            "products":[p.model_dump(mode="json") for p in chosen]}
