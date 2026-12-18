---
id: L0319-a-rewritten-history-is-diagnosed-at-either-hash-width
kind: claim
stated: 2026-12-17T20:31:09-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: eac4006fa6668fd8bf59a9a435c19e467a664537551c12d84a07cb80a4472d9b
---

## Assertion

A full-width pin whose commit a rewritten history dropped is given the rewritten-history diagnosis in a repository that hashes with sha256 as it is in one that hashes with sha1, and a name wider than the repository's own hash is never given it.

## Scope

metric: which diagnosis an unresolvable bare-hex pin receives, by its width and the repository's object format
cohort: evidence pins of seven to sixty-four hex characters that git has no object for
condition: the repository's object format is sha1 or sha256, and git can be asked which

## Grounds

- code: src/claims_ledger/resolve.py § "OBJECT_NAME" =sha256:c098b8dbf6c13f3fe52ff611da22d14f3c8538f14ed1d1583c80e5ad9ecee6da
- code: src/claims_ledger/resolve.py § "why_not" =sha256:3c296f717d4b930987c733a61e421ad3c17b1cc19daff7fea11f0294dc6f463e
- entry: L0032-a-rewritten-history-is-the-last-reading · distinguishes

## Warrant

OBJECT_NAME admits bare hex up to sixty-four characters, the width of a full object id in a sha256 repository, so a pin written there reaches the readings that follow it. A sixty-four-hex name in a sha1 repository is answered by rev-parse --disambiguate with no candidates, which is what it says of a commit that is gone, so why_not asks the repository its object format before a name wider than forty goes further, and answers anything other than sha256 as a name git cannot resolve here. A format question git could not answer is reported as that. L0032 is about the order in which the readings are ruled out and holds at either width; this entry is about which pins reach them. Measured on 2026-12-17: tests/qe/test_a_diagnosis_names_what_git_established.py::test_a_sha256_pin_a_rewrite_dropped_is_named_a_rewritten_history squashes a sha256 repository's history and passes, and tests/test_git_degradation.py::test_o_a_sixty_four_hex_pin_in_a_sha1_repository_is_not_a_rewritten_history fails when the object-format check is removed.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/resolve.py · standing · cites-as-live
