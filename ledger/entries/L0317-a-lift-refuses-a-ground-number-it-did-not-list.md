---
id: L0317-a-lift-refuses-a-ground-number-it-did-not-list
kind: claim
stated: 2026-12-13T15:06:00-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: 47708f6c8a4a01d17accefae8a8874f84fc7b7508d4555d065f683dbb3e058c6
---

## Assertion

A lift given a ground number outside the grounds it lists, numbered from 1 to their count, writes nothing and exits 2 as a usage error.

## Scope

metric: what a lift does with a `--ground` number that names none of the grounds it lists
cohort: the lift command
condition: `--ground` is 0, negative, or greater than the number of sectioned grounds the entry rests on, with or without `--write`

## Grounds

- code: src/claims_ledger/cli.py § "cmd_lift" =sha256:7f281385db6037dbf219d3d3a4a67c7dcae649835e2bb6b11c4f6133005a59ae
- code: tests/test_passages.py § "test_a_lift_refuses_a_ground_number_it_did_not_list" =sha256:6764f11a77dd65a7dd5d194b035aaee9aa14fa2d64d5d5b2c4b15dc530cf4732
- entry: L0272-a-lift-says-what-it-would-do-before-it-does-it · distinguishes

## Warrant

cmd_lift numbers the sectioned grounds from 1 when it lists them and asks for one with `--ground N`. It now checks that the number given lies in 1 to the count before it reads any file, and otherwise prints the entry, the range and the list to stderr and returns 2. Issue #133 measured the rule this replaces, which indexed the list with `(N or 1) - 1`: 0 and -1 picked out ground 1 and `--write` removed its docstring body at exit 0, and a number past the count raised IndexError, which main reports as a bug in the tool. The test gives 0, -1 and 3 to an entry with two grounds and 2 to an entry with one, each with `--write`, and holds that every source file and the entry are as they were, that stderr names the range and does not call it a bug, and that `--ground 2` on the two-ground entry then lifts the second file and leaves the first alone. L0272 is that a lift without `--write` writes nothing; this one is that a lift with it still writes nothing when the ground it is asked for is not one it listed.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/cli.py · standing · cites-as-live
