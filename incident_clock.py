"""Measure time to acknowledgment and surface overdue open incidents by severity."""

import argparse
import visuals
import csv
import json
from datetime import datetime, timezone
from math import ceil
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("include a UTC offset on every timestamp")
    return dt.astimezone(timezone.utc)


def choice(value, *allowed):
    if value not in allowed:
        raise ValueError(f"expected one of {allowed}")
    return value


def unique(rows, *fields):
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in fields)
        if key in seen:
            raise ValueError(f"duplicate key {key}")
        seen.add(key)


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"expected columns {FIELDS}")
        rows = []
        for row in reader:
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"incomplete or extra fields near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError("empty export")
        return rows


FIELDS = "incident,severity,opened,acknowledged".split(",")


TARGET = {"P1": 15, "P2": 60, "P3": 240}


def analyze(rows, now):
    unique(rows, "incident")
    findings = []
    groups = {}
    for r in rows:
        level = choice(r["severity"], *TARGET)
        start = instant(r["opened"])
        pending = r["acknowledged"] == "open"
        end = now if pending else instant(r["acknowledged"])
        if not start <= end <= now:
            raise ValueError("invalid incident chronology")
        minutes = (end - start).total_seconds() / 60
        group = groups.setdefault(level, dict(open=0, completed=[], breaches=0))
        if pending:
            group["open"] += 1
        else:
            group["completed"].append(minutes)
        if minutes > TARGET[level]:
            group["breaches"] += 1
            findings.append(dict(incident=r["incident"], severity=level,
                                 pending=pending, target_min=TARGET[level],
                                 overdue_min=round(minutes - TARGET[level], 2)))
    for group in groups.values():
        values = sorted(group.pop("completed"))
        group["acknowledged"] = len(values)
        group["p90_min"] = values[ceil(.9 * len(values))-1] if values else None
    findings.sort(key=lambda x: (not x["pending"], x["severity"], -x["overdue_min"]))
    return dict(by_severity=groups, findings=findings)


def enrich(rows, now, result):
    """Attach triage evidence and return metrics, bar values and chart scale."""
    findings = result["findings"]
    debt = {level: 0.0 for level in TARGET}
    pending = []
    for r in rows:
        level = r["severity"]
        start = instant(r["opened"])
        open_case = r["acknowledged"] == "open"
        end = now if open_case else instant(r["acknowledged"])
        left = TARGET[level] - (end - start).total_seconds() / 60
        debt[level] += max(0, -left)
        if open_case and left >= 0:
            pending.append(dict(incident=r["incident"], severity=level,
                                minutes_left=round(left, 3)))
    for item in findings:
        item["decision"] = "Page responder" if item["pending"] else "Review delay"
    result["upcoming"] = sorted(pending, key=lambda x: x["minutes_left"])
    result["overrun_minutes"] = {k: round(v, 3) for k, v in debt.items()}
    return ([("Incidents", len(rows)), ("Breaches", len(findings)),
             ("Open breaches", sum(x["pending"] for x in findings))],
            list(result["overrun_minutes"].items()), sum(debt.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?")
    parser.add_argument("--as-of", type=instant, help="ISO 8601 timestamp with offset")
    parser.add_argument("--fail-on-findings", action="store_true")
    parser.add_argument("--format", choices=["json", "svg", "html"], default="json")
    args = parser.parse_args()
    if args.csv and not args.as_of:
        parser.error("specify --as-of for your own export")
    try:
        rows = load(args.csv or Path(__file__).with_name("sample.csv"))
        cutoff = args.as_of or instant("2026-12-01T12:00:00Z")
        result = analyze(rows, cutoff)
        result["as_of"] = cutoff.isoformat()
        view = enrich(rows, cutoff, result)
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        graphic = visuals.svg(view, cutoff, not args.csv)
        print(graphic if args.format == "svg" else visuals.html(result, graphic))
    return int(args.fail_on_findings and bool(result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
