"""source add --keep-path records a file outside the project tree by absolute path."""

import json

import pytest

from claims_ledger import cli


@pytest.mark.xfail(
    strict=True,
    reason="149: --keep-path is documented as 'the row names the file in the tree', and a file "
    "outside the project is recorded by its absolute path",
)
def test_keep_path_registration_names_a_file_in_the_tree(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    assert cli.main(["--root", str(root), "init"]) == 0
    outside = tmp_path / "outside.txt"
    outside.write_text("text that lives outside the project\n", encoding="utf-8")
    rc = cli.main(
        [
            "--root",
            str(root),
            "source",
            "add",
            str(outside),
            "--id",
            "o1",
            "--type",
            "paper",
            "--citation",
            "c",
            "--keep-path",
        ]
    )
    rows = [
        json.loads(ln)
        for ln in (root / "ledger" / "sources.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    named = [r["bytes"] for r in rows if "bytes" in r]
    assert not (
        rc == 0 and any(not (root / b).resolve().is_relative_to(root.resolve()) for b in named)
    ), f"exit {rc}, registry row names bytes outside the tree: {named}"
