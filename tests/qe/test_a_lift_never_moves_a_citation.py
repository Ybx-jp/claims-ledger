"""A lift never moves a citation, including one wrapped after its comma."""

import subprocess

import pytest

from claims_ledger import cli

MODULE = '''"""A module."""


def one(root, agent):
    """Write the harness into a project.

    The harness is copied, not linked.
    They live in the wheel, as the other entry says (A0002-other,
    cites-as-live), and the differences are measured.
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


@pytest.mark.xfail(
    strict=True,
    reason=(
        "issue #200: liftable looks for a citation one line at a time, and a citation "
        "wrapped after its comma spans two. Held to liftable's own docstring: \"A line "
        "carrying a citation is never lifted, of this entry's id or any other.\""
    ),
)
def test_lift_leaves_a_citation_wrapped_across_two_lines(tmp_path):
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
    (root / "pkg" / "one.py").write_text(MODULE, encoding="utf-8")
    assert cl("new", "first", "--grade", "measured") == 0
    entry = root / "ledger" / "entries" / "A0001-first.md"
    text = entry.read_text(encoding="utf-8")
    start = text.index("## Grounds")
    end = text.index("\n## ", start + 1)
    text = text[:start] + '## Grounds\n\n- code: pkg/one.py § "one" =?\n' + text[end:]
    entry.write_text(text, encoding="utf-8")
    assert cl("sha", "--write", str(entry)) == 0
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "seed")
    assert cl("lift", "A0001-first", "--write") == 0
    after = (root / "pkg" / "one.py").read_text(encoding="utf-8")
    moved = "A0002-other" in entry.read_text(encoding="utf-8")
    assert "(A0002-other," in after and not moved, (
        f"CITATION MOVED: the wrapped citation of A0002 left the artifact "
        f"(entry holds it: {moved}); artifact now:\n{after}"
    )
