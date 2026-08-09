import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from guard.cli import main


SCHEMA = {
    "type": "object",
    "required": ["id", "answer"],
    "properties": {
        "id": {"type": "string"},
        "answer": {"type": "string"},
    },
}


class GuardCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.schema_path = self.root / "out.schema.json"
        self.schema_path.write_text(json.dumps(SCHEMA), encoding="utf-8")
        self.responses = self.root / "responses.jsonl"
        rows = [
            {"id": "a", "answer": "one"},
            {"id": "b"},
            {"id": "c", "answer": "three"},
        ]
        self.responses.write_text(
            "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_accepted_rows_are_written(self):
        out = self.root / "clean.jsonl"
        code = main(
            [
                str(self.responses),
                "--schema",
                str(self.schema_path),
                "--out",
                str(out),
                "--db",
                str(self.root / "q.db"),
            ]
        )
        self.assertEqual(code, 0)
        lines = out.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)

    def test_invalid_rows_land_in_quarantine(self):
        db = self.root / "q.db"
        main(
            [
                str(self.responses),
                "--schema",
                str(self.schema_path),
                "--out",
                str(self.root / "clean.jsonl"),
                "--db",
                str(db),
            ]
        )
        with sqlite3.connect(db) as conn:
            rows = conn.execute("SELECT line_no, reason FROM quarantined").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], 2)
        self.assertIn("answer", rows[0][1])

    def test_fail_on_invalid_sets_exit_code(self):
        code = main(
            [
                str(self.responses),
                "--schema",
                str(self.schema_path),
                "--out",
                str(self.root / "clean.jsonl"),
                "--db",
                str(self.root / "q.db"),
                "--fail-on-invalid",
            ]
        )
        self.assertEqual(code, 1)
