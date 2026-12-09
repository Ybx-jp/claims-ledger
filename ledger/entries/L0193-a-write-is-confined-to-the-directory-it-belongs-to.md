---
id: L0193-a-write-is-confined-to-the-directory-it-belongs-to
kind: claim
stated: 2026-09-08T22:33:12-07:00
author: main
grade: measured
supersedes: L0183-the-harness-is-not-installed-through-an-escaping-link
verbatim_change: the confinement question is asked against the directory each name belongs to, rather than against the project root alone, because one file the install writes is not in the project
verbatim_sha: 01e0285676f89114c88a2fa52cfc18884bda0d9dbb01d6e8e51b3a891972bff4
---

## Assertion

Every name an install is about to write is asked where it really leads, against the directory that name belongs to, and nothing is written through a link that leaves it.

## Scope

metric: whether a write's destination is confined to the directory it belongs to
cohort: every file an install writes, under every agent
condition: any component of a destination may be a symbolic link the project does not control, and one destination is not under the project at all

## Grounds

- code: src/claims_ledger/harness.py § "install" @922d6cec6ce535b84b13f651c01225b8242d5ca8
- code: src/claims_ledger/harness.py § "install_wiring" @922d6cec6ce535b84b13f651c01225b8242d5ca8

## Warrant

The skills and the scripts are confined to the project root; the wiring file is confined to the directory it lives in, which for codex is its configuration home rather than anything under the project. Both ask the same containment question through the same test rather than through a second one that could drift from it — the question `hook --install` asks of the hooks directory version control names, which is likewise not in the project. A link planted at any of these paths would otherwise take a file elsewhere while the report named the path it was never written to.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-12-08T03:40:00-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/harness.py § "install" =sha256:9bb345877af297eab28a4ebc923fd754dd2881dbd0e1b855b63368538d9c4a12
  note: re-read after containment moved ahead of the write loop (issue #121). Every planned name is still asked leaves_root against the project root, now all of them before the first write rather than each at its own, and none is written through a link that leaves it.
- 2026-12-08T03:40:00-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/harness.py § "install_wiring" =sha256:87e64c1277f2455b550bf2a3f01b668365d4e35d140d16790dd4eded28f8e1b6
  note: re-read after the directory this section asks the wiring file's containment against moved into wiring_boundary, which answers it exactly as before — codex's configuration home, the project root otherwise — and is asked by install too, ahead of every write (issue #121). Nothing is written through a link that leaves that directory.

## References

- src/claims_ledger/harness.py · standing · cites-as-live
