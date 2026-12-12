# Incident Clock

Measure time to acknowledgment and surface overdue open incidents by severity.

## Try it

Run inside this folder with Python 3.11 or newer. The default run uses [synthetic records](sample.csv) and a fixed cutoff of noon UTC on December 1, 2026.

```sh
python3 incident_clock.py
python3 -m unittest discover
python3 incident_clock.py sample.csv --as-of 2026-12-01T12:00:00Z
```

## Interpret the report

Use one row per incident with its first acknowledgment timestamp or the literal open. The example targets for P1, P2 and P3 are 15, 60 and 240 elapsed minutes. Prioritize pending breaches. Nearest-rank p90 excludes pending cases, which can bias the percentile downward. Review open counts alongside it. No business-hour pauses apply.

Use the exact CSV header shown below. All fields are required. Include an offset or Z on timestamps. Use a consistent snapshot at the cutoff.

```csv
incident,severity,opened,acknowledged
```

Reports go to standard output. Add `--fail-on-findings` to return exit code 1 when the queue has entries. Invalid input returns 2. Keep real exports and reports outside the repository.

## Sample result

```json
{
  "by_severity": {
    "P1": {
      "open": 1,
      "breaches": 1,
      "acknowledged": 2,
      "p90_min": 15.0
    },
    "P2": {
      "open": 1,
      "breaches": 1,
      "acknowledged": 1,
      "p90_min": 90.0
    }
  },
  "findings": [
    {
      "incident": "I2",
      "severity": "P1",
      "pending": true,
      "target_min": 15,
      "overdue_min": 45.0
    },
    {
      "incident": "I3",
      "severity": "P2",
      "pending": false,
      "target_min": 60,
      "overdue_min": 30.0
    }
  ]
}
```
