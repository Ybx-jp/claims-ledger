"""A Scope still saying what the scaffold wrote is no cohort, and nests with nothing."""

import pytest

from claims_ledger import neighbours, open_ledger


@pytest.mark.xfail(
    strict=True,
    reason="#180: neighbours.cohort_words says \"An empty cohort yields no words and "
    "nests with nothing, which is what a scaffold still saying `TODO` should do here.\"",
)
def test_two_scaffolds_saying_todo_are_not_neighbours(project):
    assert project.cl("new", "first") == 0
    assert project.cl("new", "second") == 0
    ledger = open_ledger(str(project.root))
    lines = neighbours.run(ledger, "A0001-first")
    assert not any("cohort nests" in line for line in lines)
