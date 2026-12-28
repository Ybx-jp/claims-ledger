---
id: L0130-the-hook-is-not-installed-through-an-escaping-link
kind: claim
stated: 2026-09-08T02:42:36-07:00
author: main
grade: measured
supersedes: none
verbatim_sha: c1b965026bf51ea3271e397e1e89c46e61e164aef3291a0255005014d7c68625
---

## Assertion

The hook is not written through a link that leaves the hooks directory, including when the hooks directory is itself the link.

## Scope

metric: whether the hook write is confined to the hooks directory
cohort: hook installation where nothing occupies the hook path
condition: the link may be at the hook name or one level up

## Grounds

- code: src/claims_ledger/cli.py § "cmd_hook" @a3df5b5b0d1ea7ec0d3cd95ba40a2aaa3d716395

## Warrant

With nothing at the path, cmd_hook asks where the write would land relative to the hooks directory and refuses an answer outside it. A dangling link at the hook name took an executable shell script outside the project at exit 0, naming the in-root path it had not written to; a link at the hooks directory does the same one level up, and the existence test cannot see that one at all. Refusing is the only safe answer, because the file being written is executed by git.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

- 2026-09-11T19:57:19-07:00 · corroborated · grade: measured · author: main
  evidence: code: src/claims_ledger/cli.py § "cmd_hook" =sha256:83e6591b8dc27100bba8c3eb6c269a0823bfa9ae91e9544d9c5a621469dba086
  note: re-read after the commit that gives this installer a `--force`. The containment guard is unchanged and is now asked on the forced path as well, which is what keeps a shared hook shared: the write resolves a symlink before it replaces, so forcing over a link that leaves the hooks directory would rewrite the file at the other end. Measured — the team's file is untouched and the command exits 2. The claim is that the hook is not installed through an escaping link, and it holds on one more path than it did.
- 2026-12-27T22:53:19-08:00 · corroborated · grade: measured · author: cl-master
  evidence: code: src/claims_ledger/cli.py § "cmd_hook" =sha256:d32df31a7c3039ac91319523b37dfa212faa98e84fcd10aaadfe69c52de7410a
  note: re-read after the containment guard was changed for issue #91. Until this change the half of the claim about the hooks directory itself was not kept, and the reading before this one missed it: the guard compared the hook with the hooks directory after following both, so a directory that was the escaping link was its own boundary, and an executable was written outside the repository at exit 0. The directory is now held first to the one that contains it, and the hook then to the directory. Measured both with and without `--force`: exit 2, the link named, nothing written or replaced at the far end; a hooks directory linked to a sibling inside the git directory is still installed into. The assertion stands as written, and the code now keeps all of it.

## References

- src/claims_ledger/cli.py · standing · cites-as-live
