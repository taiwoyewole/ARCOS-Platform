from arcos.bus import EventBus
from arcos.predict import PredictiveFailureEngine
from arcos.telemetry import Sample


def feed(engine: PredictiveFailureEngine, values: list) -> None:
    for v in values:
        engine.ingest([Sample("svc", "latency_ms", v)])
        engine.cycle()


def test_steady_state_is_low_risk(bus: EventBus) -> None:
    engine = PredictiveFailureEngine(bus, window=20, alert_threshold=0.7)
    feed(engine, [40 + (i % 3) for i in range(20)])
    assert engine.risk_of("svc") < 0.2
    assert bus.history("risk.alert") == []


def test_spike_raises_alert(bus: EventBus) -> None:
    engine = PredictiveFailureEngine(bus, window=20, alert_threshold=0.7)
    feed(engine, [40 + (i % 3) for i in range(19)] + [400])
    assert engine.risk_of("svc") > 0.9
    alerts = bus.history("risk.alert")
    assert len(alerts) == 1
    assert alerts[0].payload["component"] == "svc"
    assert alerts[0].payload["driver"] == "latency_ms"


def test_drop_is_also_anomalous(bus: EventBus) -> None:
    engine = PredictiveFailureEngine(bus, window=20, alert_threshold=0.7)
    feed(engine, [1000 + (i % 5) for i in range(19)] + [10])
    assert engine.risk_of("svc") > 0.9


def test_unknown_component_has_zero_risk(bus: EventBus) -> None:
    engine = PredictiveFailureEngine(bus)
    assert engine.risk_of("ghost") == 0.0


def test_no_alerts_during_warmup(bus: EventBus) -> None:
    engine = PredictiveFailureEngine(bus, window=20, alert_threshold=0.7)
    feed(engine, [40, 41, 400, 42, 39, 400, 41, 40, 43, 40])
    assert bus.history("risk.alert") == []
    assert engine.risk_of("svc") < 0.05
