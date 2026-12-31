import subprocess

from claims_ledger.renumber import tree_files


def test_renumber_reads_literal_tree_paths(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init", "-q")
    names = ["café.md", "plain.md"]
    for name in names:
        (tmp_path / name).write_text("data")
    git("add", ".")
    tree = git("write-tree")
    assert sorted(path for _, _, path in tree_files(tmp_path, tree)) == names
