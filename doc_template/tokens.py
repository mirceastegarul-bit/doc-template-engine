"""Merge-field token parsing and substitution.

Merge fields are written as ``<< field >>`` or ``<< client.name >>``.
Dotted paths are resolved recursively through nested dictionaries.
"""

from __future__ import annotations

import re
from typing import Any

from .models import Record

# Pattern: << field >> — optional whitespace, one or more non->> chars
_TOKEN_RE = re.compile(r"<<\s*([^>]+?)\s*>>")


def find_tokens(text: str) -> list[str]:
    """Return all merge-field paths found in *text*, in order of appearance.

    Duplicate paths are included as many times as they appear.

    Args:
        text: Raw template text to scan.

    Returns:
        Ordered list of field-path strings (e.g. ``["client.name", "date"]``).

    Example:
        >>> find_tokens("Hello << client.name >>, signed on << date >>.")
        ['client.name', 'date']
    """
    return [m.group(1) for m in _TOKEN_RE.finditer(text)]


def _resolve_path(path: str, record: Record) -> tuple[str | None, bool]:
    """Resolve a single dotted path against *record*.

    Args:
        path: Dot-separated key path.
        record: The data record to query.

    Returns:
        A tuple ``(str_value, resolved)`` where *resolved* is False if the
        path produced ``None``.
    """
    value: Any = record.get(path)
    if value is None:
        return None, False
    return str(value), True


def substitute(text: str, record: Record) -> tuple[str, list[str]]:
    """Replace all merge fields in *text* with values from *record*.

    Fields that cannot be resolved are left as-is in the output, and their
    paths are collected into the returned list.

    Args:
        text: Template text containing ``<< field >>`` placeholders.
        record: Data record supplying substitution values.

    Returns:
        A tuple ``(rendered_text, unresolved_paths)`` where *unresolved_paths*
        is a deduplicated list of field paths that had no value in *record*.

    Example:
        >>> from .models import Record
        >>> r = Record(id="x", data={"name": "Ada"})
        >>> substitute("Hi << name >> and << missing >>.", r)
        ('Hi Ada and << missing >>.', ['missing'])
    """
    unresolved: list[str] = []
    seen_unresolved: set[str] = set()

    def replacer(m: re.Match) -> str:  # type: ignore[type-arg]
        path = m.group(1)
        value, resolved = _resolve_path(path, record)
        if resolved:
            return value  # type: ignore[return-value]
        if path not in seen_unresolved:
            unresolved.append(path)
            seen_unresolved.add(path)
        return m.group(0)  # leave token intact

    rendered = _TOKEN_RE.sub(replacer, text)
    return rendered, unresolved
