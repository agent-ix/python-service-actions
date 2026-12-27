"""Offline tests of the tag and Poetry steps in image-metadata."""

import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
ACTION = (ROOT / "image-metadata/action.yml").read_text()
WORKFLOW = (ROOT / ".github/workflows/ci.yml").read_text()


def input_default(text, name):
    declared = re.split(rf"\n +{name}:\n", text, maxsplit=1)[1]
    return re.search(r"default: (\S+)", declared).group(1).strip('"')


def requests_latest(ref_type, publish_latest):
    """Evaluate the `is_release` expression of the action."""
    expression = re.search(r"is_release: \$\{\{ (.+?) \}\}", ACTION).group(1)
    python = (
        expression.replace("github.ref_type", repr(ref_type))
        .replace("inputs.publish_latest", repr(publish_latest))
        .replace("&&", "and")
    )
    return eval(python, {"__builtins__": {}})


class ImageMetadata(unittest.TestCase):
    def test_latest_follows_a_git_tag_unless_the_caller_turns_it_off(self):
        """Trace: FR-003-AC-1"""
        default = input_default(ACTION, "publish_latest")
        self.assertTrue(requests_latest("tag", default))
        self.assertTrue(requests_latest("tag", "true"))
        self.assertFalse(requests_latest("tag", "false"))
        self.assertFalse(requests_latest("branch", "true"))

    def test_the_workflow_passes_the_input_on(self):
        """Trace: FR-003-AC-2"""
        declared = WORKFLOW.split("      publish_latest:\n", 1)[1]
        declared = declared.split("    secrets:\n", 1)[0]
        self.assertIn("type: boolean", declared)
        self.assertIn("default: true", declared)
        call = WORKFLOW.split("image-metadata@main\n", 1)[1].split("- name:", 1)[0]
        self.assertIn("publish_latest: ${{ inputs.publish_latest }}", call)

    def test_poetry_gets_an_environment_of_its_own(self):
        """Trace: FR-003-AC-3"""
        step = ACTION.split("- name: Set up Poetry\n", 1)[1].split("\n    - ", 1)[0]
        script = textwrap.dedent(step.split("run: |\n", 1)[1])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log, path_file = root / "calls.log", root / "github-path"
            python = root / "python3"
            python.write_text(
                "#!/bin/sh\n"
                f'echo "$*" >> "{log}"\n'
                'if [ "$2" = venv ]; then\n'
                '  mkdir -p "$3/bin"; cp "$0" "$3/bin/python"\n'
                "fi\n"
            )
            python.chmod(0o755)
            clean = {k: v for k, v in os.environ.items() if k != "BASH_ENV"}
            subprocess.run(
                ["bash", "-eo", "pipefail", "-c", script],
                env={
                    **clean,
                    "PATH": f"{root}:{clean['PATH']}",
                    "RUNNER_TEMP": str(root),
                    "GITHUB_PATH": str(path_file),
                },
                check=True,
            )
            venv, install = log.read_text().splitlines()
            environment = venv.removeprefix("-m venv ")
            self.assertTrue(environment.startswith(f"{root}/agent-ix-poetry."))
            self.assertEqual(install, "-m pip install poetry==2.3.1")
            self.assertEqual(path_file.read_text(), f"{environment}/bin\n")


if __name__ == "__main__":
    unittest.main()
