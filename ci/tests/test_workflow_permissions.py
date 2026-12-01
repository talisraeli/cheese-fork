"""Tests for .github/workflows. Run with: python3 -m unittest discover -s ci/tests"""

import re
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


def block(text: str, key: str, indent: int) -> str | None:
    """The lines nested under `key:` at the given indentation, or None if it's missing."""
    pattern = rf"^ {{{indent}}}{re.escape(key)}:[ \t]*\n((?:(?: {{{indent + 1},}}.*)?\n)*)"
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1) if match else None


def pushing_jobs(text: str) -> dict[str, bool]:
    """Maps each job that runs `git push` to whether its token may write the contents."""
    jobs = block(text, "jobs", 0) or ""
    result = {}
    for name in re.findall(r"^ {4}([\w-]+):", jobs, re.MULTILINE):
        job = block(jobs, name, 4) or ""
        if not re.search(r"\bgit push\b", job):
            continue
        # A job's permissions replace the workflow's, they aren't merged with them.
        permissions = block(job, "permissions", 8)
        if permissions is None:
            permissions = block(text, "permissions", 0) or ""
        result[name] = bool(re.search(r"^\s+contents: write\b", permissions, re.MULTILINE))
    return result


class PushPermissionTest(unittest.TestCase):
    def test_every_job_that_pushes_may_write_the_contents(self):
        checked = {}
        for path in sorted(WORKFLOWS.glob("*.yml")):
            for job, may_write in pushing_jobs(path.read_text(encoding="utf-8")).items():
                checked[f"{path.name}:{job}"] = may_write

        # The two scheduled data updates. Guards against the parsing silently finding nothing.
        self.assertIn("deploy.yml:run", checked)
        self.assertIn("english-catalog.yml:run", checked)
        self.assertEqual([job for job, may_write in checked.items() if not may_write], [])


if __name__ == "__main__":
    unittest.main()
