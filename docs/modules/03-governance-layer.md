# Module 3 — DevOps Governance and Deployment Stability Layer

**Source:** `src/arcos/govern.py`

## Responsibility

1. **Score deployments** against `DeploymentPolicy` (test coverage, security scan, change
   approval, rollback plan, change freeze). Passing deployments are registered; failing
   ones are blocked with reasons.
2. **Keep a versioned configuration registry** per component so rollbacks are precise.
3. **Guard remediation.** `permits(action, component, **context)` is the single choke
   point every automated action passes through (ADR-0002).

## Built-in guard rules

| Action | Refused when |
|---|---|
| any except `escalate` | `change_freeze` is set |
| `rollback_config` | fewer than two registered versions |
| `scale_out` | `replicas >= max_replicas` |

## Replacing the guard

Anything with a `permits(...) -> Decision` method satisfies the `Guard` protocol. A policy
engine such as OPA can be wrapped and injected into `RemediationEngine`.
