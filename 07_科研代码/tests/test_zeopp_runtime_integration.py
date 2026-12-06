from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "07_科研代码" / "scripts" / "verify_zeopp_reference.py"
BINARY = ROOT / "07_科研代码" / "environments" / "zeopp-lsmo-cygwin" / "runtime" / "network.exe"
RUNTIME = BINARY.parent
FIXTURES = ROOT / "07_科研代码" / "tests" / "fixtures" / "zeopp_edi"


class ZeoppRuntimeIntegrationTests(unittest.TestCase):
    def test_official_edi_inputs_generate_and_parse_all_five_output_types(self):
        self.assertTrue(BINARY.is_file(), f"formal Zeo++ executable missing: {BINARY}")
        with tempfile.TemporaryDirectory(prefix="zeopp_edi_integration_") as temp:
            workdir = Path(temp) / "run"
            completed = subprocess.run(
                [
                    sys.executable, str(SCRIPT),
                    "--binary", str(BINARY),
                    "--cygwin-bin", str(RUNTIME),
                    "--tests-dir", str(FIXTURES),
                    "--workdir", str(workdir),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                completed.returncode, 0,
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
            )
            report = json.loads((workdir / "zeopp_benchmark_report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(len(report["tests"]), 5)
            self.assertEqual(
                {entry["comparison"] for entry in report["tests"]}, {"PASS"},
            )
            outputs = {Path(entry["command"][-1]).suffix for entry in report["tests"]}
            self.assertEqual(outputs, {".cssr"})
            self.assertTrue((workdir / "EDI.res").is_file())
            self.assertTrue((workdir / "EDI.chan").is_file())
            self.assertTrue((workdir / "EDI.sa").is_file())
            self.assertTrue((workdir / "EDI.vol").is_file())
            self.assertTrue((workdir / "EDI.psd_histo").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
