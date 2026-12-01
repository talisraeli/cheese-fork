"""Tests for the versions that CI and the functions run on.
Run with: python3 -m unittest discover -s ci/tests"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# The oldest major of each action that the workflows may use.
MINIMUM_MAJORS = {
    "actions/checkout": 7,
    "actions/setup-node": 7,
    "actions/setup-python": 7,
    "pnpm/action-setup": 6,
}
WORKFLOW_NODE = "26"
# The newest runtime that Firebase offers as generally available; 26 is still in beta there.
FUNCTIONS_NODE = "24"


def workflows() -> str:
    paths = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    return "\n".join(path.read_text(encoding="utf-8") for path in paths)


class WorkflowVersionsTest(unittest.TestCase):
    def test_actions_are_up_to_date(self):
        used = re.findall(r"uses:\s*([\w./-]+)@v(\d+)", workflows())
        # Guards against an action being dropped or pinned in a way the pattern misses.
        self.assertLessEqual(set(MINIMUM_MAJORS), {action for action, _ in used})
        outdated = [
            f"{action}@v{major}"
            for action, major in used
            if int(major) < MINIMUM_MAJORS.get(action, 0)
        ]
        self.assertEqual(outdated, [])

    def test_every_node_setup_uses_the_same_version(self):
        text = workflows()
        versions = re.findall(r"node-version:\s*'?([\w.]+)'?", text)
        self.assertEqual(len(versions), text.count("actions/setup-node@"))
        self.assertEqual(set(versions), {WORKFLOW_NODE})


def read_json(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ProjectVersionTest(unittest.TestCase):
    def test_the_project_requires_the_workflows_node_version(self):
        engines = read_json("package.json").get("engines", {})
        self.assertEqual(engines.get("node"), f">={WORKFLOW_NODE}")

    def test_the_readme_states_the_same_requirement(self):
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        self.assertIn(f"Node.js {WORKFLOW_NODE} or later", readme)


class FunctionsRuntimeTest(unittest.TestCase):
    def test_the_deployed_runtime_matches_the_package_engine(self):
        runtime = read_json("firebase.json")["functions"]["runtime"]
        self.assertEqual(runtime, f"nodejs{FUNCTIONS_NODE}")
        self.assertEqual(read_json("functions/package.json")["engines"]["node"], FUNCTIONS_NODE)


if __name__ == "__main__":
    unittest.main()
