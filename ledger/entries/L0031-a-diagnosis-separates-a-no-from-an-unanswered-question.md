---
id: L0031-a-diagnosis-separates-a-no-from-an-unanswered-question
kind: claim
stated: 2026-09-08T02:02:27-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: 4b99a8342ab5e19dfc490613a856538b3d32779b4ab52cbd105a096e062f1f3c
---

## Assertion

Every git question the failed-pointer diagnosis asks reports a negative answer and an unanswerable question as different outcomes, so no part of the diagnosis states as established what git declined to answer.

## Scope

metric: whether each git invocation in the diagnosis distinguishes a non-zero answer from a failure to run
cohort: evidence pointers that did not resolve
condition: git may be broken in one subcommand while the repository-level check passes

## Grounds

- code: src/claims_ledger/resolve.py § "why_not" @ec82c16045421ce5a6cb71befe8ddbe6067489ae

## Warrant

why_not reaches git through git_call, which carries the exit code and the reason separately, and it tests whether the code is absent before drawing any conclusion from a non-zero result. What it refuses to use is git()'s folding of the two into one None. The unasked gate in run asks rev-parse --git-dir and nothing more, so a git that answers there and fails in show reaches this function; a diagnosis built on the folded answer would tell a reader that a healthy commit lacks a path it has.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-09-20T18:08:44-07:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "why_not" @ec82c16045421ce5a6cb71befe8ddbe6067489ae
  artifact: sha256:c83756cbb8de1bd35d7b459aad0f1ed0181c70be336d0a51754135b6a73b9368
  note: propagated from a moved ground

- 2026-09-20T18:08:58-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/resolve.py § "why_not" =sha256:c83756cbb8de1bd35d7b459aad0f1ed0181c70be336d0a51754135b6a73b9368
  note: `why_not` gained nothing and lost nothing in its reasoning: the branch this entry is about still distinguishes the commit git has never heard of from the one it cannot read. What moved is the sentence that ends the squashed-history message, which now names the installed copy of `docs/OPERATING.md` where there is one instead of a relative path an installed reader has no root for.
- 2026-12-17T20:31:32-08:00 · contested · grade: measured · author: propagation
  evidence: code: src/claims_ledger/resolve.py § "why_not" =sha256:c83756cbb8de1bd35d7b459aad0f1ed0181c70be336d0a51754135b6a73b9368
  artifact: sha256:3c296f717d4b930987c733a61e421ad3c17b1cc19daff7fea11f0294dc6f463e
  note: propagated from a moved ground

- 2026-12-17T20:32:10-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/resolve.py § "why_not" =sha256:3c296f717d4b930987c733a61e421ad3c17b1cc19daff7fea11f0294dc6f463e
  note: Re-read after #151 added a question to why_not: a pin wider than forty hex asks git the repository's object format. That question goes through git_call like the others, and an unanswered one is reported as git could not be asked rather than read as a format, so the separation this entry asserts holds over the new branch.

## References

- src/claims_ledger/resolve.py · standing · cites-as-live
