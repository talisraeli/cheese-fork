"""Tests for what Firebase uploads of the functions. Run with: python3 -m unittest discover -s ci/tests"""

import json
import unittest
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FunctionsUploadTest(unittest.TestCase):
    def test_the_files_the_cloud_install_needs_are_uploaded(self):
        config = json.loads((ROOT / "firebase.json").read_text(encoding="utf-8"))
        ignored = config["functions"]["ignore"]
        # Without pnpm-workspace.yaml, pnpm sees the dependencies' build scripts as unreviewed
        # and fails the install (ERR_PNPM_IGNORED_BUILDS).
        for name in ["package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml"]:
            with self.subTest(name):
                self.assertTrue((ROOT / "functions" / name).is_file())
                self.assertEqual([p for p in ignored if fnmatch(name, p)], [])


if __name__ == "__main__":
    unittest.main()
