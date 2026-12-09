---
id: L0316-an-install-refused-for-one-name-writes-none-of-them
kind: claim
stated: 2026-12-08T03:33:28-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: 4302ba7bfea5ba7c2e8090bc129600768d7832f9f21ab33641a49ee886dd5248
---

## Assertion

When any name a harness install would write, or the file that wires its hooks, leads out of the directory it belongs to, the install writes none of them and exits 2.

## Scope

metric: whether a refused install leaves anything written behind it
cohort: every file `harness install` plans for an agent, and that agent's wiring file
condition: one or more of those destinations is reached through a symbolic link that leaves the directory it belongs to

## Grounds

- code: src/claims_ledger/harness.py § "plan" =sha256:dccf727585db21a36302a7de37ccbbe14823a8b688664585be9b35b8525e9397
- code: src/claims_ledger/harness.py § "install" =sha256:9bb345877af297eab28a4ebc923fd754dd2881dbd0e1b855b63368538d9c4a12
- code: src/claims_ledger/cli.py § "cmd_harness" =sha256:f872a9d79fb04efed01b4ccdb812636ced7b5788afdd616f8a825aa22dc5e1fd
- code: tests/test_harness.py § "test_an_install_refused_for_one_name_writes_none_of_them" =sha256:91c2e427e7293064d28e0d9ec1b9ae458d6680e3c16b293dad05dd965329b64a
- entry: L0193-a-write-is-confined-to-the-directory-it-belongs-to · distinguishes

## Warrant

plan composes every destination and writes none of them. install asks leaves_root of every destination plan returns, and of the wiring file against wiring_boundary, before it opens the first one, and returns the refusals alone when there are any, so the write loop is never reached. cmd_harness does not call install_wiring after an install that refused, because the wiring is what arms the hooks and is the half of an install that does harm when the scripts it names were never written; it prints each refusal and that nothing was installed, and exits 2. Issue #121 measured the rule this replaces, which asked containment one file at a time inside the write loop: a hooks directory linked out of the project was refused only after the nine skill files had landed, and the wiring file was then written over the refusal. The test links each of the two names that come last — the hooks directory and the settings file — out of the project, and holds that the only thing under `.claude/` afterwards is the link it planted and that nothing reached the directory it points at. L0193 is the claim that no file is written through such a link; this one is that a refusal of one leaves none of the others written, which L0193 held true of an install that wrote everything else.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/cli.py · standing · cites-as-live
- src/claims_ledger/harness.py · standing · cites-as-live
