# Incident Clock

Measure acknowledgment delays while accounting for unresolved incidents.

![Estimated share still waiting and sensitivity across five settings](scenario.svg)

[Dashboard build and tests](https://github.com/VinayK88/Incident-Clock/actions/workflows/tests.yml) · [Analysis](studio.py) · [Scenario tests](test_studio.py) · [CSV format](sample.csv)

## Field example · Incident handoff at shift change

The closed P1 cases met their targets. Which open cases still need a responder before the next shift?

The acknowledged P1 p90 is 12 minutes, below the 15-minute target. **SOC-43** is already ten minutes overdue. SOC-44 has five minutes left and SOC-45 has twenty. These are acknowledgment deadlines only.

**Operational decision**  
The shift lead escalates SOC-43 immediately and confirms ownership of SOC-44 before 12:05 UTC. Record actual human acknowledgments and rerun with the next cutoff. Keep historical breaches in the review even after someone responds.

**Try the fictional airline case**

```sh
python3 case_study.py --html > case-report.html
```

[Input CSV](case.csv) · [Policy and cutoff](case.json) · [Expected evidence](case-result.json) · [Decision test](test_case.py)

<details>
<summary>Using an operational export</summary>

Export one row per incident from the case system. Use creation time and the first human acknowledgment. Map unresolved acknowledgments to open. Avoid substituting automatic assignment or closure time.

Match the example headers and update the policy cutoff to the export time. Keep sensitive files outside this repository. Run locally with Python 3.11 or later.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > /path/to/result.json
```

The sample snapshot is December 1, 2026 at 12:00 UTC. This is a read-only exercise with fictional records. The script does not connect to enterprise systems or apply changes.

</details>

## Response time with incomplete observations

For P1 incidents, the closed-only mean capped at 15 minutes is **7.21 minutes**. Including censored cases using restricted mean survival time gives **8.24 minutes** with a **7.52–8.97 minute** bootstrap interval.

**Synthetic benchmark** · [Methods](analysis_engine.py) · [Results](metrics.json) · [Verification](test_benchmark.py)

Integrate the Kaplan–Meier survival step function up to each severity target. Compare with the mean of completed delays capped at the same horizon. Resample incidents within severity 500 times and report percentile intervals. The output includes all three severity groups, counts of open observations and the number of supported draws.

A point estimate beyond observed follow-up is withheld when survival remains positive. Intervals are withheld if any resample lacks support. Independent censoring and independent incidents are assumptions. The interval describes the adjusted mean, not the difference.

<details>
<summary>Reproduce the comparison or test a different scenario</summary>

Run from the repository root with Python 3.11 or newer.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
python3 -m unittest discover -v
```

Edit the generated JSON to change assumptions or replace the example records. Open **evaluation.html** to filter the underlying evidence. The GitHub Actions demo archive includes both this report and the original interactive dashboard. Only synthetic inputs belong in public artifacts.

</details>

## What can the closed-ticket percentile hide?

At the original response targets, **109 of 600 incidents** are already late and **115 remain undecided**. The final breach fraction can still range from 18.2% to 37.3%. Those are outcome bounds, not confidence intervals.

These results come from a seeded synthetic dataset as of December 1, 2026 at noon UTC. The model runs locally with Python 3.11+ and the standard library.

## Explore the scenarios

```sh
git clone https://github.com/VinayK88/Incident-Clock.git
cd Incident-Clock
python3 studio.py > dashboard.html
```

Open **dashboard.html** in a browser. Select a setting under **Target multiplier**, filter the table by status, then select **Inspect** for the evidence. Export filtered JSON includes all matching pages. The chart and headline numbers always describe the full scenario.

You can also download **Incident-Clock-demo** from a successful GitHub Actions run while the artifact is available. Extract the archive before opening the dashboard.

### Method and assumptions

For each severity, estimate the probability of still waiting at time t using the Kaplan–Meier product of (1 − events / at risk). Open incidents are censored at the cutoff. At a tie, acknowledgments use the risk set before censoring. Curves stop when observations run out. Changing targets rescales time and reclassifies the same incidents. It does not accelerate response.

Curves stop at the last observed time or twice the target. Informative censoring can bias estimates. Bounds use raw outcomes.

### Reproduce or replace the dataset

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
python3 -m unittest discover -v
```

For a local export, substitute its filename and actual cutoff. The dashboard embeds evidence for all five settings, even when filters hide rows. Keep real reports private. For large inputs, start with a bounded cohort because the browser loads all scenarios into memory.

---

## Single-snapshot CLI

The smaller [sample.csv](sample.csv) below is a separate worked example for checking individual decisions by hand.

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

### Run the snapshot report

```sh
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

### Reproduce the snapshot visual

```sh
python3 -m unittest discover -v
python3 incident_clock.py --format svg > preview.svg
```

The [analysis code](incident_clock.py) computes the metrics used by the [renderer](visuals.py). The [report tests](test_reports.py) compare the checked-in chart with fresh output, check threshold behavior and verify that input labels are escaped. The chart displays up to eight groups. JSON includes the complete analysis.
