---
id: L0315-new-writes-the-full-id-of-the-entry-it-supersedes
kind: claim
stated: 2026-12-08T01:58:54-08:00
author: main
grade: measured
supersedes: none
verbatim_sha: 6d8979c20938c06c24bec41eb8186f89c31f5f7ea91fb35fdcaefe95f0d8f924
---

## Assertion

claims-ledger new --supersedes writes into the new entry's supersedes line either none or the full id of an entry the ledger holds: an entry's number alone is written as the full id of the one entry that holds it, and a number no entry holds or two entries share, a full id the ledger does not hold, and a name that is not a number or an id are refused before anything is written.

## Scope

metric: the supersedes line claims-ledger new writes, or its refusal
cohort: every mint given --supersedes, including the default none
condition: the ledger as load_entries reads it at the moment of the mint; whether the named predecessor already carries a superseded verdict is not asked here and stays validate's

## Grounds

- code: src/claims_ledger/authoring.py § "resolve_supersedes" =sha256:f4698cf9f1c9515f8e9b2fbdc0ff6404de6f6595612cf0c760487444f04f225e
- code: src/claims_ledger/authoring.py § "create_entry" =sha256:2d86a60574112e2c86f1f64dbff45ff8ed28c588472d732e26c6b137143055b4
- code: tests/test_new_supersedes.py § "test_a_number_is_written_as_the_full_id_of_the_entry_that_holds_it" =sha256:3547e1c6b1e16e34768865421abaaef4b98c1a68d119ef182c5e2b82474c6dd9
- code: tests/test_new_supersedes.py § "test_a_number_two_entries_share_is_refused_naming_both" =sha256:f926557a223fae15b479853ddf17614c8a5aade77f64af623bb91cdf2bf07bcd
- entry: L0305-a-number-named-by-hand-is-refused-where-the-repository-holds-it · distinguishes

## Warrant

validate reads a supersedes line as none or a key of the id index, so the full id is the only spelling of a predecessor it accepts; claims-ledger 0.0.4 wrote the flag's value unread, and thalamus minted A0317 and A0318 with bare numbers that every checker then rejected until the frontmatter was edited by hand (issue #123). create_entry now passes the value through resolve_supersedes after the ledger is loaded and before the id is allocated or anything is written. That function returns none for none; refuses what matches neither ID_RE nor a letter and four digits; looks the number up in by_number, the same index a marker naming no slug resolves through; returns the name when it is one of the holders; returns the one holder's id when the name is a bare number held once; and otherwise raises AuthoringError naming the holders or saying there are none. The first test ground mints by number and reads the written line back as a key of by_id, the index validate looks it up in, red against the old create_entry; the second builds two entries on one number and sees the mint refused naming both. L0305 is about the number of the entry being minted and this about the entry it replaces: two names on one command, held by different checks.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/authoring.py · standing · cites-as-live
