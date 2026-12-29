"""A pin that follows the work is flagged as a name, measured against a pin that moved."""

import pytest

from claims_ledger import freshness
from claims_ledger.schema import open_ledger


@pytest.mark.xfail(
    strict=True,
    reason="153: `git resolves `main`, `HEAD`, `HEAD~2` and `v1.0` just as readily as a sha, "
    "and a pointer written that way resolves forever and can never go stale`, and a `HEAD~1` "
    "pin is read as a commit and compared from wherever it points now",
)
def test_a_relative_revision_pin_is_flagged_as_a_name(project):
    project.git("init", "-q")
    project.git("add", "-A")
    project.git("commit", "-qm", "the artifact")
    assert project.cl("new", "fraction-law") == 0
    path = next(project.entries.glob("A0001-*.md"))
    project.write_full_entry(path)
    text = path.read_text(encoding="utf-8").replace(
        'lab: docs/note-001.md § "Observation" @working',
        'lab: docs/note-001.md § "Observation" @HEAD~1',
    )
    path.write_text(text, encoding="utf-8")
    assert project.cl("sha", "--write", str(path)) == 0
    project.git("add", "-A")
    project.git("commit", "-qm", "the claim")
    note = project.root / "docs" / "note-001.md"
    note.write_text(note.read_text(encoding="utf-8").replace("0.04", "0.09"), encoding="utf-8")
    project.git("add", "-A")
    project.git("commit", "-qm", "remeasure")
    project.git("commit", "-q", "--allow-empty", "-m", "more work")
    out = [(r.outcome, r.message) for r in freshness.run(open_ledger(root=project.root))]
    assert any(o == "flag" and "pinned to a name, not a commit" in m for o, m in out), out
