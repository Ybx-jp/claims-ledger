---
id: L0321-a-write-creates-its-temporary-file-and-never-opens-one
kind: claim
stated: 2026-12-27T22:48:59-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: 5dd3404f5324459c155770335454f12cbd50c1bb6419d118a1ad10675f2e048c
---

## Assertion

The temporary file a write goes through is one that write created: a name that already exists, whether as a file or as a link, is refused rather than opened, and the name is drawn at random for each write.

## Scope

metric: whether a write can send its bytes through something already standing at its temporary name
cohort: every write that lands through the temporary-file funnel
condition: the directory the target is in may already hold a file or a link at any name

## Grounds

- code: src/claims_ledger/schema.py § "write_bytes_atomically" =sha256:eb1421e42b2df8b74207019d0fc5ceb7826462562b15f699d61b9b120ff94a88
- code: tests/test_write_paths.py § "test_the_temporary_file_is_created_and_never_opened_where_one_already_is" =sha256:fba88d8da75cd9acb2084547a2e33c9d1ef1b9af4365db2ec6345c3b2195488a
- code: tests/test_write_paths.py § "test_each_write_draws_its_own_temporary_name" =sha256:387ac18c0504c56cff56b310430d1ddfa7c562c033693c02a5ceb004a6c45fdd
- entry: L0147-every-write-lands-through-a-temporary-file-and-a-replace · distinguishes
- entry: L0148-a-write-resolves-a-symlink-before-it-replaces · distinguishes

## Warrant

write_bytes_atomically opens its temporary file for exclusive creation, which fails on any name that is present and does not follow a link to find out, and it opens it before the block that cleans up, so a refused name is left as it was found. The name carries sixteen random hexadecimal digits. Issue #89 measured what it replaced: a name built from the target and the process id, opened for truncation, so a link planted there took the bytes to a file outside the project root and the replace then installed that link as the entry. Asking where the target leads does not settle this, because the temporary name is a second path the caller never sees. Exclusive creation alone would be enough for confinement; the random name is what keeps a file left by a killed run from refusing a later one that draws the same process id. The first test fixes the random part and plants a link to an existing file, a link to nothing and a plain file, and each is refused with the target and the planted name unchanged; the second records that two writes in one process use two names and leave neither behind. Each was red with its half of the change taken out.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/schema.py · standing · cites-as-live
