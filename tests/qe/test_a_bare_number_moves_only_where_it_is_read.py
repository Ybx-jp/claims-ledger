"""A renumber rewrites a bare number only in the entries and the documents."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_renumber import head, make_collision  # noqa: E402


@pytest.mark.xfail(
    strict=True,
    reason="#197: a file beside the entries directory is read as an entry, against "
    'renumber.substitutions: "it is rewritten only where this package knows an id is '
    'what it means: the entries, and the documents a citation is read from"',
)
def test_a_bare_number_beside_the_entries_directory_is_not_moved(project):
    notes = project.root / "ledger" / "entries-notes.md"
    notes.write_text("Triage: A0002 is the number we argued about.\n", encoding="utf-8")
    make_collision(project)
    assert project.cl("renumber", "--onto", "main", "--write") == 0
    text = head(project, "show", "HEAD:ledger/entries-notes.md")
    assert text == "Triage: A0002 is the number we argued about."
