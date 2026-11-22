"""Offline pilot runner. Reads dialogue inputs only; never reads gold labels."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
from pathlib import Path
import sys
from time import perf_counter
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.nlp_summary.preprocessing import split_segments
from backend.nlp_summary.textrank import TextRankConfig, summarize_textrank
from backend.nlp_summary.vit5 import ViT5Config, ViT5Summarizer


def positive(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return result


def read_dialogues(file):
    rows, seen = [], set()
    for line_number, line in enumerate(file.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        sid = row.get("sample_id")
        if not isinstance(sid, str) or not sid or sid in seen:
            raise ValueError(f"line {line_number}: missing/duplicate sample_id")
        if row.get("schema_version") != "1.0" or not isinstance(row.get("input"), dict):
            raise ValueError(f"line {line_number}: expected dialogue input schema 1.0")
        if any(k in row or k in row["input"] for k in ("units", "gold_actions", "reference_summary")):
            raise ValueError("Annotations must not be passed as model input")
        seen.add(sid)
        rows.append(row)
    if not rows:
        raise ValueError("No dialogue records found")
    return rows


def package_versions():
    result = {"python":sys.version.split()[0]}
    for name in ("torch", "transformers", "sentencepiece"):
        try:
            result[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            result[name] = None
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("textrank", "vit5"), default="textrank")
    parser.add_argument("--input", type=Path, default=ROOT/"data/phase4/pilot/dialogues.jsonl")
    parser.add_argument("--output-dir", type=Path, default=ROOT/"experiments/phase4/runs")
    parser.add_argument("--sample-id")
    parser.add_argument("--limit", type=positive)
    parser.add_argument("--max-syllables", type=positive, default=180)
    parser.add_argument("--max-sentences", type=positive, default=8)
    parser.add_argument("--max-input-tokens", type=positive, default=512)
    parser.add_argument("--max-new-tokens", type=positive, default=128)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--revision", default=ViT5Config().revision)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--allow-download", action="store_true", help="Allow HF download; otherwise only cached files")
    args = parser.parse_args(argv)
    rows = read_dialogues(args.input)
    if args.sample_id:
        rows = [r for r in rows if r["sample_id"] == args.sample_id]
        if not rows:
            raise ValueError("sample-id not found")
    if args.limit:
        rows = rows[:args.limit]
    # Preflight configuration before creating output directories.
    text_config = TextRankConfig(max_syllables=args.max_syllables, max_sentences=args.max_sentences)
    text_config.validate()
    model = None
    if args.method == "vit5":
        model = ViT5Summarizer(ViT5Config(
            device=args.device, revision=args.revision,
            max_input_tokens=args.max_input_tokens, max_new_tokens=args.max_new_tokens,
            local_files_only=not args.allow_download,
            cache_dir=str(args.cache_dir) if args.cache_dir else None,
        ))
        model.load()
    now = datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    run_dir = args.output_dir/run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    results = []
    for row in rows:
        started = perf_counter()
        result = {"sample_id":row["sample_id"], "group_id":row.get("group_id"),
                  "topic":row.get("metadata", {}).get("topic"),
                  "data_review_status":row.get("metadata", {}).get("review_status", "unknown"),
                  "method":args.method}
        try:
            units = split_segments(row["input"]["segments"])
            generated = summarize_textrank(units, text_config) if model is None else model.summarize(units)
            result.update(generated)
            result["status"] = "success"
        except Exception as exc:
            result.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        result["elapsed_seconds"] = perf_counter()-started
        results.append(result)
        print(f"{row['sample_id']}: {result['status']}", flush=True)
    failures = sum(r["status"] != "success" for r in results)
    run = {"schema_version":"1.0", "run_id":run_id, "created_at_utc":now.isoformat(),
           "method":args.method, "status":"failed" if failures else "completed_smoke_run",
           "input_file":str(args.input.resolve()), "input_sha256":hashlib.sha256(args.input.read_bytes()).hexdigest(),
           "samples":len(results), "failures":failures,
           "versions":package_versions(),
           "configuration":asdict(text_config if model is None else model.config),
           "quality_evaluation_performed":False,
           "notice":"Pilot smoke outputs only. Not human-approved references, benchmark scores or evidence of model quality."}
    (run_dir/"run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir/"results.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results)+"\n", encoding="utf-8")
    report = [f"# Thử baseline {args.method}", "", "Đây là kết quả chạy thử, chưa đánh giá độ đúng. Dữ liệu pilot do AI soạn, chưa được người duyệt. Không phải kết quả test cuối.", "", f"Mẫu: {len(results)}. Lỗi: {failures}. Run: {run_id}.", ""]
    for r in results:
        report.extend([f"## {r['sample_id']}: {r.get('topic') or ''}", "", r.get("summary", r.get("error", "")), ""])
        if "selected_units" in r:
            report.extend(["Nguồn các câu trích xuất: " + ", ".join(str(u["segment_id"]) for u in r["selected_units"]), ""])
    (run_dir/"report.md").write_text("\n".join(report)+"\n", encoding="utf-8")
    print(f"Output: {run_dir}")
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
