"""`harness install` writes what its flags ask for and nothing that arms what it skipped."""

import pytest

from claims_ledger import cli, harness


@pytest.mark.xfail(
    strict=True,
    reason="issue #117: held to resources/agent-harness/README.md, "
    "'`--no-hooks` writes the skills only, for a project running the hooks from somewhere else.'",
)
def test_no_hooks_writes_no_wiring_file(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    assert cli.main(["--root", str(tmp_path), "harness", "install", "--no-hooks"]) == 0
    assert not harness.wiring_path(harness.TARGETS["claude"], tmp_path).exists()
