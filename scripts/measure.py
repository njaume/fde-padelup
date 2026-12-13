"""Runs the 5 queries of data/test_queries.json against the real model and measures
tokens, cost and latency. Usage:  python -m scripts.measure
"""

import json
import logging
import sys
from pathlib import Path

from src.config import ConfigError, load_config
from src.motor import build_controller_from_config

ROOT = Path(__file__).resolve().parents[1]
TECHNICAL_KPI_TARGET = 98.0  # % of registrations with the category well resolved (PE1)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        cfg = load_config()
    except ConfigError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1

    controller = build_controller_from_config(cfg)
    queries = json.loads((ROOT / "data" / "test_queries.json").read_text(encoding="utf-8"))

    print(f"Model: {cfg.model} | prices USD/MTok: "
          f"{cfg.pricing.input_usd_per_mtok} input, {cfg.pricing.output_usd_per_mtok} output\n")

    rows = []
    for q in queries:
        print(f"=== Query {q['n']} ({q['kind']}) ===")
        print(f"Message: {q['input']['message']}")
        res = controller.handle(q["input"])
        print(json.dumps(res, ensure_ascii=False, indent=2))
        print()
        status = res["output"]["status"] if res["ok"] else None
        rows.append({
            "n": q["n"], "kind": q["kind"], "expected": q["expected"],
            "got": status, "valid": res["ok"], "correct": status == q["expected"],
            **res["metering"], "attempts": res.get("attempts", 1),
        })

    print("| # | Query | Valid? | Expected | Got | Tokens (in / out) | Cost USD | Latency ms |")
    print("|---|-------|--------|----------|-----|-------------------|----------|------------|")
    for r in rows:
        print(f"| {r['n']} | {r['kind']} | {'yes' if r['valid'] else 'no'} | {r['expected']} | "
              f"{r['got']} | {r['input_tokens']} / {r['output_tokens']} | "
              f"{r['cost_usd']:.6f} | {r['latency_ms']:.0f} |")

    n = len(rows)
    avg = lambda k: sum(r[k] for r in rows) / n  # noqa: E731
    valid_pct = 100 * sum(r["valid"] for r in rows) / n
    correct_pct = 100 * sum(r["correct"] for r in rows) / n
    print(f"\nAverages: {avg('input_tokens'):.0f} input tokens, "
          f"{avg('output_tokens'):.0f} output tokens, USD {avg('cost_usd'):.6f} per query, "
          f"{avg('latency_ms'):.0f} ms")
    print(f"Outputs that met the contract: {valid_pct:.0f}% ({sum(r['valid'] for r in rows)}/{n})")
    print(f"Correct status vs expected: {correct_pct:.0f}% ({sum(r['correct'] for r in rows)}/{n}) "
          f"| PE1 technical KPI target: {TECHNICAL_KPI_TARGET:.0f}% (with only {n} queries it is indicative)")

    (ROOT / "results" / "measurement.json").write_text(
        json.dumps({"model": cfg.model, "rows": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
