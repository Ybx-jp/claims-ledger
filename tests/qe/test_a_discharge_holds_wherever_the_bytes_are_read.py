"""A discharge recorded from the index holds when the same bytes are read from the tree."""

import subprocess

import pytest

from claims_ledger import freshness
from claims_ledger.schema import open_ledger


@pytest.mark.xfail(
    strict=True,
    reason="157: `--cached` compares the artifact 'as the index has it rather than as the "
    "working tree does', and a drift it recorded for a file that is not UTF-8 is reported "
    "again by a working-tree run over the same committed bytes",
)
def test_a_cached_discharge_of_a_non_utf8_artifact_holds_in_the_working_tree(project):
    project.git("init", "-q")
    project.git("add", "-A")
    project.git("commit", "-qm", "the artifact")
    pin = subprocess.run(
        ["git", "-C", str(project.root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert project.cl("new", "fraction-law") == 0
    path = next(project.entries.glob("A0001-*.md"))
    project.write_full_entry(path)
    text = path.read_text(encoding="utf-8").replace(
        'lab: docs/note-001.md § "Observation" @working', f"lab: docs/note-001.md @{pin}"
    )
    path.write_text(text, encoding="utf-8")
    project.git("add", "-A")
    project.git("commit", "-qm", "the claim")
    note = project.root / "docs" / "note-001.md"
    edited = note.read_text(encoding="utf-8").replace("0.04", "0.04 (Jörg)")
    note.write_bytes(edited.encode("latin-1"))
    project.git("add", "-A")
    freshness.run(open_ledger(root=project.root), write=True, cached=True)
    project.git("add", "-A")
    project.git("commit", "-qm", "remeasure, and the recorded drift")
    assert freshness.run(open_ledger(root=project.root), cached=True) == []
    assert freshness.run(open_ledger(root=project.root)) == []
