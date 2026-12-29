"""A lift appends its passage under the entry's Passages heading and nowhere else."""

import pytest
from test_passages import entry_of, lifted  # noqa: F401


@pytest.mark.xfail(
    strict=True,
    reason=(
        "#129: append_passage promises `text` with `block` appended to its "
        "`## Passages` section, the section added when it is not there; a mention of "
        "the heading elsewhere in the entry stops the section being added"
    ),
)
def test_a_mention_of_the_heading_is_not_the_heading(lifted):  # noqa: F811
    path = lifted.entry("A0001-first.md")
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "supports the assertion over this cohort.",
        "supports the assertion over this cohort. Prose about it goes under ## Passages.",
    )
    path.write_text(text, encoding="utf-8")
    lifted.git("commit", "-q", "--amend", "-am", "seed")
    assert lifted.cl("lift", "A0001-first", "--write") == 0
    assert len(entry_of(lifted).passages) == 1
    assert lifted.cl("validate") == 0
