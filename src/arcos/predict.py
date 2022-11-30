"""Module 1 — Predictive Failure Engine.

Scores each component with a probability-like failure risk in ``[0, 1]`` from its
telemetry window and publishes ``risk.scored`` on every cycle and ``risk.alert`` when the
score crosses the configured threshold.

The reference implementation uses a z-score anomaly detector with a logistic squash.
It is intentionally simple so that it is auditable; the scorer is a pluggable callable so
that sequence models (LSTM, Isolation Forest) can be dropped in without touching the loop.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Callable

from arcos.bus import EventBus
from arcos.telemetry import Sample, TelemetryWindow

Scorer = Callable[[deque[float]], float]


def zscore_scorer(series: deque[float], midpoint: float = 2.5, steepness: float = 1.5) -> float:
    """Map the latest z-score to a risk in ``[0, 1]`` via a logistic curve.

    A z-score at ``midpoint`` yields 0.5 risk. Negative deviations (e.g. a sudden drop in
    throughput) are treated as equally anomalous as positive ones.
    """
    z = abs(TelemetryWindow.zscore(series))
    return 1.0 / (1.0 + math.exp(-steepness * (z - midpoint)))


@dataclass
class RiskScore:
    component: str
    risk: float
    driver: str  # the metric contributing the highest risk
    per_metric: dict[str, float] = field(default_factory=dict)


class PredictiveFailureEngine:
    def __init__(
        self,
        bus: EventBus,
        window: int = 60,
        alert_threshold: float = 0.7,
        scorer: Scorer | None = None,
    ) -> None:
        self.bus = bus
        self.window = TelemetryWindow(size=window)
        self.alert_threshold = alert_threshold
        self.scorer: Scorer = scorer or zscore_scorer
        self.latest: dict[str, RiskScore] = {}

    def ingest(self, samples: Iterable[Sample]) -> None:
        self.window.ingest(samples)

    def score_component(self, component: str) -> RiskScore:
        per_metric = {m: self.scorer(s) for m, s in self.window.metrics_for(component).items()}
        if not per_metric:
            return RiskScore(component, 0.0, "none", {})
        driver = max(per_metric, key=per_metric.__getitem__)
        return RiskScore(component, per_metric[driver], driver, per_metric)

    def risk_of(self, component: str) -> float:
        """Latest risk for a component, or 0.0 if unknown. Queried by other modules."""
        score = self.latest.get(component)
        return score.risk if score else 0.0

    def cycle(self) -> dict[str, RiskScore]:
        """Score every known component and publish results."""
        for component in sorted(self.window.components()):
            score = self.score_component(component)
            self.latest[component] = score
            self.bus.publish(
                "risk.scored", component=component, risk=score.risk, driver=score.driver
            )
            if score.risk >= self.alert_threshold:
                self.bus.publish(
                    "risk.alert", component=component, risk=score.risk, driver=score.driver
                )
        return dict(self.latest)
