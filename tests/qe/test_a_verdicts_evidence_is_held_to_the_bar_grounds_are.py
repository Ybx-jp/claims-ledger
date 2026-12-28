"""A verdict's evidence is a typed pointer of a type the project declared, as a ground is."""

import pytest

from claims_ledger import cli, validate
from claims_ledger.schema import open_ledger

ENTRY = """---
id: A0001-a-claim
kind: claim
stated: 2026-01-01T00:00:00Z
author: main
grade: argued
supersedes: none
verbatim_sha: {sha}
---

## Assertion

The mean aggregation error is governed by the stale fraction and not by degree.

## Scope

## Grounds

- search: corpus=web; query="stale fraction"; date=2026-01-01

## Warrant

The argument in the Grounds supports the assertion.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-02-01T00:00:00Z · corroborated · grade: measured · author: main
  evidence: bogus: no/such/file.md @0000000

## References
"""


@pytest.mark.xfail(
    strict=True,
    reason=(
        "#188: docs/SCHEMA.md says a verdict's `evidence: <typed pointer, held to the "
        "same resolution bar as Grounds>`, and a type the project never declared is "
        "refused in Grounds and accepted as a verdict's evidence"
    ),
)
def test_an_undeclared_type_as_verdict_evidence_is_refused(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    assert cli.main(["--root", str(root), "init"]) == 0
    path = root / "ledger" / "entries" / "A0001-a-claim.md"
    path.write_text(ENTRY.format(sha="0" * 64), encoding="utf-8")
    assert cli.main(["--root", str(root), "sha", "--write", str(path)]) == 0
    fails = [r for r in validate.run(open_ledger(root=root)) if r.outcome == "fail"]
    assert [(r.entry, r.part) for r in fails] == [("A0001", "verdict 1")]
    assert "not a typed pointer" in fails[0].message
