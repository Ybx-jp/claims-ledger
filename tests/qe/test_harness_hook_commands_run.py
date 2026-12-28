"""Every command the wiring names runs the script it names, wherever the project is."""

import json
import os
import subprocess

import pytest

from claims_ledger import cli, harness


@pytest.mark.xfail(
    strict=True,
    reason="issue #119: held to harness.py, 'the hook scripts have to become real files at "
    "real paths before any agent can execute them' — an unquoted $CLAUDE_PROJECT_DIR splits "
    "on a space and names no file",
)
def test_claude_hook_command_survives_a_space_in_the_project_path(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    root = tmp_path / "my project"
    root.mkdir()
    assert cli.main(["--root", str(root), "harness", "install", "--agent", "claude"]) == 0
    settings = json.loads(harness.wiring_path(harness.TARGETS["claude"], root).read_text())
    command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    run = subprocess.run(
        ["sh", "-c", command],
        input="{}",
        text=True,
        env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)),
        capture_output=True,
        cwd=root,
        check=False,
    )
    assert run.returncode != 127, run.stderr
