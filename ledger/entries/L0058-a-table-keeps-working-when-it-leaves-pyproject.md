---
id: L0058-a-table-keeps-working-when-it-leaves-pyproject
kind: claim
stated: 2026-09-08T02:13:07-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: d66df196a758deb8e22b2540d8de9fe52ab0090dcdffbbf5f1f18e1b6a5fbf49
---

## Assertion

A configuration table is read from a standalone file whether its keys sit at the top level or under a tool.claims-ledger table, so a table lifted out of a pyproject.toml keeps working where it lands.

## Scope

metric: whether a standalone configuration file is read under both key layouts
cohort: claims-ledger.toml and .claims-ledger.toml
condition: the file parses as TOML

## Grounds

- code: src/claims_ledger/config.py § "_read_table" @72ad99b4a138640f009ee09b911c741f84776135

## Warrant

_read_table looks for the tool table and falls back to the parsed document itself, so both layouts resolve to the same table. Moving a configuration out of a pyproject.toml is the ordinary way a project's ledger settings grow into their own file, and a reader who copies the table across without unwrapping it gets the configuration they wrote rather than a file that parses and configures nothing.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-12-19T22:58:18-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/config.py § "_read_table" =sha256:6e3e2418af6460867593383c841ef37c8ce5c7ae6d3dd62c822740e00b555b9c
  note: re-read after the commit that fixes issue 160. _read_table still returns the parsed document when the file has no tool.claims-ledger table and the nested table when it has one, so a table written in either layout reads as the configuration it is; what it gained is a refusal of a file that writes keys in both, which is neither of the two layouts this claim is about. Its keys used to be dropped unread, and L0320 states the refusal. The assertion holds as written.

## References

- src/claims_ledger/config.py · standing · cites-as-live
