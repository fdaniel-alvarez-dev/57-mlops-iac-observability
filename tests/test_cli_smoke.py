import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    base_env = os.environ.copy()
    base_env["PYTHONPATH"] = str(REPO_ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "portfolio_proof", *args],
        cwd=str(REPO_ROOT),
        env=base_env,
        text=True,
        capture_output=True,
        check=False,
    )


class TestCliSmoke(unittest.TestCase):
    def test_validate_examples_passes(self) -> None:
        p = _run(["validate", "--examples", "examples"])
        self.assertEqual(p.returncode, 0, msg=p.stdout + "\n" + p.stderr)

    def test_report_generates_markdown_and_json(self) -> None:
        with TemporaryDirectory() as td:
            out = Path(td) / "report.md"
            p = _run(["report", "--examples", "examples", "--out", str(out)])
            self.assertEqual(p.returncode, 0, msg=p.stdout + "\n" + p.stderr)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_suffix(".json").exists())
            md = out.read_text(encoding="utf-8")
            self.assertIn("Portfolio Proof Report", md)
            self.assertIn("Findings", md)

    def test_validate_bad_examples_fails(self) -> None:
        p = _run(["validate", "--examples", "examples/bad"])
        self.assertNotEqual(p.returncode, 0, msg=p.stdout + "\n" + p.stderr)
