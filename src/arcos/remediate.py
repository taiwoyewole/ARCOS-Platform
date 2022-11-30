"""Module 2 — Autonomous Remediation Engine.

On ``risk.alert`` the engine selects an action from a priority-weighted action table,
asks the Governance Layer whether the action is permitted, executes it through a
pluggable executor, and records the outcome so that future selections improve.

The selection rule is a cost-adjusted expected-success estimate with a confidence
threshold: when no action is confidently expected to succeed, the engine escalates to
a human instead of guessing. Every action and outcome is published for audit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

from arcos.bus import Event, EventBus
from arcos.govern import Decision


class Guard(Protocol):
    def permits(self, action: str, component: str, **context: object) -> Decision: ...


Executor = Callable[[str, str], bool]  # (action, component) -> success


@dataclass
class ActionStats:
    cost: float
    successes: float = 1.0  # Laplace prior
    attempts: float = 2.0

    @property
    def success_rate(self) -> float:
        return self.successes / self.attempts


@dataclass
class RemediationRecord:
    component: str
    action: str
    allowed: bool
    success: bool | None
    reason: str = ""


DEFAULT_ACTIONS: dict[str, float] = {
    # action: relative cost / blast radius (lower is tried first on ties)
    "restart_container": 0.2,
    "scale_out": 0.4,
    "reroute_traffic": 0.5,
    "rollback_config": 0.7,
}


class RemediationEngine:
    def __init__(
        self,
        bus: EventBus,
        guard: Guard,
        executor: Executor | None = None,
        actions: dict[str, float] | None = None,
        confidence_threshold: float = 0.35,
        cost_weight: float = 0.2,
    ) -> None:
        self.bus = bus
        self.guard = guard
        self.executor: Executor = executor or (lambda action, component: True)
        self.actions: dict[str, ActionStats] = {
            name: ActionStats(cost=c) for name, c in (actions or DEFAULT_ACTIONS).items()
        }
        self.confidence_threshold = confidence_threshold
        self.cost_weight = cost_weight
        self.records: list[RemediationRecord] = []
        self._replicas: dict[str, int] = {}
        bus.subscribe("risk.alert", self.on_alert)

    # -- selection --------------------------------------------------------------

    def utility(self, name: str) -> float:
        s = self.actions[name]
        return s.success_rate - self.cost_weight * s.cost

    def select(self, component: str) -> str | None:
        """Highest-utility permitted action, or ``None`` to escalate."""
        ranked = sorted(self.actions, key=self.utility, reverse=True)
        for name in ranked:
            if self.utility(name) < self.confidence_threshold:
                break
            decision = self.guard.permits(
                name, component, replicas=self._replicas.get(component, 1)
            )
            if decision.allowed:
                return name
            self.records.append(RemediationRecord(component, name, False, None, decision.reason))
            self.bus.publish(
                "remediation.blocked", component=component, action=name, reason=decision.reason
            )
        return None

    # -- execution --------------------------------------------------------------

    def on_alert(self, event: Event) -> None:
        component = str(event.payload["component"])
        action = self.select(component)
        if action is None:
            self.records.append(RemediationRecord(component, "escalate", True, None))
            self.bus.publish(
                "remediation.escalated", component=component, risk=event.payload.get("risk")
            )
            return
        success = bool(self.executor(action, component))
        if action == "scale_out" and success:
            self._replicas[component] = self._replicas.get(component, 1) + 1
        self.record_outcome(action, success)
        self.records.append(RemediationRecord(component, action, True, success))
        self.bus.publish(
            "remediation.executed", component=component, action=action, success=success
        )

    def record_outcome(self, action: str, success: bool) -> None:
        """Feed an outcome back into the action table (continuous improvement)."""
        stats = self.actions[action]
        stats.attempts += 1
        if success:
            stats.successes += 1
