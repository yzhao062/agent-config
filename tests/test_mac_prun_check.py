"""Exercise the offline citation check without dispatching workers."""

from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "docs/mac-restore-assets/prun-check.py"


class PrunCheckTest(unittest.TestCase):
    def test_score_requires_exact_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            reply = Path(tmp) / "reply.txt"
            rows = sorted(runpy.run_path(str(SCRIPT))["cases"]())
            self.assertEqual(len(rows), 72)
            for name, data, valid in (
                ("markdown", ["- `" + row + "`" for row in rows], True),
                ("duplicate", rows + rows[:1], False),
                ("missing", rows[1:], False),
                ("wrong", rows[1:] + ["B01-1 R000 Y"], False),
            ):
                with self.subTest(name=name):
                    reply.write_text("\n".join(data), encoding="utf-8-sig")
                    result = subprocess.run([sys.executable, SCRIPT, "--check", reply],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0 if valid else 1, result.stderr)
                    self.assertEqual("72/72 correct" in result.stdout, valid)
