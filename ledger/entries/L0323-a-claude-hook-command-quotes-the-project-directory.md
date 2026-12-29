---
id: L0323-a-claude-hook-command-quotes-the-project-directory
kind: claim
stated: 2026-12-27T22:59:23-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: cce9b5de12ad318bdb321eb3b20259ef2623801c9848df7adc2d9f837b9311c4
---

## Assertion

Every hook command the installer writes for Claude Code reaches the script it names when a shell runs it with `CLAUDE_PROJECT_DIR` set, whatever whitespace or glob characters the project's path holds.

## Scope

metric: whether `sh -c <command>` executes the installed script the command names
cohort: the four hook commands `wiring_json` renders for the `claude` target
condition: `CLAUDE_PROJECT_DIR` holds the project root and the command is run by a POSIX shell; the other targets' commands are not covered

## Grounds

- code: src/claims_ledger/harness.py § "hook_command_prefix" =sha256:5c59137e1697a396377183f9fed239423f45178bd39a4c113675d58dafa1e6f5
- code: tests/test_harness.py § "test_a_claude_hook_command_reaches_its_script_from_any_project_path" =sha256:69841e764b1f725d31595d01a5f72a7f54fc870e0cb18d41eeb3f1c1ec2fbbea

## Warrant

hook_command_prefix writes the variable inside double quotes, and a double-quoted expansion is neither field-split nor globbed, so the path reaches the shell as one word. Issue #119 measured what the unquoted spelling did: from a project path holding a space the command exited 127 and no hook ran, the merge guard included, while the scripts themselves were installed correctly. The test installs into a path holding two spaces, brackets and an asterisk, replaces each script with one that prints its own path, and runs all four commands through `sh -c`; it requires the paths printed to be the four scripts WIRING names, because an exit code alone cannot tell a hook that had nothing to say from one that was never reached. It is red against the unquoted prefix.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/harness.py · standing · cites-as-live
