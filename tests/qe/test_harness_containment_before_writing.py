"""Every name an install would write is asked where it leads before the first one lands."""

import pytest

from claims_ledger import cli


@pytest.mark.xfail(
    strict=True,
    reason="issue #121: held to plan's docstring, 'Composed before anything is written, so "
    "that the containment question can be asked of every name before the first one lands'",
)
def test_an_escaping_name_refuses_before_any_skill_lands(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "project"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / "hooks").symlink_to(outside)
    assert cli.main(["--root", str(root), "harness", "install", "--agent", "claude"]) == 2
    assert not (root / ".claude" / "skills").exists()
