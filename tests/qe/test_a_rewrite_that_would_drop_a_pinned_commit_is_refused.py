"""A ground stated by reference into a commit the rewrite replaces is refused, however
git is able to read the commit's name."""

import re
import sys
from pathlib import Path

import pytest

from claims_ledger import renumber
from claims_ledger.schema import open_ledger

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_renumber import head, make_collision  # noqa: E402


@pytest.mark.xfail(
    strict=True,
    reason="#195: an uppercase pin is not seen, against renumber.pinned_commit: "
    '"Asked of git rather than matched as a pattern."',
)
def test_an_uppercase_pin_into_the_branch_is_refused(project):
    make_collision(project)
    pinned = head(project, "rev-parse", "HEAD").upper()
    path = project.entries / "A0002-beta-claim.md"
    path.write_text(
        re.sub(
            r'(lab: docs/note-001\.md § "Observation Beta" )=sha256:[0-9a-f]{64}',
            rf"\1@{pinned}",
            path.read_text(encoding="utf-8"),
            count=1,
        ),
        encoding="utf-8",
    )
    project.git("commit", "-a", "-m", "a ground pinned at an uppercase commit name")
    ledger = open_ledger(root=project.root)
    refused = renumber.refusals(ledger, renumber.plan(ledger, "main", "HEAD"))
    assert any("by reference" in r for r in refused), refused
