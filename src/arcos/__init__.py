"""ARCOS — Autonomous Cloud Resilience and Carbon Optimization.

A closed-loop reference implementation in which five modules share one event bus
and constrain each other's decisions within the same control cycle:

* :mod:`arcos.predict`   — Predictive Failure Engine
* :mod:`arcos.remediate` — Autonomous Remediation Engine
* :mod:`arcos.govern`    — DevOps Governance and Deployment Stability Layer
* :mod:`arcos.traffic`   — Intelligent Network Traffic Optimization
* :mod:`arcos.carbon`    — Carbon-Aware Workload Scheduling Engine

:mod:`arcos.loop` wires them together.
"""

from arcos.bus import Event, EventBus
from arcos.loop import ControlLoop

__version__ = "0.1.0"
__all__ = ["Event", "EventBus", "ControlLoop", "__version__"]
