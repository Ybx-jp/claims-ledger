"""`claims-ledger new --supersedes`: the name of the entry being replaced.

`validate` reads a `supersedes:` line as the full id of an entry the ledger holds and
nothing else, and the line sits in the frozen region of an entry about to be committed.
`new` used to write whatever it was given there, so a successor minted with the entry's
number alone — the spelling a marker may use — landed in a form every checker rejected,
and was repaired by a hand edit to the frontmatter before the first commit (issue #123).

A number names one entry, so `new` resolves it to that entry and writes the full id. What
names no entry, or more than one, is refused before anything is written.
"""

import pytest

from claims_ledger.schema import by_id, load_entries, open_ledger


def supersedes_line(path):
    lines = [
        ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith("supersedes:")
    ]
    assert len(lines) == 1, lines
    return lines[0].split(":", 1)[1].strip()


def minted(project, slug):
    found = sorted(project.entries.glob(f"*-{slug}.md"))
    return found[0] if found else None


@pytest.fixture
def predecessor(project):
    assert project.cl("new", "the-old-claim", "--grade", "asserted") == 0
    path = minted(project, "the-old-claim")
    assert path is not None
    return path.stem


def test_a_number_is_written_as_the_full_id_of_the_entry_that_holds_it(project, predecessor):
    number = predecessor.split("-", 1)[0]
    assert project.cl("new", "the-new-claim", "--grade", "asserted", "--supersedes", number) == 0

    written = supersedes_line(minted(project, "the-new-claim"))
    assert written == predecessor
    # The line is in the form `validate` reads: a key of the id index it looks it up in.
    assert written in by_id(load_entries(open_ledger(root=project.root)))


def test_what_validate_says_of_a_successor_minted_by_number(project, predecessor, capsys):
    number = predecessor.split("-", 1)[0]
    assert project.cl("new", "the-new-claim", "--grade", "asserted", "--supersedes", number) == 0
    capsys.readouterr()

    project.cl("validate")
    out = capsys.readouterr().out
    assert "which does not exist" not in out, out


def test_a_full_id_is_written_as_given(project, predecessor):
    assert (
        project.cl("new", "the-new-claim", "--grade", "asserted", "--supersedes", predecessor) == 0
    )
    assert supersedes_line(minted(project, "the-new-claim")) == predecessor


def test_none_is_still_the_default(project, predecessor):
    assert project.cl("new", "the-new-claim", "--grade", "asserted") == 0
    assert supersedes_line(minted(project, "the-new-claim")) == "none"


def test_a_number_no_entry_holds_is_refused_and_nothing_is_written(project, predecessor, capsys):
    assert project.cl("new", "the-new-claim", "--supersedes", "A0099") != 0
    err = capsys.readouterr().err
    assert "A0099" in err, err
    assert minted(project, "the-new-claim") is None


def test_a_full_id_with_the_wrong_slug_is_refused_naming_the_entry_that_holds_the_number(
    project, predecessor, capsys
):
    number = predecessor.split("-", 1)[0]
    assert project.cl("new", "the-new-claim", "--supersedes", f"{number}-a-mistyped-slug") != 0
    err = capsys.readouterr().err
    assert predecessor in err, err
    assert minted(project, "the-new-claim") is None


def test_a_number_two_entries_share_is_refused_naming_both(project, predecessor, capsys):
    number = predecessor.split("-", 1)[0]
    twin = project.entry(f"{number}-a-twin.md")
    twin.write_text(
        project.entry(f"{predecessor}.md")
        .read_text(encoding="utf-8")
        .replace(f"id: {predecessor}", f"id: {number}-a-twin"),
        encoding="utf-8",
    )
    assert project.cl("new", "the-new-claim", "--supersedes", number) != 0
    err = capsys.readouterr().err
    assert predecessor in err and f"{number}-a-twin" in err, err
    assert minted(project, "the-new-claim") is None


@pytest.mark.parametrize("name", ["the-old-claim", "a0001", "A1", ""])
def test_a_name_that_is_not_an_id_is_refused(project, predecessor, capsys, name):
    assert project.cl("new", "the-new-claim", "--supersedes", name) != 0
    assert minted(project, "the-new-claim") is None
