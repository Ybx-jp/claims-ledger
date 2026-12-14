"""A configuration file named with --config is the one a command uses, or it refuses."""

import pytest

from claims_ledger import cli


@pytest.mark.xfail(
    strict=True,
    reason="#140: --config is the 'configuration file to use instead of searching for "
    "one', and init exits 0 having written a different file",
)
def test_init_does_not_succeed_over_a_config_it_ignored(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    named = root / "conf" / "ledger.toml"
    rc = cli.main(["--root", str(root), "--config", str(named), "init"])
    assert rc != 0 or named.exists()
