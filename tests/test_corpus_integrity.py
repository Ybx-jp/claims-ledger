"""Fifth-pass QE: the corpus as a metamorphic base, and the release gates around it.

`tests/test_corpus.py` asks whether the corpus is well-formed and whether the checkers
reproduce it. These tests ask two harder questions the first file cannot:

1. **Is a seed's pass load-bearing?** A seed passes when the named checker produces the
   named outcome at the named place — and a place that two rules both fail at used to be
   claimed by whichever rule survived, because the runner compared neither the message nor
   the place exactly. The mutation tests below delete one rule from a copy of the source
   tree and ask the corpus to notice. Where it does not, the seed's coverage claim is
   decoration.

2. **Does a transformation that must not change the verdict change it, and does one that
   must, not?** Line endings, Unicode normalization form, frontmatter key order, Backing
   block order and a consistent id rename are all things an editor, a filesystem or an
   author does; none of them is a change to what an entry says.

Plus the gates: what an empty or unmatched corpus run reports, and what `release.yml`
proves before it uploads.

Findings are written up in `.qe/findings-corpus-release.md`.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

import pytest
from conftest import redigest

from claims_ledger.corpus import run as corpus_run

CORPUS = Path(corpus_run.CORPUS)
SEEDS = sorted(p for p in (CORPUS / "seeds").iterdir() if p.is_dir())
SEED_NAMES = [s.name for s in SEEDS]
# The tree these tests were read from, not the tree the *module* was imported from. It
# was `CORPUS.parents[2]`, which under an installed copy is a directory inside the
# environment — so every test here that reads a repository file skipped rather than ran,
# including inside a source distribution that carries all of them. Seven tests, silently.
# (docs/audits/0.1.0.md, QE10-3.)
REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src"
WORKFLOWS = REPO / ".github" / "workflows"


def project_file(*parts):
    """A file in the checkout. A wheel-only install has no checkout, so tests that read
    one skip rather than fail: they are about the repository, not about the package."""
    path = REPO.joinpath(*parts)
    if not path.is_file():
        pytest.skip(f"{path} is not in this tree (installed, not a checkout)")
    return path


# ---------------------------------------------------------------------------
# The runner's own exit contract: a run that checked nothing is not a pass.
# ---------------------------------------------------------------------------


def test_an_empty_corpus_is_not_a_pass(capsys, tmp_path):
    (tmp_path / "seeds").mkdir()
    code = corpus_run.main(["--corpus", str(tmp_path)])
    out = capsys.readouterr().out
    assert code != 0, out


def test_a_filter_that_matches_nothing_is_not_a_pass(capsys):
    code = corpus_run.main(["THERE-IS-NO-SUCH-SEED"])
    out = capsys.readouterr().out
    assert code != 0, out


def test_a_filter_that_matches_something_still_runs_it(capsys):
    """The control for the two above: the filter itself works."""
    code = corpus_run.main(["K01"])
    out = capsys.readouterr().out
    assert code == 0, out
    assert "1/1 seeds pass" in out


@pytest.mark.xfail(
    strict=True,
    reason="#114: corpus/README.md — `checker` is one of `validate`, `resolve`, "
    "`references`, `propagate`, `freshness` — the five programs that live beside this "
    "directory — or `review`; a row outside that vocabulary is dropped, not refused",
)
def test_a_row_naming_no_known_checker_outcome_is_not_a_pass(tmp_path):
    root = tmp_path / "corpus"
    (root / "seeds").mkdir(parents=True)
    seed = root / "seeds" / "K01-measured-claim"
    shutil.copytree(CORPUS / "seeds" / "K01-measured-claim", seed)
    shutil.copytree(CORPUS / "fixtures", root / "fixtures")
    shutil.copyfile(CORPUS / "sources.jsonl", root / "sources.jsonl")
    exp = json.loads((seed / "expected.json").read_text(encoding="utf-8"))
    exp["expect"].append(
        {"checker": "resolve", "outcome": "FAIL", "where": "A0001 Backing quote 1", "why": "x"}
    )
    (seed / "expected.json").write_text(json.dumps(exp), encoding="utf-8")
    ok, lines, _ = corpus_run.run_seed(seed, root)
    assert not ok, "a row demanding a resolve failure nothing produced let the seed pass"


# ---------------------------------------------------------------------------
# Expectation rows: one row, one report.
# ---------------------------------------------------------------------------


def produced_for(seed):
    ok, lines, produced = corpus_run.run_seed(seed, CORPUS)
    assert ok, f"{seed.name}: {lines}"
    return produced


def binding_rows(seed):
    exp = json.loads((seed / "expected.json").read_text(encoding="utf-8"))
    return [
        r
        for r in exp["expect"]
        if r["checker"] in corpus_run.CHECKERS and r["outcome"] in ("fail", "flag")
    ]


def hits_for(row, produced):
    commit, entry, part = corpus_run.parse_where(row["where"])
    return [
        r
        for r in produced[row["checker"]]
        if corpus_run.matches(r, commit, entry, part) and r.outcome == row["outcome"]
    ]


def test_no_expectation_row_is_satisfied_by_more_than_one_report():
    ambiguous = []
    for seed in SEEDS:
        produced = produced_for(seed)
        for row in binding_rows(seed):
            hits = hits_for(row, produced)
            if len(hits) > 1:
                ambiguous.append(
                    (seed.name, row["where"], [f"{h.part}: {h.message[:50]}" for h in hits])
                )
    assert not ambiguous, ambiguous


def test_every_expectation_row_names_the_report_place_exactly():
    loose = []
    for seed in SEEDS:
        produced = produced_for(seed)
        for row in binding_rows(seed):
            _, _, part = corpus_run.parse_where(row["where"])
            for hit in hits_for(row, produced):
                if hit.part.casefold() != part.casefold():
                    loose.append((seed.name, row["where"], hit.part))
    assert not loose, sorted(set(loose))


def test_a_row_at_a_passage_place_pins_a_message():
    """`validate` reports at a passage's place from two rules — `check_passages` for the
    block's shape and `check_history` for the append-only comparison — and `matches()`
    folds case, so `Passage 1` and `passage 1` are one place. A row there that named no
    message would be held up by whichever of the two rules still existed, which is the
    decoration the exact-place rule exists to prevent. The ambiguity test above catches it
    only where one seed happens to produce both reports at once; this catches the row."""
    loose = []
    for seed in SEEDS:
        for row in binding_rows(seed):
            _, _, part = corpus_run.parse_where(row["where"])
            if re.fullmatch(r"passage \d+", part, re.IGNORECASE) and not row.get("message"):
                loose.append((seed.name, row["checker"], row["where"]))
    assert not loose, loose


def test_only_the_documented_seeds_produce_no_report_at_all():
    """A defect seed that trips nothing is review-only, and the corpus README names which
    ones those are. A new silent seed would be a defect class nobody is checking."""
    documented = {"D11", "D13", "D33", "D40", "D41", "D68"}
    silent = {
        s.name.split("-")[0]
        for s in SEEDS
        if not any(produced_for(s).values()) and s.name.startswith("D")
    }
    assert silent == documented, silent ^ documented


def test_no_two_seeds_are_the_same_case():
    """Ids repeat across seeds and mean nothing outside them, so two seeds that differ
    only in their ids would be one case counted twice."""

    def signature(seed):
        parts = []
        for path in sorted(p for p in seed.rglob("*") if p.is_file()):
            if path.name == "expected.json":
                continue
            # Bytes, so that a seed whose whole point is a document that will not decode
            # is signed like every other one.
            data = re.sub(rb"[A-Z]\d{4}", b"ID", path.read_bytes())
            parts.append(path.relative_to(seed).as_posix().encode("utf-8") + b"\n" + data)
        return hashlib.sha256(b"\n".join(parts)).hexdigest()

    seen = {}
    for seed in SEEDS:
        seen.setdefault(signature(seed), []).append(seed.name)
    assert not [v for v in seen.values() if len(v) > 1], [v for v in seen.values() if len(v) > 1]


# ---------------------------------------------------------------------------
# Mutation: is the rule a seed exists for the rule that holds the seed up?
# ---------------------------------------------------------------------------

# Each anchor is the exact source of one report site. The corpus is asked to notice its
# removal. `test_the_mutation_anchors_are_still_in_the_source` is the guard that keeps a
# refactor from turning these into tests that pass by failing to find their target.

TERMINAL_VERDICT_RULE = (
    "validate.py",
    """                fail(
                    part,
                    f"follows a terminal `{terminal}` verdict; nothing may follow it"
""",
)
RESOLVES_WHEN_RULE = (
    "validate.py",
    """    if needs_credence and not f.get("resolves_when"):
        fail("frontmatter resolves_when", f"kind: {f.get('kind')} requires resolves_when")
""",
)
FRESHNESS_NOT_CHECKED_RULE = (
    "freshness.py",
    """                    f"`{raw}` was not checked: {found.detail}",
""",
)
UNREADABLE_DOCUMENT_RULE = (
    "references.py",
    """        reports.append(Report("fail", None, name, problem))
""",
)
ANCHORS = {
    "terminal verdict": TERMINAL_VERDICT_RULE,
    "resolves_when": RESOLVES_WHEN_RULE,
    "freshness was-not-checked": FRESHNESS_NOT_CHECKED_RULE,
    "unreadable document": UNREADABLE_DOCUMENT_RULE,
}


def test_the_mutation_anchors_are_still_in_the_source():
    """If a refactor moves one of these, the mutation tests below would delete nothing
    and xfail for the wrong reason. This test goes red instead."""
    project_file("src", "claims_ledger", "validate.py")
    missing = []
    for name, (module, anchor) in ANCHORS.items():
        text = (SRC / "claims_ledger" / module).read_text(encoding="utf-8")
        if text.count(anchor) != 1:
            missing.append((name, module, text.count(anchor)))
    assert not missing, missing


def corpus_notices(tmp_path, module, anchor, replacement):
    """Copy src/, neutralize one report site, run the whole corpus against the copy.

    Returns True when the corpus fails — i.e. when some seed was actually holding that
    rule up. A subprocess, because the checkers are already imported in this one.
    """
    project_file("src", "claims_ledger", module)
    tree = tmp_path / "src"
    shutil.copytree(SRC, tree, ignore=shutil.ignore_patterns("__pycache__"))
    path = tree / "claims_ledger" / module
    text = path.read_text(encoding="utf-8")
    assert text.count(anchor) == 1, module
    path.write_text(text.replace(anchor, replacement), encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from claims_ledger.corpus import run; sys.exit(run.main([]))",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
        env={"PYTHONPATH": str(tree), "PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
        timeout=600,
    )
    assert "seeds pass" in result.stdout, result.stdout + result.stderr
    return result.returncode != 0


def test_the_terminal_verdict_rule_is_load_bearing_in_the_corpus(tmp_path):
    module, anchor = TERMINAL_VERDICT_RULE
    neutered = (
        "                if False:\n"
        "                    fail(\n"
        "                    part,\n"
        '                    "",\n'
    )
    assert corpus_notices(tmp_path, module, anchor, neutered)


def test_the_resolves_when_rule_is_load_bearing_in_the_corpus(tmp_path):
    module, anchor = RESOLVES_WHEN_RULE
    assert corpus_notices(
        tmp_path,
        module,
        anchor,
        '    if False:\n        fail("frontmatter resolves_when", "")\n',
    )


def test_the_freshness_not_checked_rule_is_load_bearing_in_the_corpus(tmp_path):
    module, anchor = FRESHNESS_NOT_CHECKED_RULE
    assert corpus_notices(tmp_path, module, anchor, '                    "",\n')


def test_the_unreadable_document_rule_is_load_bearing_in_the_corpus(tmp_path):
    module, anchor = UNREADABLE_DOCUMENT_RULE
    assert corpus_notices(tmp_path, module, anchor, "        pass\n")


# ---------------------------------------------------------------------------
# Metamorphic relations: transformations that must not move a verdict.
# ---------------------------------------------------------------------------


def is_text(path):
    """Whether the file is a regular file this transformation can be applied to at all.
    D50's document is deliberately not UTF-8 — rewriting its line endings or its
    normalization form is not a transformation that says nothing new, it is a different
    file."""
    try:
        path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return False
    return True


def seed_markdown(corpus):
    return [p for p in (corpus / "seeds").rglob("*.md") if p.is_file() and is_text(p)]


def to_crlf(corpus):
    for path in seed_markdown(corpus):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        path.write_bytes(data.replace(b"\n", b"\r\n"))


def to_nfd(corpus):
    for path in seed_markdown(corpus):
        text = path.read_text(encoding="utf-8")
        path.write_text(unicodedata.normalize("NFD", text), encoding="utf-8")


def reverse_frontmatter(corpus):
    for path in seed_markdown(corpus):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            continue
        head, sep, body = text[4:].partition("\n---\n")
        if not sep:
            continue
        keys = [ln for ln in head.split("\n") if ln.strip()]
        path.write_text("---\n" + "\n".join(reversed(keys)) + "\n---\n" + body, encoding="utf-8")


BACKING_BLOCK = re.compile(r"(- source: .*\n(?:\s+\w+: .*\n?)*)")


def reverse_backing_blocks(corpus):
    for path in seed_markdown(corpus):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^## Backing\n(.*?)(?=^<!-- APPEND|^## )", text, re.MULTILINE | re.DOTALL)
        if not m:
            continue
        blocks = BACKING_BLOCK.findall(m.group(1))
        if len(blocks) < 2:
            continue
        swapped = "\n".join(b.rstrip("\n") for b in reversed(blocks)) + "\n\n"
        path.write_text(text[: m.start(1)] + swapped + text[m.end(1) :], encoding="utf-8")


def trailing_space_on_body_lines(corpus):
    """Two trailing spaces is Markdown's hard line break. Not the `---` fences: see
    test_a_frontmatter_fence_with_trailing_whitespace_is_still_frontmatter. An anchor
    stated by value names an artifact's text by digest, and this is a change to that
    text, so the anchors are recomputed for the transformed seeds (`redigest`)."""
    for path in seed_markdown(corpus):
        text = path.read_text(encoding="utf-8")
        lines = [
            ln if (not ln.strip() or ln.strip() == "---") else ln + "  " for ln in text.split("\n")
        ]
        path.write_text("\n".join(lines), encoding="utf-8")
    for seed in SEEDS:
        redigest(seed, corpus / "seeds" / seed.name)


INVARIANCES = {
    "crlf line endings": to_crlf,
    "nfd normalization": to_nfd,
    "frontmatter keys reversed": reverse_frontmatter,
    "backing blocks reversed": reverse_backing_blocks,
    "trailing whitespace on body lines": trailing_space_on_body_lines,
}


def copy_corpus(tmp_path):
    dst = tmp_path / "corpus"
    shutil.copytree(CORPUS, dst, ignore=shutil.ignore_patterns("__pycache__"))
    return dst


@pytest.mark.parametrize("name", sorted(INVARIANCES))
def test_a_transformation_that_says_nothing_new_moves_no_verdict(capsys, tmp_path, name):
    corpus = copy_corpus(tmp_path)
    INVARIANCES[name](corpus)
    code = corpus_run.main(["--corpus", str(corpus)])
    out = capsys.readouterr().out
    assert code == 0, f"{name}\n{out}"
    assert f"{len(SEEDS)}/{len(SEEDS)} seeds pass" in out


ENTRY_ID = re.compile(r"(?<![0-9A-Za-z])([A-Z])(\d{4})(?![0-9])")

# The one seed whose frozen region names another entry: D28's Scope line reads
# `condition: as in A0003`, so the fingerprint is coupled to A0003's id and a rename
# legitimately moves it. Recorded rather than worked around — it is the only one.
FINGERPRINT_NAMES_AN_ID = "D28-challenge-against-fallen-target"


def test_only_one_seed_couples_its_fingerprint_to_another_entrys_id():
    """The precondition for the rename test below, kept separate so a second such seed
    shows up as its own failure rather than as a mysterious rename regression."""
    coupled = []
    for seed in SEEDS:
        for path in seed.rglob("entries/*.md"):
            text = path.read_text(encoding="utf-8")
            m = re.search(r"^## Scope\n(.*?)^## Grounds", text, re.MULTILINE | re.DOTALL)
            frozen = (m.group(1) if m else "") + "".join(
                re.findall(
                    r"^## Backing\n(.*?)(?=^<!-- APPEND|^## )", text, re.MULTILINE | re.DOTALL
                )
            )
            if ENTRY_ID.search(frozen):
                coupled.append(seed.name)
    assert sorted(set(coupled)) == [FINGERPRINT_NAMES_AN_ID], sorted(set(coupled))


def test_a_consistent_entry_id_rename_moves_no_verdict(capsys, tmp_path):
    """Ids are labels. Shifting every well-formed id by a constant — in the files, in the
    filenames, in the documents that cite them and in the expectation rows — says nothing
    about any claim, so every seed must land exactly where it landed before.

    Five-digit and archived-prefix ids are left alone by the pattern itself: D20's
    `A10000` has a fifth digit, and `C0001` keeps its quarantined `C`.

    The anchors are recomputed afterwards (`redigest`), as they are for trailing
    whitespace, and for the same reason: an id that sits inside a span some entry anchors
    by value is text, and renaming it is a change to that text. D70 is the seed that has
    one — a held passage that names the entry the rename is about — and in a real project
    it is `renumber --write` doing exactly this. Nothing about the rename is invisible to
    the digests; what the test asserts is that with the digests re-derived, no seed's
    verdict moves.
    """
    corpus = copy_corpus(tmp_path)

    def bump(m):
        return f"{m.group(1)}{int(m.group(2)) + 500:04d}"

    for seed in sorted(p for p in (corpus / "seeds").iterdir() if p.is_dir()):
        if seed.name == FINGERPRINT_NAMES_AN_ID:
            continue
        for path in sorted(p for p in seed.rglob("*") if p.is_file()):
            if not is_text(path):
                continue  # no id in it to rename, and nothing that reads it decodes it
            text = path.read_text(encoding="utf-8")
            renamed = ENTRY_ID.sub(bump, text)
            if renamed != text:
                path.write_text(renamed, encoding="utf-8")
        for path in sorted(seed.rglob("*.md"), key=lambda p: -len(p.parts)):
            if ENTRY_ID.match(path.name):
                path.rename(path.with_name(ENTRY_ID.sub(bump, path.name, count=1)))
        redigest(CORPUS / "seeds" / seed.name, seed)

    code = corpus_run.main(["--corpus", str(corpus)])
    out = capsys.readouterr().out
    assert code == 0, out
    assert f"{len(SEEDS)}/{len(SEEDS)} seeds pass" in out


def test_a_frontmatter_fence_with_trailing_whitespace_is_still_frontmatter(capsys, tmp_path):
    corpus = copy_corpus(tmp_path)
    for path in (corpus / "seeds" / "K01-measured-claim").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        path.write_text(
            "\n".join(ln + " " if ln.strip() == "---" else ln for ln in text.split("\n")),
            encoding="utf-8",
        )
    code = corpus_run.main(["K01", "--corpus", str(corpus)])
    out = capsys.readouterr().out
    assert code == 0, out


# ---------------------------------------------------------------------------
# What the corpus says about itself, and what the release says about the corpus.
# ---------------------------------------------------------------------------


def test_every_seed_is_named_in_the_corpus_readme():
    readme = (CORPUS / "README.md").read_text(encoding="utf-8")
    missing = [n for n in SEED_NAMES if not re.search(rf"\b{n.split('-')[0]}\b", readme)]
    assert not missing, missing


def test_the_crlf_seed_still_has_crlf_in_it():
    """K32 is K31 with one difference, and the difference is in bytes no rendering shows.
    A line-ending normalization — a `.gitattributes` rule, an editor, a careless `sed -i`
    — would turn it into a second copy of K31 that passes for the wrong reason, and
    `test_no_two_seeds_are_the_same_case` would not catch it, because the entries still
    differ. What the seed pins is that a witness taken over CRLF text resolves against a
    passage stored with LF, so the CRLF has to actually be there."""
    seed = next(s for s in SEEDS if s.name.startswith("K32"))
    notes = sorted(seed.glob("commits/*/docs/note-*.md"))
    assert notes, seed.name
    for note in notes:
        assert b"\r\n" in note.read_bytes(), note


def test_the_corpus_the_package_ships_is_the_corpus_the_repository_has():
    """`hatchling` takes `packages = ["src/claims_ledger"]`, so the seeds ride along inside
    the package. This is the invariant the empty-corpus gate (above) is there to protect:
    a wheel that shipped a partial corpus would still print `N/N seeds pass`."""
    assert CORPUS.parent.name == "claims_ledger"
    assert len(SEEDS) == 111
    assert {n[0] for n in SEED_NAMES} == {"D", "K"}
    for seed in SEEDS:
        assert (seed / "expected.json").is_file(), seed.name


# ---------------------------------------------------------------------------
# What a seed's pass is worth: a floor under a single seed, and under a row.
# ---------------------------------------------------------------------------


def test_a_ground_citing_an_entry_that_does_not_exist_is_load_bearing(tmp_path):
    """Fixed. The defect, as this pass wrote it: corpus/README.md says the corpus proves `every
    rule about not silently passing`. Deleting references.py's `cites X, which does not exist`
    leaves the corpus at 75/75 and the unit suite green — one of seven semantic rules an
    independent AST sweep found held by neither gate

    A Grounds pointer naming an entry the ledger does not have is the dead-pointer class,
    which `corpus/README.md`'s Coverage table lists as `catch, loudly`. It is the minimal case
    of the sweep's finding, and the cheapest one to keep.
    """
    from test_corpus_integrity import corpus_notices

    anchor = (
        "                reports.append(\n"
        '                    Report("fail", e.prefix, "Grounds", '
        'f"cites {p.target}, which does not exist")\n'
        "                )"
    )
    assert corpus_notices(tmp_path, "references.py", anchor, "                pass")


def test_a_seed_that_expects_nothing_is_not_a_pass(capsys, tmp_path):
    """Fixed. The defect, as this pass wrote it: a seed whose expected.json carries an empty
    `expect` array counts as a full pass — `1/1 seeds pass`, exit 0, over a seed that checked
    nothing. HIGH-45 put a floor under the corpus; there is none under a single seed.

    HIGH-45's own reasoning, one level down: a gate that can be made green by an absence is
    not a gate. `run.py` is what an installed wheel runs, so a dev-time assertion in `tests/`
    does not stand where this one has to.
    """
    import json

    from claims_ledger.corpus import run as corpus_run

    seed = tmp_path / "seeds" / "Z01-expects-nothing"
    (seed / "entries").mkdir(parents=True)
    (seed / "expected.json").write_text(
        json.dumps({"note": "a seed that asserts nothing at all", "expect": []}),
        encoding="utf-8",
    )
    code = corpus_run.main(["--corpus", str(tmp_path)])
    out = capsys.readouterr().out
    assert code != 0, out


def test_an_empty_expected_message_does_not_match_every_report():
    """Fixed. The defect, as this pass wrote it: matches() tests `message.casefold() in
    report.message.casefold()`, and `"" in x` is always true, so an expectation row carrying
    `"message": ""` is indistinguishable from one that omits the field and pins nothing

    Not exploitable today — the one-row-one-report bijection catches HIGH-46's case regardless
    of message content. Held so the next seed author who writes `""` meaning `no message yet`
    is told rather than quietly satisfied.
    """
    from types import SimpleNamespace

    from claims_ledger.corpus.run import matches

    report = SimpleNamespace(
        commit="01", entry="A0001", part="Grounds", message="cites A0002, which does not exist"
    )
    # The control: a message that really is a substring of the report's does match, and a
    # message that is not does not. Only the empty string is the question here.
    assert matches(report, "01", "A0001", "Grounds", message="does not exist")
    assert not matches(report, "01", "A0001", "Grounds", message="some other rule")
    assert not matches(report, "01", "A0001", "Grounds", message=""), (
        "an empty message substring matched a report it names nothing about"
    )


def test_the_scratch_directory_survives_a_removal_that_races_a_writer(tmp_path):
    """The condition itself, staged, rather than the flag that answers it.

    A thread keeps making files under a `.git` inside the directory while it is being
    removed, which is what git does on its own schedule and what the CI failure was:
    `OSError: [Errno 39] Directory not empty: '/tmp/corpus-hbiy3dvr/.git'`, run
    35194363883 attempt 1, ubuntu 3.14, after 71 seeds had passed. The bare
    `TemporaryDirectory` is the control and it has to fire, or this test showed nothing and
    says so instead of passing.
    """
    from claims_ledger.corpus import run as corpus_run

    def race(make):
        stop = threading.Event()
        holder = make()
        git_dir = Path(holder.name) / ".git"
        git_dir.mkdir(exist_ok=True)
        for i in range(400):
            (git_dir / f"o{i}").touch()

        def writer():
            i = 1000
            while not stop.is_set():
                try:
                    git_dir.mkdir(exist_ok=True)
                    (git_dir / f"w{i}").touch()
                except OSError:
                    pass
                i += 1

        thread = threading.Thread(target=writer, daemon=True)
        thread.start()
        time.sleep(0.01)
        try:
            holder.cleanup()
            return None
        except OSError as exc:
            return exc
        finally:
            stop.set()
            thread.join(timeout=2)
            shutil.rmtree(holder.name, ignore_errors=True)

    control = [race(lambda: tempfile.TemporaryDirectory(prefix="corpus-")) for _ in range(5)]
    if not any(isinstance(e, OSError) for e in control):
        pytest.skip("the race did not stage on this machine; the control never fired")
    for _ in range(5):
        assert race(corpus_run.scratch) is None


GIT_FLAGS = ("gc.auto=0", "maintenance.auto=false")


def test_every_git_command_the_runner_makes_carries_both_flags():
    """Read off the syntax tree, not counted in the source. The count this replaced —
    `source.count('"gc.auto=0"') == 2` — was loud about a third *correct* surface and
    silent about a third *wrong* one: adding an unflagged `subprocess.run(["git", ...])`
    left it green. A seed's repository is real, and a git command that starts a writer the
    teardown then races is the incident this is about."""
    source = SRC.joinpath("claims_ledger", "corpus", "run.py").read_text(encoding="utf-8")
    unflagged = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        argv = node.args[0]
        if not isinstance(argv, ast.List):
            continue
        literals = [e.value for e in argv.elts if isinstance(e, ast.Constant)]
        if "git" not in literals[:1]:
            continue
        missing = [flag for flag in GIT_FLAGS if flag not in literals]
        if missing:
            unflagged.append((node.lineno, missing))
    assert not unflagged, unflagged


def test_a_git_that_will_not_answer_is_a_finding_not_a_bug_report(tmp_path, monkeypatch):
    """The shape QE8-92 found, one command further on. `git rev-parse` and `git
    hash-object` are asked for a value, and `subprocess.run(check=True, timeout=...)`
    raises two exceptions no caller here expects — so a loaded machine printed `this is a
    bug. Please report it` over a corpus that was building normally. Both are now findings
    that name the command, and `run_seed` puts the seed in front of them."""
    from claims_ledger.corpus import run as corpus_run
    from claims_ledger.schema import LedgerError

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)

    def timed_out(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="git", timeout=30)

    monkeypatch.setattr(corpus_run.subprocess, "run", timed_out)
    with pytest.raises(LedgerError, match="did not answer within"):
        corpus_run.head(repo)

    def refused(*args, **kwargs):
        raise subprocess.CalledProcessError(128, "git", stderr=b"fatal: not a repository")

    monkeypatch.setattr(corpus_run.subprocess, "run", refused)
    with pytest.raises(LedgerError, match="fatal: not a repository"):
        corpus_run.head(repo)


def test_a_seed_that_could_not_be_built_says_which_seed(tmp_path, monkeypatch):
    """The other half: the report names the command and that nothing was proven, and a
    reader with a hundred seeds still has to be told where to look."""
    from claims_ledger.corpus import run as corpus_run
    from claims_ledger.schema import LedgerError

    def unbuildable(*args, **kwargs):
        raise LedgerError("`git commit` failed while building the corpus repository")

    monkeypatch.setattr(corpus_run, "apply_seed", unbuildable)
    seed = next(s for s in SEEDS if s.name.startswith("K01"))
    with pytest.raises(LedgerError, match=r"K01-measured-claim: `git commit` failed"):
        corpus_run.run_seed(seed, CORPUS)


def test_a_blob_token_naming_nothing_is_a_seed_error_not_a_bug_report(tmp_path):
    """QE8-92 — QE7-76's shape in new code. A seed-authoring mistake reached the CLI's
    catch-all as `unexpected FileNotFoundError … this is a bug. Please report it`, on the
    surface `release.yml` runs against both built artifacts."""
    from claims_ledger.corpus import run as corpus_run
    from claims_ledger.schema import LedgerError

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    with pytest.raises(LedgerError, match="not a file in this seed"):
        corpus_run.blob_id(repo, tmp_path / "commits", "07", "docs/nope.md", {})


# ---------------------------------------------------------------------------
# The inventory: a report site nobody has swept
# ---------------------------------------------------------------------------


REPORT_SITE_COUNTS = {
    # 75 + 1: the history a ledger inside somebody else's repository never read
    # (docs/audits/ARCH-AUDIT.md finding 3). Swept — deleting it reddens
    # test_a_ledger_inside_someone_elses_repository_says_its_history_was_not_read.
    # 76 + 1: the Scope scoped to the fallen statuses while the Warrant argues from
    # terminality. Swept — deleting it reddens the corpus at
    # D57-scope-narrower-than-its-warrant, which is the only thing holding it.
    # 77 + 1: the entry whose every ground is a `distinguishes` act. Swept — deleting it
    # reddens the corpus at D58-entry-resting-only-on-a-distinction, and nothing else.
    # 78 + 2: an anchor stated by value that is the `=?` placeholder, and one that is not
    # a digest. Swept — deleting the first reddens the corpus at D62-anchor-left-pending
    # and tests/test_anchors.py; deleting the second reddens tests/test_anchors.py alone.
    # 80 + 1: two entries carrying one number. Swept — deleting it reddens the corpus at
    # D66-two-entries-carrying-one-number and
    # test_two_entries_carrying_one_number_are_a_failure, and nothing else: nothing
    # reported a duplicated number before this site, which is why a merge could land one
    # in silence.
    # 81 + 11: the eleven things a `## Passages` block can be wrong about — a malformed
    # block, a timestamp that is not ISO 8601, one before the entry was stated, one out of
    # order, an author who may not write, a witness that is not an evidence pointer, one
    # written for the wrong sectionedness, one stated by reference, one still pending, one
    # that is not a digest, and a block holding no prose. Swept (2026-09-15) against a
    # copied tree whose venv `.pth` was repointed at the copy first — without that the
    # mutant silently tests HEAD and every site reads as unheld, which is how the first
    # run of this sweep returned 0 of 14. Deleting each reddens tests/test_passages.py.
    "validate.py": 92,
    # 16 + 4: a ground anchored by value, resolved from the tree or from history. Swept
    # (2026-09-11) — the uncommitted anchor that does not digest to the tree and the flag
    # for text no version of the path holds redden the corpus (D63, D64) and
    # test_resolve_by_value; a search git could not make reddens the shallow-clone test
    # there; and a git that could not say whether the entry is committed was held by
    # nothing, so test_a_git_that_cannot_say_whether_the_entry_is_committed_is_a_failure
    # was written for it.
    # 24 + 3: a passage whose witness git could not be asked about, one no version of the
    # path digests to, and one whose prose is not a contiguous run of the version the
    # witness found. Swept (2026-09-15) the same way; the third is the site the whole
    # mechanism exists for. The sweep's record that deleting it reddened
    # test_a_passage_the_artifact_never_held_fails *alone* was true of the tree it was run
    # against and is not true now: D67 and D70 both redden it, as do the two comparison
    # tests written with the line rule.
    # 20 + 1: the artifact of a `working` ground that git could not read out of the index,
    # which is not the index saying it does not hold the path. Swept (2026-09-11) —
    # deleting it reddens
    # test_an_artifact_the_index_could_not_be_read_for_is_a_pointer_that_fails and nothing
    # else. Its three siblings raise rather than report, so they are not sites and are not
    # counted here, but each was swept the same way and each was held by nothing until the
    # test named in its own commit was written: the entry list, the source registry, and
    # the configured documents.
    "resolve.py": 24,
    # 15 + 1: the parenthetical shaped like a citation whose act is not a citation act.
    # Swept — deleting it reddens the corpus at
    # D59-document-cites-with-an-act-that-is-not-one, and nothing else.
    # 16 + 1: the citation outside the span its entry pins, which only fires where the
    # project configures it. Swept — deleting it reddens the corpus at
    # D60-citation-outside-the-span-it-pins, and nothing else.
    "references.py": 17,
    "propagate.py": 5,
    # 13 - 3: the history walk went, and its three sites with it — the discharge git could
    # not settle, the drift `--write` could not record because git could not say what the
    # artifact was, and the orphan whose drift could not be established; no site was added,
    # since a comparison by digest on both sides asks history nothing and has nothing to
    # report about it.
    "freshness.py": 10,
}


def report_sites(module):
    """Every statement in `module` that emits a Report, by the same definition the sweep
    under `.qe/probe6/enumerate_sites.py` uses: a bare `fail(...)`/`flag(...)` call, a
    bare `<list>.append(Report(...))`, or a `return [Report(...), ...]`.

    Duplicated here rather than imported because `.qe/` is the record of an adversarial
    pass and does not ship; this file has to answer the question from the package alone.
    """
    path = project_file("src", "claims_ledger", module)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def emits(node):
        return (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("fail", "flag", "Report")
        )

    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr):
            value = node.value
            if emits(value) or (
                isinstance(value, ast.Call)
                and isinstance(value.func, ast.Attribute)
                and value.func.attr == "append"
                and value.args
                and emits(value.args[0])
            ):
                sites.append(node)
        elif (
            isinstance(node, ast.Return)
            and isinstance(node.value, ast.List)
            and any(emits(elt) for elt in node.value.elts)
        ):
            sites.append(node)
    return sites


def test_every_report_site_has_been_through_the_sweep():
    """A report site is a sentence the checkers promise to say. Whether anything holds
    one up is not knowable by reading it -- it is answered by deleting it and seeing
    whether the corpus or this suite goes red, which is what the sweep does.

    The sweep is not run in CI: it is minutes per site, and it needs a copy of the tree
    per mutant. So this stands in its place. It does not prove a site is held; it proves
    nobody added one *without being asked the question*. Fourteen sites accumulated
    unswept between the sixth pass and here, and two of those turned out to be held by
    nothing at all -- both silent-pass paths under a checkout whose git had stopped
    answering.

    When this goes red you have added or removed a report site. Sweep it before you
    change the number: `.qe/probe6/enumerate_sites.py` lists the sites, `mutate_one.py`
    deletes one and runs both gates against the result. A site that survives both needs
    a test, or a documented reason it cannot have one -- `corpus/README.md` names the
    four that cannot.
    """
    counts = {module: len(report_sites(module)) for module in REPORT_SITE_COUNTS}
    assert counts == REPORT_SITE_COUNTS
