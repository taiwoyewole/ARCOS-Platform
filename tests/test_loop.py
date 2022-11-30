from arcos.carbon import Region, Workload
from arcos.govern import Deployment
from arcos.loop import ControlLoop
from arcos.telemetry import Sample


def test_fault_triggers_remediation_in_same_cycle() -> None:
    executed = []
    loop = ControlLoop(
        window=20, alert_threshold=0.7, executor=lambda a, c: executed.append(a) or True
    )
    for i in range(19):
        loop.tick([Sample("api", "latency_ms", 40 + i % 2)])
    assert executed == []
    result = loop.tick([Sample("api", "latency_ms", 900)])
    assert result.risks["api"].risk > 0.9
    assert executed == ["restart_container"]
    topics = [e.topic for e in loop.bus.history()][-3:]
    assert topics == ["risk.scored", "risk.alert", "remediation.executed"]


def test_risk_steers_traffic_and_carbon_in_same_cycle() -> None:
    loop = ControlLoop(window=20, alert_threshold=0.7)
    loop.traffic.observe("east", "aws", 40, 0.01, 1.0)
    loop.traffic.observe("west", "aws", 40, 0.01, 1.0)
    loop.carbon.update_region(Region("east", "aws", 100, 40))
    loop.carbon.update_region(Region("west", "aws", 500, 40))
    w = Workload("batch", "west", shiftable=True, latency_budget_ms=100)
    for i in range(19):
        loop.tick([Sample("east", "cpu", 50 + i % 2)], [w])
    assert w.current_region == "east"  # moved to clean region while healthy
    w.current_region = "west"
    result = loop.tick([Sample("east", "cpu", 99)], [w])
    assert result.weights["east"] < result.weights["west"]
    assert w.current_region == "west"  # clean region now too risky to move into


def test_governance_history_enables_rollback_action() -> None:
    loop = ControlLoop(window=20, alert_threshold=0.7, executor=lambda a, c: a == "rollback_config")
    loop.remediate.actions = {
        k: v for k, v in loop.remediate.actions.items() if k == "rollback_config"
    }
    for v in ("1", "2"):
        loop.govern.deploy(Deployment("api", v, {}, 0.95, True, True, True))
    for i in range(19):
        loop.tick([Sample("api", "cpu", 50 + i % 2)])
    loop.tick([Sample("api", "cpu", 500)])
    assert loop.remediate.records[-1].action == "rollback_config"
