# ADR-0002: Every remediation action is checked by Governance before execution

**Status:** Accepted · **Date:** 2026-11-30

## Context

Automated remediation that is not itself constrained becomes a second source of outages:
a scale-out that exhausts quota, a rollback to a version that no longer exists, a restart
during a change freeze. This is the hard problem in incident automation.

## Decision

`RemediationEngine.select` calls `Guard.permits(action, component, **context)` for each
candidate action, in descending utility order, and executes only the first permitted one.
Refusals are published as `remediation.blocked` with the reason. If nothing is permitted
above the confidence threshold, the engine publishes `remediation.escalated` and stops.

## Consequences

- Governance policy (change freezes, replica caps, rollback history) applies uniformly to
  humans and automation.
- Every refusal is auditable.
- The Guard is an injectable protocol so a policy engine such as OPA can replace the
  built-in layer without changing the Remediation Engine.
