import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class CleanCheckoutSmokeTests(unittest.TestCase):
    def test_smoke_runs_without_a_prepared_dataset(self):
        repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            shutil.copytree(repo/"nexusops",root/"nexusops",ignore=shutil.ignore_patterns("__pycache__"))
            run=subprocess.run([sys.executable,"-m","nexusops.mcp_smoke"],cwd=root,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn("PASS",run.stdout)
            self.assertEqual([p.name for p in root.iterdir()],["nexusops"])
