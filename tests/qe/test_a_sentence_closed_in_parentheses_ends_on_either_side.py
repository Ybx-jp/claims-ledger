"""A sentence closed inside parentheses ends there, for a quote ending at it as for one after it."""

import pytest
from conftest import QUOTE

from claims_ledger import resolve
from claims_ledger.schema import open_ledger


@pytest.mark.xfail(
    strict=True,
    reason=(
        "#177: docs/SCHEMA.md holds that 'a span that starts or ends inside a sentence "
        "must have the elision mark on that side'; a span ending at `note.)` ends a "
        "sentence, as the opening-side check reads it, and is failed as ending inside one"
    ),
)
def test_a_quote_ending_at_a_closing_parenthesis_after_a_stop_verifies(project, tmp_path):
    source = tmp_path / "s2.txt"
    source.write_text("The bound is tight (see the note.) We stop here.\n", encoding="utf-8")
    assert (
        project.cl(
            "source",
            "add",
            str(source),
            "--id",
            "s2",
            "--type",
            "paper",
            "--citation",
            "X",
            "--authors",
            "Okafor",
        )
        == 0
    )
    assert project.cl("new", "fraction-law") == 0
    path = next(project.entries.glob("A0001-*.md"))
    project.write_full_entry(path)
    text = path.read_text(encoding="utf-8").replace(
        f'- source: fx-source · whole text\n  speaker: Okafor\n  quote: "{QUOTE}"',
        "- source: s2 · whole text\n  speaker: Okafor\n"
        '  quote: "The bound is tight (see the note.)"',
    )
    path.write_text(text, encoding="utf-8")
    assert project.cl("sha", "--write", str(path)) == 0
    fails = [r.message for r in resolve.run(open_ledger(root=project.root)) if r.outcome == "fail"]
    assert fails == [], fails
