"""Command line entry point for the model JSON guard."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from guard.schema import summarize, validate

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS quarantined (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    line_no INTEGER NOT NULL,
    payload TEXT NOT NULL,
    reason TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guard",
        description="Validate JSONL model responses and quarantine bad rows.",
    )
    parser.add_argument("responses", type=Path, help="JSONL file with model responses")
    parser.add_argument("--schema", type=Path, required=True, help="JSON schema file")
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("quarantine.db"),
        help="sqlite database for rejected rows",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="write accepted rows here instead of stdout",
    )
    parser.add_argument(
        "--fail-on-invalid",
        action="store_true",
        help="exit 1 when any row is quarantined",
    )
    return parser


def load_schema(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SystemExit("guard: cannot read schema: %s" % exc)
    except json.JSONDecodeError as exc:
        raise SystemExit("guard: schema is not valid JSON: %s" % exc)
    if not isinstance(data, dict):
        raise SystemExit("guard: schema root must be a JSON object")
    return data


def open_store(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute(SCHEMA_SQL)
    conn.commit()
    return conn


def quarantine(conn: sqlite3.Connection, line_no: int, payload: str, errors: list) -> None:
    conn.execute(
        "INSERT INTO quarantined (line_no, payload, reason) VALUES (?, ?, ?)",
        (line_no, payload, summarize(errors)),
    )
    conn.commit()


def run(args: argparse.Namespace) -> int:
    if not args.responses.is_file():
        raise SystemExit("guard: input file not found: %s" % args.responses)
    schema = load_schema(args.schema)
    conn = open_store(args.db)
    accepted = 0
    rejected = 0
    kept = []
    with args.responses.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                value = json.loads(text)
            except json.JSONDecodeError as exc:
                rejected += 1
                quarantine(conn, line_no, text, ["$: invalid JSON (%s)" % exc.msg])
                continue
            errors = validate(value, schema)
            if errors:
                rejected += 1
                quarantine(conn, line_no, text, errors)
            else:
                accepted += 1
                kept.append(text)
    conn.close()
    if args.out is not None:
        body = "\n".join(kept)
        args.out.write_text(body + ("\n" if body else ""), encoding="utf-8")
    else:
        for text in kept:
            print(text)
    print("accepted=%d quarantined=%d" % (accepted, rejected), file=sys.stderr)
    return rejected


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    rejected = run(args)
    if rejected and args.fail_on_invalid:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
