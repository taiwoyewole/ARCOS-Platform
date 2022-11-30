# Architecture

## The one rule

Every module publishes to and subscribes on a single `EventBus`, and every module's
output is available to every other module **inside the same control cycle**. The loop
is synchronous on purpose. Asynchronous hand-offs between predict → act are exactly the
failure mode ARCOS exists to remove: by the time a queued alert is picked up, the
intervention window has closed.

```
                 telemetry (samples)             regions / carbon feeds
                        │                                 │
                        ▼                                 │
   ┌────────────────────────────────┐                     │
   │ 1. Predictive Failure Engine   │── risk.scored ──┐   │
   │    per-component risk ∈ [0,1]  │── risk.alert ───┼─┐ │
   └────────────────────────────────┘                 │ │ │
                                                      │ │ │
   ┌────────────────────────────────┐                 │ │ │
   │ 2. Remediation Engine          │◄── risk.alert ──┼─┘ │
   │    select → permits? → execute │── remediation.* │   │
   └──────────────┬─────────────────┘                 │   │
                  │ permits(action)?                   │   │
                  ▼                                   │   │
   ┌────────────────────────────────┐                 │   │
   │ 3. Governance Layer            │── deploy.*      │   │
   │    policy, registry, rollback  │── config.*      │   │
   └────────────────────────────────┘                 │   │
                                                      │   │
   ┌────────────────────────────────┐                 │   │
   │ 4. Traffic Optimizer           │◄── risk map ────┤   │
   │    weights, circuit breakers   │── traffic.*     │   │
   └────────────────────────────────┘                 │   │
                                                      │   │
   ┌────────────────────────────────┐                 │   │
   │ 5. Carbon Scheduler            │◄── risk_of() ───┘   │
   │    lowest-carbon, risk-gated   │◄────────────────────┘
   └────────────────────────────────┘── carbon.*
```

## One control cycle (`ControlLoop.tick`)

| Step | Module | Input | Output | Why this order |
|---|---|---|---|---|
| 1 | Predict | fresh samples | `risk.scored` per component, `risk.alert` above threshold | Everything downstream needs the freshest risk picture |
| 2 | Remediate | `risk.alert` (delivered synchronously during step 1) | `remediation.executed` / `.blocked` / `.escalated` | Act while the window is open; Governance is consulted before every action |
| 3 | Traffic | backend health + risk map | `traffic.weights`, breaker events | Routing must reflect both current health and *predicted* failure |
| 4 | Carbon | workloads + regions + `risk_of()` | `carbon.moved` | Never move a workload into a region predicted to fail; savings never override reliability |

Governance does not have a step of its own: it is invoked by the Remediation Engine
(`permits`) and by deployment pipelines (`deploy`) whenever they need a decision.

## Event contract

| Topic | Publisher | Payload | Meaning |
|---|---|---|---|
| `risk.scored` | Predict | `component, risk, driver` | Risk computed this cycle |
| `risk.alert` | Predict | `component, risk, driver` | Risk crossed the alert threshold |
| `remediation.executed` | Remediate | `component, action, success` | An action ran |
| `remediation.blocked` | Remediate | `component, action, reason` | Governance refused an action |
| `remediation.escalated` | Remediate | `component, risk` | No confident, permitted action; human needed |
| `deploy.accepted` | Govern | `component, version` | Deployment passed policy and was registered |
| `deploy.blocked` | Govern | `component, version, reasons` | Deployment failed policy |
| `config.rolled_back` | Govern | `component, version` | Registry rolled back to a previous version |
| `traffic.weights` | Traffic | `weights` | New routing weights |
| `traffic.breaker_open` / `_closed` | Traffic | `backend[, error_rate]` | Circuit breaker state change |
| `carbon.moved` | Carbon | `workload, source, target, saved_g_per_kwh, power_kw` | Workload relocated |

Payloads are plain dicts. `EventBus.history()` is the audit log; in production it is
replaced by the durable transport's log.

## Extension points

| Seam | Type | Default | Replace with |
|---|---|---|---|
| Scorer | `Callable[[deque[float]], float]` | logistic(z-score) | LSTM, Isolation Forest, any model returning [0, 1] |
| Executor | `Callable[[action, component], bool]` | no-op returning True | Kubernetes client, Argo CD API, cloud SDK |
| Guard | `permits(action, component, **ctx) -> Decision` | `GovernanceLayer` | OPA/Rego policy engine |
| Carbon feed | `CarbonScheduler.update_region(Region)` | manual | Electricity Maps, WattTime, eGRID poller |
| Bus | `publish` / `subscribe` | in-process | NATS, Kafka, Redis Streams |

## Design decisions

See `docs/adr/` for the records. The foundational one is
[ADR-0001: synchronous closed loop](adr/0001-synchronous-closed-loop.md).
