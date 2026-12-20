"""Where the ledger is and what its local vocabulary is.

Everything a project can legitimately name differently lives here: where the entries
sit, which documents may cite them, what an evidence pointer is called, which id
prefixes are quarantined, and which authors may write a verdict. What is settable at all
is the list `KEYS`; what each value has to be, and every consistency rule between them,
is checked in `from_table` as the configuration is read.

A project declares its configuration in `claims-ledger.toml` at the project root, or in
a `[tool.claims-ledger]` table in `pyproject.toml`. With neither, the defaults below
apply and the ledger is expected at `<root>/ledger`.
"""

from __future__ import annotations

import dataclasses
import os
import re
import tomllib
from pathlib import Path

CONFIG_FILENAMES = ("claims-ledger.toml", ".claims-ledger.toml")
PYPROJECT = "pyproject.toml"
TABLE = "claims-ledger"

PLACEMENT_OUTCOMES = ("off", "flag", "fail")
DEFAULT_CITATION_PLACEMENT = "off"
# What `citation-placement` may be set to. Off by default, because the rule is only worth
# turning on once a project's existing citations satisfy it: a setting that reports fifty
# sites the day it ships is one its readers learn to scroll past
# (L0172-citation-placement-is-configured-and-defaults-to-off, cites-as-live).

CITATION_SLUG_POLICIES = ("either", "require", "forbid")
DEFAULT_CITATION_SLUG = "either"
# What a marker carries between the id and the act. `(A0007-<slug>, cites-as-live)` states
# the entry's slug; the `-<slug>` may be left off, and the id alone states the same entry.
# `require` refuses the short form, `forbid` refuses the slug, and `either` — the default —
# asks nothing, because a project that has said nothing about the shape of its markers has
# not chosen one and both forms resolve to the same entry
# (L0285-the-slug-a-marker-carries-is-configured, cites-as-live).

MERGE_RENUMBER_POLICIES = ("off", "refuse", "rewrite")
DEFAULT_MERGE_RENUMBER = "refuse"
# What a merge guard does when the branch being merged holds a number the receiving side
# already holds. `refuse` by default: the merge would land two entries answering to one
# number, which `validate` fails on from that commit onward, so stopping it is the answer
# that costs the operator least. `rewrite` renumbers the incoming branch and lets the
# merge proceed, and is opt-in because rewriting a branch is a thing to have asked for
# (L0243-the-merge-time-policy-is-configured-and-defaults-to-refusing, cites-as-live).

RESERVED_POINTER_TYPES = ("entry", "source", "search", "defect")
# Pointer type names the schema reserves for itself; a project cannot use one of these as
# the name of an evidence type
# (L0052-an-evidence-type-cannot-take-a-reserved-pointer-name, cites-as-live).

DEFAULT_DOCUMENTS = ("*.md", "docs/*.md")
DEFAULT_DOCUMENT_EXCLUDES = ()
DEFAULT_EVIDENCE_SECTIONED = ("lab",)
DEFAULT_EVIDENCE_PLAIN = ("experiment",)
DEFAULT_VERDICT_AUTHORS = ("main", "propagation")
DEFAULT_PROPAGATION_AUTHOR = "propagation"
DEFAULT_ROSTER = "ROSTER.md"

# How a `§ "<section>"` pointer finds its section in the artifact it names. `{name}` is
# the only substitution: it is replaced with the section name, escaped, and everything
# else is an ordinary Python regular expression matched with re.MULTILINE. The default is
# a Markdown heading, which is what every sectioned type meant before this was
# configurable.
#
# A section runs from its own header to the next line matching the same pattern with the
# name slot widened, so the pattern decides both ends. Anchor it at the granularity the
# section really has: `^(?:def|class)[ \t]+{name}\b` treats a top-level Python
# definition as one section, while allowing leading whitespace would end that section at
# the first nested definition and leave everything after it uncompared.
#
# A pattern that can nest says so with a group named `depth`: a match whose `depth` is
# longer than the header's is a subsection of it rather than the start of the next one.
# Without that group every match ends the section, which is what a flat pattern wants.
# The Markdown default nests, because `## Observation` is not ended by `### Detail` under
# it — a default that could not say so would leave every subsection of a pinned section
# outside the comparison, and `#+` cannot be anchored to one depth the way a hand-written
# pattern can.
DEFAULT_SECTION_PATTERN = r"^(?P<depth>#+)\s*{name}\s*$"
NAME_SLOT = "{name}"
# What the name slot becomes when the question is "where does the next section start":
# some name, not this one. Kept off `.` so a pattern anchored with `$` cannot run on.
ANY_NAME = "[^\n]+?"


class ConfigError(Exception):
    """A configuration file that cannot be honoured. Raised rather than defaulted: a
    checker that silently ran under a configuration nobody wrote proves nothing
    (L0063-a-configuration-that-cannot-be-read-stops-the-command, cites-as-live)."""


@dataclasses.dataclass(frozen=True)
class Config:
    """A project's ledger configuration, with every path resolved against `root`."""

    root: Path
    ledger_dir: Path
    entries_dir: Path
    registry: Path
    cache: Path | None
    documents: tuple = DEFAULT_DOCUMENTS
    document_excludes: tuple = DEFAULT_DOCUMENT_EXCLUDES
    roster: str = DEFAULT_ROSTER
    archived_prefixes: tuple = ()
    evidence_sectioned: tuple = DEFAULT_EVIDENCE_SECTIONED
    evidence_plain: tuple = DEFAULT_EVIDENCE_PLAIN
    # ((type name, pattern), …) rather than a dict, because a Config is frozen and is
    # compared and hashed as a whole.
    section_patterns: tuple = ()
    verdict_authors: tuple = DEFAULT_VERDICT_AUTHORS
    propagation_author: str = DEFAULT_PROPAGATION_AUTHOR
    citation_placement: str = DEFAULT_CITATION_PLACEMENT
    # ((paths, policy), …) in the order the project wrote them, the first rule whose
    # paths match a document deciding it; `paths` is None for the rule a bare string
    # makes, which is every document.
    citation_slug: tuple = ((None, DEFAULT_CITATION_SLUG),)
    merge_renumber: str = DEFAULT_MERGE_RENUMBER
    source: Path | None = None  # the file these values were read from, when there was one

    @property
    def evidence_types(self):
        """Pointer type names that name an artifact — the ones a `measured` grade
        requires and an `asserted` grade forbids."""
        return tuple(self.evidence_sectioned) + tuple(self.evidence_plain)

    @property
    def ground_types(self):
        return (*self.evidence_types, "entry", "source", "search")

    def is_sectioned(self, type_name):
        return type_name in self.evidence_sectioned

    def section_pattern(self, type_name):
        """The pattern that finds a section in an artifact of this type. Every sectioned
        type has one; a type the project did not write a pattern for gets the Markdown
        heading that sectioned types have always meant."""
        for name, pattern in self.section_patterns:
            if name == type_name:
                return pattern
        return DEFAULT_SECTION_PATTERN

    def relative(self, path):
        """`path` as the project sees it, for a message a reader has to act on."""
        try:
            return str(Path(path).resolve().relative_to(self.root.resolve()))
        except (ValueError, OSError, RuntimeError):
            # OSError/RuntimeError: resolving a symlink loop. A message about a path we
            # cannot resolve still has to print, so fall back to the path as written.
            return str(path)


def default_config(root):
    """The configuration of a project that has not written one down.

    The default layout is confined the same way a configured one is: a project with no
    `claims-ledger.toml` at all can still have a `ledger` that is a symlink out of the
    tree, and the containment is a property of the tool rather than of the file
    (L0060-the-default-layout-is-confined-too, cites-as-live).
    """
    root = resolved(root)
    ledger = confined(root, "ledger", "ledger")
    return Config(
        root=root,
        ledger_dir=ledger,
        entries_dir=confined(root, "entries", ledger / "entries"),
        registry=confined(root, "registry", ledger / "sources.jsonl"),
        cache=confined(root, "cache", ledger / "cache"),
    )


def find_config_file(start):
    """The nearest configuration file at or above `start`, or None
    (L0057-the-nearest-configuration-at-or-above-the-start-is-used, cites-as-live). A
    `pyproject.toml` counts only when it carries a `[tool.claims-ledger]` table, so a
    package that merely depends on this one is not mistaken for the project root
    (L0056-a-pyproject-is-a-configuration-only-with-the-table, cites-as-live)."""
    start = resolved(start)
    for directory in (start, *start.parents):
        for name in CONFIG_FILENAMES:
            if (directory / name).is_file():
                return directory / name
        candidate = directory / PYPROJECT
        if candidate.is_file() and _pyproject_table(candidate) is not None:
            return candidate
    return None


def _pyproject_table(path):
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    return data.get("tool", {}).get(TABLE)


def _read_table(path):
    path = Path(path)
    if path.name == PYPROJECT:
        table = _pyproject_table(path)
        if table is None:
            raise ConfigError(f"{path} has no [tool.{TABLE}] table")
        return table
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    # A standalone file may use the bare keys or nest them under [tool.claims-ledger],
    # so a table lifted out of a pyproject.toml keeps working when it is moved
    # (L0058-a-table-keeps-working-when-it-leaves-pyproject, cites-as-live).
    tools = data.get("tool")
    if not isinstance(tools, dict) or TABLE not in tools:
        return data
    nested = tools[TABLE]
    # A file that nests its table and also writes keys beside it would have those keys
    # read by nothing, so they are refused by name rather than dropped: a top-level
    # `ledger` the file meant, and a misspelling beside it, would otherwise leave the
    # checks running under defaults nobody wrote
    # (L0320-a-standalone-file-refuses-keys-beside-its-nested-table, cites-as-live).
    stray = sorted(k for k in data if k != "tool")
    stray += sorted(f"tool.{k}" for k in tools if k != TABLE)
    if stray:
        raise ConfigError(
            f"{path}: key(s) {', '.join(stray)} sit outside [tool.{TABLE}], which this "
            f"file also has, and would be ignored; put every setting in one of the two "
            f"layouts"
        )
    return nested


KEYS = {
    "ledger": str,
    "entries": str,
    "registry": str,
    "cache": (str, type(None)),
    "documents": list,
    "document-excludes": list,
    "roster": str,
    "archived-prefixes": list,
    "evidence-sectioned": list,
    "section-patterns": dict,
    "evidence-plain": list,
    "verdict-authors": list,
    "propagation-author": str,
    "citation-placement": str,
    "citation-slug": (str, list),
    "merge-renumber": str,
}
# The whole of what a project may set, and the type each value takes. The schema itself —
# grades, kinds, statuses, citation acts, the fingerprint, the immutability rules — is
# absent from this table on purpose: those are the claims model rather than a project's
# naming, and a project that could rename them would have a different model
# (L0208-the-schema-itself-is-not-configurable, cites-as-live). The types are what
# `from_table` refuses a value by name against
# (L0051-a-configured-value-of-the-wrong-type-is-refused-by-name, cites-as-live).


def _escapes(root, path):
    """Whether `path` lands outside `root`, comparing the two as written."""
    return path != root and root not in path.parents


def resolved(path, what="root"):
    """`path` with its symlinks followed, or a ConfigError naming it.

    A symlink loop reaches pathlib as a RuntimeError on 3.12 and earlier and as the
    unresolved path on 3.14; `--root` pointing at one is a misconfigured root either way,
    not an internal error to ask for a bug report over
    (L0061-an-unresolvable-path-is-a-configuration-error, cites-as-live).
    """
    try:
        return Path(path).resolve()
    except (OSError, RuntimeError) as exc:
        raise ConfigError(
            f"{what} {path} cannot be resolved ({exc}); a symlink loop, or a path that "
            "walks through something that is not a directory"
        ) from exc


def _followed(path):
    """`path` with its symlinks followed, or `path` itself when they cannot be. A loop
    reaches us as an OSError or a RuntimeError depending on the interpreter, and a path
    we cannot resolve is not evidence that it escapes."""
    try:
        return Path(path).resolve()
    except (OSError, RuntimeError):
        return Path(path)


def confined(root, key, value):
    """`root / value` for a path a configuration file names, refused if it leaves `root`.

    An absolute value discards `root` outright — that is what `Path("/a") / "/b"` means —
    and a `..` value walks out of it. For a tool whose subject is confinement, a cloned
    repository's own `claims-ledger.toml` writing entries into /tmp is a hole, so both are
    a ConfigError naming the key rather than a path we quietly honour.

    A symlink is the same hole with a different spelling: a clone carries `ledger ->
    /tmp/outside` as readily as it carries a configuration file, and a lexical check alone
    says yes to it. So the path is checked twice — as written, and with its symlinks
    followed — and the value returned is the one as written, so a ledger reached through a
    symlink that stays inside the root goes on working.

    Ledger: (L0004-configured-paths-stay-under-the-root, cites-as-live).
    """
    lexical = Path(os.path.normpath(root / value))
    if _escapes(root, lexical):
        raise ConfigError(
            f"{key} path `{value}` resolves to {lexical}, outside the project root "
            f"{root}; every path a configuration names must stay under the root"
        )
    followed = _followed(lexical)
    if _escapes(_followed(root), followed):
        # Phrased without "a configuration": the default layout is confined too, and a
        # project that never wrote a configuration file can still carry this symlink.
        raise ConfigError(
            f"{key} path `{value}` is a symlink to {followed}, outside the project root "
            f"{root}; a ledger outside the root is not one this tool will write to"
        )
    return lexical


def leaves_root(root, path):
    """Where `path` really is, when that is outside `root`; None when it is not.

    The same question `confined()` asks of a configured path, asked of a file the tool is
    about to write, through the same escape test rather than through a second one that
    could drift from it
    (L0062-one-test-answers-confinement-for-configured-paths-and-writes, cites-as-live). A
    configuration is not the only thing a clone carries: an entry inside `entries/` can be
    a symlink to anywhere, and following one on a write is a write outside the project
    root — which is the property this package states it has.
    """
    followed = _followed(path)
    return followed if _escapes(_followed(Path(root)), followed) else None


def confined_pattern(root, key, value):
    """A glob pattern a configuration names, refused if it addresses outside `root`.

    Lexical, and only lexical: a pattern is not a path — there is no `*` on disk to
    follow — and what is being closed here is a configuration that points the checkers at
    a file the project does not contain, printing its path and its citations into a
    report. Where a symlink inside the tree leads is the document's own business.
    """
    if not isinstance(value, str):
        raise ConfigError(f"{key} pattern `{value}` is {type(value).__name__}, expected str")
    lexical = Path(os.path.normpath(root / value))
    if _escapes(root, lexical):
        raise ConfigError(
            f"{key} pattern `{value}` addresses {lexical}, outside the project root "
            f"{root}; every path a configuration names must stay under the root"
        )
    return value


def _section_patterns(table, sectioned):
    """((type, pattern), …), every one checked here rather than at the entry that turns
    out to use it. A pattern that does not compile, or that never mentions the section it
    is supposed to find, would otherwise become a checker that quietly matched the wrong
    text or nothing at all
    (L0059-a-section-pattern-is-checked-when-it-is-read, cites-as-live).

    Both substitutions are compiled, because the pattern is used twice: once with the
    section's own name to find where it starts, and once with the name slot widened to
    find where the next one does. A pattern that compiles under one and not the other is
    a section with an end nothing can locate.
    """
    out = []
    for name in sorted(table):
        pattern = table[name]
        if not isinstance(pattern, str):
            raise ConfigError(
                f"section-patterns.{name} is {type(pattern).__name__}, expected a string"
            )
        if name not in sectioned:
            raise ConfigError(
                f"section-patterns names `{name}`, which is not in evidence-sectioned "
                f"{list(sectioned)}; a plain evidence type has no section to find"
            )
        if NAME_SLOT not in pattern:
            raise ConfigError(
                f"section-patterns.{name} does not contain {NAME_SLOT}, so it would find "
                "the same text for every section; the pattern must say where the name goes"
            )
        for slot in (re.escape("x"), ANY_NAME):
            try:
                re.compile(pattern.replace(NAME_SLOT, slot))
            except re.error as exc:
                raise ConfigError(f"section-patterns.{name} is not a regex ({exc})") from None
        out.append((name, pattern))
    return tuple(out)


def _citation_slug(value, root):
    """((paths, policy), …) for `citation-slug`, checked here rather than at the document
    that turns out to be governed by it.

    A string is the whole project's rule, and is kept as one rule whose paths are None:
    every document, including one a glob would have to name explicitly. A list is rules
    in the order they were written, and the first whose paths match a document decides
    it — order the project can see, rather than the order a TOML table happens to
    deserialize in, which is how two readers of one configuration come to disagree about
    which rule won. A document no rule matches is asked nothing, so a project that wants
    a rule everywhere writes a final `paths = ["**"]`
    (L0286-a-path-rule-is-the-first-one-that-matches, cites-as-live).

    The paths are confined like every other pattern a configuration names: a rule that
    addressed outside the root could only ever govern a document the checkers do not
    read.
    """
    if isinstance(value, str):
        if value not in CITATION_SLUG_POLICIES:
            raise ConfigError(
                f"citation-slug `{value}` is not one of {list(CITATION_SLUG_POLICIES)}"
            )
        return ((None, value),)
    out = []
    for i, rule in enumerate(value):
        where = f"citation-slug[{i}]"
        if not isinstance(rule, dict):
            raise ConfigError(
                f"{where} is {type(rule).__name__}, expected a table with `paths` and `slug`"
            )
        unknown = sorted(set(rule) - {"paths", "slug"})
        if unknown:
            raise ConfigError(
                f"{where} has unknown key(s) {', '.join(unknown)}; it takes paths and slug"
            )
        for key in ("paths", "slug"):
            if key not in rule:
                raise ConfigError(
                    f"{where} has no `{key}`; a rule names the paths it governs "
                    "and the slug it asks for"
                )
        if not isinstance(rule["paths"], list) or not rule["paths"]:
            raise ConfigError(f"{where}.paths is not a non-empty list of globs")
        if rule["slug"] not in CITATION_SLUG_POLICIES:
            raise ConfigError(
                f"{where}.slug `{rule['slug']}` is not one of {list(CITATION_SLUG_POLICIES)}"
            )
        paths = tuple(confined_pattern(root, f"{where}.paths", p) for p in rule["paths"])
        out.append((paths, rule["slug"]))
    return tuple(out)


def from_table(table, root, source=None):
    """A Config from a parsed table, with every name checked here rather than at the entry
    that turns out to need it.

    Unknown keys are an error, not a silent no-op: a misspelled key that changes nothing
    is how a project ends up unchecked
    (L0003-unknown-configuration-key-is-an-error, cites-as-live). A value of the wrong
    type is refused by name
    (L0051-a-configured-value-of-the-wrong-type-is-refused-by-name, cites-as-live).

    An evidence type may not take a name the schema reserves for a pointer of its own
    (L0052-an-evidence-type-cannot-take-a-reserved-pointer-name, cites-as-live), nor be
    both sectioned and plain, and a configuration leaving the project without any evidence
    type is refused because a measured grade would have nothing it could rest on
    (L0053-the-evidence-types-are-disjoint-and-there-is-one, cites-as-live). The
    propagation author has to be one of the verdict authors, or every verdict the
    machinery writes would carry an author the ledger declines
    (L0054-the-propagation-author-is-one-of-the-verdict-authors, cites-as-live). A
    quarantined prefix is a single uppercase letter
    (L0055-a-quarantined-prefix-is-a-single-uppercase-letter, cites-as-live). And
    `citation-placement` is one of the three outcomes the setting has, refused here rather
    than read as `off` by a checker that then said nothing
    (L0172-citation-placement-is-configured-and-defaults-to-off, cites-as-live), and
    `merge-renumber` is one of the three a merge guard has, refused on the same account
    (L0243-the-merge-time-policy-is-configured-and-defaults-to-refusing, cites-as-live).
    """
    unknown = sorted(set(table) - set(KEYS))
    if unknown:
        raise ConfigError(f"unknown key(s) {', '.join(unknown)}; known keys are {sorted(KEYS)}")
    for key, want in KEYS.items():
        if key in table and not isinstance(table[key], want):
            names = want if isinstance(want, tuple) else (want,)
            raise ConfigError(
                f"{key} is {type(table[key]).__name__}, expected "
                f"{' or '.join(t.__name__ for t in names)}"
            )

    root = resolved(root)
    ledger = confined(root, "ledger", table.get("ledger", "ledger"))
    documents = tuple(table.get("documents", DEFAULT_DOCUMENTS))
    for pattern in documents:
        confined_pattern(root, "documents", pattern)
    cache = table.get("cache", "cache")
    sectioned = tuple(table.get("evidence-sectioned", DEFAULT_EVIDENCE_SECTIONED))
    plain = tuple(table.get("evidence-plain", DEFAULT_EVIDENCE_PLAIN))
    authors = tuple(table.get("verdict-authors", DEFAULT_VERDICT_AUTHORS))
    propagation = table.get("propagation-author", DEFAULT_PROPAGATION_AUTHOR)

    patterns = _section_patterns(table.get("section-patterns", {}), sectioned)

    clash = sorted(set(sectioned + plain) & set(RESERVED_POINTER_TYPES))
    if clash:
        raise ConfigError(
            f"evidence type(s) {', '.join(clash)} collide with a reserved pointer type "
            f"{sorted(RESERVED_POINTER_TYPES)}"
        )
    both = sorted(set(sectioned) & set(plain))
    if both:
        raise ConfigError(f"evidence type(s) {', '.join(both)} are both sectioned and plain")
    if not sectioned + plain:
        raise ConfigError("no evidence types; a measured grade would have nothing it could rest on")
    if propagation not in authors:
        raise ConfigError(
            f"propagation-author `{propagation}` is not among verdict-authors {list(authors)}"
        )
    for prefix in table.get("archived-prefixes", ()):
        if not (isinstance(prefix, str) and len(prefix) == 1 and prefix.isupper()):
            raise ConfigError(f"archived prefix `{prefix}` is not a single uppercase letter")
    placement = table.get("citation-placement", DEFAULT_CITATION_PLACEMENT)
    if placement not in PLACEMENT_OUTCOMES:
        raise ConfigError(
            f"citation-placement `{placement}` is not one of {list(PLACEMENT_OUTCOMES)}"
        )
    citation_slug = _citation_slug(table.get("citation-slug", DEFAULT_CITATION_SLUG), root)
    merge_renumber = table.get("merge-renumber", DEFAULT_MERGE_RENUMBER)
    if merge_renumber not in MERGE_RENUMBER_POLICIES:
        raise ConfigError(
            f"merge-renumber `{merge_renumber}` is not one of {list(MERGE_RENUMBER_POLICIES)}"
        )

    return Config(
        root=root,
        ledger_dir=ledger,
        entries_dir=confined(root, "entries", ledger / table.get("entries", "entries")),
        registry=confined(root, "registry", ledger / table.get("registry", "sources.jsonl")),
        cache=confined(root, "cache", ledger / cache) if cache else None,
        documents=documents,
        document_excludes=tuple(table.get("document-excludes", DEFAULT_DOCUMENT_EXCLUDES)),
        roster=table.get("roster", DEFAULT_ROSTER),
        archived_prefixes=tuple(table.get("archived-prefixes", ())),
        evidence_sectioned=sectioned,
        evidence_plain=plain,
        section_patterns=patterns,
        verdict_authors=authors,
        propagation_author=propagation,
        citation_placement=placement,
        citation_slug=citation_slug,
        merge_renumber=merge_renumber,
        source=Path(source) if source else None,
    )


def load_config(root=None, config_path=None):
    """The configuration for a project.

    `config_path` names a file directly; `root` overrides the project root that paths
    resolve against. With neither, the nearest configuration file at or above the
    current directory is used, and the defaults apply when there is none.
    """
    if root is not None and not str(root).strip():
        raise ConfigError("root is empty; give a directory or omit --root")
    if config_path is not None:
        path = resolved(config_path, what="the configuration file")
        if not path.is_file():
            raise ConfigError(f"no configuration file at {path}")
        return from_table(_read_table(path), root or path.parent, source=path)
    path = find_config_file(root or Path.cwd())
    if path is None:
        return default_config(root or Path.cwd())
    return from_table(_read_table(path), root or path.parent, source=path)
