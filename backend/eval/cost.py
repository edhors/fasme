"""Monthly cost of API, local and hybrid answering.

Usage (from backend/): .venv/bin/python eval/cost.py ../.resources/eval ../.resources/cost
Token counts are measured (the evaluation run's usage_metadata); prices and hardware are inputs.
"""
import csv
import sys
from pathlib import Path

# USD per 1M tokens (input, output), standard tier, read 2026-12-05 from
# https://developers.openai.com/api/docs/pricing
PRICES = {"gpt-4o-mini": (0.15, 0.60), "gpt-6-luna": (0.10, 0.50)}

# Local server: ASSUMED values, replace with real quotes.
HARDWARE_USD, LIFETIME_MONTHS = 800, 36
AVERAGE_WATTS, USD_PER_KWH = 65, 0.12

QUESTIONS_PER_USER_PER_DAY, WORKING_DAYS = 20, 22  # assumed usage
USERS = [10, 25, 50]
LARGE_INPUT_TOKENS = 2000  # sensitivity: real documents give longer context


def api_cost(model, tokens_in, tokens_out):
    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000


def main(eval_dir, out):
    with open(Path(eval_dir) / "results-openai.csv") as f:
        rows = list(csv.DictReader(f))
    tokens_in = sum(int(r["input_tokens"]) for r in rows) / len(rows)
    tokens_out = sum(int(r["output_tokens"]) for r in rows) / len(rows)
    local = HARDWARE_USD / LIFETIME_MONTHS + AVERAGE_WATTS * 24 * 30 / 1000 * USD_PER_KWH

    lines = [
        "# Cost analysis", "",
        f"Measured over {len(rows)} questions: {tokens_in:.0f} input and {tokens_out:.0f} output tokens per question.",
        "Token counts are from `gpt-4o-mini`; other models are assumed to use the same.", "",
        "| Model | Price per 1M in / out | Per question | Per 1,000 questions | Per 1,000 with long context |",
        "|---|---|---|---|---|",
    ]
    for model, (pin, pout) in PRICES.items():
        one = api_cost(model, tokens_in, tokens_out)
        large = api_cost(model, LARGE_INPUT_TOKENS, tokens_out)
        lines.append(f"| {model} | ${pin} / ${pout} | ${one:.6f} | ${1000 * one:.3f} | ${1000 * large:.3f} |")

    lines += ["", f"Monthly cost at {QUESTIONS_PER_USER_PER_DAY} questions per user per day, "
              f"{WORKING_DAYS} days (long-context figure in brackets):", "",
              "| Users | Questions | " + " | ".join(f"API {m}" for m in PRICES)
              + " | Local only | Hybrid (gpt-4o-mini + standby) |",
              "|---" * (len(PRICES) + 4) + "|"]
    for users in USERS:
        n = users * QUESTIONS_PER_USER_PER_DAY * WORKING_DAYS
        api = [f"${n * api_cost(m, tokens_in, tokens_out):.2f} (${n * api_cost(m, LARGE_INPUT_TOKENS, tokens_out):.2f})"
               for m in PRICES]
        hybrid = n * api_cost("gpt-4o-mini", tokens_in, tokens_out) + local
        lines.append(f"| {users} | {n:,} | " + " | ".join(api) + f" | ${local:.2f} | ${hybrid:.2f} |")

    lines += ["", "## Assumptions and exclusions",
              f"- Local server (assumed): ${HARDWARE_USD} hardware over {LIFETIME_MONTHS} months, "
              f"{AVERAGE_WATTS} W average, ${USD_PER_KWH} per kWh.",
              "- Excluded: staff time, hosting of the API, Chroma and SpiceDB, taxes, backups.",
              "- Embeddings run locally, so they add no API cost.",
              "- Local-only cost does not buy the same quality or speed: see the evaluation and load results."]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "cost.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
