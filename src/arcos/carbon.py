"""Module 5 — Carbon-Aware Workload Scheduling Engine.

Places workloads on regions using live grid carbon intensity (gCO2eq/kWh) as a
first-class scheduling variable, subject to each workload's latency budget. Workloads
flagged as not shiftable stay where they are. Before placing a workload the scheduler
queries the Predictive Failure Engine and refuses regions whose failure risk exceeds the
configured ceiling — carbon savings never override reliability.

Carbon intensity feeds (Electricity Maps, WattTime, EPA eGRID) are plugged in through
``update_region``; the reference implementation ships without network access.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from arcos.bus import EventBus

RiskLookup = Callable[[str], float]


@dataclass
class Region:
    name: str
    provider: str
    carbon_intensity: float  # gCO2eq/kWh
    latency_ms: float  # to the workload's users


@dataclass
class Workload:
    name: str
    current_region: str
    shiftable: bool
    latency_budget_ms: float
    power_kw: float = 1.0


@dataclass
class Placement:
    workload: str
    region: str
    moved: bool
    carbon_intensity: float
    reason: str


class CarbonScheduler:
    def __init__(
        self,
        bus: EventBus,
        risk_of: RiskLookup | None = None,
        risk_ceiling: float = 0.5,
        min_improvement: float = 0.10,
    ) -> None:
        self.bus = bus
        self.risk_of: RiskLookup = risk_of or (lambda region: 0.0)
        self.risk_ceiling = risk_ceiling
        self.min_improvement = min_improvement  # fractional carbon reduction to justify a move
        self.regions: dict[str, Region] = {}

    def update_region(self, region: Region) -> None:
        self.regions[region.name] = region

    def candidates(self, w: Workload) -> list[Region]:
        return [
            r
            for r in self.regions.values()
            if r.latency_ms <= w.latency_budget_ms and self.risk_of(r.name) <= self.risk_ceiling
        ]

    def place(self, w: Workload) -> Placement:
        current = self.regions[w.current_region]
        if not w.shiftable:
            return Placement(w.name, current.name, False, current.carbon_intensity, "not shiftable")
        options = self.candidates(w)
        if not options:
            return Placement(
                w.name, current.name, False, current.carbon_intensity, "no eligible region"
            )
        best = min(options, key=lambda r: r.carbon_intensity)
        improvement = (
            (current.carbon_intensity - best.carbon_intensity) / current.carbon_intensity
            if current.carbon_intensity
            else 0.0
        )
        if best.name == current.name or improvement < self.min_improvement:
            return Placement(
                w.name, current.name, False, current.carbon_intensity, "already near optimal"
            )
        placement = Placement(
            w.name, best.name, True, best.carbon_intensity, f"{improvement:.0%} lower intensity"
        )
        self.bus.publish(
            "carbon.moved",
            workload=w.name,
            source=current.name,
            target=best.name,
            saved_g_per_kwh=current.carbon_intensity - best.carbon_intensity,
            power_kw=w.power_kw,
        )
        return placement

    def cycle(self, workloads: list[Workload]) -> list[Placement]:
        results = []
        for w in workloads:
            p = self.place(w)
            if p.moved:
                w.current_region = p.region
            results.append(p)
        return results
