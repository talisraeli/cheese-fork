"""Tests for ci/english_catalog.py. Run with: python3 -m unittest discover -s ci/tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import english_catalog  # noqa: E402


class AvailableSemestersTest(unittest.TestCase):
    def write(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "semesters.js"
        path.write_text(text, encoding="utf-8")
        return path

    def test_reads_the_sites_data_file_by_default(self):
        semesters = english_catalog.available_semesters()
        self.assertIn("202401", semesters)
        self.assertTrue(all(not key.endswith("_") for key in semesters))

    def test_parses_a_multiline_object_and_skips_unpublished_semesters(self):
        path = self.write(
            "'use strict';\n\n"
            "var availableSemesters = {\n"
            '    "202501": {"start": "2025-10-29", "end": "2026-01-29"},\n'
            '    "202502_": {"start": "2026-03-22", "end": "2026-07-09"}\n'
            "};\n"
        )
        self.assertEqual(english_catalog.available_semesters(path), ["202501"])

    def test_raises_a_clear_error_when_the_variable_is_missing(self):
        path = self.write("'use strict';\n\nvar somethingElse = {};\n")
        with self.assertRaisesRegex(RuntimeError, "availableSemesters not found"):
            english_catalog.available_semesters(path)


if __name__ == "__main__":
    unittest.main()
