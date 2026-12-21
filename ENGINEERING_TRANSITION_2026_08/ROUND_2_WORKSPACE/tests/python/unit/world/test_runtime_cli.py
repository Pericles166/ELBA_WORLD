from __future__ import annotations

import json

import pytest

from elba_world_runtime.cli import main, validate_resources


def test_runtime_cli_safe_commands(capsys):
    assert main(["version"])==0
    assert capsys.readouterr().out.strip()=="3.0.0"
    assert main(["canonical-hash",'{"b":2,"a":1}'])==0
    assert len(capsys.readouterr().out.strip())==64
    report=validate_resources();assert report["status"]=="PASS" and len(report["domains"])==11


def test_runtime_cli_has_no_official_or_execution_command():
    with pytest.raises(SystemExit): main(["official-run"])


def test_runtime_cli_help_imports_and_advertises_only_safe_commands(capsys):
    with pytest.raises(SystemExit) as exited:
        main(["--help"])
    assert exited.value.code == 0
    help_text = capsys.readouterr().out
    for command in ("version", "canonical-hash", "validate-resources", "diagnostic-info"):
        assert command in help_text
    assert "official-run" not in help_text and "execute" not in help_text
