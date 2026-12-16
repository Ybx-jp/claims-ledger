---
id: L0318-init-writes-the-configuration-it-is-named
kind: claim
stated: 2026-12-15T21:37:29-08:00
author: cl-master
grade: measured
supersedes: none
verbatim_sha: 7c495f985bda46b06bf51ebe0ec1e64f5edcbbd51c309b249ebb430dad751f62
---

## Assertion

When the configuration file is named with the global option, the scaffolder writes that file, with the project root defaulting to its directory as every other command defaults it, or exits 2 having written nothing.

## Scope

metric: whether the file the scaffolder reports writing is the file the option named, so that the next command given the same options opens it
cohort: the scaffold command run with the configuration option, with and without an explicit root
condition: the named file is a pyproject.toml, lies outside the project root, or is an ordinary path under it

## Grounds

- code: src/claims_ledger/cli.py § "init_targets" =sha256:24436a2eb1b6a56a3781cb9f3e13eda9788977caf12954450318750d7791fa76
- code: src/claims_ledger/cli.py § "cmd_init" =sha256:7f3bb2490eac107e38db604a9320752222d78132ca4d25056eb2049e9097b914
- code: tests/test_cli.py § "test_init_writes_the_configuration_it_is_named" =sha256:426ed56d118d88d10965df7c2be6e94f6cbf5911edb13a46b6c54407bf294aa6
- code: tests/test_cli.py § "test_init_named_a_configuration_it_cannot_write_writes_nothing" =sha256:8c99ac81aa28f7c1e6e03a3e11350f8fbb404d91a66a5c6750ac2a073c42020c
- entry: L0126-init-asks-the-containment-question-of-every-name-it-writes · distinguishes

## Warrant

init_targets returns the file the option names as the configuration to write, with its directory resolved and its own name left for the containment question, and returns as the root the explicit root when one is given and that file's directory otherwise, which is the root load_config gives a named file. cmd_init writes the configuration there, creating its directory, and prints the next commands with the options that reach it. It refuses with exit 2, before anything is written, a pyproject.toml, which it would otherwise write over whole with a standalone table, and a file outside the root it scaffolds. Issue #140 measured the rule this replaces: init wrote the root's claims-ledger.toml whatever the option named, exited 0, and the next command given the same option failed with no configuration file. The first test runs init with the option, with and without a root, and holds that the named file exists, the default does not, and status run with the same options exits 0; the second holds that each refusal leaves the temporary directory as it found it. L0126 is that each name the scaffolder writes is asked whether it leads outside the root through a link; this one is which name the configuration is, and that a configuration named outside the root is refused as a path rather than followed as a link.

## Backing

none

<!-- APPEND BELOW THIS LINE ONLY -->

## Verdicts

## References

- src/claims_ledger/cli.py · standing · cites-as-live
