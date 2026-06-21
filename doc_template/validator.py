"""Validation utilities for rendered documents.

After rendering, a document may still contain unresolved placeholder tokens
if the data record was incomplete. This module provides a structured report
of such issues.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import RenderResult
from .tokens import find_tokens


@dataclass
class ValidationReport:
    """Summary of validation findings for a single rendered document.

    Attributes:
        record_id: Identifier of the record that was rendered.
        unresolved_tokens: Merge-field paths still present as raw tokens in
            the rendered text (i.e. not substituted).
        is_valid: True when no unresolved tokens remain.
    """

    record_id: str
    unresolved_tokens: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True if no unresolved tokens are present."""
        return len(self.unresolved_tokens) == 0


def validate(result: RenderResult) -> ValidationReport:
    """Build a :class:`ValidationReport` for a :class:`RenderResult`.

    The report is derived from the ``unresolved`` list already collected during
    rendering, cross-checked against tokens still visible in the final text.
    This catches any edge cases where substitution logic and token-detection
    disagree.

    Args:
        result: A :class:`~doc_template.models.RenderResult` to inspect.

    Returns:
        A :class:`ValidationReport` describing any remaining placeholders.

    Example:
        >>> from doc_template.models import RenderResult
        >>> r = RenderResult(record_id="r1", text="Hi << missing >>", unresolved=["missing"])
        >>> report = validate(r)
        >>> report.is_valid
        False
        >>> report.unresolved_tokens
        ['missing']
    """
    # Combine tokens reported during render with those still detectable in text
    from_render = set(result.unresolved)
    from_scan = set(find_tokens(result.text))
    combined = sorted(from_render | from_scan)
    return ValidationReport(record_id=result.record_id, unresolved_tokens=combined)
