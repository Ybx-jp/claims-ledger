"""F2: a lift takes the summary line when it sits on the line after the opening quotes."""

import ast

import pytest

MODULE = '''"""A module."""


def install(root, agent):
    """
    Write the harness into a project.

    They live in the wheel, and the differences are measured.
    """
    return root, agent
'''


@pytest.fixture
def lifted(project):
    root = project.root
    (root / "pkg").mkdir(exist_ok=True)
    (root / "pkg" / "mod.py").write_text(MODULE, encoding="utf-8")
    toml = root / "claims-ledger.toml"
    text = toml.read_text(encoding="utf-8")
    text = text.replace('evidence-sectioned = ["lab"]', 'evidence-sectioned = ["lab", "code"]')
    text += (
        "\n[tool.claims-ledger.section-patterns]\n"
        "code = '^(?![ \\t])(?:(?:def|class)[ \\t]+{name}\\b|{name}[ \\t]*=)'\n"
    )
    toml.write_text(text, encoding="utf-8")
    assert project.cl("new", "first") == 0
    path = project.write_full_entry(project.entry("A0001-first.md"))
    t = path.read_text(encoding="utf-8")
    t = t.replace(
        '- lab: docs/note-001.md § "Observation" @working', '- code: pkg/mod.py § "install" =?'
    )
    path.write_text(t, encoding="utf-8")
    assert project.cl("sha", "--write", str(path)) == 0
    project.git("init", "-q")
    project.git("add", "-A")
    project.git("commit", "-qm", "seed")
    return project


@pytest.mark.xfail(
    strict=True,
    reason='#127: README says lift "leaves the summary line, so `help()` and pydoc still '
    'answer with a sentence"; a summary on the line after the opening quotes is lifted',
)
def test_a_summary_on_the_line_after_the_quotes_stays(lifted):
    lifted.cl("lift", "A0001-first", "--write")
    after = (lifted.root / "pkg" / "mod.py").read_text(encoding="utf-8")
    doc = ast.get_docstring(ast.parse(after).body[-1]) or ""
    assert "Write the harness into a project." in doc
