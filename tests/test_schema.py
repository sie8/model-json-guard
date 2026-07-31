import unittest

from guard.schema import summarize, type_matches, validate


SCHEMA = {
    "type": "object",
    "required": ["id", "answer"],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "string", "minLength": 3},
        "answer": {"type": "string"},
        "score": {"type": "number", "minimum": 0, "maximum": 1},
        "tags": {"type": "array", "items": {"type": "string"}, "maxItems": 3},
        "status": {"enum": ["ok", "retry", "drop"]},
    },
}


class TypeMatchTest(unittest.TestCase):
    def test_booleans_are_not_integers(self):
        self.assertFalse(type_matches(True, "integer"))
        self.assertTrue(type_matches(3, "integer"))

    def test_number_accepts_float(self):
        self.assertTrue(type_matches(0.25, "number"))


class ValidateTest(unittest.TestCase):
    def test_accepts_complete_row(self):
        row = {"id": "r-1", "answer": "yes", "score": 0.5, "tags": ["a"]}
        self.assertEqual(validate(row, SCHEMA), [])

    def test_reports_missing_key(self):
        errors = validate({"id": "r-1"}, SCHEMA)
        self.assertTrue(any("answer" in item for item in errors))

    def test_reports_unexpected_key(self):
        row = {"id": "r-1", "answer": "yes", "extra": 1}
        errors = validate(row, SCHEMA)
        self.assertTrue(any("unexpected key" in item for item in errors))

    def test_reports_bad_enum(self):
        row = {"id": "r-1", "answer": "yes", "status": "later"}
        errors = validate(row, SCHEMA)
        self.assertTrue(any("not one of" in item for item in errors))

    def test_checks_nested_items(self):
        row = {"id": "r-1", "answer": "yes", "tags": ["a", 2]}
        errors = validate(row, SCHEMA)
        self.assertTrue(any("$.tags[1]" in item for item in errors))

    def test_checks_string_length(self):
        errors = validate({"id": "x", "answer": "yes"}, SCHEMA)
        self.assertTrue(any("shorter than 3" in item for item in errors))

    def test_summarize_trims_long_error_lists(self):
        text = summarize(["a", "b", "c", "d"])
        self.assertIn("(+1 more)", text)
