---
id: L0322-an-anchor-fill-writes-only-where-the-parser-reads-a-pointer
kind: claim
stated: 2026-12-27T22:49:29-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: ffbe4ccb8f9711ccfdaf2e63852cc9fb386a525939ee1a54054b536b6c9c1377
---

## Assertion

sha --write fills a pending anchor only on a `- ` line of the Grounds section or an evidence line of the Verdicts section; the same text on a line of any other section is left as written.

## Scope

metric: which lines of an entry sha --write rewrites when it fills a pending anchor
cohort: every line of the entry whose text is a pending pointer the entry also states as a ground or as a verdict's evidence
condition: --write is passed; sections are the ones the entry parser splits the file into, so a heading inside a code fence starts none

## Grounds

- code: src/claims_ledger/authoring.py § "restamp" =sha256:7ba1ca3aade541fc41a59555c776ae0fbdff55daa9aea64a94977238c8fba990
- code: src/claims_ledger/schema.py § "section_bounds" =sha256:b70439bc206147439de29c09599bbd03a81ccbbf2ed7ec09b1cb19514371af74
- code: tests/test_records_by_value.py § "test_sha_write_fills_the_ground_and_not_the_warrant_bullet_that_repeats_it" =sha256:190e6d0323bea7c69559aa8fcfaa1e6fbce24afc16e35137a53424320f23ba2d
- entry: L0207-sha-write-fills-a-pending-anchor-from-the-tree · distinguishes
- entry: L0007-sha-write-refuses-a-committed-entry · distinguishes

## Warrant

restamp walks the sections section_bounds finds, skips every one but Grounds and Verdicts, and in each of those two replaces only the shape of line the parser reads a pointer from there. The parser takes its own sections from section_bounds, so the writer and the reader cannot place a heading differently. Issue #93 measured the rule this replaces, a substitution over the whole file on any line beginning `- `: a Warrant bullet with the text of a verdict's pending pointer was rewritten in the frozen region of a committed entry at exit 0, because the refusal for a committed entry is asked only when the write would change the fingerprint or fill a ground. Cutting the file at the APPEND marker would have closed that case and not the one the test drives, where the ground and the bullet are the same line and both are above the marker; there the ground is filled, the bullet is not, and the CRLF line endings are kept. L0207 says which pointers are filled and from what, and L0007 when a write is refused; this one says which lines a fill may touch.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-12-29T11:30:54-08:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:7ba1ca3aade541fc41a59555c776ae0fbdff55daa9aea64a94977238c8fba990
  artifact: sha256:13c5bc965faef83d6a4992097b1ef9ddde208c69be92b8990b45a70ac1fedecf
  note: propagated from a moved ground

- 2026-12-29T11:32:00-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:13c5bc965faef83d6a4992097b1ef9ddde208c69be92b8990b45a70ac1fedecf
  note: re-read after the section-limited fill of a pending anchor was made to match a line with whatever whitespace the parser strips from its pointer, and to refuse a pointer whose line it cannot find (#145). The fill still walks only the Grounds and Verdicts sections and looks in each for its own shape of line; the added whitespace is within the line and reaches no other section. Measured with the same line, whitespace included, as a ground and as a Warrant bullet: the ground is filled and the bullet is left as written; the assertion holds as written.

## References

- src/claims_ledger/authoring.py · standing · cites-as-live
