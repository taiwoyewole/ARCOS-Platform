from arcos.bus import EventBus
from arcos.traffic import TrafficOptimizer


def make(bus: EventBus) -> TrafficOptimizer:
    t = TrafficOptimizer(bus)
    t.observe("a", "aws", 40, 0.01, 1.0)
    t.observe("b", "azure", 40, 0.01, 1.0)
    return t


def test_equal_backends_share_traffic(bus: EventBus) -> None:
    w = make(bus).cycle()
    assert abs(w["a"] - w["b"]) < 1e-9


def test_unhealthy_backend_loses_weight(bus: EventBus) -> None:
    t = make(bus)
    t.observe("a", "aws", 400, 0.04, 1.0)
    w = t.cycle()
    assert w["a"] < w["b"]


def test_predicted_risk_shifts_traffic(bus: EventBus) -> None:
    w = make(bus).cycle(risk_of={"a": 0.9})
    assert w["a"] < w["b"]


def test_breaker_opens_after_consecutive_errors(bus: EventBus) -> None:
    t = make(bus)
    for _ in range(3):
        t.observe("a", "aws", 40, 0.5, 1.0)
    w = t.cycle()
    assert t.backends["a"].breaker_open
    assert w["a"] == 0.0 and abs(w["b"] - 1.0) < 1e-9
    assert bus.history("traffic.breaker_open")
    t.observe("a", "aws", 40, 0.0, 1.0)
    assert not t.backends["a"].breaker_open
    assert bus.history("traffic.breaker_closed")
