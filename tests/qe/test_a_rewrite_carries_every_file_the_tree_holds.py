"""A renumber rewrites a branch whatever the names of the files its tree holds."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_renumber import head, make_collision  # noqa: E402


@pytest.mark.xfail(
    strict=True,
    reason="#193: a non-ASCII file name stops the rewrite, against `renumber --help`: "
    '"Every commit on it is replaced with one that carries the new ids"',
)
def test_a_non_ascii_file_name_does_not_stop_the_rewrite(project):
    (project.root / "docs" / "café.md").write_text("A note.\n", encoding="utf-8")
    make_collision(project)
    assert project.cl("renumber", "--onto", "main", "--write") == 0
    names = head(project, "ls-tree", "-r", "--name-only", "-z", "HEAD").split("\0")
    assert "ledger/entries/A0003-beta-claim.md" in names
    assert "docs/café.md" in names
