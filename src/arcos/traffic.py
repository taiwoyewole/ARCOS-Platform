"""Module 4 — Intelligent Network Traffic Optimization.

Maintains routing weights across backends (which may live on different cloud providers)
from live health and cost signals, and opens a circuit breaker on backends whose error
rate stays above threshold. Weights are recomputed each cycle and published as
``traffic.weights`` so the Carbon Scheduler and Remediation Engine can act on them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from arcos.bus import EventBus


@dataclass
class BackendHealth:
    name: str
    provider: str
    latency_ms: float
    error_rate: float  # 0..1
    cost_per_hour: float
    consecutive_bad: int = 0
    breaker_open: bool = False
    history: list[float] = field(default_factory=list)


class TrafficOptimizer:
    def __init__(
        self,
        bus: EventBus,
        error_threshold: float = 0.05,
        trip_after: int = 3,
        cost_weight: float = 0.3,
        temperature: float = 0.5,
    ) -> None:
        self.bus = bus
        self.error_threshold = error_threshold
        self.trip_after = trip_after
        self.cost_weight = cost_weight
        self.temperature = temperature
        self.backends: dict[str, BackendHealth] = {}
        self.weights: dict[str, float] = {}

    def observe(
        self,
        name: str,
        provider: str,
        latency_ms: float,
        error_rate: float,
        cost_per_hour: float,
    ) -> None:
        b = self.backends.get(name) or BackendHealth(name, provider, latency_ms, error_rate, 0.0)
        b.latency_ms, b.error_rate, b.cost_per_hour = latency_ms, error_rate, cost_per_hour
        if error_rate > self.error_threshold:
            b.consecutive_bad += 1
        else:
            b.consecutive_bad = 0
            if b.breaker_open:
                b.breaker_open = False
                self.bus.publish("traffic.breaker_closed", backend=name)
        if b.consecutive_bad >= self.trip_after and not b.breaker_open:
            b.breaker_open = True
            self.bus.publish("traffic.breaker_open", backend=name, error_rate=error_rate)
        self.backends[name] = b

    def _penalty(self, b: BackendHealth, max_latency: float, max_cost: float) -> float:
        latency = b.latency_ms / max_latency if max_latency else 0.0
        cost = b.cost_per_hour / max_cost if max_cost else 0.0
        return latency + 10.0 * b.error_rate + self.cost_weight * cost

    def cycle(self, risk_of: dict[str, float] | None = None) -> dict[str, float]:
        """Recompute softmax routing weights. ``risk_of`` lets the Predictive Engine
        steer traffic away from backends predicted to fail (closed loop)."""
        live = [b for b in self.backends.values() if not b.breaker_open]
        if not live:
            self.weights = {}
            return {}
        max_latency = max(b.latency_ms for b in live)
        max_cost = max(b.cost_per_hour for b in live)
        risk_of = risk_of or {}
        scores = {
            b.name: -(self._penalty(b, max_latency, max_cost) + 2.0 * risk_of.get(b.name, 0.0))
            for b in live
        }
        peak = max(scores.values())
        exps = {n: math.exp((s - peak) / self.temperature) for n, s in scores.items()}
        total = sum(exps.values())
        self.weights = {n: e / total for n, e in exps.items()}
        for b in self.backends.values():
            if b.breaker_open:
                self.weights[b.name] = 0.0
        self.bus.publish("traffic.weights", weights=dict(self.weights))
        return dict(self.weights)
