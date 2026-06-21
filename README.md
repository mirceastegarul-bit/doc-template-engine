# doc-template-engine

**Generate documents from plain-text templates — merge fields, conditional blocks, and validation for unresolved placeholders — with zero dependencies.**

---

## What it does

```
 .tmpl file          JSON records          output docs
┌──────────┐         ┌──────────┐         ┌──────────────────┐
│ Template │──────▶  │ Records  │──────▶  │ out/client-1.txt │
│ with     │  render │ [{id,    │  batch  │ out/client-2.txt │
│<< merge>>│         │  data}]  │         │ out/client-3.txt │
│[[ IF ]] │         └──────────┘         └──────────────────┘
└──────────┘                                       │
                                                   ▼
                                        render_report.md
                                        (which records
                                         were clean / had
                                         unresolved fields)
```

Pipeline:

1. **Conditionals** — evaluate `[[ IF field op value ]] ... [[ ELSE ]] ... [[ ENDIF ]]` blocks first.
2. **Merge fields** — substitute `<< field >>` and `<< client.name >>` (dotted paths) from record data.
3. **Validation** — collect any tokens still unresolved and report them per-record.

---

## Quickstart

```bash
# No install needed — standard library only
python -m doc_template \
  --template data/service_agreement.tmpl \
  --records  data/sample_records.json \
  --out      reports
```

Expected output:

```
Template : data/service_agreement.tmpl
Records  : data/sample_records.json
Output   : reports

  [           OK            ] client-001 -> reports/out/client-001.txt
  [           OK            ] client-002 -> reports/out/client-002.txt
  [           OK            ] client-003 -> reports/out/client-003.txt
  [   WARN (5 unresolved)   ] client-004-incomplete -> reports/out/client-004-incomplete.txt

Validation report written to reports/render_report.md
```

---

## Sample output — conditional resolving

Template snippet:

```
[[ IF billing.model == hourly ]]
Services will be billed at a rate of << billing.rate >> per hour.
[[ ELSE ]]
Services will be billed at a fixed project fee of << billing.fixed_fee >>.
[[ ENDIF ]]

[[ IF client.nda_required == true ]]
A separate Non-Disclosure Agreement has been executed concurrently...
[[ ELSE ]]
The confidentiality provisions of this Agreement constitute the entire...
[[ ENDIF ]]
```

Rendered for `client-002` (hourly billing, no NDA):

```
Services will be billed at a rate of £185 per hour.
Invoices will be issued bi-weekly and are due within 14 days of receipt.

The confidentiality provisions of this Agreement constitute the entire
non-disclosure arrangement between the parties.
```

---

## Running the tests

```bash
PYTHONPATH=. python3 -c "
import sys; sys.path.insert(0, 'tests')
import test_engine as t
[getattr(t,n)() for n in sorted(dir(t)) if n.startswith('test_')]
print('TESTS OK')
"
```

25 tests covering merge-field substitution, dotted-path resolution, conditional true/false branches, numeric comparisons, sequential blocks, unresolved-placeholder detection, and validator union logic.

---

## Project layout

```
doc-template-engine/
├── doc_template/
│   ├── __init__.py         — public API re-exports
│   ├── __main__.py         — python -m doc_template entry point
│   ├── models.py           — Template, Record, RenderResult dataclasses
│   ├── tokens.py           — merge-field parsing and substitution
│   ├── conditionals.py     — [[ IF ]] block evaluation
│   ├── engine.py           — render() — conditionals then merge fields
│   ├── validator.py        — ValidationReport from RenderResult
│   └── pipeline.py         — batch runner + CLI (main())
├── data/
│   ├── service_agreement.tmpl   — generic service engagement template
│   └── sample_records.json      — 4 synthetic client records
├── tests/
│   └── test_engine.py      — 25 plain-function tests (no pytest required)
├── reports/
│   └── sample_render_report.md  — committed sample validation report
├── pyproject.toml
├── LICENSE
└── README.md
```

---

## Syntax reference

### Merge fields

```
<< field >>
<< client.name >>
<< engagement.start_date >>
```

Dotted paths traverse nested JSON objects. Missing fields are left intact and reported as unresolved.

### Conditional blocks

```
[[ IF field op value ]]
  ...true branch...
[[ ELSE ]]
  ...false branch...
[[ ENDIF ]]
```

Operators: `==`, `!=`, `>`, `<`, `>=`, `<=`

Comparison is numeric when both sides parse as floats; otherwise case-sensitive string comparison. The `[[ ELSE ]]` clause is optional. Blocks may not be nested.

---

## License

MIT — Copyright (c) 2026 Mircea Stegaru
