"""An entry renamed to a new number on another branch is not seen by id allocation."""

import subprocess

import pytest

from claims_ledger import cli


def git(root, *args):
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        check=True,
        capture_output=True,
    )


@pytest.mark.xfail(
    strict=True,
    reason="147: an id is allocated above 'every entry filename any ref has ever carried', "
    "and a filename a ref carries by rename is not read",
)
def test_a_number_carried_by_a_renamed_entry_on_another_branch_is_not_minted(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert cli.main(["--root", str(root), "init"]) == 0
    entries = root / "ledger" / "entries"
    assert cli.main(["--root", str(root), "new", "first"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "one")
    git(root, "checkout", "-qb", "other")
    assert cli.main(["--root", str(root), "new", "second"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "two")
    git(root, "mv", "ledger/entries/A0002-second.md", "ledger/entries/A0003-second.md")
    moved = entries / "A0003-second.md"
    moved.write_text(
        moved.read_text(encoding="utf-8").replace("id: A0002-second", "id: A0003-second"),
        encoding="utf-8",
    )
    git(root, "add", "-A")
    git(root, "commit", "-qm", "renumber by hand")
    git(root, "checkout", "-q", "main")
    assert cli.main(["--root", str(root), "new", "third"]) == 0
    minted = sorted(p.name for p in entries.glob("*.md"))
    assert "A0003-third.md" not in minted, (
        f"minted A0003, which refs/heads/other carries as A0003-second: {minted}"
    )
