"""Batch rendering pipeline and CLI entry point.

The pipeline reads a template file and a JSON array of records, renders each
record, writes individual output documents, validates them, and produces a
markdown summary report.

CLI usage::

    python -m doc_template \\
        --template data/service_agreement.tmpl \\
        --records  data/sample_records.json \\
        --out      reports

Output structure::

    <out>/out/<record_id>.txt     — rendered document per record
    <out>/render_report.md        — validation summary
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .engine import render
from .models import Record, Template
from .validator import ValidationReport, validate


def load_template(path: Path) -> Template:
    """Load a template from a plain-text file.

    Args:
        path: Filesystem path to the ``.tmpl`` file.

    Returns:
        A :class:`~doc_template.models.Template` instance.

    Raises:
        FileNotFoundError: If *path* does not exist.
    """
    source = path.read_text(encoding="utf-8")
    return Template(source=source, name=path.stem)


def load_records(path: Path) -> list[Record]:
    """Load records from a JSON file.

    The file must contain a JSON array of objects. Each object must have an
    ``"id"`` key (string) and any additional keys become the record's data.

    Args:
        path: Filesystem path to the ``.json`` file.

    Returns:
        List of :class:`~doc_template.models.Record` instances.

    Raises:
        FileNotFoundError: If *path* does not exist.
        ValueError: If the JSON is not a list of objects, or any object lacks
            an ``"id"`` field.
    """
    raw: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"Expected a JSON array in {path}, got {type(raw).__name__}")
    records: list[Record] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"Item {i} in {path} is not a JSON object")
        record_id = item.get("id")
        if not record_id:
            raise ValueError(f"Item {i} in {path} is missing an 'id' field")
        data = {k: v for k, v in item.items() if k != "id"}
        records.append(Record(id=str(record_id), data=data))
    return records


def _write_text(path: Path, content: str) -> None:
    """Write *content* to *path*, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _build_report(reports: list[ValidationReport], template_name: str) -> str:
    """Construct the markdown render report.

    Args:
        reports: Validation reports for every rendered record.
        template_name: Name of the template used.

    Returns:
        Markdown-formatted report string.
    """
    clean = [r for r in reports if r.is_valid]
    dirty = [r for r in reports if not r.is_valid]

    lines: list[str] = [
        f"# Render Report — `{template_name}`",
        "",
        f"**Total records:** {len(reports)}  ",
        f"**Clean:** {len(clean)}  ",
        f"**With unresolved tokens:** {len(dirty)}",
        "",
        "---",
        "",
    ]

    if clean:
        lines.append("## Clean Renders")
        lines.append("")
        for r in clean:
            lines.append(f"- `{r.record_id}` — all fields resolved")
        lines.append("")

    if dirty:
        lines.append("## Unresolved Tokens")
        lines.append("")
        for r in dirty:
            token_list = ", ".join(f"`{t}`" for t in r.unresolved_tokens)
            lines.append(f"- `{r.record_id}` — unresolved: {token_list}")
        lines.append("")

    return "\n".join(lines)


def run(template_path: Path, records_path: Path, out_dir: Path) -> None:
    """Execute the full render pipeline.

    Loads the template and records, renders each record, writes output
    documents to ``<out_dir>/out/<id>.txt``, and writes the validation
    report to ``<out_dir>/render_report.md``.

    Args:
        template_path: Path to the template file.
        records_path: Path to the JSON records file.
        out_dir: Root directory for all outputs.
    """
    template = load_template(template_path)
    records = load_records(records_path)

    reports: list[ValidationReport] = []

    for record in records:
        result = render(template, record)
        doc_path = out_dir / "out" / f"{record.id}.txt"
        _write_text(doc_path, result.text)
        report = validate(result)
        reports.append(report)
        status = "OK" if report.is_valid else f"WARN ({len(report.unresolved_tokens)} unresolved)"
        print(f"  [{status:^25}] {record.id} -> {doc_path}")

    report_md = _build_report(reports, template.name)
    report_path = out_dir / "render_report.md"
    _write_text(report_path, report_md)
    print(f"\nValidation report written to {report_path}")


def main() -> None:
    """CLI entry point for the doc-template-engine pipeline.

    Parses command-line arguments and delegates to :func:`run`.
    """
    parser = argparse.ArgumentParser(
        prog="doc_template",
        description="Render document templates with merge fields and conditional logic.",
    )
    parser.add_argument(
        "--template",
        required=True,
        type=Path,
        metavar="PATH",
        help="Path to the .tmpl template file.",
    )
    parser.add_argument(
        "--records",
        required=True,
        type=Path,
        metavar="PATH",
        help="Path to the JSON records file (array of objects with 'id' key).",
    )
    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        metavar="DIR",
        help="Output directory. Rendered docs go to <DIR>/out/, report to <DIR>/render_report.md.",
    )

    args = parser.parse_args()

    if not args.template.exists():
        print(f"ERROR: template not found: {args.template}", file=sys.stderr)
        sys.exit(1)
    if not args.records.exists():
        print(f"ERROR: records file not found: {args.records}", file=sys.stderr)
        sys.exit(1)

    print(f"Template : {args.template}")
    print(f"Records  : {args.records}")
    print(f"Output   : {args.out}")
    print()

    run(args.template, args.records, args.out)
