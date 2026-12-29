"""An artifact whose bytes are the bytes at the pin is fresh, whatever those bytes are."""

import subprocess

import pytest

from claims_ledger import freshness
from claims_ledger.schema import open_ledger

LATIN1 = "# note 001\n\n## Observation\n\nMeasured by Jörg: error 0.04.\n".encode("latin-1")


@pytest.mark.xfail(
    strict=True,
    reason="155: `moved` is 'The path exists and its bytes differ from the bytes at the "
    "pin', and an artifact that is not UTF-8 is reported moved with not a byte changed",
)
def test_an_unchanged_artifact_that_is_not_utf8_is_fresh(project):
    (project.root / "docs" / "note-001.md").write_bytes(LATIN1)
    project.git("init", "-q")
    project.git("add", "-A")
    project.git("commit", "-qm", "the artifact")
    pin = subprocess.run(
        ["git", "-C", str(project.root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert project.cl("new", "fraction-law") == 0
    path = next(project.entries.glob("A0001-*.md"))
    project.write_full_entry(path)
    text = path.read_text(encoding="utf-8").replace(
        'lab: docs/note-001.md § "Observation" @working', f"lab: docs/note-001.md @{pin}"
    )
    path.write_text(text, encoding="utf-8")
    project.git("add", "-A")
    project.git("commit", "-qm", "the claim")
    assert freshness.run(open_ledger(root=project.root)) == []
