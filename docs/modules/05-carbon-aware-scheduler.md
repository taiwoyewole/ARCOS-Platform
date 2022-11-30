# Module 5 — Carbon-Aware Workload Scheduler

**Source:** `src/arcos/carbon.py`

## Responsibility

Place shiftable workloads in the region with the lowest grid carbon intensity that
satisfies their latency budget, and never in a region the predictor flags as risky.

## Placement rule

For a shiftable workload:

1. Candidates = regions with `latency_ms <= latency_budget_ms` and `risk_of(region) <= risk_ceiling`.
2. Pick the lowest `carbon_intensity`.
3. Move only if the improvement is at least `min_improvement` (default 10%) to avoid churn.
4. Publish `carbon.moved` with the gCO2eq/kWh saved and the workload's power draw, so
   savings can be aggregated into tCO2e.

Non-shiftable workloads are never moved.

## Carbon-intensity feeds

`update_region(Region(...))` is the ingestion point. Planned adapters: Electricity Maps,
WattTime, and EPA eGRID as a static fallback. The core never makes network calls.

## Why reliability wins

Carbon savings are gated on `risk_of`. A clean region that is predicted to fail is not a
candidate. This is the closed-loop guarantee: optimisation never trades away resilience.
