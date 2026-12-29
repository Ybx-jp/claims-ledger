"""A lift onto a committed CRLF entry rewrites its frozen region with LF endings."""

import subprocess

import pytest

from claims_ledger import cli

MODULE = '''"""A module."""


def one(root, agent):
    """Write the harness into a project.

    They live in the wheel, and the differences are measured.
    """
    return root, agent
'''


def git(root, *args):
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    cl = lambda *a: cli.main(["--root", str(root), *a])  # noqa: E731
    assert cl("init") == 0
    toml = root / "claims-ledger.toml"
    text = toml.read_text(encoding="utf-8").replace(
        'evidence-sectioned = ["lab"]', 'evidence-sectioned = ["lab", "code"]'
    )
    text += (
        "\n[tool.claims-ledger.section-patterns]\n"
        "code = '^(?![ \\t])(?:(?:def|class)[ \\t]+{name}\\b|{name}[ \\t]*=)'\n"
    )
    toml.write_text(text, encoding="utf-8")
    (root / "pkg").mkdir()
    (root / "pkg" / "one.py").write_bytes(MODULE.replace("\n", "\r\n").encode())
    assert cl("new", "first", "--grade", "asserted") == 0
    entry = root / "ledger" / "entries" / "A0001-first.md"
    text = entry.read_text(encoding="utf-8")
    start = text.index("## Grounds")
    end = text.index("\n## ", start + 1)
    text = text[:start] + '## Grounds\n\n- code: pkg/one.py § "one" =?\n' + text[end:]
    entry.write_text(text, encoding="utf-8")
    assert cl("sha", "--write", str(entry)) == 0
    entry.write_bytes(entry.read_bytes().replace(b"\n", b"\r\n"))
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "seed")
    return root, cl, entry


@pytest.mark.xfail(
    strict=True,
    reason="issue #171: held to lift.append_passage, 'so a lift onto an entry "
    "that is already committed touches no frozen byte'; a lift onto a CRLF entry "
    "rewrites its frozen region with LF",
)
def test_lift_keeps_the_frozen_bytes_of_a_crlf_entry(tmp_path, capsys):
    root, cl, _entry = project(tmp_path)
    assert cl("validate") == 1  # the asserted-grade code ground, and nothing else
    before = capsys.readouterr().out
    assert "immutable" not in before
    assert cl("lift", "A0001-first", "--write") == 0
    capsys.readouterr()
    cl("validate")
    out = capsys.readouterr().out
    print(out)
    assert "line endings included" not in out, out
    source = (root / "pkg" / "one.py").read_bytes()
    bare = source.replace(b"\r\n", b"").count(b"\n")
    assert bare == 0, f"pkg/one.py now has {bare} bare LF line endings"
