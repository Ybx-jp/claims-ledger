"""A `--ground` number names one of the grounds the lift lists, or is refused."""

import subprocess

import pytest

from claims_ledger import cli

MODULE = '''"""A module."""


def {name}(root, agent):
    """Write the harness into a project.

    They live in the wheel, and the differences are measured.
    """
    return root, agent
'''


def git(root, *args):
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@e",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    )


@pytest.mark.xfail(
    strict=True,
    reason="issue #133: held to cmd_lift, which lists the grounds numbered from 1 and says "
    "'name one with --ground N'; --ground 0 and -1 lift ground 1 at exit 0",
)
def test_ground_zero_lifts_nothing(tmp_path):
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
    (root / "pkg" / "one.py").write_text(MODULE.format(name="one"), encoding="utf-8")
    (root / "pkg" / "two.py").write_text(MODULE.format(name="two"), encoding="utf-8")
    assert cl("new", "first", "--grade", "asserted") == 0
    entry = root / "ledger" / "entries" / "A0001-first.md"
    text = entry.read_text(encoding="utf-8")
    start = text.index("## Grounds")
    end = text.index("\n## ", start + 1)
    text = (
        text[:start]
        + '## Grounds\n\n- code: pkg/one.py § "one" =?\n- code: pkg/two.py § "two" =?\n'
        + text[end:]
    )
    entry.write_text(text, encoding="utf-8")
    assert cl("sha", "--write", str(entry)) == 0
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "seed")
    assert cl("lift", "A0001-first", "--ground", "0", "--write") == 2
    assert "differences are measured" in (root / "pkg" / "one.py").read_text(encoding="utf-8")
