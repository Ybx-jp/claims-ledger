"""A command's help says what the command does, measured against the command doing it."""

import subprocess

import pytest

from claims_ledger import cli


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


@pytest.mark.xfail(
    strict=True,
    reason="#138: `hook --help` says --install will 'write it to .git/hooks/pre-commit', "
    "and under core.hooksPath the install writes somewhere else",
)
def test_the_install_help_names_where_the_install_writes(tmp_path, capsys):
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "core.hooksPath", ".husky")
    assert cli.main(["--root", str(root), "init"]) == 0
    assert cli.main(["--root", str(root), "hook", "--install"]) == 0
    assert not (root / ".git" / "hooks" / "pre-commit").exists()
    capsys.readouterr()
    with pytest.raises(SystemExit):
        cli.main(["hook", "--help"])
    line = next(
        ln.strip()
        for ln in capsys.readouterr().out.splitlines()
        if ln.strip().startswith("--install")
    )
    assert ".git/hooks/pre-commit" not in line
