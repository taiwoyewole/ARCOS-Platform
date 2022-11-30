# ADR-0001: The control loop is synchronous within a cycle

**Status:** Accepted · **Date:** 2026-11-30

## Context

Commercial observability, incident, deployment, and sustainability tools are separate
products connected (if at all) by webhooks and queues. A predicted failure becomes an
alert, the alert becomes a ticket or a page, and a human or a runbook acts minutes later.
For infrastructure failure propagation the useful intervention window is seconds.

## Decision

Within one `ControlLoop.tick`, all five modules run in a fixed order on a single
synchronous event bus. Alerts raised by the Predictive Failure Engine are handled by the
Remediation Engine *during* the predictor's publish call. Traffic and Carbon decisions in
the same tick read the risk scores just computed. No module may defer a decision to a
later cycle.

## Consequences

- A prediction is always either acted on, blocked by governance, or escalated before the
  cycle ends. There is no "alert queue".
- Modules must be fast; heavy models run out-of-band and expose a cheap `score()`.
- Production transports must preserve ordering and delivery within a cycle. This rules
  out fire-and-forget webhooks as the primary bus.
- Testing is simple: a tick is a pure function of its inputs and prior state.
