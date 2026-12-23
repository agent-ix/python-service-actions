"""Offline tests of the evidence steps in lib-ci.yml, with stand-in tools."""

import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/lib-ci.yml"
ORIGINAL_ARGS = "run pytest --json-report --json-report-file=pytest.json"
GUARD = (
    "if: ${{ !cancelled() && inputs.record_evidence "
    "&& steps.run_pytest.outcome != 'skipped' }}"
)


def pytest_job():
    return WORKFLOW.read_text().split("\n  pytest:\n", 1)[1].split("\n  black:\n", 1)[0]


def step(name):
    return pytest_job().split(f"- name: {name}\n", 1)[1].split("\n      - ", 1)[0]


def script(name):
    return textwrap.dedent(step(name).split("run: |\n", 1)[1])


class LibCiEvidence(unittest.TestCase):
    def run_step(self, name, env, exit_code=0, stale=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "calls.log"
            installed = root / "quoin-cli/bin/quoin"
            installed.parent.mkdir(parents=True)
            for stub in (root / "poetry", root / "quoin", root / "npm", installed):
                tool = stub.name
                stub.write_text(
                    "#!/bin/sh\n"
                    f'echo "{tool} $* emit=${{QUIRE_TRACE_EMIT-unset}}'
                    f' stale=$(test -e junit.xml && echo yes || echo no)" >> "{log}"\n'
                    'case "$*" in *--version*) echo "pytest 9.9.9" ;; esac\n'
                    f'case "{tool} $*" in *--version*) ;; *) exit {exit_code} ;; esac\n'
                )
                stub.chmod(0o755)
            if stale:
                (root / "junit.xml").write_text("old")
            # BASH_ENV could put the real tools ahead of the stand-ins.
            drop = ("QUIRE_TRACE_EMIT", "BASH_ENV")
            clean = {k: v for k, v in os.environ.items() if k not in drop}
            result = subprocess.run(
                ["bash", "-eo", "pipefail", "-c", script(name)],
                cwd=root,
                env={**clean, "PATH": f"{root}:{clean['PATH']}", **env},
                text=True,
                capture_output=True,
                check=False,
            )
            return result, log.read_text().splitlines()

    def test_recording_is_off_by_default_and_the_run_is_unchanged(self):
        """Trace: FR-002-AC-1"""
        declared = WORKFLOW.read_text().split("      record_evidence:\n", 1)[1]
        self.assertIn("default: false", declared.split("      evidence_suite:", 1)[0])
        for value in ("false", ""):
            result, calls = self.run_step(
                "Run pytest and generate JSON report",
                {"RECORD_EVIDENCE": value},
                stale=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(calls, [f"poetry {ORIGINAL_ARGS} emit=unset stale=yes"])
        for name in ("Install quoin", "Record evidence", "Upload evidence records"):
            self.assertIn(GUARD, step(name))

    def test_the_switch_is_the_input_and_a_failed_run_is_not_the_end(self):
        """Trace: FR-002-AC-1, FR-002-AC-3"""
        pytest_step = step("Run pytest and generate JSON report")
        self.assertIn(
            "RECORD_EVIDENCE: ${{ inputs.record_evidence }}\n", pytest_step
        )
        self.assertIn("continue-on-error: true\n", pytest_step)

    def test_quoin_comes_from_the_public_registry_without_a_secret(self):
        """Trace: FR-002-AC-4"""
        result, calls = self.run_step(
            "Install quoin", {"RUNNER_TEMP": ".", "GITHUB_PATH": "github_path"}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        installs = [call for call in calls if call.startswith("npm install ")]
        self.assertEqual(len(installs), 1, calls)
        self.assertIn(" --registry=https://registry.npmjs.org/ ", installs[0])
        self.assertIn(
            " --@agent-ix:registry=https://registry.npmjs.org/ ", installs[0]
        )
        self.assertNotIn("secrets.", step("Install quoin"))

    def test_recording_run_emits_traces_into_a_fresh_junit_file(self):
        """Trace: FR-002-AC-2"""
        result, calls = self.run_step(
            "Run pytest and generate JSON report",
            {"RECORD_EVIDENCE": "true"},
            stale=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            calls, [f"poetry {ORIGINAL_ARGS} --junit-xml=junit.xml emit=1 stale=no"]
        )

    def test_record_step_names_suite_and_pytest_version_and_can_fail(self):
        """Trace: FR-002-AC-3"""
        for exit_code in (0, 1):
            result, calls = self.run_step(
                "Record evidence", {"EVIDENCE_SUITE": "SUITE-007"}, exit_code
            )
            self.assertEqual(result.returncode, exit_code, result.stderr)
            self.assertTrue(
                calls[-1].startswith(
                    "quoin evidence record --suite SUITE-007 --tool pytest 9.9.9 "
                    "--adapter junit --results junit.xml "
                ),
                calls,
            )
        self.assertIn(
            "steps.run_pytest.outcome != 'success'", step("Fail if pytest failed")
        )


if __name__ == "__main__":
    unittest.main()
