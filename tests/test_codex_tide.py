import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "codex_tide.py"
PYTHON = sys.executable

class CodexTideTests(unittest.TestCase):
    def run_cli(self, *args, cwd):
        return subprocess.run([PYTHON, str(SCRIPT), *args], cwd=cwd, text=True, capture_output=True, check=False)

    def test_thresholds(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_cli("status", "--tokens", "185000", cwd=d)
            self.assertEqual(p.returncode, 0)
            self.assertEqual(json.loads(p.stdout)["recommendedAction"], "prepare-checkpoint")
            p = self.run_cli("status", "--tokens", "200000", cwd=d)
            self.assertEqual(json.loads(p.stdout)["recommendedAction"], "checkpoint-now")

    def test_ledger_has_seven_sections_and_verifies(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_cli("ledger", "--tokens", "200000", cwd=d)
            self.assertEqual(p.returncode, 0, p.stderr)
            latest = Path(d) / ".codex" / "context-tide" / "ledgers" / "latest.md"
            self.assertTrue(latest.exists())
            v = self.run_cli("verify", "--ledger", str(latest), cwd=d)
            self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
            self.assertTrue(json.loads(v.stdout)["ok"])

if __name__ == "__main__":
    unittest.main()
