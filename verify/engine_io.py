"""Exercise the optional engine commands without the original data or site packages."""

import os
from pathlib import Path
from stat import S_IMODE
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine_physics.ml.bridge import report


class EngineIO(unittest.TestCase):
    def command(self, script, *args):
        return subprocess.run(
            [sys.executable, "-E", "-S", "-B", str(ROOT/"engine_physics/ml"/script), *args],
            cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30,
        )

    def test_optional_help(self):
        for script in ("burn/extract.py", "flow/edge.py", "flow/audit.py", "bridge/report.py"):
            with self.subTest(script=script):
                process = self.command(script, "--help")
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertIn("usage:", process.stdout)

    def test_bad_sources(self):
        with TemporaryDirectory() as folder:
            bad = Path(folder)/"wrong-input"
            bad.write_bytes(b"wrong revision")
            for script, token in (("flow/edge.py", "EngineBench"),
                                  ("flow/audit.py", "EngineBench"),
                                  ("burn/extract.py", "ETRF")):
                for path in (bad, bad.with_suffix(".missing")):
                    with self.subTest(script=script, path=path):
                        process = self.command(script, str(path))
                        self.assertNotEqual(process.returncode, 0)
                        self.assertIn(token, process.stderr)
                        self.assertNotIn("Traceback", process.stderr)
            invalid = self.command("flow/edge.py", "--ranks", "1")
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("2 to 60", invalid.stderr)

    def test_private_view(self):
        with TemporaryDirectory() as folder:
            view = Path(folder)/"local"/"power.html"
            with patch.object(report, "DEST", view), patch.object(report, "payload", return_value={}):
                old_mask = os.umask(0o022)
                try:
                    for _ in range(2):
                        report.render(None)
                        if os.name == "posix":
                            self.assertEqual(S_IMODE(view.stat().st_mode), 0o600)
                    original = view.read_bytes()
                    self.assertNotIn(b"__STUDY_DATA__", original)
                    with patch.object(report.os, "replace", side_effect=OSError("interrupted")):
                        with self.assertRaises(OSError):
                            report.render(None)
                    self.assertEqual(list(view.parent.iterdir()), [view])
                    self.assertEqual(view.read_bytes(), original)
                    view.write_bytes(b"personal")
                    with self.assertRaises(ValueError):
                        report.render(None)
                    self.assertEqual(view.read_bytes(), b"personal")
                finally:
                    os.umask(old_mask)


if __name__ == "__main__":
    unittest.main()
