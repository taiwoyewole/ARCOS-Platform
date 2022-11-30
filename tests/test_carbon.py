from arcos.bus import EventBus
from arcos.carbon import CarbonScheduler, Region, Workload


def make(bus: EventBus, risk=None) -> CarbonScheduler:
    s = CarbonScheduler(bus, risk_of=risk)
    s.update_region(Region("dirty", "aws", 500, 30))
    s.update_region(Region("clean", "azure", 100, 60))
    s.update_region(Region("far-clean", "gcp", 50, 400))
    return s


def test_shiftable_workload_moves_to_lowest_carbon_within_latency(bus: EventBus) -> None:
    s = make(bus)
    w = Workload("batch", "dirty", shiftable=True, latency_budget_ms=100)
    p = s.place(w)
    assert p.moved and p.region == "clean"
    assert bus.history("carbon.moved")[0].payload["saved_g_per_kwh"] == 400


def test_non_shiftable_stays(bus: EventBus) -> None:
    p = make(bus).place(Workload("api", "dirty", shiftable=False, latency_budget_ms=1000))
    assert not p.moved and p.reason == "not shiftable"


def test_latency_budget_excludes_far_region(bus: EventBus) -> None:
    p = make(bus).place(Workload("batch", "dirty", shiftable=True, latency_budget_ms=100))
    assert p.region != "far-clean"


def test_risky_region_is_avoided(bus: EventBus) -> None:
    s = make(bus, risk=lambda r: 0.9 if r == "clean" else 0.0)
    p = s.place(Workload("batch", "dirty", shiftable=True, latency_budget_ms=100))
    assert not p.moved and p.region == "dirty"


def test_cycle_updates_workload_region(bus: EventBus) -> None:
    s = make(bus)
    w = Workload("batch", "dirty", shiftable=True, latency_budget_ms=100)
    s.cycle([w])
    assert w.current_region == "clean"
    assert not s.place(w).moved
