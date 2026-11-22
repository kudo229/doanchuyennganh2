"""TF-IDF cosine graph + weighted PageRank, with no external dependencies."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import math
from .preprocessing import Unit, tokens


@dataclass(frozen=True)
class TextRankConfig:
    max_syllables: int = 180
    max_sentences: int = 8
    damping: float = 0.85
    tolerance: float = 1e-8
    max_iterations: int = 200
    redundancy_threshold: float = 0.85
    max_units: int = 1500

    def validate(self):
        for name in ("max_syllables", "max_sentences", "max_iterations", "max_units"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        if not 0 < self.damping < 1 or not 0 < self.tolerance < 1:
            raise ValueError("invalid PageRank damping/tolerance")
        if not 0 <= self.redundancy_threshold <= 1:
            raise ValueError("invalid redundancy threshold")


def _vectors(documents):
    counts = [Counter(tokens(u.text)) for u in documents]
    df = Counter(word for c in counts for word in c)
    n = len(counts)
    vectors = []
    for c in counts:
        v = {w: (1 + math.log(tf)) * (math.log((1+n)/(1+df[w])) + 1) for w, tf in c.items()}
        norm = math.sqrt(sum(x*x for x in v.values()))
        vectors.append({w: x/norm for w, x in v.items()} if norm else {})
    return vectors


def _cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x*b.get(w, 0.0) for w, x in a.items())


def summarize_textrank(units: list[Unit], config: TextRankConfig | None = None) -> dict:
    config = config or TextRankConfig()
    config.validate()
    if len(units) > config.max_units:
        raise ValueError("Too many units for O(n²) TextRank; input was not truncated")
    # Duplicates carry one graph vote; keep the first source occurrence.
    unique, seen = [], set()
    for u in units:
        key = tuple(tokens(u.text))
        if key and key not in seen:
            unique.append(u)
            seen.add(key)
    n = len(unique)
    if n == 0:
        raise ValueError("No nonempty lexical units to summarize")
    vectors = _vectors(unique)
    graph = [[] for _ in range(n)]
    for i in range(n):
        for j in range(i):
            score = _cosine(vectors[i], vectors[j])
            if score > 0:
                graph[i].append((j, score))
                graph[j].append((i, score))
    totals = [sum(w for _, w in row) for row in graph]
    rank = [1/n]*n
    converged = False
    for iteration in range(1, config.max_iterations + 1):
        dangling = sum(rank[i] for i in range(n) if not totals[i]) / n
        nxt = [(1-config.damping)/n + config.damping*dangling for _ in range(n)]
        for i, edges in enumerate(graph):
            if totals[i]:
                for j, weight in edges:
                    nxt[j] += config.damping * rank[i] * weight / totals[i]
        diff = sum(abs(a-b) for a, b in zip(nxt, rank))
        rank = nxt
        if diff <= config.tolerance:
            converged = True
            break
    ranked = sorted(range(n), key=lambda i: (-rank[i], i))
    selected, used = [], 0
    for i in ranked:
        length = len(tokens(unique[i].text))
        if used + length > config.max_syllables:
            continue
        if any(_cosine(vectors[i], vectors[j]) >= config.redundancy_threshold for j in selected):
            continue
        selected.append(i)
        used += length
        if len(selected) >= config.max_sentences:
            break
    if not selected:
        raise ValueError("No complete sentence fits the output budget; increase --max-syllables")
    selected.sort()
    return {
        "method": "textrank", "summary": " ".join(unique[i].text for i in selected),
        "selected_units": [{**unique[i].to_dict(), "score": rank[i]} for i in selected],
        "syllable_count": used, "config": asdict(config),
        "diagnostics": {"input_units":len(units), "unique_units":n,
                        "iterations":iteration, "converged":converged},
        "limitations": ["Extractive baseline; does not resolve superseded decisions or deadlines.",
                        "Tokenization uses Unicode syllable/number units, not a Vietnamese word segmenter."],
    }
