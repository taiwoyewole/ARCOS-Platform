import json
from pathlib import Path

from arcos.cli import main


def test_demo_runs(capsys) -> None:
    assert main(["demo", "--ticks", "30", "--seed", "1", "--fault-at", "22"]) == 0
    out = capsys.readouterr().out
    assert "risk.alert" in out
    assert "remediation" in out


def test_demo_writes_audit_log(tmp_path: Path, capsys) -> None:
    log = tmp_path / "audit.jsonl"
    args = ["demo", "--ticks", "30", "--seed", "1", "--fault-at", "22", "--audit-log", str(log)]
    assert main(args) == 0
    records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert records
    assert all({"ts", "topic", "payload"} <= set(r) for r in records)
    assert any(r["topic"] == "risk.alert" for r in records)
    assert f"Wrote {len(records)} events" in capsys.readouterr().out
