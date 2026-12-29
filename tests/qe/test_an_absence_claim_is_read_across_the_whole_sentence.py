"""An absence claim is read across the whole sentence, and an abbreviation does not end one."""

import pytest

from claims_ledger.validate import is_absence_claim


@pytest.mark.xfail(
    strict=True,
    reason=(
        "#190: docs/SCHEMA.md reads an Assertion as an absence claim on `the standalone "
        "word `no` followed within the sentence by `has``, and the sentence is split at "
        "the full stop of `e.g.`"
    ),
)
def test_an_abbreviation_inside_the_sentence_does_not_hide_the_claim():
    assert is_absence_claim("No tool, e.g. DVC, has a ledger of claims about its own code.")
