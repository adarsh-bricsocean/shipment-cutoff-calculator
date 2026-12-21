import json

from shipment_cutoff_calculator.cli import main

ARGS = [
    "--now", "2026-12-19T10:00:00+05:30",
    "--gate-open", "2026-12-20T05:00:00+05:30",
    "--si", "2026-12-21T09:00:00+05:30",
    "--vgm", "2026-12-21T10:00:00+05:30",
    "--document", "2026-12-23T23:59:00+05:30",
    "--gate-closing", "2026-12-24T05:00:00+05:30",
]


def test_cli_table(capsys):
    assert main(ARGS) == 0
    out = capsys.readouterr().out
    assert "SI cut-off" in out
    assert "warning_48h" in out
    assert "Draft B/L ceiling (= SI cut-off): 2026-12-21T09:00:00+05:30" in out


def test_cli_json(capsys):
    assert main(ARGS + ["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["draft_bl_ceiling"] == "2026-12-21T09:00:00+05:30"
    assert [d["kind"] for d in payload["deadlines"]] == [
        "gate_open", "si_cutoff", "vgm_cutoff", "document_cutoff", "gate_closing",
    ]


def test_cli_rejects_naive_and_empty(capsys):
    assert main(["--si", "2026-12-21T09:00:00"]) == 2
    assert main([]) == 2


def test_cli_warns_on_inconsistent_schedule(capsys):
    args = [
        "--now", "2026-12-19T10:00:00+05:30",
        "--gate-open", "2026-12-24T05:00:00+05:30",
        "--gate-closing", "2026-12-23T05:00:00+05:30",
    ]
    assert main(args) == 0
    assert "Warning: Gate closing" in capsys.readouterr().out
    assert main(args + ["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload["warnings"]) == 1
