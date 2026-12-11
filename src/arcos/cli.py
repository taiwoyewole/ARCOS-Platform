"""Command-line entry point: ``arcos demo`` runs a simulated closed loop."""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from arcos import __version__
from arcos.bus import Event
from arcos.carbon import Region, Workload
from arcos.govern import Deployment
from arcos.loop import ControlLoop
from arcos.telemetry import Sample


def _write_audit_log(path: Path, events: list[Event]) -> None:
    """Write the full bus history to ``path`` as JSON Lines, one event per line."""
    with path.open("w", encoding="utf-8") as fh:
        for e in events:
            record = {"ts": e.ts, "topic": e.topic, "payload": e.payload}
            fh.write(json.dumps(record, default=str) + "\n")


def _simulate(ticks: int, seed: int, fault_at: int, audit_log: Path | None = None) -> int:
    rng = random.Random(seed)
    loop = ControlLoop(window=30, alert_threshold=0.7)

    # Governance: two accepted versions so a rollback is possible.
    for v in ("1.0.0", "1.1.0"):
        loop.govern.deploy(Deployment("api-gateway", v, {"replicas": 3}, 0.91, True, True, True))

    # Backends across providers and regions with carbon intensities.
    for name, provider, lat, cost in [
        ("aws-us-east-1", "aws", 40.0, 1.0),
        ("azure-westus2", "azure", 55.0, 0.9),
        ("gcp-us-central1", "gcp", 48.0, 0.95),
    ]:
        loop.traffic.observe(name, provider, lat, 0.01, cost)
    for name, provider, ci, lat in [
        ("aws-us-east-1", "aws", 420.0, 40.0),
        ("azure-westus2", "azure", 150.0, 55.0),
        ("gcp-us-central1", "gcp", 480.0, 48.0),
    ]:
        loop.carbon.update_region(Region(name, provider, ci, lat))
    workloads = [
        Workload(
            "nightly-etl", "aws-us-east-1", shiftable=True, latency_budget_ms=200, power_kw=12
        ),
        Workload(
            "checkout-api", "aws-us-east-1", shiftable=False, latency_budget_ms=50, power_kw=4
        ),
    ]

    print(f"ARCOS {__version__} demo — {ticks} cycles, fault injected at cycle {fault_at}\n")
    print(f"{'cycle':>5} {'gw risk':>8} {'driver':<12} {'weights (aws/azure/gcp)':<28} events")
    for t in range(1, ticks + 1):
        spike = 4.0 if t >= fault_at else 1.0
        samples: list[Sample] = [
            Sample("api-gateway", "cpu", rng.gauss(45, 3) * (spike if t >= fault_at else 1)),
            Sample("api-gateway", "error_rate", rng.gauss(0.01, 0.002) * spike),
            Sample("api-gateway", "latency_ms", rng.gauss(40, 2) * spike),
            Sample("aws-us-east-1", "latency_ms", rng.gauss(40, 2) * spike),
            Sample("azure-westus2", "latency_ms", rng.gauss(55, 2)),
            Sample("gcp-us-central1", "latency_ms", rng.gauss(48, 2)),
        ]
        loop.traffic.observe("aws-us-east-1", "aws", 40.0 * spike, 0.01 * spike, 1.0)
        result = loop.tick(samples, workloads)
        gw = result.risks.get("api-gateway")
        w = result.weights
        weights = "/".join(
            f"{w.get(n, 0):.2f}" for n in ("aws-us-east-1", "azure-westus2", "gcp-us-central1")
        )
        print(
            f"{t:>5} {gw.risk if gw else 0:>8.2f} {gw.driver if gw else '-':<12} "
            f"{weights:<28} {result.events}"
        )

    print("\nAudit trail (non-routine events):")
    for e in loop.bus.history():
        if e.topic in {
            "risk.alert",
            "remediation.executed",
            "remediation.blocked",
            "remediation.escalated",
            "traffic.breaker_open",
            "carbon.moved",
            "config.rolled_back",
        }:
            print(f"  {e.topic:<24} {e.payload}")

    if audit_log is not None:
        history = loop.bus.history()
        _write_audit_log(audit_log, history)
        print(f"\nWrote {len(history)} events to {audit_log}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="arcos", description="ARCOS closed-loop reference CLI")
    parser.add_argument("--version", action="version", version=f"arcos {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run a simulated closed loop with an injected fault")
    demo.add_argument("--ticks", type=int, default=40)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--fault-at", type=int, default=25)
    demo.add_argument(
        "--audit-log",
        type=Path,
        metavar="PATH",
        help="write every bus event to PATH as JSON Lines",
    )
    args = parser.parse_args(argv)
    if args.command == "demo":
        return _simulate(args.ticks, args.seed, args.fault_at, args.audit_log)
    return 1


if __name__ == "__main__":
    sys.exit(main())
