"""Data models for the doc-template-engine package.

This module defines the core dataclasses used across the package:
Template, Record, and RenderResult.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Template:
    """A parsed document template.

    Attributes:
        source: Raw template string including merge fields and conditional blocks.
        name: Human-readable identifier for the template.
    """

    source: str
    name: str = "unnamed"


@dataclass
class Record:
    """A data record used to populate a template.

    Attributes:
        id: Unique identifier for the record, used when naming output files.
        data: Nested dictionary of field values. Supports dotted-path access
            (e.g. ``client.name`` maps to ``data["client"]["name"]``).
    """

    id: str
    data: dict[str, Any]

    def get(self, path: str) -> Any:
        """Retrieve a value from the record using a dotted-path key.

        Args:
            path: Dot-separated key path, e.g. ``"client.address.city"``.

        Returns:
            The value at the given path, or ``None`` if any segment is missing.

        Example:
            >>> r = Record(id="r1", data={"client": {"name": "Ada"}})
            >>> r.get("client.name")
            'Ada'
            >>> r.get("client.missing") is None
            True
        """
        parts = path.strip().split(".")
        node: Any = self.data
        for part in parts:
            if not isinstance(node, dict):
                return None
            node = node.get(part)
            if node is None:
                return None
        return node


@dataclass
class RenderResult:
    """The outcome of rendering a single template against a single record.

    Attributes:
        record_id: The identifier of the source Record.
        text: The fully (or partially) rendered document text.
        unresolved: List of merge-field tokens that could not be resolved.
    """

    record_id: str
    text: str
    unresolved: list[str] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        """Return True if no unresolved tokens remain."""
        return len(self.unresolved) == 0
