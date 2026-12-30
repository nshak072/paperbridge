"""Exercise the CLI without registering a real LaunchAgent."""

import os
import plistlib
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "service.py"


@pytest.fixture
def cli(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(os, "getuid", lambda: 501, raising=False)
    launch = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(subprocess, "run", launch)

    def invoke(command, *, loaded=True):
        launch.return_value = subprocess.CompletedProcess([], 0 if loaded else 113)
        monkeypatch.setattr(sys, "argv", [str(SCRIPT), command])
        runpy.run_path(str(SCRIPT), run_name="__main__")
        return launch

    return invoke


@pytest.mark.parametrize(
    "command,action", [("start", "bootstrap"), ("stop", "bootout")]
)
def test_service_dispatch(cli, command, action):
    launch = cli(command, loaded=command == "stop")
    assert [c.args[0][1] for c in launch.call_args_list] == ["print", action]


@pytest.mark.parametrize("command,state", [("start", "on"), ("stop", "off")])
def test_already_in_requested_state(cli, capsys, command, state):
    launch = cli(command, loaded=state == "on")
    launch.assert_called_once()
    assert launch.call_args.args[0][:2] == ["launchctl", "print"]
    assert capsys.readouterr().out.strip() == f"PaperBridge is already {state}."


def test_install_and_uninstall(cli, tmp_path):
    cli("install")
    plist = tmp_path / "Library/LaunchAgents/com.paperbridge.sync.plist"
    settings = plistlib.loads(plist.read_bytes())
    assert settings["ProgramArguments"] == [
        sys.executable,
        "-u",
        str(SCRIPT.with_name("sync.py")),
    ]
    assert "StandardOutPath" not in settings
    pdf = tmp_path / "keep.pdf"
    pdf.write_bytes(b"keep")
    launch = cli("uninstall")
    assert [c.args[0][1] for c in launch.call_args_list] == ["print", "bootout"]
    assert not plist.exists()
    assert pdf.read_bytes() == b"keep"


def test_unloaded_status(cli, capsys):
    launch = cli("install")
    cli("status", loaded=False)
    assert "Service: Not loaded" in capsys.readouterr().out
    cli("uninstall", loaded=False)
    assert all(c.args[0][1] == "print" for c in launch.call_args_list)
