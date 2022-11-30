from arcos.bus import EventBus
from arcos.govern import Decision, DeploymentPolicy, GovernanceLayer
from arcos.remediate import RemediationEngine


class AllowAll:
    def permits(self, action, component, **context):
        return Decision(True)


class DenyAll:
    def permits(self, action, component, **context):
        return Decision(False, "policy")


def test_executes_cheapest_confident_action(bus: EventBus) -> None:
    done = []
    eng = RemediationEngine(
        bus, guard=AllowAll(), executor=lambda a, c: done.append((a, c)) or True
    )
    bus.publish("risk.alert", component="svc", risk=0.9)
    assert done == [("restart_container", "svc")]
    rec = eng.records[-1]
    assert rec.action == "restart_container" and rec.success is True
    assert bus.history("remediation.executed")[0].payload["success"] is True


def test_escalates_when_nothing_is_permitted(bus: EventBus) -> None:
    eng = RemediationEngine(bus, guard=DenyAll())
    bus.publish("risk.alert", component="svc", risk=0.9)
    assert eng.records[-1].action == "escalate"
    assert len(bus.history("remediation.blocked")) == len(eng.actions)
    assert bus.history("remediation.escalated")


def test_escalates_when_confidence_is_low(bus: EventBus) -> None:
    eng = RemediationEngine(bus, guard=AllowAll(), confidence_threshold=0.99)
    bus.publish("risk.alert", component="svc", risk=0.9)
    assert eng.records[-1].action == "escalate"


def test_outcomes_change_future_selection(bus: EventBus) -> None:
    eng = RemediationEngine(bus, guard=AllowAll(), executor=lambda a, c: a != "restart_container")
    for _ in range(6):
        bus.publish("risk.alert", component="svc", risk=0.9)
    assert eng.records[-1].action != "restart_container"
    assert eng.actions["restart_container"].success_rate < eng.actions["scale_out"].success_rate


def test_governance_guard_blocks_rollback_without_history(bus: EventBus) -> None:
    g = GovernanceLayer(bus, policy=DeploymentPolicy())
    eng = RemediationEngine(bus, guard=g, actions={"rollback_config": 0.1})
    bus.publish("risk.alert", component="svc", risk=0.9)
    assert eng.records[0].allowed is False
    assert eng.records[-1].action == "escalate"
