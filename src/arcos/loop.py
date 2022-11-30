"""The closed loop: one control cycle across all five modules.

Order within a cycle matters and is the whole point of the architecture:

1. Predict   — score every component from fresh telemetry; raise ``risk.alert``.
2. Remediate — alerts are handled synchronously as they are published, each action
               checked against Governance before execution.
3. Traffic   — routing weights recomputed with the *new* risk scores.
4. Carbon    — workloads placed with the *new* risk scores and regions.

Nothing is queued for a later cycle. A prediction that is not acted on within the same
cycle is a prediction that was not used.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from arcos.bus import EventBus
from arcos.carbon import CarbonScheduler, Placement, Workload
from arcos.govern import DeploymentPolicy, GovernanceLayer
from arcos.predict import PredictiveFailureEngine, RiskScore
from arcos.remediate import Executor, RemediationEngine
from arcos.telemetry import Sample
from arcos.traffic import TrafficOptimizer


@dataclass
class CycleResult:
    risks: dict[str, RiskScore] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)
    placements: list[Placement] = field(default_factory=list)
    events: int = 0


class ControlLoop:
    def __init__(
        self,
        bus: EventBus | None = None,
        policy: DeploymentPolicy | None = None,
        executor: Executor | None = None,
        alert_threshold: float = 0.7,
        window: int = 60,
    ) -> None:
        self.bus = bus or EventBus()
        self.predict = PredictiveFailureEngine(
            self.bus, window=window, alert_threshold=alert_threshold
        )
        self.govern = GovernanceLayer(self.bus, policy=policy)
        self.remediate = RemediationEngine(self.bus, guard=self.govern, executor=executor)
        self.traffic = TrafficOptimizer(self.bus)
        self.carbon = CarbonScheduler(self.bus, risk_of=self.predict.risk_of)
        self.cycles = 0

    def tick(
        self, samples: Iterable[Sample], workloads: list[Workload] | None = None
    ) -> CycleResult:
        before = len(self.bus.history())
        self.predict.ingest(samples)
        risks = self.predict.cycle()  # remediation fires synchronously on alerts
        risk_map = {c: r.risk for c, r in risks.items()}
        weights = self.traffic.cycle(risk_of=risk_map) if self.traffic.backends else {}
        placements = self.carbon.cycle(workloads) if workloads else []
        self.cycles += 1
        return CycleResult(
            risks=risks,
            weights=weights,
            placements=placements,
            events=len(self.bus.history()) - before,
        )
