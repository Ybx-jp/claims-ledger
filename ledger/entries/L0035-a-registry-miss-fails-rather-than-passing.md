---
id: L0035-a-registry-miss-fails-rather-than-passing
kind: claim
stated: 2026-09-08T02:02:28-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: bca04c8e4618ffaaec6e8bddb6a23b460b447fad272439e1be82ff103e2c890d
---

## Assertion

A source id the registry does not hold makes the pointer or the Backing block that named it fail, saying the check could not run.

## Scope

metric: the outcome for a pointer or Backing block naming an unregistered source
cohort: source pointers and Backing blocks
condition: the registry itself loads

## Grounds

- code: src/claims_ledger/resolve.py § "Sources" @ec82c16045421ce5a6cb71befe8ddbe6067489ae
- code: src/claims_ledger/resolve.py § "resolve_pointer" @ec82c16045421ce5a6cb71befe8ddbe6067489ae
- code: src/claims_ledger/resolve.py § "check_quote" @ec82c16045421ce5a6cb71befe8ddbe6067489ae

## Warrant

Sources.text answers a missing row with a problem rather than with empty text, and both callers treat a problem as a failure and stop: resolve_pointer reports it for a source pointer, and check_quote reports it and returns before a span is matched. A missing row therefore cannot become an empty haystack in which quotes quietly fail to be found, nor a check that silently had nothing to do.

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
  note: read against the working tree after the anchor-by-value branch was added: the source branch is untouched and a registry miss still fails naming the check that could not run; the assertion holds as written.
- 2026-09-11T02:49:32-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:f01906eb76fb139642ae98df2065ca95a93dceb22e3ed5ee178f036c9203d30b
  artifact: sha256:55d28960d1b04ffe2db203a3b19334115b161628741178ffc4ed4882dac5893d
  note: propagated from a moved ground
- 2026-09-11T02:49:51-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:55d28960d1b04ffe2db203a3b19334115b161628741178ffc4ed4882dac5893d
  note: read against the working tree after the by-value branch was moved out of resolve_pointer into resolve_by_value: what remains is the unpinned read from the tree, the pinned read out of git, and the entry and source branches, and the failure messages now write the pin as @<pin> since no by-value anchor reaches them; the assertion holds as written.

- 2026-09-11T19:50:54-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "Sources" =sha256:10b6e2e89ca3151df0f26d542563a1e0be7f6c72ddf21c655f1c4187173c549a
  note: re-read after the commit that has this reader take the source registry from the index when the run was asked for the index. Which registry is read is a new question here; what a row says, and what a missing row does, are unchanged.

- 2026-09-11T21:12:37-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "resolve_pointer" =sha256:fc0a18fb75dbff09becb8ca4c1722262b0bde177a4bc084884ee11dcf75a8f5c
  note: re-read after the commit that has a ground pinned at working read from the tree the run reads — the index under the flag, the working tree for a path the index does not hold, and the staged bytes decoded strictly so that an artifact which is not UTF-8 is not resolved where the working-tree read would refuse it. The rule this claim states is untouched and is the one that decided the strict decode.

- 2026-09-11T22:04:31-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "Sources" =sha256:96e0d8199e6c027a3f2c3838f40301b237366c23c0be0d137303dd06c41e583a
  note: re-read after the commit answering the fix-review gate on this branch (qe ticket e9b7d35601214a1b). A registry git could not hand over now stops the run rather than falling back to the working tree's. Which registry is read under the flag is unchanged.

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
