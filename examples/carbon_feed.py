"""Illustrative Electricity Maps poller feeding the Carbon Scheduler.

Requires `requests` and an Electricity Maps API token. Not covered by the test suite.
"""

from __future__ import annotations

from arcos.carbon import CarbonScheduler, Region

ZONES = {"aws-us-east-1": "US-MIDA-PJM", "azure-westus2": "US-NW-BPAT", "gcp-us-central1": "US-MIDW-MISO"}
LATENCY = {"aws-us-east-1": 40.0, "azure-westus2": 55.0, "gcp-us-central1": 48.0}


def refresh(scheduler: CarbonScheduler, token: str) -> None:
    import requests  # type: ignore[import-untyped]

    for region, zone in ZONES.items():
        r = requests.get(
            "https://api.electricitymap.org/v3/carbon-intensity/latest",
            params={"zone": zone},
            headers={"auth-token": token},
            timeout=10,
        )
        r.raise_for_status()
        intensity = float(r.json()["carbonIntensity"])
        scheduler.update_region(
            Region(region, region.split("-")[0], intensity, LATENCY[region])
        )
