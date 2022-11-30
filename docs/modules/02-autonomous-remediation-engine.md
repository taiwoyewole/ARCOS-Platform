# Module 2 — Autonomous Remediation Engine

**Source:** `src/arcos/remediate.py`

## Responsibility

On `risk.alert`, choose and execute the best permitted action, or escalate to a human.
Record every outcome so future choices improve. Never act without Governance's permission.

## Selection rule

Each action has a `cost` (blast radius) and a running success rate with a Laplace prior.

```
utility(action) = success_rate(action) − cost_weight × cost(action)
```

Actions are tried in descending utility. The first one that (a) has utility at or above
`confidence_threshold` and (b) is permitted by the Guard is executed. If none qualifies,
the engine publishes `remediation.escalated`.

Default action table:

| Action | Cost |
|---|---|
| `restart_container` | 0.2 |
| `scale_out` | 0.4 |
| `reroute_traffic` | 0.5 |
| `rollback_config` | 0.7 |

## Feedback

`record_outcome(action, success)` updates the success rate. In the demo, an action that
keeps failing is quickly out-ranked by alternatives.

## Executors

The default executor is a no-op that reports success. Supply a real one:

```python
def k8s_executor(action: str, component: str) -> bool:
    if action == "restart_container":
        return rollout_restart(component)
    ...

engine = RemediationEngine(bus, guard=governance, executor=k8s_executor)
```

Executors must be idempotent and enforce least privilege (see SECURITY.md).
