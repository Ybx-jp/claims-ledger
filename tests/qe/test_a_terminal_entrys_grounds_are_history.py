"""A terminal entry's frozen Grounds are history, and no checker holds them to a target
that fell after it: a failure no verdict or edit can reach is one no run can clear."""

from datetime import datetime, timedelta

import pytest

from claims_ledger import propagate, references, validate
from claims_ledger.schema import open_ledger


def _append(path, text):
    body = path.read_text(encoding="utf-8")
    head, refs = body.split("\n## References", 1)
    path.write_text(head.rstrip("\n") + "\n\n" + text + "\n## References" + refs, encoding="utf-8")


def _stamp(days):
    return (datetime.now().astimezone() + timedelta(days=days)).isoformat(timespec="seconds")


def _fails(project, module):
    ledger = open_ledger(root=project.root)
    return [(r.entry, r.message) for r in module.run(ledger) if r.outcome == "fail"]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "issue #202: propagate exempts a terminal entry's cites-as-live grounds but not "
        "its challenges act, so a challenger and target that are both terminal fail forever. "
        'Held to docs/SCHEMA.md: "once its own status is terminal — fallen, or '
        "`non-comparable` — its Grounds are history, exempt from the act check, and it needs "
        'no further flag".'
    ),
)
def test_a_terminal_challenger_of_a_fallen_target_fails_nothing(project):
    assert project.cl("new", "first", "--grade", "measured") == 0
    assert project.cl("new", "second", "--grade", "measured") == 0
    first = project.write_full_entry(next(project.entries.glob("A0001-*.md")))
    second = project.write_full_entry(next(project.entries.glob("A0002-*.md")))
    text = second.read_text(encoding="utf-8").replace(
        "- source: fx-source · whole text\n\n## Warrant",
        f"- source: fx-source · whole text\n- entry: {first.stem} · challenges\n\n## Warrant",
        1,
    )
    second.write_text(text, encoding="utf-8")
    assert project.cl("sha", "--write", str(second)) == 0
    assert project.cl("propagate", "--write") == 1
    for path, days in ((first, 1), (second, 2)):
        _append(
            path,
            f"- {_stamp(days)} · refuted · grade: measured · author: main\n"
            '  evidence: lab: docs/note-001.md § "Observation" @working\n'
            "  note: the sweep did not replicate\n",
        )
    assert _fails(project, validate) == []
    assert _fails(project, references) == []
    assert _fails(project, propagate) == []
