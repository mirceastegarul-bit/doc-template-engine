"""doc-template-engine: document generation from templates with merge fields and conditional logic."""

from .engine import render
from .models import Record, RenderResult, Template

__all__ = ["Template", "Record", "RenderResult", "render"]
