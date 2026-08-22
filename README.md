# model-json-guard

Validate JSONL model responses against a JSON Schema file, keep the rows that
pass, and quarantine the rest in sqlite with the first errors that were found.

## Quick start

```sh
python -m guard.cli responses.jsonl --schema out.schema.json --out clean.jsonl
```

Accepted rows go to `clean.jsonl`. Rejected rows are inserted into
`quarantine.db` so they can be inspected or replayed later.

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `responses` | required | JSONL file to validate |
| `--schema` | required | JSON Schema describing one response |
| `--db` | `quarantine.db` | sqlite file for rejected rows |
| `--out` | stdout | destination for accepted rows |
| `--fail-on-invalid` | off | exit 1 when any row is quarantined |

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | every row passed, or failures were recorded without the strict flag |
| 1 | `--fail-on-invalid` was set and at least one row was quarantined |
| 2 | bad arguments, unreadable schema, or missing input file |

## Sample run

Input:

```json
{"id": "r-1", "answer": "yes"}
{"id": "r-2"}
```

Output on stderr:

```text
accepted=1 quarantined=1
```

Quarantine row:

```text
line_no  payload        reason
2        {"id": "r-2"}  $.answer: missing required key 'answer'
```

## Schema subset

Supported keywords: `type`, `enum`, `required`, `properties`,
`additionalProperties`, `items`, `minimum`, `maximum`, `minLength`,
`maxLength`, `minItems`, `maxItems`. Unknown keywords are ignored.

## Tests

```sh
python -m unittest discover -s tests -v
```
