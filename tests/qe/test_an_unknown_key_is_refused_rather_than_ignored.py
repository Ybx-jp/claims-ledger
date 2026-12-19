"""A key a configuration file carries is either honoured or refused by name, never dropped."""

import pytest

from claims_ledger.config import ConfigError, load_config


@pytest.mark.xfail(
    strict=True,
    reason="160: 'An unknown key is an error rather than a silent no-op', and a "
    "standalone file's top-level keys are dropped unread once it also has a "
    "[tool.claims-ledger] table",
)
def test_top_level_keys_beside_a_tool_table_are_not_dropped(tmp_path):
    conf = tmp_path / "claims-ledger.toml"
    conf.write_text(
        'misspeled-key = 1\nledger = "/etc"\n[tool.claims-ledger]\ncache = "c"\n',
        encoding="utf-8",
    )
    with pytest.raises(ConfigError):
        load_config(config_path=conf)
