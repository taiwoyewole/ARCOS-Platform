# Contributing to ARCOS

Thank you for considering a contribution. This document covers the mechanics; the
architecture you are contributing to is described in [docs/architecture.md](docs/architecture.md).

## Development setup

```bash
git clone https://github.com/taiwoyewole/ARCOS-Platform.git
cd ARCOS-Platform
python -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev]"
pre-commit install    # optional, runs ruff on commit
make lint typecheck test
```

CI runs the same three targets on Python 3.9 through 3.13 plus a Docker build. It also runs `arcos demo --audit-log` and checks that the log parses and records a `risk.alert`. Coverage must stay at or above 90%.

When a change alters what the loop decides, run `arcos demo --audit-log audit.jsonl` before and after and compare the two files; the diff of events is the clearest description of the behaviour change for a reviewer.

## What to work on

- Issues labelled **good first issue** are scoped and self-contained.
- Issues labelled **adapter** are integrations with real systems (Kubernetes, Prometheus, Electricity Maps, NATS). These are the highest-value contributions right now.
- For anything else, open an issue first so we can agree on the interface.

## Ground rules for changes

1. **The loop stays synchronous within a cycle.** If your change queues work for a later cycle, explain why in the PR; it will usually be declined.
2. **Every action goes through Governance.** Remediation, traffic, and carbon changes that mutate infrastructure must call `GovernanceLayer.permits` (or a `Guard`) first.
3. **Every decision is an event.** New behaviour publishes to the bus with a documented topic. Add the topic to the table in `docs/architecture.md`.
4. **No hidden network calls in the core.** External feeds live in adapters with an injectable interface so the core stays testable offline.
5. **Tests are not optional.** Behavioural changes need a test; bug fixes need a regression test.

## Pull request process

1. Fork, branch from `main`, and keep the PR focused on one change.
2. Fill in the PR template, including which modules you touched.
3. Add a line under *Unreleased* in `CHANGELOG.md`.
4. A maintainer will review within a week. Squash-merge is the default.

## Commit messages

Use the imperative mood and keep the first line under 72 characters, e.g. `Add WattTime carbon-intensity adapter`. Reference issues with `Fixes #123` in the body.

## Decision records

Architecture-level choices are recorded in `docs/adr/`. If your change alters an existing decision, add a new ADR that supersedes it rather than editing the old one.
