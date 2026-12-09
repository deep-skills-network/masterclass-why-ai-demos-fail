"""A small TF-IDF retriever in pure Python.

Why not a vector database? For a live demo we want retrieval that is instant, deterministic
and needs no model download. The lesson (filter inside retrieval, measure retrieval
separately) is the same for pgvector, OpenSearch or any vector store: they all accept a
metadata filter alongside the query.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .corpus import Chunk

STOPWORDS = set("""
a an the and or of to in on for with is are was were be been by at as it its this that these
those from into than then there their our your you we i me my do does did how what which who
whom when where why can could should would will shall may might must not no yes if about up
per all any each every get gets got have has had please tell give summarise summarize
""".split())


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if w in STOPWORDS or len(w) < 2:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]  # crude plural folding: "bands" -> "band"
        out.append(w)
    return out


class TfidfRetriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        n = len(chunks)
        df = Counter()
        tokenised = []
        for c in chunks:
            toks = tokenize(f"{c.title} {c.section} {c.text}")
            tokenised.append(toks)
            df.update(set(toks))
        self.idf = {t: math.log((1 + n) / (1 + d)) + 1.0 for t, d in df.items()}
        self.vectors = [self._vec(toks) for toks in tokenised]

    def _vec(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        v = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def search(self, query: str, k: int = 4, allowed=None) -> list[tuple[Chunk, float]]:
        """Top-k chunks by cosine similarity.

        `allowed` is an optional predicate Chunk -> bool applied BEFORE ranking (pre-filter).
        Filtering after top-k would leave fewer than k results, or none.
        """
        q = self._vec(tokenize(query))
        scored = []
        for chunk, vec in zip(self.chunks, self.vectors):
            if allowed is not None and not allowed(chunk):
                continue
            score = sum(w * vec.get(t, 0.0) for t, w in q.items())
            scored.append((chunk, score))
        scored.sort(key=lambda cs: (-cs[1], cs[0].id))
        return scored[:k]
