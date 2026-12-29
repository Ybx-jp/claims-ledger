"""The shipped agent harness, and what `claims-ledger harness install` promises about it.

The hooks and skills are package data now rather than an example somebody copies, so what
holds them is the same thing that holds the checkers: a test per promise. The install
writes into a project's own directories, and every one of these is about not damaging
something a person put there.
"""

import contextlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess

import pytest

from claims_ledger import cli, harness

AGENTS = sorted(harness.TARGETS)


@pytest.fixture(autouse=True)
def throwaway_codex_home(tmp_path, monkeypatch):
    """codex's wiring is not in the project, so the suite must never reach the real one."""
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))


def install(root, *args):
    return cli.main(["--root", str(root), "harness", "install", *args])


def test_every_agent_gets_every_skill_with_its_reference_directory(tmp_path):
    for agent in AGENTS:
        root = tmp_path / agent
        root.mkdir()
        assert install(root, "--agent", agent) == 0
        target = harness.TARGETS[agent]
        for name in harness.skill_names():
            entry = root / target.skills / name / "SKILL.md"
            assert entry.is_file(), entry
            assert entry.read_text(encoding="utf-8").strip()
            reference = root / target.skills / name / "reference"
            assert sorted(p.name for p in reference.glob("*.md")) == sorted(
                p.name for p in (harness.SKILLS / name / "reference").glob("*.md")
            )


def test_a_skill_installs_as_the_same_file_under_every_agent(tmp_path):
    """One skill, not one per agent: only the directory it lands in differs."""
    shipped = (harness.SKILLS / "repair-a-drifted-pin" / "SKILL.md").read_bytes()
    for agent in AGENTS:
        root = tmp_path / agent
        root.mkdir()
        assert install(root, "--agent", agent) == 0
        target = harness.TARGETS[agent]
        assert (root / target.skills / "repair-a-drifted-pin" / "SKILL.md").read_bytes() == shipped


def test_every_agent_gets_the_hooks_and_a_wiring_file_naming_them(tmp_path):
    for agent in AGENTS:
        root = tmp_path / agent
        root.mkdir()
        assert install(root, "--agent", agent) == 0
        target = harness.TARGETS[agent]
        assert (root / target.hooks / "merge-guard.sh").is_file()
        wiring = harness.wiring_path(target, root)
        assert "pin-guard.sh" in wiring.read_text(encoding="utf-8")


def test_each_agent_is_wired_in_the_file_and_the_schema_it_reads(tmp_path):
    """Cursor and codex declare hooks in `hooks.json`, and only one of the two shares
    Claude Code's schema. Measured against the shipped CLIs rather than assumed."""
    for agent in ("claude", "codex"):
        root = tmp_path / agent
        root.mkdir()
        assert install(root, "--agent", agent) == 0
        wiring = json.loads(harness.wiring_path(harness.TARGETS[agent], root).read_text("utf-8"))
        assert sorted(wiring["hooks"]) == ["PostToolUse", "PreToolUse", "SessionStart"]
        # matcher groups, and the edit matcher names codex's editor as well
        assert wiring["hooks"]["PostToolUse"][0]["matcher"] == "Edit|Write|MultiEdit|apply_patch"
        assert len(wiring["hooks"]["PostToolUse"][0]["hooks"]) == 2

    root = tmp_path / "cursor"
    root.mkdir()
    assert install(root, "--agent", "cursor") == 0
    wiring = json.loads((root / ".cursor" / "hooks.json").read_text(encoding="utf-8"))
    assert wiring["version"] == 1
    # Cursor's own event names, and a flat list per event rather than matcher groups.
    assert sorted(wiring["hooks"]) == ["beforeShellExecution", "postToolUse", "sessionStart"]
    assert [h["command"] for h in wiring["hooks"]["postToolUse"]] == [
        "./.cursor/hooks/pin-guard.sh",
        "./.cursor/hooks/status-guard.sh",
    ]


def test_codex_is_wired_where_codex_reads_and_nowhere_in_the_project(tmp_path):
    """`$CODEX_HOME/hooks.json` is the only file codex loads hooks from: a project-level
    `.codex/hooks.json` is not discovered, so writing one would arm nothing."""
    root = tmp_path / "project"
    root.mkdir()
    assert install(root, "--agent", "codex") == 0
    assert not (root / ".codex" / "hooks.json").exists()
    wiring = harness.wiring_path(harness.TARGETS["codex"], root)
    assert wiring == pathlib.Path(os.environ["CODEX_HOME"]) / "hooks.json"
    # One file for every project on the machine, and codex resolves a relative command
    # against the session's cwd, so the commands in it are absolute.
    text = wiring.read_text(encoding="utf-8")
    assert str(root / ".codex" / "hooks" / "pin-guard.sh") in text


def test_no_hooks_writes_the_skills_only(tmp_path):
    """For a project running the shipped hooks from where they already are."""
    assert install(tmp_path, "--agent", "claude", "--no-hooks") == 0
    assert (tmp_path / ".claude" / "skills").is_dir()
    assert not (tmp_path / ".claude" / "hooks").exists()


def test_the_hooks_are_installed_executable_where_the_agent_runs_them(tmp_path):
    assert install(tmp_path, "--agent", "claude") == 0
    hooks = tmp_path / ".claude" / "hooks"
    assert (hooks / "merge-guard.cases").is_file()  # the guard's committed verdicts
    for script in hooks.glob("*.sh"):
        assert stat.S_IMODE(script.stat().st_mode) & 0o111 == 0o111, script


def test_the_wiring_file_is_written_when_the_project_has_none(tmp_path, capsys):
    assert install(tmp_path, "--agent", "claude") == 0
    settings = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [
        hook["command"]
        for event in settings["hooks"].values()
        for matcher in event
        for hook in matcher["hooks"]
    ]
    assert commands == [
        '"$CLAUDE_PROJECT_DIR"/.claude/hooks/ledger-orientation.sh',
        '"$CLAUDE_PROJECT_DIR"/.claude/hooks/merge-guard.sh',
        '"$CLAUDE_PROJECT_DIR"/.claude/hooks/pin-guard.sh',
        '"$CLAUDE_PROJECT_DIR"/.claude/hooks/status-guard.sh',
    ]


def test_a_claude_hook_command_reaches_its_script_from_any_project_path(tmp_path):
    """Claude Code hands each command to a shell with the variable set, so every command is
    run that way, from a path holding a space and a glob character. Each script is replaced
    by one that prints its own path: a hook that exits 0 having said nothing would otherwise
    read the same as a hook that was reached."""
    root = tmp_path / "my  [project] *"
    root.mkdir()
    assert install(root, "--agent", "claude") == 0
    hooks = root / ".claude" / "hooks"
    for script in hooks.glob("*.sh"):
        script.write_text('#!/bin/sh\nprintf %s "$0"\n', encoding="utf-8")
    settings = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [
        hook["command"]
        for event in settings["hooks"].values()
        for matcher in event
        for hook in matcher["hooks"]
    ]
    reached = []
    for command in commands:
        run = subprocess.run(
            ["sh", "-c", command],
            env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)),
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 0, run.stderr
        reached.append(run.stdout)
    assert reached == [str(hooks / script) for *_, script in harness.WIRING]


def test_a_settings_file_that_is_already_there_is_printed_to_and_never_edited(tmp_path, capsys):
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    mine = '{\n  "permissions": {"allow": ["Bash(git status)"]}\n}\n'
    settings.write_text(mine, encoding="utf-8")

    assert install(tmp_path, "--agent", "claude") == 1
    assert settings.read_text(encoding="utf-8") == mine
    printed = capsys.readouterr()
    assert "is not edited by this command" in printed.err
    assert "pin-guard.sh" in printed.out


def test_a_file_that_differs_is_left_alone_and_the_exit_says_so(tmp_path, capsys):
    assert install(tmp_path, "--agent", "claude") == 0
    guard = tmp_path / ".claude" / "hooks" / "merge-guard.sh"
    guard.write_text("# mine now\n", encoding="utf-8")

    assert install(tmp_path, "--agent", "claude") == 1
    assert guard.read_text(encoding="utf-8") == "# mine now\n"
    assert "left alone" in capsys.readouterr().err

    assert install(tmp_path, "--agent", "claude", "--force") == 0
    assert "permissionDecision" in guard.read_text(encoding="utf-8")


def test_an_install_that_changed_nothing_exits_zero(tmp_path, capsys):
    assert install(tmp_path, "--agent", "claude") == 0
    capsys.readouterr()
    assert install(tmp_path, "--agent", "claude") == 0
    out = capsys.readouterr().out
    assert "wrote" not in out
    assert (
        out.count("present") == len(harness.plan(harness.TARGETS["claude"], tmp_path)) + 1
    )  # the settings file, which already names these hooks


def test_nothing_is_written_through_a_link_that_leaves_the_project(tmp_path, capsys):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "project"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / "hooks").symlink_to(outside)

    assert install(root, "--agent", "claude") == 2
    assert not list(outside.iterdir())
    assert "outside the project" in capsys.readouterr().err


@pytest.mark.parametrize("linked", ["hooks", "settings.json"])
def test_an_install_refused_for_one_name_writes_none_of_them(tmp_path, capsys, linked):
    """Every name is asked where it leads before the first lands, the wiring file with them.

    The hooks directory is the last of the plan and the wiring file comes after it, so each
    is a name found only once everything before it had been written, while the refusal was
    asked one file at a time inside the write loop.
    """
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "project"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / linked).symlink_to(outside / linked)

    assert install(root, "--agent", "claude") == 2
    err = capsys.readouterr().err
    assert f"left alone .claude/{linked}" in err and "(outside the project, at" in err
    assert "nothing was installed" in err
    assert sorted(p.name for p in (root / ".claude").iterdir()) == [linked]
    assert not list(outside.iterdir())


def test_an_install_refused_for_one_name_reports_only_the_refusal(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "project"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / "hooks").symlink_to(outside)
    target = harness.TARGETS["claude"]

    refused = harness.install(target, root)
    hooks = {path for path, _data, _mode in harness.plan(target, root)} - {
        path for path, _data, _mode in harness.plan(target, root, hooks=False)
    }
    assert {item.path for item in refused} == hooks
    assert all(item.state.startswith("outside the project") for item in refused)


def test_the_installer_needs_no_ledger(tmp_path):
    """Installing the harness is a thing to do before `init`, not after it."""
    assert not (tmp_path / "claims-ledger.toml").exists()
    assert install(tmp_path, "--agent", "claude") == 0


def test_list_prints_a_row_for_every_agent(capsys):
    assert cli.main(["harness", "list"]) == 0
    out = capsys.readouterr().out
    for agent in AGENTS:
        assert agent in out


@pytest.mark.parametrize("script", sorted(p.name for p in harness.HOOKS.glob("*.sh")))
def test_no_hook_script_counts_directories_to_the_project_root(script):
    """The same file runs from inside the package and from a project's own hook directory,
    so a fixed `..` count would guard the wrong tree from one of them."""
    text = (harness.HOOKS / script).read_text(encoding="utf-8")
    if "project_root" not in text:
        pytest.skip(f"{script} needs no project root")
    assert 'cd -- "$here/../.."' not in text
    assert "CLAIMS_LEDGER_PROJECT_DIR" in text


def test_the_shipped_resources_are_beside_the_package(tmp_path):
    """What a wheel carries is what these paths name, so they are asserted rather than
    assumed: an install from a wheel with no `resources/` in it would write nothing and
    say it had."""
    assert (harness.HOOKS / "merge-guard.sh").is_file()
    assert harness.skill_names() == [
        "choosing-a-citation-act",
        "repair-a-drifted-pin",
        "tagging-prose-with-claims",
    ]
    assert os.path.samefile(harness.RESOURCES.parent, os.path.dirname(cli.__file__))


def test_an_install_with_nothing_to_install_refuses(tmp_path, monkeypatch, capsys):
    """A package that carries no resources writes nothing, and must not report success."""
    empty = tmp_path / "empty-resources"
    (empty / "agent-skills").mkdir(parents=True)
    (empty / "agent-harness").mkdir()
    monkeypatch.setattr(harness, "RESOURCES", empty)
    monkeypatch.setattr(harness, "SKILLS", empty / "agent-skills")
    monkeypatch.setattr(harness, "HOOKS", empty / "agent-harness")

    root = tmp_path / "project"
    root.mkdir()
    assert install(root, "--agent", "claude") == 2
    assert "carries no skills" in capsys.readouterr().err
    assert not (root / ".claude").exists()


def test_no_symlink_in_the_repository_reaches_into_the_package(repository):
    """A symlink out of `.claude/` into `src/` silently empties the distribution.

    hatchling follows it, counts each file as seen at a path no `include` covers, and
    drops the real one from the wheel and the sdist with no error at all. The skills were
    symlinked that way and shipped as nothing; `.claude/skills/` is a local install now,
    and this is what stops the shortcut coming back.
    """
    package = (repository / "src" / "claims_ledger").resolve()
    for path in repository.rglob("*"):
        if not path.is_symlink() or ".git/" in str(path) or "/worktrees/" in str(path):
            continue
        resolved = (path.parent / os.readlink(path)).resolve()
        assert package not in resolved.parents and resolved != package, path


def test_a_built_distribution_carries_every_shipped_resource(tmp_path, repository):
    """What the wheel holds is what an installed copy can write, so it is measured."""
    build = pytest.importorskip("hatchling.build")
    shipped = {
        str(p.relative_to(repository / "src"))
        for p in (harness.RESOURCES).rglob("*")
        if p.is_file()
    }
    cwd = os.getcwd()
    os.chdir(repository)
    try:
        name = build.build_wheel(str(tmp_path))
    finally:
        os.chdir(cwd)
    import zipfile

    with zipfile.ZipFile(tmp_path / name) as wheel:
        carried = {n for n in wheel.namelist() if "/resources/" in n}
    assert {n for n in shipped} == carried


def test_a_guard_answers_in_the_dialect_it_was_called_in():
    """One script, three harnesses: the payload says which, and the answer matches it.

    Claude Code and codex send `hook_event_name` and read a decision under
    `hookSpecificOutput`; Cursor sends a top-level `command` and reads a top-level
    `permission`. A refusal in the wrong shape is not a refusal.
    """
    if shutil.which("jq") is None:
        pytest.skip("the hooks parse their payload with jq")
    guard = str(harness.HOOKS / "merge-guard.sh")

    def answer(payload):
        done = subprocess.run(
            ["bash", guard], input=json.dumps(payload), text=True, capture_output=True, check=False
        )
        return json.loads(done.stdout) if done.stdout.strip() else {}

    claude = answer(
        {"hook_event_name": "PreToolUse", "tool_input": {"command": "git merge --squash x"}}
    )
    assert claude["hookSpecificOutput"]["permissionDecision"] == "deny"

    cursor = answer({"conversation_id": "c1", "command": "git merge --squash x"})
    assert cursor["permission"] == "deny"
    assert cursor["user_message"] == cursor["agent_message"]

    assert answer({"conversation_id": "c1", "command": "git merge --no-ff x"}) == {}


def test_a_guard_reads_the_whole_command_however_much_follows_the_match():
    """`printf | grep -q` under `pipefail` reads as no match whenever more than a pipe
    buffer follows the matching line: `grep` exits at the match, the writer dies of SIGPIPE,
    and the pipeline's status is the writer's. Measured before the fix, both rewriting
    merges below were allowed with 200 KB of further lines behind them."""
    if shutil.which("jq") is None:
        pytest.skip("the hooks parse their payload with jq")
    guard = str(harness.HOOKS / "merge-guard.sh")
    tail = "echo a line after the merge\n" * 8000
    assert len(tail) > 200_000

    for merge in ("gh pr merge 13 --squash", "git merge --squash feature"):
        payload = {"hook_event_name": "PreToolUse", "tool_input": {"command": f"{merge}\n{tail}"}}
        done = subprocess.run(
            ["bash", guard], input=json.dumps(payload), text=True, capture_output=True, check=False
        )
        assert done.stdout.strip(), f"{merge} was allowed with {len(tail)} bytes behind it"
        assert json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_a_merge_the_package_refuses_is_refused_however_much_follows_it(tmp_path):
    """The guard's third test, the one that hands an ordinary `git merge <branch>` to
    `renumber --on-merge`, went through the same pipe as the other two and nothing drove it
    with bulk behind the match: put back on the pipe, the merge was allowed with 200 KB
    behind it while the suite stayed green. The interpreter here is a stand-in whose
    `renumber` refuses, so the verdict is the guard's reading of the command alone."""
    if shutil.which("jq") is None or shutil.which("git") is None:
        pytest.skip("the guard parses its payload with jq and asks git for the branch")
    guard = str(harness.HOOKS / "merge-guard.sh")
    tail = "echo a line after the merge\n" * 8000
    assert len(tail) > 200_000

    root = tmp_path / "project"
    (root / ".venv" / "bin").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null"]
    subprocess.run(
        ["git", "-C", str(root), *identity, "commit", "-q", "--allow-empty", "-m", "root"],
        check=True,
    )
    interpreter = root / ".venv" / "bin" / "python"
    # `-c 'import claims_ledger'` is how the guard picks an interpreter; `-m` is the run.
    interpreter.write_text(
        '#!/bin/bash\n[ "$1" = -m ] && { echo "the stand-in refuses this merge"; exit 1; }\n'
        "exit 0\n",
        encoding="utf-8",
    )
    interpreter.chmod(0o755)
    env = {**os.environ, "CLAIMS_LEDGER_PROJECT_DIR": str(root)}

    for command in ("git merge feature", f"git merge feature\n{tail}"):
        payload = {"hook_event_name": "PreToolUse", "tool_input": {"command": command}}
        done = subprocess.run(
            ["bash", guard],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )
        behind = len(command) - len("git merge feature")
        assert done.stdout.strip(), f"the merge was allowed with {behind} bytes behind it"
        answer = json.loads(done.stdout)["hookSpecificOutput"]
        assert answer["permissionDecision"] == "deny"
        assert "the stand-in refuses" in answer["permissionDecisionReason"]


def test_no_shipped_script_tests_its_input_through_a_pipe_into_a_quiet_grep():
    """Each of the four sites #73 changed has a test that drives it with bulk behind the
    match, and a fifth written tomorrow would have none, so the shape itself is refused
    wherever the package ships shell. The matcher is shown every spelling of the shape
    first, the two that shipped among them, so a clean scan cannot come from a pattern that
    sees nothing: the first version of this scan missed `egrep -q`, a pipe at the end of a
    line, `LC_ALL=C grep -q` and `grep -m1`, measured by the `qe` fix-review round. `grep -c`
    and `grep >/dev/null` read their whole input and are not the shape; nor is a pipe into
    `head`, `awk … exit` or `sed q`, which stop early too and which this scan does not read.
    A comment or a quoted string that spells the shape after code on the same line is read as
    the shape; that errs toward a refusal, which a reword answers. The second round found
    the scan blind to the grep behind a wrapper — `{ grep -q; }`, `( grep -q )`, `\\grep`,
    `"grep"`, `env`, `timeout 5`, the hooks' own `bounded` — to `--qui`, which getopt takes
    for `--quiet`, and to `grep -l`, which stops at the first match as well; and a comment
    ending in `|` or `\\` swallowed the line under it. The fourth found it blind to `--si`,
    `--m=1`, a quoted `"-q"` and `-5q`. So whatever is between the pipe and
    the grep is allowed, short of an operator, and comments are dropped before lines are
    joined. A comment *between* the pipe and the grep, on a line of its own, is not read.
    """
    # Written inside the test so that the rule and the span an entry pins are the same text.
    grep_word = r"""(?:'[^']*'|"(?:\\.|[^"\\])*"|[^|;&\n'"])"""
    # A word of the grep's arguments: a quoted string, which may hold `|` or `;`, or anything
    # that is not an operator. Between the pipe, which may be `|&`, and the grep, which may be
    # `egrep`/`fgrep`, a path to one, quoted or escaped, anything that is not an operator: an
    # assignment, `command`, `env`, `timeout 5`, a brace or a subshell. What makes it stop
    # early is `-q`, `-l` or `-L` in any cluster, digits included and quoted or not, a match
    # count `-m1`, or any abbreviation of `--quiet`, `--silent`, `--max-count` or
    # `--files-with(out)-matches`. GNU grep has no other long option that begins with `s` or
    # `m`, so `--s` and `--m` are read as the abbreviations they are.
    stops_at_a_match = re.compile(
        r"\|&?[^|;&\n]*?(?<![\w-])\\?[\"']?(?:\S*/)?[ef]?grep\b[\"']?"
        + grep_word
        + r"*?\s[\"']?(?:-[a-zA-Z0-9]*[qmlL][a-zA-Z0-9]*|--(?:q|s|m|files-with)[a-z-]*)(?:\b|=)"
    )

    def piped_quiet_greps(text):
        """The lines of a shell script that pipe into a `grep` that stops at its first match,
        continuations joined and comments dropped, so a wrapped command is read as the one
        command it is. A line ending in `|` continues without a backslash, so it is joined too."""
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        joined = re.sub(r"\\\n\s*", " ", code)
        joined = re.sub(r"(\|&?)[ \t]*\n\s*", r"\1 ", joined)
        return [line.strip() for line in joined.splitlines() if stops_at_a_match.search(line)]

    stops_early = [
        """if ! printf '%s' "$x" | grep -q 'clean'; then""",
        """if printf '%s' "$cmd" | grep -qE \\\n  "pattern"; then""",
        """if printf '%s' "$x" | grep -Eq 'a'; then""",
        """if printf '%s' "$x" | grep --quiet a; then""",
        """if printf '%s' "$x" | grep --silent a; then""",
        """if printf '%s' "$x" | egrep -q a; then""",
        """if printf '%s' "$x" | fgrep -q a; then""",
        """if printf '%s' "$x" \\\n  | grep -q a; then""",
        """if printf '%s' "$x" |\n  grep -q a; then""",
        """if printf '%s' "$x" |& grep -q a; then""",
        """if printf '%s' "$x" | LC_ALL=C grep -q a; then""",
        """if printf '%s' "$x" | command grep -q a; then""",
        """if printf '%s' "$x" | /usr/bin/grep -q a; then""",
        """if printf '%s' "$x" | grep -E 'a|b' -q; then""",
        """if printf '%s' "$x" | grep -e 'a;b' -q; then""",
        """if [ -n "$(printf '%s' "$x" | grep -m1 a)" ]; then""",
        """hit=$(printf '%s' "$x" | grep --max-count=1 a) || exit 0""",
        """if printf '%s' "$x" | { grep -qF a; }; then""",
        """if printf '%s' "$x" | ( grep -qF a ); then""",
        """if printf '%s' "$x" | \\grep -qF a; then""",
        """if printf '%s' "$x" | "grep" -qF a; then""",
        """if printf '%s' "$x" | timeout 5 grep -qF a; then""",
        """if printf '%s' "$x" | bounded grep -qF a; then""",
        """if printf '%s' "$x" | env grep -q a; then""",
        """if printf '%s' "$x" | grep --qui a; then""",
        """hit=$(printf '%s' "$x" | grep -l a)""",
        """# a comment ending in a pipe |\nif printf '%s' "$x" | grep -qF a; then""",
        """# a comment ending in a backslash \\\nif printf '%s' "$x" | grep -qF a; then""",
        """if printf '%s' "$x" | grep --si a; then""",
        """if printf '%s' "$x" | grep --s a; then""",
        """hit=$(printf '%s' "$x" | grep --m=1 a)""",
        """hit=$(printf '%s' "$x" | grep --ma=1 a)""",
        """if printf '%s' "$x" | grep "-q" a; then""",
        """if printf '%s' "$x" | grep '-qF' a; then""",
        """if printf '%s' "$x" | grep -5q a; then""",
    ]
    reads_it_all = [
        """if grep -qE "pattern" <<< "$cmd"; then""",
        """hit=$(printf '%s\\n' "$x" | grep -F 'word' || true)""",
        """n=$(printf '%s' "$x" | grep -c a)""",
        """if printf '%s' "$x" | grep a >/dev/null; then""",
        """grep -qxF "$k" "$f" """,
    ]
    assert [shape for shape in stops_early if not piped_quiet_greps(shape)] == []
    assert [shape for shape in reads_it_all if piped_quiet_greps(shape)] == []

    scripts = sorted(harness.RESOURCES.rglob("*.sh"))
    assert {p.name for p in scripts} >= {"merge-guard.sh", "pin-guard.sh", "status-guard.sh"}
    found = {p.name: piped_quiet_greps(p.read_text(encoding="utf-8")) for p in scripts}
    found["HOOK_TEMPLATE"] = piped_quiet_greps(cli.HOOK_TEMPLATE)
    assert {name: lines for name, lines in found.items() if lines} == {}


def test_the_pin_guard_reads_the_whole_report_however_much_follows_the_summary(tmp_path):
    """The pin guard's test runs the other way round from the merge guard's: it asks whether
    the report is clean, so a pipe that loses the match turns a clean report into drift.
    `freshness` prints its summary last, so nothing it writes today puts a pipe buffer behind
    it, and the interpreter here is a stand-in that does. Measured before the fix, a clean
    summary with 100 KB behind it was reported as a drifted pin."""
    if shutil.which("jq") is None:
        pytest.skip("the hooks parse their payload with jq")
    guard = str(harness.HOOKS / "pin-guard.sh")
    # More than a pipe buffer, and less than the 128 KB Linux takes as one argument: the guard
    # hands its report to `jq --arg`, and past that it says nothing at all (#77).
    tail = "a line after the summary\n" * 4000
    assert 65_536 < len(tail) < 120_000

    root = tmp_path / "project"
    (root / ".venv" / "bin").mkdir(parents=True)
    interpreter = root / ".venv" / "bin" / "python"
    # `-c 'import claims_ledger'` is how the guard picks an interpreter; `-m` is the run.
    interpreter.write_text(
        '#!/bin/bash\n[ "$1" = -m ] && cat "$(dirname "$0")/../../report"\nexit 0\n',
        encoding="utf-8",
    )
    interpreter.chmod(0o755)
    env = {
        **os.environ,
        "CLAIMS_LEDGER_PROJECT_DIR": str(root),
        "XDG_STATE_HOME": str(tmp_path / "state"),
    }

    def answer(session, report):
        (root / "report").write_text(report, encoding="utf-8")
        payload = {"hook_event_name": "PostToolUse", "session_id": session, "tool_input": {}}
        done = subprocess.run(
            ["bash", guard],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )
        return done.stdout.strip()

    clean = "freshness (3 entries): 0 failure(s), 0 flag(s)\n"
    assert answer("clean", clean + tail) == "", "a clean report was read as drift"

    # The other half, so a guard that says nothing at all cannot pass: the same bulk behind a
    # report that is not clean still speaks.
    drifted = "L0001 has moved\nfreshness (3 entries): 0 failure(s), 1 flag(s)\n"
    spoken = answer("drifted", drifted + tail)
    assert spoken, "a drifted report was not reported"
    assert "has moved" in json.loads(spoken)["hookSpecificOutput"]["additionalContext"]


def test_the_pin_guard_reads_the_whole_count_and_not_a_substring_of_it(tmp_path):
    """`10 failure(s), 0 flag(s)` holds `0 failure(s), 0 flag(s)` as a substring, and a guard
    that looked for the substring said nothing about ten failures. Measured before the fix:
    silent on 10 and on 20 failures, speaking on 9. The interpreter is a stand-in whose
    `freshness` prints the report it is given, so each count is the only thing that varies."""
    if shutil.which("jq") is None:
        pytest.skip("the hooks parse their payload with jq")
    guard = str(harness.HOOKS / "pin-guard.sh")
    root = tmp_path / "project"
    (root / ".venv" / "bin").mkdir(parents=True)
    interpreter = root / ".venv" / "bin" / "python"
    interpreter.write_text(
        '#!/bin/bash\n[ "$1" = -m ] && cat "$(dirname "$0")/../../report"\nexit 0\n',
        encoding="utf-8",
    )
    interpreter.chmod(0o755)
    env = {
        **os.environ,
        "CLAIMS_LEDGER_PROJECT_DIR": str(root),
        "XDG_STATE_HOME": str(tmp_path / "state"),
    }

    def spoken(counts):
        (root / "report").write_text(f"freshness (30 entries): {counts}\n", encoding="utf-8")
        payload = {"hook_event_name": "PostToolUse", "session_id": counts, "tool_input": {}}
        done = subprocess.run(
            ["bash", guard],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )
        return bool(done.stdout.strip())

    assert not spoken("0 failure(s), 0 flag(s)"), "a clean report was read as drift"
    assert not spoken("0 failure(s), 0 flag(s)\r"), "a clean report ending CRLF was read as drift"
    for counts in (
        "10 failure(s), 0 flag(s)",
        "20 failure(s), 0 flag(s)",
        "0 failure(s), 10 flag(s)",
        "100 failure(s), 100 flag(s)",
        "9 failure(s), 0 flag(s)",
    ):
        assert spoken(counts), f"{counts} was read as clean"


def path_without(tool, tmp_path):
    """A PATH that holds everything the real one does except `tool`.

    Built as a farm of symlinks rather than by dropping directories, because the utility
    this is written for lives in `/usr/bin` beside `bash`, `git` and `jq` — dropping its
    directory takes the shell with it.
    """
    farm = tmp_path / "path-without" / tool
    farm.mkdir(parents=True, exist_ok=True)
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not directory or not os.path.isdir(directory):
            continue
        for entry in os.scandir(directory):
            if entry.name == tool or (farm / entry.name).exists():
                continue
            with contextlib.suppress(OSError):
                (farm / entry.name).symlink_to(entry.path)
    return str(farm)


def test_the_guards_hold_their_verdicts_where_there_is_no_timeout(tmp_path):
    """`timeout` is GNU coreutils and macOS ships none. Measured before the fix, on
    macos-latest in CI: `merge-guard.sh: line 140: timeout: command not found`, and the
    guard denied an ordinary merge — while the three hooks that append `|| true` swallowed
    the same failure and reported nothing at all, which is a drift check silent on a whole
    platform."""
    if shutil.which("jq") is None:
        pytest.skip("the hooks parse their payload with jq")
    bare = path_without("timeout", tmp_path)
    assert shutil.which("timeout", path=bare) is None
    for needed in ("git", "jq"):
        assert shutil.which(needed, path=bare), f"the farm lost {needed}; it proves nothing"
    shell = shutil.which("bash", path=bare)
    assert shell, "the farm lost bash; it proves nothing"

    guard = str(harness.HOOKS / "merge-guard.sh")
    env = {**os.environ, "PATH": bare}

    def answer(payload):
        done = subprocess.run(
            [shell, guard],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )
        return json.loads(done.stdout) if done.stdout.strip() else {}

    assert answer({"conversation_id": "c1", "command": "git merge --no-ff x"}) == {}
    assert answer({"conversation_id": "c1", "command": "git merge --squash x"})["permission"] == (
        "deny"
    )
