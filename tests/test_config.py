"""Configuration is discovered, validated, and refused when it says something impossible.

A misconfigured ledger that checks nothing is worse than none, so the loader raises
rather than defaulting past a key it does not understand.
"""

import re

import pytest

from claims_ledger.config import (
    ConfigError,
    default_config,
    find_config_file,
    from_table,
    load_config,
)


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def test_defaults_put_the_ledger_under_the_root(tmp_path):
    config = default_config(tmp_path)
    assert config.entries_dir == tmp_path / "ledger" / "entries"
    assert config.registry == tmp_path / "ledger" / "sources.jsonl"
    assert config.cache == tmp_path / "ledger" / "cache"
    assert config.evidence_types == ("lab", "experiment")
    assert config.ground_types == ("lab", "experiment", "entry", "source", "search")


def test_a_standalone_file_is_found_from_a_subdirectory(tmp_path):
    write(tmp_path / "claims-ledger.toml", 'ledger = "record"\n')
    deep = tmp_path / "a" / "b"
    deep.mkdir(parents=True)
    assert find_config_file(deep) == tmp_path / "claims-ledger.toml"
    assert load_config(root=tmp_path).ledger_dir == tmp_path / "record"


def test_a_pyproject_counts_only_when_it_carries_the_table(tmp_path):
    write(tmp_path / "pyproject.toml", '[project]\nname = "unrelated"\n')
    assert find_config_file(tmp_path) is None
    write(
        tmp_path / "pyproject.toml",
        '[project]\nname = "unrelated"\n\n[tool.claims-ledger]\nledger = "claims"\n',
    )
    assert find_config_file(tmp_path) == tmp_path / "pyproject.toml"
    assert load_config(root=tmp_path).ledger_dir == tmp_path / "claims"


def test_the_table_may_be_nested_or_bare_in_a_standalone_file(tmp_path):
    write(tmp_path / "claims-ledger.toml", '[tool.claims-ledger]\nledger = "nested"\n')
    assert load_config(root=tmp_path).ledger_dir == tmp_path / "nested"


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ('ledger = "top"\n[tool.claims-ledger]\ncache = "c"\n', "ledger"),
        ('ledgr = "typo"\n[tool.claims-ledger]\nledger = "nested"\n', "ledgr"),
        ('[tool.claims-ledger]\nledger = "nested"\n[tool.ruff]\nline-length = 1\n', "tool.ruff"),
    ],
    ids=["a-known-key", "a-misspelling", "a-sibling-tool-table"],
)
def test_a_key_beside_the_nested_table_is_refused_by_name(tmp_path, text, named):
    write(tmp_path / "claims-ledger.toml", text)
    with pytest.raises(ConfigError, match=rf"key\(s\) {re.escape(named)} sit outside"):
        load_config(root=tmp_path)


def test_an_unknown_key_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="unknown key"):
        from_table({"ledgers": "typo"}, tmp_path)


def test_a_key_of_the_wrong_type_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="documents is str"):
        from_table({"documents": "*.md"}, tmp_path)


def test_an_evidence_type_may_not_shadow_a_reserved_pointer(tmp_path):
    with pytest.raises(ConfigError, match="reserved pointer type"):
        from_table({"evidence-plain": ["source"]}, tmp_path)


def test_an_evidence_type_is_sectioned_or_plain_but_not_both(tmp_path):
    with pytest.raises(ConfigError, match="both sectioned and plain"):
        from_table({"evidence-sectioned": ["run"], "evidence-plain": ["run"]}, tmp_path)


def test_there_must_be_some_evidence_type(tmp_path):
    with pytest.raises(ConfigError, match="no evidence types"):
        from_table({"evidence-sectioned": [], "evidence-plain": []}, tmp_path)


def test_the_propagation_author_must_be_allowed_to_write_a_verdict(tmp_path):
    with pytest.raises(ConfigError, match="propagation-author"):
        from_table({"verdict-authors": ["me"], "propagation-author": "machine"}, tmp_path)


def test_an_archived_prefix_is_one_uppercase_letter(tmp_path):
    with pytest.raises(ConfigError, match="archived prefix"):
        from_table({"archived-prefixes": ["CP"]}, tmp_path)


def test_a_missing_named_configuration_file_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="no configuration file"):
        load_config(config_path=tmp_path / "absent.toml")


def test_a_merge_renumber_outside_the_three_policies_is_refused(tmp_path):
    """Refused by name rather than read as one of them: a misspelled policy that fell back
    to `off` would be a merge guard that silently stopped guarding."""
    from claims_ledger.config import ConfigError, load_config

    root = tmp_path / "project"
    root.mkdir()
    (root / "claims-ledger.toml").write_text(
        '[tool.claims-ledger]\nledger = "ledger"\nmerge-renumber = "renumber"\n', encoding="utf-8"
    )
    with pytest.raises(ConfigError) as caught:
        load_config(root=root)
    assert "merge-renumber" in str(caught.value)
    assert "'off', 'refuse', 'rewrite'" in str(caught.value).replace('"', "'")


def test_merge_renumber_defaults_to_refusing(tmp_path):
    """A project that has said nothing gets the policy that costs it least: the merge it
    would have made is one `validate` fails on from that commit onward."""
    from claims_ledger.config import default_config, load_config

    root = tmp_path / "project"
    root.mkdir()
    (root / "claims-ledger.toml").write_text(
        '[tool.claims-ledger]\nledger = "ledger"\n', encoding="utf-8"
    )
    assert load_config(root=root).merge_renumber == "refuse"
    assert default_config(root).merge_renumber == "refuse"


@pytest.mark.xfail(
    strict=True,
    reason="issue #110: ConfigError is 'A configuration file that cannot be honoured. "
    "Raised rather than defaulted'; a [tool] claims-ledger value that is not a table "
    "escapes as a TypeError or AttributeError",
)
def test_a_claims_ledger_table_that_is_not_a_table_is_a_config_error(tmp_path):
    for name, text in (
        ("claims-ledger.toml", "[tool]\nclaims-ledger = 5\n"),
        ("claims-ledger.toml", "tool = 1\n"),
        ("pyproject.toml", "[tool]\nclaims-ledger = 5\n"),
    ):
        root = tmp_path / name.replace(".", "-") / str(len(text))
        root.mkdir(parents=True)
        write(root / name, text)
        with pytest.raises(ConfigError):
            load_config(root=root)
