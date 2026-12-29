"""A cached run reads a staged entry as strictly as the working-tree run reads it."""

import subprocess

import pytest

from claims_ledger import cli


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


@pytest.mark.xfail(
    strict=True,
    reason="169: 'an unreadable entry is a thing to report, not a traceback', and "
    "validate --cached decodes a staged entry that is not UTF-8 with replacement and passes it",
)
def test_a_staged_entry_that_is_not_utf8_is_reported_by_the_cached_run(tmp_path, capsys):
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-q")
    cl = lambda *a: cli.main(["--root", str(root), *a])  # noqa: E731
    assert cl("init") == 0
    cl("new", "test-claim", "--author", "alice")
    entry = next((root / "ledger" / "entries").glob("*.md"))
    entry.write_bytes(entry.read_bytes().replace(b"TODO: the rule", b"Caf\xe9 the rule"))
    git(root, "add", "-A")
    capsys.readouterr()
    assert cl("validate", "--cached") == 2
    assert "not UTF-8" in capsys.readouterr().err
