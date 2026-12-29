---
id: L0207-sha-write-fills-a-pending-anchor-from-the-tree
kind: claim
stated: 2026-09-11T02:55:50-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: 3d8fd31b2d10373e4c4d92afae4b7fa632b7fca6a54b1ab03e51e9d709f22b03
---

## Assertion

sha --write fills every evidence pointer whose anchor is the placeholder, in the Grounds and in verdict evidence alike, with the digest of its section as the working tree has it, refuses by name a pointer whose text the tree does not hold before writing anything, and refuses to fill one in the Grounds of a committed entry unless --force is passed.

## Scope

metric: what sha --write does with an evidence pointer whose anchor is the placeholder
cohort: every evidence pointer of the entry being written, in its Grounds and in each verdict's evidence
condition: --write is passed; without it the placeholders are left as written and reported by validate

## Grounds

- code: src/claims_ledger/authoring.py § "anchors_to_fill" =sha256:07fc8708a22ce06e398a0b1b959a42a50cd1444c20992498b960c16c34b07b04
- code: src/claims_ledger/authoring.py § "restamp" =sha256:462643362dd16beb66b7c055e703fda5f8d8a7cf2d2722a33eb4c2f2789f9c23

## Warrant

anchors_to_fill walks the Grounds and every verdict's evidence, and for each evidence pointer whose anchor is the placeholder reads the path from the working tree and digests the named section, or the whole text for a plain pointer, through the same functions the freshness comparison uses; a path that is not a file, one that cannot be read, or a section not in it raises before restamp writes, so a fingerprint is never written beside an anchor that could not be. restamp asks git whether the entry is committed only when the write would touch the frozen region, which a new fingerprint and a Grounds anchor do and a verdict's evidence, below the APPEND marker, does not; then it fills every occurrence of each pending pointer at line end and writes once, atomically.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-09-11T03:57:56-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:462643362dd16beb66b7c055e703fda5f8d8a7cf2d2722a33eb4c2f2789f9c23
  artifact: sha256:240cbfdc8226c5395252e547b31e2754a27dbacca87e0fed67a4bf22bff8a774
  note: propagated from a moved ground
- 2026-09-11T03:58:17-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:240cbfdc8226c5395252e547b31e2754a27dbacca87e0fed67a4bf22bff8a774
  note: read against the working tree after the fill of a pending anchor was narrowed to a Grounds line or a verdict's evidence line, since a Warrant sentence ending in the same text was being rewritten in the frozen region of a committed entry (qe gate, ticket c4e62619f4d5476f): every placeholder in the Grounds and in verdict evidence is still filled from the tree, a pointer whose text is not there is still refused by name before the write, and the committed refusal is still asked only for the frozen region; the assertion holds as written.
- 2026-09-20T15:29:17-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:240cbfdc8226c5395252e547b31e2754a27dbacca87e0fed67a4bf22bff8a774
  artifact: sha256:dc432bfba68ca4abf7a71c020848faa150b2a34a30b9c5f0336d40c128d4accc
  note: propagated from a moved ground

- 2026-09-20T15:29:43-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:dc432bfba68ca4abf7a71c020848faa150b2a34a30b9c5f0336d40c128d4accc
  note: re-read after the commit that widens what `is_committed` asks. This section calls it and is otherwise untouched; the call now takes the ledger rather than the repository, because the walk is kept on the ledger for the run. sha --write still fills a pending anchor from the tree.
- 2026-12-27T22:53:12-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:7ba1ca3aade541fc41a59555c776ae0fbdff55daa9aea64a94977238c8fba990
  note: re-read after the fill of a pending anchor was confined to the Grounds and Verdicts sections (issue #93), the only place this section moved. A pointer in the Grounds and one in a verdict's evidence are still both filled from the tree, one whose text is not there is still refused by name before the write, and one in the Grounds of a committed entry still needs --force. A placeholder followed by trailing whitespace is reported filled and is not, before this change and after it; that departure from the assertion is issue #145 and this reading does not cover it.
- 2026-12-29T11:30:54-08:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:7ba1ca3aade541fc41a59555c776ae0fbdff55daa9aea64a94977238c8fba990
  artifact: sha256:13c5bc965faef83d6a4992097b1ef9ddde208c69be92b8990b45a70ac1fedecf
  note: propagated from a moved ground

- 2026-12-29T11:32:00-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/authoring.py § "restamp" =sha256:13c5bc965faef83d6a4992097b1ef9ddde208c69be92b8990b45a70ac1fedecf
  note: re-read after the section-limited fill of a pending anchor was made to match a line with whatever whitespace the parser strips from its pointer, and to refuse a pointer whose line it cannot find (#145). The departure the previous reading named is closed: a placeholder with whitespace after it, or extra whitespace before its pointer, was reported filled and left as written, and is now filled with its whitespace kept, in the Grounds and in verdict evidence. A pointer the parser read whose line the fill cannot find (one after a form feed, say) is refused by name before anything is written. The committed refusal is unchanged; the assertion holds as written.

## References

- src/claims_ledger/authoring.py · standing · cites-as-live
