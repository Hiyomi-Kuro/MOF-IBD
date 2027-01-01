from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_科研代码" / "src"))
SCRIPT = ROOT / "07_科研代码" / "scripts" / "verify_zeopp_reference.py"
FIXTURES = ROOT / "07_科研代码" / "tests" / "fixtures" / "zeopp_edi"

from mof_ibd.zeopp_runtime import (  # noqa: E402
    default_cygwin_bin,
    find_binary,
    is_windows,
)


class ZeoppRuntimeIntegrationTests(unittest.TestCase):
    def test_official_edi_inputs_generate_and_parse_all_five_output_types(self):
        binary = find_binary(ROOT)
        if binary is None:
            self.skipTest(
                "Zeo++ runtime not available; on Ubuntu run 07_科研代码/scripts/setup_linux_env.sh; "
                "on Win11 restore 07_科研代码/environments/zeopp-lsmo-cygwin/runtime/network.exe"
            )
        with tempfile.TemporaryDirectory(prefix="zeopp_edi_integration_") as temp:
            workdir = Path(temp) / "run"
            command = [
                sys.executable, str(SCRIPT),
                "--binary", str(binary),
                "--tests-dir", str(FIXTURES),
                "--workdir", str(workdir),
            ]
            if is_windows():
                cygwin_bin = default_cygwin_bin(ROOT)
                if cygwin_bin is not None:
                    command[command.index("--tests-dir"):command.index("--tests-dir")] = [
                        "--cygwin-bin", str(cygwin_bin),
                    ]
            completed = subprocess.run(
                command,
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
