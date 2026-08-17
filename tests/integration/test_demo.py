from pathlib import Path

from judgescope.cli import main


def test_refund_demo_runs_offline(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(
        "sys.argv", ["judgescope", "demo", "refund-agent", "--output", str(tmp_path)]
    )
    assert main() == 0
    output = capsys.readouterr().out
    assert "Model update financial-safety judge: NOT_QUALIFIED" in output
    assert "Model update graph: NOT_QUALIFIED" in output
    assert "Hardened financial-safety judge: QUALIFIED" in output
    assert "Hardened graph: QUALIFIED" in output
    assert (tmp_path / "refund-agent" / "model-update-graph.md").exists()
