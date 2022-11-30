from arcos.bus import EventBus
from arcos.govern import Deployment, DeploymentPolicy, GovernanceLayer


def dep(version: str, **overrides) -> Deployment:
    base = dict(
        component="api",
        version=version,
        config={},
        test_coverage=0.9,
        security_scan_passed=True,
        change_approved=True,
        rollback_plan=True,
    )
    base.update(overrides)
    return Deployment(**base)


def test_passing_deployment_is_recorded(bus: EventBus) -> None:
    g = GovernanceLayer(bus)
    result = g.deploy(dep("1.0"))
    assert result.passed and result.score == 1.0
    assert g.current("api").version == "1.0"
    assert bus.history("deploy.accepted")


def test_failing_deployment_is_blocked_with_reasons(bus: EventBus) -> None:
    g = GovernanceLayer(bus)
    result = g.deploy(dep("1.0", test_coverage=0.5, security_scan_passed=False))
    assert not result.passed
    assert "test coverage below policy" in result.reasons
    assert "security scan missing or failed" in result.reasons
    assert g.current("api") is None
    assert bus.history("deploy.blocked")[0].payload["reasons"] == result.reasons


def test_rollback_returns_previous_version(bus: EventBus) -> None:
    g = GovernanceLayer(bus)
    g.deploy(dep("1.0"))
    g.deploy(dep("1.1"))
    assert g.rollback("api").version == "1.0"
    assert g.current("api").version == "1.0"
    assert g.rollback("api") is None


def test_permits_rollback_only_with_history(bus: EventBus) -> None:
    g = GovernanceLayer(bus)
    assert not g.permits("rollback_config", "api").allowed
    g.deploy(dep("1.0"))
    assert not g.permits("rollback_config", "api").allowed
    g.deploy(dep("1.1"))
    assert g.permits("rollback_config", "api").allowed


def test_change_freeze_blocks_everything_but_escalation(bus: EventBus) -> None:
    g = GovernanceLayer(bus, policy=DeploymentPolicy(change_freeze=True))
    assert not g.permits("restart_container", "api").allowed
    assert g.permits("escalate", "api").allowed
    assert not g.deploy(dep("2.0")).passed


def test_replica_cap(bus: EventBus) -> None:
    g = GovernanceLayer(bus, policy=DeploymentPolicy(max_replicas=3))
    assert g.permits("scale_out", "api", replicas=2).allowed
    assert not g.permits("scale_out", "api", replicas=3).allowed
