# tests/qe

Reproductions of claims-ledger defects, written and owned by the quality-engineering
scope. The oracle is not edited by the party it indicts: the code under `src/` is
written by someone else, and the tests that assert against it live here, where the
author of the code does not write.

## Layout

One file per property under attack (for example `test_<property>.py`), not one per
issue. A reproduction sits beside the other cases that attack the same property, so a
fix is checked against the whole property and not only the report that found it. Shared
fixtures and helpers are imported from `tests/conftest.py`; they are not copied here.

## Known-red convention

A reproduced defect is a test marked `xfail(strict=True)` whose `reason` names the
issue number and quotes the sentence of the docs or docstring the test holds the code
to:

```python
@pytest.mark.xfail(
    strict=True,
    reason='#NN: docs/FRESHNESS.md says "<the sentence the code is held to>"',
)
def test_...(project): ...
```

Strict xfail passes while the defect stands and fails once it is fixed, so a fix
cannot land quietly. Per `QUALITY.md` ("What happens to a defect"), the case is
checked to fail against the unfixed code before the fix lands.

## The flip

When the defect is fixed, the strict xfail fails the suite. Remove the marker and keep
the test as the regression guard. Do not delete it and do not weaken it to match the
fixed behaviour.
