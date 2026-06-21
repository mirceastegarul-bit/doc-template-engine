"""Conditional block parsing and evaluation.

Conditional blocks use the syntax::

    [[ IF field op value ]]
    ...true branch...
    [[ ELSE ]]
    ...false branch...
    [[ ENDIF ]]

The ELSE clause is optional. Blocks may not be nested. Sequential
(non-nested) blocks are evaluated left-to-right.

Supported comparison operators: ``==``, ``!=``, ``>``, ``<``, ``>=``, ``<=``.

Field values are retrieved from a :class:`~doc_template.models.Record` via
dotted-path lookup. Comparisons are performed numerically when both sides
parse as floats; otherwise as case-sensitive strings.
"""

from __future__ import annotations

import re

from .models import Record

# Matches [[ IF field op value ]] — no nesting
_IF_RE = re.compile(
    r"\[\[\s*IF\s+([^\]]+?)\s+(==|!=|>=|<=|>|<)\s+([^\]]+?)\s*\]\]",
    re.IGNORECASE,
)
_ELSE_RE = re.compile(r"\[\[\s*ELSE\s*\]\]", re.IGNORECASE)
_ENDIF_RE = re.compile(r"\[\[\s*ENDIF\s*\]\]", re.IGNORECASE)

# Full block: from [[ IF ]] to [[ ENDIF ]]
_BLOCK_RE = re.compile(
    r"\[\[\s*IF\s+(?P<field>[^\]]+?)\s+(?P<op>==|!=|>=|<=|>|<)\s+(?P<value>[^\]]+?)\s*\]\]"
    r"(?P<true_branch>.*?)"
    r"(?:\[\[\s*ELSE\s*\]\](?P<false_branch>.*?))?"
    r"\[\[\s*ENDIF\s*\]\]",
    re.DOTALL | re.IGNORECASE,
)

_OPS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
}


def _coerce(left: str, right: str) -> tuple[object, object]:
    """Coerce two string values to floats when possible, else keep as strings.

    Args:
        left: First operand (raw string from record or literal).
        right: Second operand (literal from template).

    Returns:
        A tuple of the two coerced values.
    """
    try:
        return float(left), float(right)
    except (ValueError, TypeError):
        return str(left), str(right)


def _evaluate_condition(field: str, op: str, value: str, record: Record) -> bool:
    """Evaluate a single IF condition against a record.

    Args:
        field: Dotted-path field name to look up in *record*.
        op: Comparison operator string (e.g. ``"=="``).
        value: Literal value from the template to compare against.
        record: The data record to query.

    Returns:
        True if the condition holds; False otherwise (including when the
        field is absent from the record).
    """
    raw = record.get(field.strip())
    if raw is None:
        return False
    fn = _OPS.get(op)
    if fn is None:
        return False
    left, right = _coerce(str(raw), value.strip())
    try:
        return bool(fn(left, right))
    except TypeError:
        return False


def evaluate(text: str, record: Record) -> str:
    """Evaluate all conditional blocks in *text* using data from *record*.

    Each ``[[ IF ... ]] ... [[ ELSE ]] ... [[ ENDIF ]]`` block is replaced
    with either the true branch or the false branch (empty string if ELSE is
    absent and the condition is false).

    Blocks are processed sequentially; nesting is not supported.

    Args:
        text: Template text that may contain conditional blocks.
        record: Data record used to evaluate conditions.

    Returns:
        The text with all conditional blocks resolved to their selected branch.

    Example:
        >>> from .models import Record
        >>> r = Record(id="x", data={"premium": "true"})
        >>> t = "[[ IF premium == true ]]Gold[[ ELSE ]]Silver[[ ENDIF ]]"
        >>> evaluate(t, r)
        'Gold'
    """

    def replacer(m: re.Match) -> str:  # type: ignore[type-arg]
        field = m.group("field")
        op = m.group("op")
        value = m.group("value")
        true_branch: str = m.group("true_branch") or ""
        false_branch: str = m.group("false_branch") or ""

        if _evaluate_condition(field, op, value, record):
            return true_branch
        return false_branch

    return _BLOCK_RE.sub(replacer, text)
