# Incident Clock

[![Python checks](https://github.com/VinayK88/Incident-Clock/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VinayK88/Incident-Clock/actions/workflows/tests.yml) &nbsp; **Python 3.11+** · Offline CLI · Optional FastAPI service

Prioritize overdue incidents and measure response time without dropping cases that are still waiting for acknowledgment.

[Quick start](#quick-start) · [Dashboard](#interactive-dashboard) · [Benchmark](#synthetic-benchmark) · [Your data](#use-your-own-data) · [API + ML](#api-and-forecasting) · [Reference](#technical-reference)

![SOC-43 is ten minutes overdue. SOC-44 has five minutes left and SOC-45 has twenty.](case-map.svg)

**Escalate SOC-43 now.** The two acknowledged P1 cases have a 90th percentile of 12 minutes, within the 15-minute target. That statistic excludes two open P1 cases. Confirm ownership of SOC-44 before 12:05 UTC.

*Fictional airline case · December 1, 2026 at 12:00 UTC* &nbsp; [Input](case.csv) · [Policy](case.json) · [Evidence](case-result.json)

## Quick start

```sh
git clone https://github.com/VinayK88/Incident-Clock.git
cd Incident-Clock
python3 case_study.py --html > case-report.html
python3 studio.py > dashboard.html
```

Open `case-report.html` to inspect the case above or `dashboard.html` to explore a larger synthetic dataset.

**Prefer a ready-made demo?** Open a [successful workflow run](https://github.com/VinayK88/Incident-Clock/actions/workflows/tests.yml), download `Incident-Clock-demo` from **Artifacts** and unzip it. The archive also includes the benchmark report and JSON evidence.

## Interactive dashboard

At **100%** of the original targets, 109 of 600 incidents are late and 115 remain undecided. Final breaches could range from **18.2% to 37.3%**. These bounds represent possible outcomes, not a confidence interval.

[![Estimated share still waiting and sensitivity across five settings. Synthetic dashboard preview.](scenario.svg)](scenario.svg)

Choose a setting, filter the queue and select **Inspect** to see the evidence. **Export filtered JSON** includes matches from every page. The charts always show the full scenario.

<details>
<summary>How to read the chart and reproduce the dashboard</summary>

The chart estimates the share still waiting by severity. At tied times, acknowledgments are counted before censoring. Each curve stops at the last observation or twice the target. Changing the target reclassifies the same incidents without changing elapsed time.

```sh
python3 studio.py --format csv > demo.csv
python3 studio.py demo.csv --as-of 2026-12-01T12:00:00Z > replay.html
python3 studio.py --format json > scenarios.json
python3 figure.py > scenario.svg
```

[Scenario model](studio.py) · [Dashboard template](template.html) · [Visual generator](figure.py) · [Scenario tests](test_studio.py)

</details>

## Synthetic benchmark

### How much waiting time do closed cases hide?

| Severity | Time limit | Closed cases only | Censoring-adjusted mean |
| --- | ---: | ---: | ---: |
| P1 | 15 min | 7.21 min | 8.24 min |
| P2 | 60 min | 31.14 min | 36.59 min |
| P3 | 240 min | 141.73 min | 160.62 min |

Both means cap waiting time at the severity target. For P1, the **95% bootstrap interval is 7.52–8.97 minutes** for the adjusted mean. The interval does not estimate the difference between methods.

[Results](metrics.json) · [Algorithm](analysis_engine.py) · [Tests](test_benchmark.py)

<details>
<summary>Method, assumptions and reproduction steps</summary>

An open incident contributes its observed wait up to the cutoff. The engine integrates the Kaplan–Meier survival curve to the severity target to estimate restricted mean waiting time. It draws 500 bootstrap samples within each severity and reports percentile intervals.

**Limits**  
If the curve still has positive survival when observations end before the target, the estimate is withheld. Every resample must support the horizon to report an interval. Dependence among incidents or informative censoring can bias interpretation.

```sh
python3 benchmark.py --format input > experiment.json
python3 benchmark.py experiment.json > evidence.json
python3 benchmark.py experiment.json --format html > evaluation.html
```

Edit `experiment.json` to change the data or assumptions, then rerun the last two commands. Open `evaluation.html` to filter the evidence.

</details>

## API and forecasting

[![Service verification](https://github.com/VinayK88/Incident-Clock/actions/workflows/service.yml/badge.svg?branch=main)](https://github.com/VinayK88/Incident-Clock/actions/workflows/service.yml) · [Run with Docker](OPERATIONS.md) · [Example request](example.json) · [Model card](MODEL.md)

**Will an incident miss its first acknowledgment target?** The optional forecasting experiment ranks cases for review. The operational analysis still uses the explicit rules and assumptions described above.

| Synthetic time split | Result |
| --- | ---: |
| Training rows available before cutoff | 479 |
| Held-out records | 120 |
| Constant baseline Brier score | 0.2069 |
| Logistic model Brier score | 0.1289 |
| Positive outcomes among the top 24 | 19 |

Lower Brier scores indicate smaller squared probability errors. The simulation generates outcomes from the input features. These results test the evaluation pipeline and cannot establish performance on real records.

The local service accepts **ServiceNow incident export with first human acknowledgment** in a prepared JSON format. It returns the case evidence and keeps aggregate history in PostgreSQL or SQLite. It requires no access to a live vendor account.

## Use your own data

Use one row per incident. Supply the opening time and first human acknowledgment, or `open` for a pending acknowledgment. Automatic assignment and closure timestamps measure different events. The P1, P2 and P3 targets are 15, 60 and 240 elapsed minutes.

```csv
incident,severity,opened,acknowledged
```

Match [case.csv](case.csv) and adapt [case.json](case.json) to your export. Set `as_of` to the snapshot time. Include a UTC offset or `Z` on every timestamp.

```sh
python3 case_study.py --csv /path/to/export.csv --policy /path/to/policy.json > result.json
```

> [!IMPORTANT]
> Keep real exports and generated reports outside public repositories. HTML reports contain the underlying evidence even when rows are hidden. These tools work on local files and do not change live systems.

## Technical reference

<details>
<summary>Single-snapshot CLI, sample output and exit codes</summary>

The [small sample](sample.csv) is separate from the airline case and the larger dashboard.

![Snapshot report for Incident Clock](preview.svg)

**I2** is still waiting, 45 minutes beyond its P1 target. **I3** was acknowledged 30 minutes late. The P1 p90 is only 15 minutes because it excludes pending cases. **I4** has 50 minutes left.

| Incident | Target | Elapsed | At the cutoff |
| --- | ---: | ---: | --- |
| I1 | 15 min | 15 min | Met |
| I2 | 15 min | 60 min | Open, 45 min late |
| I3 | 60 min | 90 min | Acknowledged 30 min late |
| I4 | 60 min | 10 min | Open, 50 min left |
| I5 | 15 min | 5 min | Met |

Treat the open queue and the historical percentile as separate measures.

The snapshot shows total minutes beyond target and a separate list of open incidents within target. A zero margin means due now. The nearest-rank p90 excludes open cases. No business-hour pauses apply.

```sh
python3 incident_clock.py --format html > report.html
python3 incident_clock.py --format svg > preview.svg
python3 incident_clock.py /path/to/export.csv --as-of 2026-12-01T12:00:00Z --fail-on-findings > findings.json
```

Replace the example cutoff with your snapshot time. The chart shows up to eight groups. JSON includes the full analysis.

| Exit code | Meaning |
| ---: | --- |
| 0 | Completed successfully |
| 1 | Findings present with `--fail-on-findings` enabled |
| 2 | Invalid input or arguments |

[CLI source](incident_clock.py) · [Renderer](visuals.py) · [Report tests](test_reports.py)

</details>

<details>
<summary>Verify the case and run the test suite</summary>

```sh
python3 case_study.py | diff - case-result.json
python3 -m unittest discover -v
```

The [workflow](.github/workflows/tests.yml) runs unit tests on Python 3.11 and 3.13. A separate browser job uses Playwright to test the dashboard and package the demo. Playwright is only needed for browser testing.

[Case runner](case_study.py) · [Decision test](test_case.py) · [Benchmark runner](benchmark.py) · [Browser checks](browser_check.py)

</details>
