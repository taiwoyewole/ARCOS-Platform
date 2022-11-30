"""Telemetry ingestion: rolling windows of metric samples per component."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    """One observation of one metric on one component."""

    component: str
    metric: str
    value: float


class TelemetryWindow:
    """Fixed-length rolling window of samples keyed by ``(component, metric)``."""

    def __init__(self, size: int = 60) -> None:
        if size < 3:
            raise ValueError("window size must be at least 3")
        self.size = size
        self._series: dict[tuple[str, str], deque[float]] = defaultdict(lambda: deque(maxlen=size))

    def ingest(self, samples: Iterable[Sample]) -> None:
        for s in samples:
            self._series[(s.component, s.metric)].append(float(s.value))

    def components(self) -> set[str]:
        return {c for c, _ in self._series}

    def metrics_for(self, component: str) -> dict[str, deque[float]]:
        return {m: v for (c, m), v in self._series.items() if c == component}

    @staticmethod
    def zscore(series: deque[float]) -> float:
        """Z-score of the latest value against the *preceding* values in the window.

        Returns 0.0 when there is not enough history or the baseline has no variance.
        """
        if len(series) < 3:
            return 0.0
        *baseline, latest = series
        n = len(baseline)
        mean = sum(baseline) / n
        var = sum((x - mean) ** 2 for x in baseline) / max(n - 1, 1)
        std = math.sqrt(var)
        if std < 1e-9:
            return 0.0 if abs(latest - mean) < 1e-9 else math.copysign(6.0, latest - mean)
        return (latest - mean) / std
