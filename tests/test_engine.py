"""Tests for the doc-template-engine package.

These are plain functions (no pytest required) — run with:

    PYTHONPATH=<repo_root>:<repo_root>/tests python3 -c "
        import test_engine as t
        [getattr(t,n)() for n in dir(t) if n.startswith('test_')]
        print('TESTS OK')
    "

All assertions use Python's built-in ``assert`` statement.
"""

from __future__ import annotations

from doc_template.conditionals import evaluate
from doc_template.engine import render
from doc_template.models import Record, RenderResult, Template
from doc_template.tokens import find_tokens, substitute
from doc_template.validator import validate


# ---------------------------------------------------------------------------
# Token tests
# ---------------------------------------------------------------------------


def test_find_tokens_returns_all_paths() -> None:
    """find_tokens should return every merge-field path in order."""
    text = "Hello << client.name >>, welcome to << company >>."
    tokens = find_tokens(text)
    assert tokens == ["client.name", "company"], f"Got: {tokens}"


def test_find_tokens_returns_empty_for_plain_text() -> None:
    """find_tokens should return an empty list when no tokens are present."""
    tokens = find_tokens("No placeholders here.")
    assert tokens == [], f"Got: {tokens}"


def test_substitute_simple_field() -> None:
    """substitute should replace a top-level field token."""
    record = Record(id="r1", data={"name": "Ada"})
    result, unresolved = substitute("Hello << name >>!", record)
    assert result == "Hello Ada!", f"Got: {result!r}"
    assert unresolved == [], f"Got: {unresolved}"


def test_substitute_dotted_path() -> None:
    """substitute should resolve nested dotted paths."""
    record = Record(id="r1", data={"client": {"name": "Grace"}})
    result, unresolved = substitute("Hi << client.name >>.", record)
    assert result == "Hi Grace.", f"Got: {result!r}"
    assert unresolved == [], f"Got: {unresolved}"


def test_substitute_missing_field_left_intact() -> None:
    """substitute should leave unresolved tokens in the output unchanged."""
    record = Record(id="r1", data={"name": "Alan"})
    result, unresolved = substitute("Name: << name >>, Score: << score >>.", record)
    assert "Alan" in result
    assert "<< score >>" in result
    assert unresolved == ["score"], f"Got: {unresolved}"


def test_substitute_deduplicates_unresolved() -> None:
    """substitute should list each unresolved path only once."""
    record = Record(id="r1", data={})
    _, unresolved = substitute("<< x >> and << x >> again.", record)
    assert unresolved == ["x"], f"Got: {unresolved}"


def test_substitute_deep_dotted_path() -> None:
    """substitute should resolve deeply nested dotted paths."""
    record = Record(id="r1", data={"a": {"b": {"c": "deep"}}})
    result, unresolved = substitute("<< a.b.c >>", record)
    assert result == "deep", f"Got: {result!r}"
    assert unresolved == []


# ---------------------------------------------------------------------------
# Conditional tests
# ---------------------------------------------------------------------------


def test_evaluate_if_true_branch_selected() -> None:
    """evaluate should return the true branch when the condition holds."""
    record = Record(id="r1", data={"plan": "premium"})
    text = "[[ IF plan == premium ]]Gold tier[[ ELSE ]]Silver tier[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "Gold tier", f"Got: {result!r}"


def test_evaluate_if_false_branch_selected() -> None:
    """evaluate should return the false branch when the condition does not hold."""
    record = Record(id="r1", data={"plan": "basic"})
    text = "[[ IF plan == premium ]]Gold tier[[ ELSE ]]Silver tier[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "Silver tier", f"Got: {result!r}"


def test_evaluate_no_else_false_becomes_empty() -> None:
    """evaluate should emit an empty string for the false branch when ELSE is absent."""
    record = Record(id="r1", data={"active": "false"})
    text = "Prefix.[[ IF active == true ]]ACTIVE[[ ENDIF ]]Suffix."
    result = evaluate(text, record)
    assert "ACTIVE" not in result
    assert "Prefix." in result
    assert "Suffix." in result


def test_evaluate_numeric_comparison_gt() -> None:
    """evaluate should handle numeric > comparisons."""
    record = Record(id="r1", data={"count": "5"})
    text = "[[ IF count > 3 ]]Many[[ ELSE ]]Few[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "Many", f"Got: {result!r}"


def test_evaluate_numeric_comparison_lte() -> None:
    """evaluate should handle numeric <= comparisons."""
    record = Record(id="r1", data={"score": "100"})
    text = "[[ IF score <= 100 ]]Pass[[ ELSE ]]Fail[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "Pass", f"Got: {result!r}"


def test_evaluate_missing_field_selects_false_branch() -> None:
    """evaluate should select the false branch when the field is absent."""
    record = Record(id="r1", data={})
    text = "[[ IF missing == yes ]]YES[[ ELSE ]]NO[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "NO", f"Got: {result!r}"


def test_evaluate_sequential_blocks() -> None:
    """evaluate should process sequential (non-nested) conditional blocks independently."""
    record = Record(id="r1", data={"a": "1", "b": "2"})
    text = (
        "[[ IF a == 1 ]]A-true[[ ELSE ]]A-false[[ ENDIF ]] "
        "[[ IF b == 9 ]]B-true[[ ELSE ]]B-false[[ ENDIF ]]"
    )
    result = evaluate(text, record)
    assert "A-true" in result
    assert "B-false" in result


def test_evaluate_inequality() -> None:
    """evaluate should handle the != operator."""
    record = Record(id="r1", data={"status": "active"})
    text = "[[ IF status != inactive ]]Running[[ ELSE ]]Stopped[[ ENDIF ]]"
    result = evaluate(text, record)
    assert result.strip() == "Running", f"Got: {result!r}"


# ---------------------------------------------------------------------------
# Engine (integration) tests
# ---------------------------------------------------------------------------


def test_render_clean_document() -> None:
    """render should produce a clean RenderResult when all fields are present."""
    tmpl = Template(source="Dear << client.name >>,\nDate: << date >>.", name="t")
    record = Record(id="r1", data={"client": {"name": "Eve"}, "date": "2026-01-01"})
    result = render(tmpl, record)
    assert result.text == "Dear Eve,\nDate: 2026-01-01."
    assert result.is_clean
    assert result.unresolved == []


def test_render_unresolved_tokens_reported() -> None:
    """render should report tokens that cannot be resolved."""
    tmpl = Template(source="Ref: << ref >>, Missing: << no_such_field >>.", name="t")
    record = Record(id="r1", data={"ref": "ABC-001"})
    result = render(tmpl, record)
    assert "ABC-001" in result.text
    assert "<< no_such_field >>" in result.text
    assert result.unresolved == ["no_such_field"]
    assert not result.is_clean


def test_render_conditionals_and_merges_combined() -> None:
    """render should resolve both conditionals and merge fields in one pass."""
    source = (
        "Hello << name >>.\n"
        "[[ IF vip == true ]]You have VIP access.[[ ELSE ]]Standard access.[[ ENDIF ]]\n"
        "Account: << account.id >>."
    )
    tmpl = Template(source=source, name="combo")
    record = Record(id="r1", data={"name": "Lena", "vip": "true", "account": {"id": "X99"}})
    result = render(tmpl, record)
    assert "Hello Lena." in result.text
    assert "VIP access" in result.text
    assert "Standard access" not in result.text
    assert "X99" in result.text
    assert result.is_clean


def test_render_false_conditional_and_unresolved() -> None:
    """render should handle false conditionals and still track unresolved tokens."""
    source = (
        "[[ IF tier == gold ]]Premium clause.[[ ELSE ]]Standard clause.[[ ENDIF ]]\n"
        "Contact: << contact.email >>."
    )
    tmpl = Template(source=source, name="mix")
    record = Record(id="r1", data={"tier": "silver"})
    result = render(tmpl, record)
    assert "Standard clause." in result.text
    assert "Premium clause." not in result.text
    assert "contact.email" in result.unresolved


# ---------------------------------------------------------------------------
# Validator tests
# ---------------------------------------------------------------------------


def test_validate_clean_result() -> None:
    """validate should report is_valid=True for a result with no unresolved tokens."""
    rr = RenderResult(record_id="r1", text="All good.", unresolved=[])
    report = validate(rr)
    assert report.is_valid
    assert report.unresolved_tokens == []


def test_validate_detects_unresolved_tokens() -> None:
    """validate should detect tokens still present in the rendered text."""
    rr = RenderResult(
        record_id="r2",
        text="Missing: << ghost >>.",
        unresolved=["ghost"],
    )
    report = validate(rr)
    assert not report.is_valid
    assert "ghost" in report.unresolved_tokens


def test_validate_merges_render_and_scan_findings() -> None:
    """validate should union tokens from the render result and a fresh text scan."""
    # render reported one token, but the text also has another (edge case)
    rr = RenderResult(
        record_id="r3",
        text="A: << alpha >>. B: << beta >>.",
        unresolved=["alpha"],
    )
    report = validate(rr)
    assert "alpha" in report.unresolved_tokens
    assert "beta" in report.unresolved_tokens


# ---------------------------------------------------------------------------
# Record.get tests
# ---------------------------------------------------------------------------


def test_record_get_simple_key() -> None:
    """Record.get should retrieve a top-level key."""
    r = Record(id="r", data={"city": "London"})
    assert r.get("city") == "London"


def test_record_get_dotted_path() -> None:
    """Record.get should traverse nested dicts."""
    r = Record(id="r", data={"client": {"address": {"city": "Oslo"}}})
    assert r.get("client.address.city") == "Oslo"


def test_record_get_missing_returns_none() -> None:
    """Record.get should return None for absent keys."""
    r = Record(id="r", data={"a": "1"})
    assert r.get("b") is None
    assert r.get("a.missing") is None
