"""A pointer that does not resolve is diagnosed by what git established about its pin."""

import subprocess

from claims_ledger import resolve
from claims_ledger.schema import open_ledger


def head(root):
    out = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    )
    return out.stdout.strip()


def test_a_sha256_pin_a_rewrite_dropped_is_named_a_rewritten_history(project):
    project.git("init", "-q", "--object-format=sha256")
    project.git("add", "-A")
    project.git("commit", "-qm", "the artifact")
    pin = head(project.root)
    assert project.cl("new", "fraction-law") == 0
    path = next(project.entries.glob("A0001-*.md"))
    project.write_full_entry(path)
    text = path.read_text(encoding="utf-8").replace(
        'lab: docs/note-001.md § "Observation" @working',
        f'lab: docs/note-001.md § "Observation" @{pin}',
    )
    path.write_text(text, encoding="utf-8")
    assert project.cl("sha", "--write", str(path)) == 0
    project.git("add", "-A")
    project.git("commit", "-qm", "the claim")
    old = head(project.root)
    project.git("checkout", "-q", "--orphan", "squashed")
    project.git("commit", "-qm", "squashed")
    project.git("update-ref", "-d", "refs/heads/master")
    project.git("update-ref", "-d", "refs/heads/main")
    project.git("reflog", "expire", "--expire=now", "--all")
    project.git("gc", "-q", "--prune=now")
    for gone in (pin, old):
        assert subprocess.run(
            ["git", "-C", str(project.root), "cat-file", "-e", gone], check=False
        ).returncode
    got = [
        r.message
        for r in resolve.run(open_ledger(root=project.root))
        if r.outcome == "fail" and "does not resolve" in r.message
    ]
    assert len(got) == 1, got
    assert "squashed, rebased or force-pushed" in got[0], got
