<div align="center">

# ARCOS

**Autonomous Cloud Resilience and Carbon Optimization**

*A closed-loop control platform for cloud infrastructure: predict failures, remediate under governance, keep deployments stable, route traffic intelligently, and schedule workloads where the grid is cleanest — all in the same decision cycle.*

[![CI](https://github.com/Taiwooyewole/ARCOS-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Taiwooyewole/ARCOS-Platform/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![Status: Alpha](https://img.shields.io/badge/status-alpha-orange.svg)](ROADMAP.md)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

</div>

---

## Why ARCOS exists

Cloud operations tooling is fragmented into silos that do not talk to each other inside the window that matters:

- **Monitoring** alerts after degradation has begun.
- **Incident tooling** runs runbooks with no predictive signal and no governance check.
- **Deployment governance** is disconnected from runtime health.
- **Sustainability dashboards** report carbon after it was emitted.

The intervention window before a predicted infrastructure failure propagates is measured in seconds. A system that produces a risk score and then queues an alert for a human has functionally not used the prediction.

ARCOS is built on one architectural rule: **five modules share one event bus, and each module's output constrains every other module's decision within the same control cycle.** Carbon scheduling asks the predictor before it moves a workload. Remediation asks governance before it acts. Traffic weights incorporate fresh risk scores. Nothing waits for the next cycle.

## The five modules

| # | Module | What it does | Source |
|---|---|---|---|
| 1 | **Predictive Failure Engine** | Scores every component with a failure risk in [0, 1] from rolling telemetry; raises `risk.alert` past a threshold | [`predict.py`](src/arcos/predict.py) |
| 2 | **Autonomous Remediation Engine** | Chooses the highest-utility action, asks Governance for permission, executes, and learns from the outcome; escalates to humans when confidence is low | [`remediate.py`](src/arcos/remediate.py) |
| 3 | **Governance & Deployment Stability Layer** | Scores deployments against policy, keeps a versioned config registry for precise rollback, and guards remediation so automation cannot become a secondary failure | [`govern.py`](src/arcos/govern.py) |
| 4 | **Intelligent Traffic Optimization** | Computes multi-provider routing weights from latency, error rate, cost, and predicted risk; opens circuit breakers | [`traffic.py`](src/arcos/traffic.py) |
| 5 | **Carbon-Aware Workload Scheduler** | Moves shiftable workloads to the lowest-carbon region within their latency budget, never into a region predicted to fail | [`carbon.py`](src/arcos/carbon.py) |

The [`ControlLoop`](src/arcos/loop.py) runs them in order on every tick. Read [docs/architecture.md](docs/architecture.md) for the event contract and the reasoning behind the ordering.

## Quick start

```bash
git clone https://github.com/Taiwooyewole/ARCOS-Platform.git
cd ARCOS-Platform
python -m pip install -e ".[dev]"
arcos demo --ticks 40 --fault-at 25
```

The demo simulates three cloud regions, an API gateway, two workloads (one shiftable, one latency-critical), and injects a fault at cycle 25. You will see the risk score climb, remediation fire **in the same cycle**, traffic shift away from the failing region, and the audit trail of every decision:

```
cycle  gw risk driver       weights (aws/azure/gcp)      events
   24     0.03 latency_ms   0.38/0.28/0.34               4
   25     0.98 latency_ms   0.05/0.46/0.49               9
...
Audit trail (non-routine events):
  risk.alert               {'component': 'api-gateway', 'risk': 0.98, 'driver': 'latency_ms'}
  remediation.executed     {'component': 'api-gateway', 'action': 'restart_container', 'success': True}
  carbon.moved             {'workload': 'nightly-etl', 'source': 'aws-us-east-1', 'target': 'azure-westus2', ...}
```

Or with Docker:

```bash
docker build -t arcos . && docker run --rm arcos
```

## Use it as a library

```python
from arcos import ControlLoop
from arcos.carbon import Region, Workload
from arcos.telemetry import Sample

loop = ControlLoop(window=60, alert_threshold=0.7)
loop.carbon.update_region(Region("us-east-1", "aws", carbon_intensity=420, latency_ms=40))
loop.carbon.update_region(Region("westus2", "azure", carbon_intensity=150, latency_ms=55))
etl = Workload("nightly-etl", "us-east-1", shiftable=True, latency_budget_ms=200)

result = loop.tick(
    samples=[Sample("api", "latency_ms", 41.2), Sample("api", "error_rate", 0.004)],
    workloads=[etl],
)
print(result.risks["api"].risk, etl.current_region)
for event in loop.bus.history():
    print(event.topic, event.payload)
```

Every module is independently usable and every integration point is a plain Python callable, so you can swap in a real anomaly model, a Kubernetes executor, or a live carbon-intensity feed without touching the loop. See [docs/modules/](docs/modules/) for the extension points.

## Project status

ARCOS is in **alpha**. This repository is the reference implementation of the architecture and event contract. The algorithms shipped here are deliberately simple and auditable (z-score anomaly detection, utility-based action selection, softmax routing, greedy carbon placement). Production-grade adapters are on the [roadmap](ROADMAP.md):

- [x] Event bus, telemetry windows, and the five-module closed loop
- [x] Full test suite, strict typing, CI across Python 3.9–3.12
- [ ] Kubernetes executor and Prometheus telemetry adapter
- [ ] Electricity Maps / WattTime carbon-intensity adapters
- [ ] Pluggable LSTM / Isolation Forest scorer
- [ ] Durable bus transport (NATS / Kafka)
- [ ] Helm chart and operator

## Research foundation

ARCOS synthesizes a line of peer-reviewed work by its author on AI-based incident response automation (2019), DevOps maturity and governance (2021), predictive traffic routing (2022), and carbon-efficient cloud operations (2024). The mapping from each paper to each module is in [docs/research.md](docs/research.md). If you use ARCOS in research, please cite it ([CITATION.cff](CITATION.cff)).

## Contributing

Contributions are welcome, from a typo fix to a new adapter. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the [good first issue](https://github.com/Taiwooyewole/ARCOS-Platform/labels/good%20first%20issue) label. This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).

## Security

Please report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

Apache License 2.0. See [LICENSE](LICENSE).
