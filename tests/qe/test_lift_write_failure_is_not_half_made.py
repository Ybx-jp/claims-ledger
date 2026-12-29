"""A lift whose second write fails leaves the prose somewhere, and says why in words."""

import subprocess

import pytest

from claims_ledger import cli

PROSE = "measured against the shipped CLIs rather than assumed."
MODULE = f'''"""A module to lift from."""


def install(root, agent):
    """Write the harness into a project.

    They live in the wheel, and the three differences between the agents are
    {PROSE}
    """
    return root, agent
'''


def git(root, *args):
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@e",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True,
    )


def make_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    assert cli.main(["--root", str(root), "init"]) == 0
    toml = root / "claims-ledger.toml"
    text = toml.read_text(encoding="utf-8")
    text = text.replace('evidence-sectioned = ["lab"]', 'evidence-sectioned = ["lab", "code"]')
    text += (
        "\n[tool.claims-ledger.section-patterns]\n"
        "code = '^(?![ \\t])(?:(?:def|class)[ \\t]+{name}\\b|{name}[ \\t]*=)'\n"
    )
    toml.write_text(text, encoding="utf-8")
    (root / "pkg").mkdir()
    (root / "pkg" / "mod.py").write_text(MODULE, encoding="utf-8")
    assert cli.main(["--root", str(root), "new", "first", "--grade", "asserted"]) == 0
    entry = root / "ledger" / "entries" / "A0001-first.md"
    lines = entry.read_text(encoding="utf-8").splitlines(keepends=True)
    out, in_grounds = [], False
    for ln in lines:
        if ln.startswith("## "):
            in_grounds = ln.strip() == "## Grounds"
            out.append(ln)
            if in_grounds:
                out.append('\n- code: pkg/mod.py § "install" @working\n\n')
            continue
        if not in_grounds:
            out.append(ln)
    entry.write_text("".join(out), encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "seed")
    return root, entry


@pytest.mark.xfail(
    strict=True,
    reason="#136: CHANGELOG 0.0.1 holds ordinary write failures to 'stopped asking for a "
    "bug report'; lift --write removes the prose from the source, fails on the entry, and "
    "asks for one",
)
def test_a_lift_whose_entry_write_fails_keeps_the_prose(tmp_path, monkeypatch, capsys):
    root, entry = make_project(tmp_path)
    real = cli.write_text_atomically

    def entries_dir_read_only(path, text, mode=None):
        if path == entry:
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, text, mode=mode)

    monkeypatch.setattr(cli, "write_text_atomically", entries_dir_read_only)
    rc = cli.main(["--root", str(root), "lift", "A0001-first", "--write"])
    err = capsys.readouterr().err
    module = (root / "pkg" / "mod.py").read_text(encoding="utf-8")
    held = entry.read_text(encoding="utf-8")
    in_module, in_entry = PROSE in module, PROSE in held
    assert rc == 2
    assert "this is a bug" not in err, "an unwritable entry was reported as a bug"
    assert in_module or in_entry, "the lifted prose is in neither the module nor the entry"
