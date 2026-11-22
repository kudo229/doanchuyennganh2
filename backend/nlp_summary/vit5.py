"""Lazy local ViT5 inference and token-budgeted hierarchical Map–Reduce."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Callable
from .preprocessing import Unit


@dataclass(frozen=True)
class ViT5Config:
    model_name: str = "VietAI/vit5-base-vietnews-summarization"
    revision: str = "a54febd011c0a39ce49ceacd9225e63ef3a73ad3"
    device: str = "cpu"
    max_input_tokens: int = 512  # Conservative explicit setting; checked against tokenizer.
    max_new_tokens: int = 128
    num_beams: int = 4
    max_reduce_rounds: int = 6
    local_files_only: bool = True
    cache_dir: str | None = None

    def validate(self):
        if self.device not in ("cpu", "cuda"):
            raise ValueError("device must be cpu or cuda")
        for name in ("max_input_tokens", "max_new_tokens", "num_beams", "max_reduce_rounds"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.max_input_tokens < 8 or self.max_new_tokens >= self.max_input_tokens:
            raise ValueError("require input budget >= 8 and output budget smaller than input budget")


def pack_chunks(texts: list[str], count_tokens: Callable[[str], int], budget: int) -> list[str]:
    """Pack on sentence boundaries, splitting oversized sentences at words.

    Never truncates tokens or drops a final chunk; every piece is recounted using
    the real tokenizer including special tokens. Refuse an unrepresentable word.
    """
    if budget < 1:
        raise ValueError("budget must be positive")
    chunks, current = [], ""
    for original in texts:
        text = " ".join(original.split())
        if not text:
            continue
        pieces = [text]
        if count_tokens(text) > budget:
            pieces, piece = [], ""
            for word in text.split():
                if count_tokens(word) > budget:
                    raise ValueError("One word exceeds tokenizer budget; refusing silent truncation")
                candidate = (piece + " " + word).strip()
                if piece and count_tokens(candidate) > budget:
                    pieces.append(piece)
                    piece = word
                else:
                    piece = candidate
            if piece:
                pieces.append(piece)
        for piece in pieces:
            candidate = current + "\n" + piece if current else piece
            if current and count_tokens(candidate) > budget:
                chunks.append(current)
                current = piece
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks


def map_reduce(texts, count_tokens, generate, budget, max_rounds):
    chunks = pack_chunks(texts, count_tokens, budget)
    if not chunks:
        raise ValueError("No text to summarize")
    trace = []
    for level in range(max_rounds + 1):
        summaries = [generate(c).strip() for c in chunks]
        if any(not s for s in summaries):
            raise RuntimeError("Model generated an empty summary")
        trace.append({"level":level, "chunks":len(chunks),
                      "input_tokens":sum(count_tokens(c) for c in chunks),
                      "output_tokens":sum(count_tokens(s) for s in summaries)})
        if len(summaries) == 1:
            return summaries[0], trace
        if level == max_rounds:
            raise RuntimeError("Map–Reduce exceeded round limit; no partial result saved as success")
        if count_tokens("\n".join(summaries)) >= count_tokens("\n".join(chunks)):
            raise RuntimeError("Map–Reduce did not compress input; refusing infinite reduction")
        chunks = pack_chunks(summaries, count_tokens, budget)
    raise AssertionError("unreachable")


class ViT5Summarizer:
    def __init__(self, config: ViT5Config | None = None):
        self.config = config or ViT5Config()
        self.config.validate()
        self.tokenizer = self.model = self.torch = None
        self.load_seconds = None

    def load(self):
        if self.model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("ViT5 dependencies missing. Install requirements-phase4.txt in an isolated environment.") from exc
        if self.config.device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but unavailable; choose --device cpu")
        started = perf_counter()
        kwargs = {"revision": self.config.revision, "local_files_only":self.config.local_files_only,
                  "cache_dir":self.config.cache_dir, "trust_remote_code":False}
        tokenizer = AutoTokenizer.from_pretrained(self.config.model_name, **kwargs)
        limit = getattr(tokenizer, "model_max_length", None)
        if isinstance(limit, int) and limit < 1_000_000 and self.config.max_input_tokens > limit:
            raise ValueError(f"Input budget exceeds tokenizer limit {limit}")
        model = AutoModelForSeq2SeqLM.from_pretrained(self.config.model_name, **kwargs)
        model.to(self.config.device)
        model.eval()
        self.torch, self.tokenizer, self.model = torch, tokenizer, model
        self.load_seconds = perf_counter() - started

    def count_tokens(self, text):
        return len(self.tokenizer.encode(text, add_special_tokens=True, truncation=False))

    def _generate(self, text):
        encoded = self.tokenizer(text, return_tensors="pt", truncation=False)
        if encoded["input_ids"].shape[-1] > self.config.max_input_tokens:
            raise ValueError("Chunk exceeded input budget")
        encoded = {k:v.to(self.config.device) for k,v in encoded.items()}
        with self.torch.inference_mode():
            result = self.model.generate(
                **encoded, max_new_tokens=self.config.max_new_tokens,
                num_beams=self.config.num_beams, do_sample=False,
                no_repeat_ngram_size=3,
            )
        return self.tokenizer.decode(result[0], skip_special_tokens=True).strip()

    def summarize(self, units: list[Unit]):
        if not units:
            raise ValueError("No text to summarize")
        self.load()
        started = perf_counter()
        summary, trace = map_reduce([f"{u.speaker}: {u.text}" for u in units], self.count_tokens,
                                   self._generate, self.config.max_input_tokens,
                                   self.config.max_reduce_rounds)
        return {"method":"vit5", "summary":summary, "config":asdict(self.config),
                "model_commit":getattr(self.model.config, "_commit_hash", None),
                "model_load_seconds":self.load_seconds,
                "generation_seconds":perf_counter()-started,
                "summary_token_count":self.count_tokens(summary),
                "input_unit_ids":[u.unit_id for u in units],
                "trace":trace,
                "limitations":["Input unit IDs indicate model input, not verified sentence-level evidence.",
                               "News-trained model; factuality and meeting-domain performance need human evaluation."]}
