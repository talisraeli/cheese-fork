"""Tests for the Azure deploy workflow. Run with: python3 -m unittest discover -s ci/tests"""

import re
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "azure-deploy.yml"

# The inputs that the action's v1 tag declares. Its v1 branch declares more (skip_api_build among
# them), but `@v1` runs the tag, and the runner warns about any other input.
VALID_INPUTS = {
    "action",
    "api_build_command",
    "api_location",
    "app_artifact_location",
    "app_build_command",
    "app_location",
    "azure_static_web_apps_api_token",
    "output_location",
    "repo_token",
    "routes_location",
    "skip_app_build",
}


def deploy_inputs(text: str) -> list[set[str]]:
    """The names of the inputs of each step that uses the Azure deploy action."""
    steps = re.split(r"^ {12}- ", text, flags=re.MULTILINE)
    result = []
    for step in steps:
        if "Azure/static-web-apps-deploy@" not in step:
            continue
        block = re.search(r"^ {14}with:\n((?:(?: {18}.*)?\n)*)", step + "\n", re.MULTILINE)
        result.append(set(re.findall(r"^ {18}(\w+):", block.group(1), re.MULTILINE)) if block else set())
    return result


class AzureDeployInputsTest(unittest.TestCase):
    def test_the_deploy_steps_pass_only_known_inputs(self):
        steps = deploy_inputs(WORKFLOW.read_text(encoding="utf-8"))
        # The deploy and the closing of a preview. Guards against the parsing finding nothing.
        self.assertEqual(len(steps), 2)
        for inputs in steps:
            self.assertIn("action", inputs)
            self.assertEqual(inputs - VALID_INPUTS, set())

    def test_nothing_is_built_by_azure(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("skip_app_build: true", text)
        # With no API directory, there's no API to build.
        self.assertIn("api_location: ''", text)


if __name__ == "__main__":
    unittest.main()
