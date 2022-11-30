"""Module 3 — DevOps Governance and Deployment Stability Layer.

Two responsibilities:

1. **Deployment scoring** — every proposed deployment is scored against policy
   (test coverage, security scan, change approval, rollback readiness). Failing
   deployments are blocked before they reach production.
2. **Guarding remediation** — the Remediation Engine asks this layer whether an
   action is permitted *before* executing it. That is the governance constraint that
   stops automation itself from becoming a secondary failure source.

It also keeps a version-controlled configuration registry so that rollbacks are precise.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from arcos.bus import EventBus


@dataclass
class DeploymentPolicy:
    min_test_coverage: float = 0.8
    require_security_scan: bool = True
    require_change_approval: bool = True
    require_rollback_plan: bool = True
    max_replicas: int = 50
    change_freeze: bool = False


@dataclass
class Deployment:
    component: str
    version: str
    config: dict[str, Any]
    test_coverage: float
    security_scan_passed: bool
    change_approved: bool
    rollback_plan: bool


@dataclass
class GovernanceScore:
    score: float
    passed: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class Decision:
    allowed: bool
    reason: str = ""


class GovernanceLayer:
    def __init__(self, bus: EventBus, policy: DeploymentPolicy | None = None) -> None:
        self.bus = bus
        self.policy = policy or DeploymentPolicy()
        self._registry: dict[str, list[Deployment]] = {}

    # -- deployment scoring -------------------------------------------------

    def score(self, d: Deployment) -> GovernanceScore:
        checks = [
            (d.test_coverage >= self.policy.min_test_coverage, "test coverage below policy"),
            (
                d.security_scan_passed or not self.policy.require_security_scan,
                "security scan missing or failed",
            ),
            (
                d.change_approved or not self.policy.require_change_approval,
                "change not approved",
            ),
            (d.rollback_plan or not self.policy.require_rollback_plan, "no rollback plan"),
            (not self.policy.change_freeze, "change freeze in effect"),
        ]
        reasons = [why for ok, why in checks if not ok]
        score = sum(1 for ok, _ in checks if ok) / len(checks)
        return GovernanceScore(score=score, passed=not reasons, reasons=reasons)

    def deploy(self, d: Deployment) -> GovernanceScore:
        """Score a deployment and, if it passes, record it in the registry."""
        result = self.score(d)
        if result.passed:
            self._registry.setdefault(d.component, []).append(d)
            self.bus.publish("deploy.accepted", component=d.component, version=d.version)
        else:
            self.bus.publish(
                "deploy.blocked", component=d.component, version=d.version, reasons=result.reasons
            )
        return result

    # -- configuration registry ----------------------------------------------

    def current(self, component: str) -> Deployment | None:
        versions = self._registry.get(component)
        return versions[-1] if versions else None

    def rollback(self, component: str) -> Deployment | None:
        """Discard the current version and return the previous one, if any."""
        versions = self._registry.get(component, [])
        if len(versions) < 2:
            return None
        versions.pop()
        self.bus.publish("config.rolled_back", component=component, version=versions[-1].version)
        return versions[-1]

    # -- guarding remediation -------------------------------------------------

    def permits(self, action: str, component: str, **context: Any) -> Decision:
        """Answer the Remediation Engine's question: may I do ``action`` to ``component``?"""
        if self.policy.change_freeze and action != "escalate":
            return Decision(False, "change freeze in effect")
        if action == "rollback_config" and self.current(component) is None:
            return Decision(False, "no deployment history to roll back to")
        if action == "rollback_config" and len(self._registry.get(component, [])) < 2:
            return Decision(False, "no previous version to roll back to")
        if action == "scale_out":
            replicas = int(context.get("replicas", 1))
            if replicas >= self.policy.max_replicas:
                return Decision(False, f"replica cap {self.policy.max_replicas} reached")
        return Decision(True)
