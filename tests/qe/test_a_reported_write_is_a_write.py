"""sha --write reports a pending anchor filled while the line still ends in `=?`."""

import pytest

from claims_ledger import cli

NOTE = "# note 001\n\n## Observation\n\nAt a stale fraction of 0.1 the error was 0.04.\n"
PENDING = '- lab: docs/note-001.md § "Observation" =?'


@pytest.mark.xfail(
    strict=True,
    reason="145: `sha --write` is documented to fill 'every `=?` anchor' and reports this one "
    "filled, and a pending ground with trailing whitespace is left reading `=?`",
)
def test_sha_write_fills_a_pending_anchor_written_with_trailing_whitespace(tmp_path, capsys):
    root = tmp_path / "project"
    root.mkdir()
    assert cli.main(["--root", str(root), "init"]) == 0
    (root / "docs").mkdir()
    (root / "docs" / "note-001.md").write_text(NOTE, encoding="utf-8")
    assert cli.main(["--root", str(root), "new", "x-y"]) == 0
    path = next((root / "ledger" / "entries").glob("*.md"))
    text = path.read_text(encoding="utf-8")
    head, sep, tail = text.partition("## Grounds\n\n")
    tail = tail.split("\n", 1)[1]
    path.write_text(head + sep + PENDING + "  \n" + tail, encoding="utf-8")
    capsys.readouterr()
    rc = cli.main(["--root", str(root), "sha", "--write", str(path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "filled with the digest" in out
    still = [ln for ln in path.read_text(encoding="utf-8").splitlines() if "=?" in ln]
    assert still == [], f"reported filled, still pending: {still!r}"
