---
id: L0033-an-unreadable-evidence-file-is-an-unresolved-pointer
kind: claim
stated: 2026-09-08T02:02:28-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: 9eb2368af2d667c428c98629fd0d5b3b6342f24bf8561d8ee7c6c2a274061072
---

## Assertion

An unpinned evidence path that cannot be read, or that is not UTF-8 text, is reported as a pointer that does not resolve, and does not raise out of the checker.

## Scope

metric: the outcome of resolving an unpinned evidence pointer whose file cannot be decoded or opened
cohort: evidence pointers whose pin names no revision
condition: the path exists and is a file

## Grounds

- code: src/claims_ledger/resolve.py § "resolve_pointer" @ec82c16045421ce5a6cb71befe8ddbe6067489ae

## Warrant

resolve_pointer reads the working-tree file through read_document rather than through read_text. read_document answers a decoding error or an OS error with a problem and no text, instead of letting the exception leave the call, so the unreadable file arrives at the same branch a missing file takes and is reported against the pointer that named it.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-09-10T21:49:35-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" @ec82c16045421ce5a6cb71befe8ddbe6067489ae
  artifact: 380802d3237b2e0a79b628ddda818b883cf042b5
  note: propagated from a moved ground
- 2026-09-10T21:49:48-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:f01906eb76fb139642ae98df2065ca95a93dceb22e3ed5ee178f036c9203d30b
  note: read against the working tree after the anchor-by-value branch was added: an unpinned path is still read through read_document and reported rather than raised, and a by-value pointer now takes the same branch; the assertion holds as written.
- 2026-09-11T02:49:32-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:f01906eb76fb139642ae98df2065ca95a93dceb22e3ed5ee178f036c9203d30b
  artifact: sha256:55d28960d1b04ffe2db203a3b19334115b161628741178ffc4ed4882dac5893d
  note: propagated from a moved ground
- 2026-09-11T02:49:51-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:55d28960d1b04ffe2db203a3b19334115b161628741178ffc4ed4882dac5893d
  note: read against the working tree after the by-value branch was moved out of resolve_pointer into resolve_by_value: what remains is the unpinned read from the tree, the pinned read out of git, and the entry and source branches, and the failure messages now write the pin as @<pin> since no by-value anchor reaches them; the assertion holds as written.

- 2026-09-11T21:12:37-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:fc0a18fb75dbff09becb8ca4c1722262b0bde177a4bc084884ee11dcf75a8f5c
  note: re-read after the commit that has a ground pinned at working read from the tree the run reads — the index under the flag, the working tree for a path the index does not hold, and the staged bytes decoded strictly so that an artifact which is not UTF-8 is not resolved where the working-tree read would refuse it. The rule this claim states is untouched and is the one that decided the strict decode.

- 2026-09-11T22:04:31-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:19bcb888815f2f87524700a5797837a53eecd7d27c0e9462981a29caee410876
  note: re-read after the commit answering the fix-review gate on this branch (qe ticket e9b7d35601214a1b). An artifact git was asked for and did not answer is reported on the pointer's own line instead of being read from the working tree. The `working` rule, the strict decode and the section rule are unchanged.
- 2026-12-08T03:30:08-08:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:19bcb888815f2f87524700a5797837a53eecd7d27c0e9462981a29caee410876
  artifact: sha256:53af49fc8815aae9ca8fd96f7fc273d0e784f168a8725b141832808f1d02afb5
  note: propagated from a moved ground

- 2026-12-08T03:30:11-08:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:53af49fc8815aae9ca8fd96f7fc273d0e784f168a8725b141832808f1d02afb5
  note: re-read after #124's CI repair. The only change is the last branch, where a search pointer's missing-fields check now sits in the elif condition rather than nested under it, for ruff's SIM102. No branch this claim is about changed, and nothing follows the elif, so no pointer is judged differently.

## References

- src/claims_ledger/resolve.py · standing · cites-as-live
