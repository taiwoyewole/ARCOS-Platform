from arcos.cli import main


def test_demo_runs(capsys) -> None:
    assert main(["demo", "--ticks", "30", "--seed", "1", "--fault-at", "22"]) == 0
    out = capsys.readouterr().out
    assert "risk.alert" in out
    assert "remediation" in out
