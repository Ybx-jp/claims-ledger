"""A row `source add` writes into the registry is a row the registry reader reads back."""

import pytest

from claims_ledger import cli
from claims_ledger.schema import load_registry


@pytest.mark.xfail(
    strict=True,
    reason="167: 'The registry is JSON lines, and a line needs a newline before it.', "
    "and the reader splits rows at a Unicode line separator inside a JSON string as well",
)
def test_a_citation_holding_a_line_separator_reads_back(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    assert cli.main(["--root", str(root), "init"]) == 0
    src = root / "source.txt"
    src.write_text("hello world\n", encoding="utf-8")
    citation = "Smith\u2028(2020)"
    rc = cli.main(
        [
            "--root",
            str(root),
            "source",
            "add",
            str(src),
            "--id",
            "S1",
            "--type",
            "paper",
            "--citation",
            citation,
            "--keep-path",
        ]
    )
    assert rc == 0
    rows = load_registry(root / "ledger" / "sources.jsonl")
    assert rows["S1"]["citation"] == citation
