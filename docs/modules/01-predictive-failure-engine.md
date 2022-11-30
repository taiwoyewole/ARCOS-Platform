# Module 1 — Predictive Failure Engine

**Source:** `src/arcos/predict.py`

## Responsibility

Turn raw telemetry into a per-component failure risk in `[0, 1]` every cycle, and raise
`risk.alert` when the risk crosses the configured threshold. The score is consumed in the
same cycle by Remediation (alerts), Traffic (risk map), and Carbon (`risk_of`).

## How the reference scorer works

1. `TelemetryWindow` keeps a rolling window per `(component, metric)`.
2. For each metric, the latest value's z-score is computed against the preceding values.
3. `|z|` is squashed through a logistic curve centred at `midpoint=2.5`. A drop is as
   anomalous as a spike (a collapse in throughput is a failure signal).
4. Component risk is the maximum over its metrics; the metric responsible is the `driver`.

## Tuning

| Parameter | Default | Effect |
|---|---|---|
| `window` | 60 | Samples of history per metric. Larger = steadier baseline, slower adaptation |
| `alert_threshold` | 0.7 | Risk at which `risk.alert` fires |
| `midpoint`, `steepness` (in `zscore_scorer`) | 2.5, 1.5 | Where risk = 0.5 and how sharply it rises |

## Replacing the scorer

```python
from arcos.predict import PredictiveFailureEngine

def my_scorer(series) -> float:
    ...  # return a risk in [0, 1]

engine = PredictiveFailureEngine(bus, scorer=my_scorer)
```

Any callable from a `deque[float]` to a float works. Heavy models should precompute
out-of-band and return cached scores so the cycle stays fast (see ADR-0001).
