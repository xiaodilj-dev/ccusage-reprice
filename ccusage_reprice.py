"""Compare flat per-million-token quotes against a local ccusage Claude daily export."""

import argparse
import json
import sys
from collections import Counter
from datetime import date
from decimal import Decimal, DecimalException


CATEGORIES = ("inputTokens", "outputTokens", "cacheReadTokens", "cacheCreationTokens")
MILLION = Decimal(1_000_000)


def token_count(row, key):
    value = row.get(key)
    if type(value) is not int or value < 0:
        raise ValueError(f"{key} must be a non-negative integer")
    return value


def summarize(report, model):
    if not isinstance(report, dict) or not isinstance(report.get("daily"), list):
        raise ValueError("Expected a report from 'ccusage claude daily --json --no-cost'.")
    dates = set()
    matched_dates = []
    selected = Counter()
    other_models = set()
    unattributed_tokens = 0
    for row in report["daily"]:
        if not isinstance(row, dict) or not isinstance(row.get("date"), str):
            raise ValueError("Use the focused Claude daily report with a date on each row.")
        day = row["date"]
        if date.fromisoformat(day).isoformat() != day or day in dates:
            raise ValueError(f"Expected a unique ISO date, got {day!r}.")
        dates.add(day)
        breakdowns = row.get("modelBreakdowns")
        if not isinstance(breakdowns, list):
            raise ValueError(f"Missing modelBreakdowns on {day}.")
        row_counts = Counter()
        models_seen = set()
        for entry in breakdowns:
            if not isinstance(entry, dict) or not isinstance(entry.get("modelName"), str):
                raise ValueError(f"Missing model name on {day}.")
            name = entry["modelName"]
            if not name.strip() or name in models_seen:
                raise ValueError(f"Empty or duplicate model name on {day}.")
            models_seen.add(name)
            counts = {key: token_count(entry, key) for key in CATEGORIES}
            row_counts.update(counts)
            known_hour = token_count(entry, "cacheCreation1hTokens") if "cacheCreation1hTokens" in entry else 0
            if known_hour > counts["cacheCreationTokens"]:
                raise ValueError(f"One-hour cache writes exceed all writes on {day}.")
            if name == model:
                selected.update(counts)
                selected["known1h"] += known_hour
                matched_dates.append(day)
            else:
                other_models.add(name)
        if any(token_count(row, key) != row_counts[key] for key in CATEGORIES):
            raise ValueError(f"Model breakdowns do not add up to daily token counts on {day}.")
        remainder = token_count(row, "totalTokens") - sum(row_counts.values())
        if remainder < 0:
            raise ValueError(f"Daily total is less than categorized tokens on {day}.")
        unattributed_tokens += remainder
    if not matched_dates:
        names = ", ".join(sorted(other_models)) or "(no models)"
        raise ValueError(f"No rows matched {model!r}. Models in this report: {names}.")
    return selected, sorted(matched_dates), sorted(other_models), unattributed_tokens


def estimate(tokens, quote):
    name, *raw = quote
    rates = [Decimal(value) for value in raw]
    if not name.strip() or any(not rate.is_finite() or rate < 0 for rate in rates):
        raise ValueError("Each quote needs a name and five finite, non-negative rates.")
    input_rate, output_rate, read_rate, short_write, long_write = rates
    fixed = (tokens["inputTokens"] * input_rate + tokens["outputTokens"] * output_rate
             + tokens["cacheReadTokens"] * read_rate + tokens["known1h"] * long_write)
    remaining = tokens["cacheCreationTokens"] - tokens["known1h"]
    return tuple((fixed + remaining * write_rate) / MILLION for write_rate in (short_write, long_write))


def usd_range(endpoints):
    low, high = sorted(endpoints)
    return f"USD {low:.6f}" if low == high else f"USD {low:.6f} to {high:.6f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", help="Focused Claude daily JSON file, or - for stdin")
    parser.add_argument("--model", required=True, help="Exact modelName in the local report")
    parser.add_argument("--quote", required=True, action="append", nargs=6,
                        metavar=("NAME", "INPUT", "OUTPUT", "READ", "WRITE_5M", "WRITE_1H"),
                        help="Flat USD prices per million tokens. Supply one or two quotes.")
    args = parser.parse_args()
    try:
        if len(args.quote) > 2 or len({q[0] for q in args.quote}) != len(args.quote):
            raise ValueError("Supply one or two distinctly named quotes.")
        if args.report == "-":
            raw = sys.stdin.buffer.read()
        else:
            with open(args.report, "rb") as source:
                raw = source.read()
        tokens, days, others, remainder = summarize(json.loads(raw), args.model)
        estimates = [estimate(tokens, quote) for quote in args.quote]
    except (ValueError, DecimalException, OSError) as error:
        parser.exit(2, f"Cannot reprice: {error}\n")

    print(f"{args.model} | {days[0]} to {days[-1]} | {len(days)} matched day(s)")
    print(f"Input {tokens['inputTokens']:,} | output {tokens['outputTokens']:,} | "
          f"cache read {tokens['cacheReadTokens']:,} | cache write {tokens['cacheCreationTokens']:,}")
    print(f"Confirmed 1h writes: {tokens['known1h']:,}. Other writes are priced at both TTL endpoints.")
    if others:
        print("Excluded models: " + ", ".join(others))
    if remainder:
        print(f"Uncategorized tokens across all models: {remainder:,} (excluded).")
    for quote, prices in zip(args.quote, estimates):
        print(f"{quote[0]}: {usd_range(prices)}")
    if len(estimates) == 2:
        difference = [b - a for a, b in zip(*estimates)]
        print(f"{args.quote[1][0]} minus {args.quote[0][0]}: {usd_range(difference)}")


if __name__ == "__main__":
    main()
