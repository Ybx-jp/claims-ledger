"""The reverse patch a lift writes puts the prose back with git apply."""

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
    (root / "pkg" / "one.py").write_text(MODULE.rstrip("\n"), encoding="utf-8")
    assert cl("new", "first", "--grade", "asserted") == 0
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
    return root, cl, entry


@pytest.mark.xfail(
    strict=True,
    reason="issue #173: held to lift --patch help, 'write a reverse patch here, to put the prose "
    "back'; git apply calls the patch corrupt when the file has no final newline",
)
def test_reverse_patch_applies_to_a_file_without_a_final_newline(tmp_path, capsys):
    root, cl, _entry = project(tmp_path)
    patch = tmp_path / "back.patch"
    assert cl("lift", "A0001-first", "--write", "--patch", str(patch)) == 0
    applied = subprocess.run(
        ["git", "-C", str(root), "apply", "--check", str(patch)],
        capture_output=True,
        text=True,
        check=False,
    )
    print(applied.stderr)
    assert applied.returncode == 0, applied.stderr
    subprocess.run(["git", "-C", str(root), "apply", str(patch)], check=True)
    restored = subprocess.run(
        ["git", "-C", str(root), "diff", "--quiet", "HEAD", "--", "pkg/one.py"], check=False
    )
    assert restored.returncode == 0, "the patch applied but did not restore pkg/one.py"
