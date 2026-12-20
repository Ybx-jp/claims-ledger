---
id: L0320-a-standalone-file-refuses-keys-beside-its-nested-table
kind: claim
stated: 2026-12-19T22:57:17-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: d62d46afefeea188c2a274c2bc719b9fe98b6eb58326efff63de97793eb70b38
---

## Assertion

A standalone configuration file that nests its settings under a tool.claims-ledger table and also carries any other key, at the top level or as a sibling table under tool, is refused with every such key named, rather than read as the nested table alone.

## Scope

metric: the outcome of loading a standalone configuration file that has a tool.claims-ledger table
cohort: claims-ledger.toml and .claims-ledger.toml
condition: the file parses as TOML and carries at least one key outside that table

## Grounds

- code: src/claims_ledger/config.py § "_read_table" =sha256:6e3e2418af6460867593383c841ef37c8ce5c7ae6d3dd62c822740e00b555b9c

## Warrant

_read_table returns the parsed document itself only when it has no tool.claims-ledger table; when it has one, it collects every top-level key other than tool and every key under tool other than claims-ledger, and raises ConfigError naming them before the nested table reaches from_table. Before this, the nested table was returned alone and the rest of the file was read by nothing, so the unknown-key refusal L0003 places in from_table never saw a misspelling written beside the table, and a top-level ledger the file meant was replaced by the default without a word. Measured on 2026-12-19: tests/test_config.py::test_a_key_beside_the_nested_table_is_refused_by_name passes for a known key, a misspelling and a sibling tool table, and all three cases fail when the raise is made unreachable; tests/qe/test_an_unknown_key_is_refused_rather_than_ignored.py::test_top_level_keys_beside_a_tool_table_are_not_dropped, the reproduction of issue 160, passes.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- README.md · standing · cites-as-live
- src/claims_ledger/config.py · standing · cites-as-live
