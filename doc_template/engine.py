"""Core rendering engine.

The engine applies conditional evaluation first, then merge-field substitution,
returning a :class:`~doc_template.models.RenderResult` that captures both the
rendered text and any unresolved tokens.
"""

from __future__ import annotations

from .conditionals import evaluate
from .models import Record, RenderResult, Template
from .tokens import substitute


def render(template: Template, record: Record) -> RenderResult:
    """Render *template* against *record* and return a :class:`RenderResult`.

    Processing order:

    1. Evaluate all ``[[ IF ... ]] ... [[ ENDIF ]]`` conditional blocks.
    2. Substitute all ``<< field >>`` merge tokens.

    Unresolved tokens (fields present in the text but absent from *record*)
    are collected and exposed via :attr:`RenderResult.unresolved`.

    Args:
        template: The template to render.
        record: The data record supplying field values.

    Returns:
        A :class:`RenderResult` with the rendered text and any unresolved tokens.

    Example:
        >>> from doc_template.models import Template, Record
        >>> t = Template(source="Hello << name >>!", name="greeting")
        >>> r = Record(id="r1", data={"name": "Ada"})
        >>> result = render(t, r)
        >>> result.text
        'Hello Ada!'
        >>> result.unresolved
        []
    """
    # Step 1: resolve conditional blocks
    after_conditionals = evaluate(template.source, record)

    # Step 2: substitute merge tokens
    rendered_text, unresolved = substitute(after_conditionals, record)

    return RenderResult(
        record_id=record.id,
        text=rendered_text,
        unresolved=unresolved,
    )
