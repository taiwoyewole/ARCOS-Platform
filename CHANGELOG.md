# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `arcos demo --audit-log PATH` writes every bus event to a JSON Lines file for offline review.
- `py.typed` marker, so type checkers in downstream projects use the package's annotations.

### Fixed
- Predictive Failure Engine no longer scores components until ten baseline samples exist, removing spurious alerts during warm-up.

## [0.1.0] - 2026-11-30

### Added
- Synchronous `EventBus` with topic subscriptions, wildcard subscribers, and audit history.
- `TelemetryWindow` rolling metric windows with baseline z-scores.
- Module 1 `PredictiveFailureEngine` with pluggable scorer and `risk.alert` publishing.
- Module 2 `RemediationEngine` with utility-based action selection, governance guard,
  outcome feedback, and human escalation.
- Module 3 `GovernanceLayer` with deployment policy scoring, versioned config registry,
  rollback, change freeze, and remediation permission checks.
- Module 4 `TrafficOptimizer` with risk-aware softmax routing and circuit breakers.
- Module 5 `CarbonScheduler` with latency-bounded, risk-gated lowest-carbon placement.
- `ControlLoop` tying all five modules into one synchronous cycle.
- `arcos demo` CLI with fault injection and audit trail.
- Test suite (30 tests), strict mypy, ruff, CI matrix for Python 3.9–3.13, Dockerfile.

[Unreleased]: https://github.com/taiwoyewole/ARCOS-Platform/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/taiwoyewole/ARCOS-Platform/releases/tag/v0.1.0
