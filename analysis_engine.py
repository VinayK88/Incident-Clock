"""Restricted mean time to acknowledgment with bootstrap uncertainty."""

from collections import defaultdict
from math import ceil
from random import Random
from statistics import mean

from studio import sample, instant, survival, TARGET


def demo():
    return dict(rows=sample(), horizon_multiple=1.0, seed=57, replicates=500)


def restricted_mean(observations, horizon):
    """Integrate the survival step function without extrapolating the tail."""
    last, remaining, area = 0, 1, 0
    for time, value in survival(observations):
        area += (min(time, horizon)-last)*remaining
        if time >= horizon:
            return area
        last, remaining = time, value
    return area if remaining == 0 else None


def interval(values):
    ordered = sorted(values)
    return [round(ordered[ceil(len(values)*p)-1], 3) for p in (.025, .975)]


def evaluate(data, now):
    groups = defaultdict(list)
    for r in data["rows"]:
        pending = r["acknowledged"] == "open"
        end = now if pending else instant(r["acknowledged"])
        elapsed = (end-instant(r["opened"])).total_seconds()/60
        groups[r["severity"]].append((elapsed, pending))
    rng = Random(data["seed"])
    reps = data["replicates"]
    if not (isinstance(reps, int) and 100 <= reps <= 5000 and 0 < data["horizon_multiple"] <= 10):
        raise ValueError("invalid bootstrap parameters")
    evidence = []
    for level, obs in sorted(groups.items()):
        obs.sort()
        horizon = TARGET[level]*data["horizon_multiple"]
        resolved = [min(t, horizon) for t, pending in obs if not pending]
        complete = mean(resolved) if resolved else None
        estimate = restricted_mean(obs, horizon)
        draws = []
        if estimate is not None:
            for _ in range(reps):
                value = restricted_mean(rng.choices(obs, k=len(obs)), horizon)
                if value is not None:
                    draws.append(value)
        evidence.append(dict(severity=level, n=len(obs), horizon_min=horizon,
                             censored=sum(p for _, p in obs),
                             closed_only_min=complete, restricted_mean_min=estimate,
                             supported_resamples=len(draws),
                             ci95_min=interval(draws) if len(draws) == reps else None))
    metrics = {}
    for row in evidence:
        for key, name in [("closed_only_min", "closed"), ("restricted_mean_min", "adjusted")]:
            v = row[key]
            metrics[row["severity"]+" "+name] = round(v, 2) if v is not None else None
    return dict(metrics=metrics, evidence=evidence)
