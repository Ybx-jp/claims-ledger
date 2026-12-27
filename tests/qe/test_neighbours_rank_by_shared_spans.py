"""The neighbours lookup ranks the unrelated neighbours by how many spans they share."""

import pytest

from claims_ledger import neighbours
from claims_ledger.schema import parse_pointer


class _Entry:
    def __init__(self, ident, grounds, cohort):
        self.id = ident
        self.ground_pointers = [parse_pointer(g) for g in grounds]
        self.scope = {"cohort": cohort}
        self.front = {"supersedes": "none"}


class _Config:
    evidence_types = ("lab",)


@pytest.mark.xfail(
    strict=True,
    reason="#182: neighbours.find promises \"every neighbour, the ones nobody has related "
    "first, and among those the ones sharing the most spans.\"",
)
def test_a_shared_span_outranks_a_nesting_cohort_alone():
    shared = 'lab: docs/note-001.md § "Observation" @working'
    subject = _Entry("A0001-subject", [shared], "synthetic graphs under mean aggregation")
    nest_only = _Entry(
        "A0002-nest-only",
        ['lab: docs/note-002.md § "Method" @working'],
        "synthetic graphs under mean aggregation with degree",
    )
    span_only = _Entry("A0003-span-only", [shared], "expander families")
    config = _Config()
    found = neighbours.find(
        [subject, nest_only, span_only],
        config,
        neighbours.spans(subject, config),
        neighbours.cohort_words(subject),
        subject,
    )
    assert [e.id for e, _, _ in found] == ["A0003-span-only", "A0002-nest-only"]
