"""Build a self-contained scenario explorer from a validated snapshot."""

from collections import defaultdict
from incident_clock import TARGET
import argparse
import csv
import io
import json
from datetime import timedelta
from html import escape
from pathlib import Path
from random import Random

from incident_clock import FIELDS, analyze, instant, load

ROOT = Path(__file__).resolve().parent
NOW = instant("2026-12-01T12:00Z")
COLOR = "#494bc2"
LIGHT = "#b3c0ff"
RED = "#df605f"
GOLD = "#e69a39"
GRID = "#e5ebf3"


def label(x, y, text, anchor="start"):
    value = "".join(c for c in str(text) if c.isprintable())
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(value)}</text>'


def rect(x, y, w, h, color, title=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}">'
            f'<title>{escape(str(title))}</title></rect>')


def finish(setting, score, metrics, rows, chart):
    rows.sort(key=lambda r: (r[0], r[1][0]))
    svg = ('<svg viewBox="0 0 720 224" role="img" aria-label="' +
           META["chartTitle"] + '">' + "".join(chart) + '</svg>')
    return dict(label=setting, score=score, metrics=metrics, rows=rows, svg=svg)


def build(rows, now, demo=False):
    analyze(rows, now)  # Enforce the same input contract as the CLI.
    runs = scenarios(rows, now)
    source = "Synthetic" if demo else "Local CSV"
    return dict(**META, color=COLOR, light=LIGHT, runs=runs,
                origin=f"{source}   /   {now:%d %b %Y · %H:%M UTC}")


def render(model):
    payload = json.dumps(model, separators=(",", ":")).replace("<", "\\u003c")
    return (ROOT / "template.html").read_text(encoding="utf-8").replace("__MODEL__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--as-of", type=instant)
    parser.add_argument("--format", choices=("html", "json", "csv"), default="html")
    args = parser.parse_args()
    if bool(args.csv) != bool(args.as_of):
        parser.error("supply a CSV and --as-of together or omit both")
    if args.csv and args.format == "csv":
        parser.error("CSV generation is for the demo only")
    try:
        rows = load(args.csv) if args.csv else sample()
        if args.format == "csv":
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            print(buf.getvalue(), end="")
            return
        model = build(rows, args.as_of or NOW, not args.csv)
        if args.format == "json":
            print(json.dumps({**model, "runs": [
                {k: v for k, v in r.items() if k != "svg"} for r in model["runs"]
            ]}, indent=2))
        else:
            print(render(model))
    except (OSError, ValueError, OverflowError, csv.Error) as exc:
        parser.error(str(exc))


META = {
    "title": "Response reliability",
    "subtitle": "Measure acknowledgment delays while accounting for unresolved incidents.",
    "chartTitle": "Estimated share still waiting",
    "caption": "Kaplan–Meier · red P1 · violet P2 · green P3 · time as a multiple of target",
    "control": "Target multiplier",
    "explain": "Scale the 15, 60 and 240 minute deadlines together. Pending cases are right-censored at the snapshot.",
    "comparison": "Compared with the original targets. The vertical line marks each adjusted deadline.",
    "unit": "breaches",
    "notes": "Curves stop at the last observed time or twice the target. Informative censoring can bias estimates. Bounds use raw outcomes.",
    "base": 2,
    "headers": [
        "Incident",
        "Severity",
        "Elapsed min",
        "Target min",
        "Response"
    ],
    "states": [
        "Breach",
        "Pending",
        "Met"
    ],
    "brand": "Incident Clock"
}


def sample():
    rng = Random(93)
    data = []
    for i in range(600):
        sev = rng.choice(["P1", "P2", "P2", "P3"])
        target = TARGET[sev]
        elapsed = rng.randint(1, target*3)
        start = NOW-timedelta(minutes=elapsed)
        delay = max(1, int(rng.lognormvariate(-.55, .85)*target))
        end = start+timedelta(minutes=delay)
        data.append(dict(incident=f"IR-{2000+i}", severity=sev,
                         opened=start.isoformat(),
                         acknowledged=end.isoformat() if end <= NOW else "open"))
    return data


def survival(observations):
    """Kaplan-Meier with acknowledgments before censoring at tied times."""
    groups = defaultdict(lambda: [0,0])
    for elapsed, pending in observations:
        groups[elapsed][int(pending)] += 1
    risk, remaining = len(observations), 1.0
    curve = [(0, 1.0)]
    for time, (events, censored) in sorted(groups.items()):
        remaining *= (risk-events)/risk
        curve.append((time, remaining))
        risk -= events+censored
    return curve


def scenarios(rows, now):
    groups = defaultdict(list)
    for r in rows:
        pending = r["acknowledged"] == "open"
        end = now if pending else instant(r["acknowledged"])
        elapsed = (end-instant(r["opened"])).total_seconds()/60
        groups[r["severity"]].append((elapsed, pending))
    runs = []
    for pct in (50,75,100,125,150):
        records, chart = [], []
        for j in range(5):
            chart.extend([rect(50, 10+44*j, 640, 1, GRID),
                          label(45, 15+44*j, f"{100-j*25}%", "end"),
                          label(50+160*j, 208, f"{j*.5:g}×", "middle")])
        chart.append(rect(369, 10, 2, 176, "#8795ae"))
        for level,color in zip(TARGET,[RED, COLOR, "#199881"]):
            if level not in groups:
                continue
            target = TARGET[level]*pct/100
            path = "M50 10"
            for elapsed,remaining in survival(groups[level]):
                if elapsed > 2*target:
                    path += " H690"
                    break
                path += f" H{50+320*elapsed/target:.2f} V{186-176*remaining:.2f}"
            chart.append(f'<path d="{path}" stroke="{color}" stroke-width="2.6" fill="none"/>')
        for r in rows:
            pending = r["acknowledged"] == "open"
            end = now if pending else instant(r["acknowledged"])
            elapsed = (end-instant(r["opened"])).total_seconds()/60
            target = TARGET[r["severity"]]*pct/100
            rank = 0 if elapsed>target else 1 if pending else 2
            records.append((rank, [r["incident"], r["severity"], round(elapsed,2), target,
                                   "Pending" if pending else "Acknowledged"],
                            dict(opened=r["opened"], acknowledged=r["acknowledged"],
                                 margin_minutes=round(target-elapsed,3))))
        n = sum(r[0]==0 for r in records)
        undecided = sum(r[0]==1 for r in records)
        runs.append(finish(f"{pct}%", n, [
            ("Incidents", len(rows), "All severity levels"),
            ("Known breaches", n, "Includes overdue open cases"),
            ("Undecided", undecided, "Pending within target"),
            ("Breach bounds", f"{100*n/len(rows):.1f}–{100*(n+undecided)/len(rows):.1f}%",
             "Best to worst final outcome")], records, chart))
    return runs


if __name__ == "__main__":
    main()
