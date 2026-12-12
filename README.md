# Incident Clock

Measure time to acknowledgment and surface overdue open incidents by severity.

![Total minutes over target by severity. Synthetic data from the included CSV.](preview.svg)

**SOC performance** · Python 3.11+ · Standard library · Offline

## What the sample reveals

**I2** is still waiting, 45 minutes beyond its P1 target. **I3** was acknowledged 30 minutes late. The P1 p90 is only 15 minutes because it excludes pending cases. **I4** has 50 minutes left.

| Incident | Target | Elapsed | At the cutoff |
| --- | ---: | ---: | --- |
| I1 | 15 min | 15 min | Met |
| I2 | 15 min | 60 min | Open, 45 min late |
| I3 | 60 min | 90 min | Acknowledged 30 min late |
| I4 | 60 min | 10 min | Open, 50 min left |
| I5 | 15 min | 5 min | Met |

Treat the open queue and the historical percentile as separate measures.

## Run it locally

```sh
git clone https://github.com/VinayK88/Incident-Clock.git
cd Incident-Clock
python3 incident_clock.py --format html > report.html
```

Open `report.html` locally. Search the queue by incident, decision or evidence, expand individual findings and open **Full summary** for the underlying metrics. Filtering leaves the chart unchanged so you can compare a subset with the full snapshot.

## How to read the numbers

Sum minutes past target across completed and pending cases at the cutoff. Each bar shows a severity’s contribution to the total. The upcoming queue lists pending incidents still within target, sorted by time remaining. A case at exactly zero minutes is due now.

Use one row per incident with its first acknowledgment timestamp or the literal open. The example targets for P1, P2 and P3 are 15, 60 and 240 elapsed minutes. Prioritize pending breaches. Nearest-rank p90 excludes pending cases, which can bias the percentile downward. Review open counts alongside it. No business-hour pauses apply.

## Analyze your own export

Match the header in [sample.csv](sample.csv). Every field is required. Use timestamps with UTC offsets or Z and set the cutoff to the time of your export.

```csv
incident,severity,opened,acknowledged
```

```sh
python3 incident_clock.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

| Exit | Meaning |
| --- | --- |
| 0 | Completed successfully |
| 1 | Review items found with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

Keep real exports and reports private. HTML contains the evidence even when a row is filtered out. The tool only reads supplied records. Verify findings with the responsible team before acting.

## Reproduce the visual

```sh
python3 -m unittest discover -v
python3 incident_clock.py --format svg > preview.svg
```

The [analysis code](incident_clock.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
