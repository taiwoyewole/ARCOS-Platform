# Roadmap

Milestones are ordered; dates are targets, not commitments.

## 0.1 — Reference architecture (done, November 2026)

- Closed-loop control cycle across all five modules with an auditable event contract.
- Simple, explainable algorithms in every module.
- Tests, typing, CI, Docker.

## 0.2 — Real telemetry in, real actions out (Q1 2027)

- Prometheus / OpenTelemetry telemetry adapter.
- Kubernetes executor: restart, scale, reroute via Service weights, rollback via Argo CD or Flux.
- Electricity Maps and WattTime carbon-intensity adapters; EPA eGRID static fallback.
- Durable bus transport (NATS JetStream first).

## 0.3 — Better predictions (Q2 2027)

- Pluggable scorer interface with LSTM and Isolation Forest implementations.
- Per-component model registry and drift detection.
- Replayable incident datasets for benchmarking scorers against the baseline.

## 0.4 — Operability (Q3 2027)

- Helm chart and Kubernetes operator.
- Grafana dashboards for risk, remediation outcomes, routing weights, and carbon saved.
- Policy-as-code for Governance (OPA/Rego) with a conformance test suite.

## 1.0 — Production (2028)

- Published performance validation: MTTD/MTTR deltas, outage cost avoided, tCO2e avoided,
  from at least two independent pilot deployments.
- Security review of the executor and governance path.
- Submission to CNCF Sandbox; stable API and documented upgrade path.

## Beyond

- Multi-cluster federation; edge/cloud carbon optimization; quantum-safe governance signing.
