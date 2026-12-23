import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/bibref-filler/scripts/check_cite_keys.py"


class ActiveBibliographyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.main = self.root / "main.tex"
        (self.root / "curated.bib").write_text("@article{old, title={Old}}")
        (self.root / "working.bib").write_text("@article{new, title={New}}")

    def check(self, code, *args):
        result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_unused_working_bib_cannot_resolve_section(self):
        self.main.write_text(r"\bibliography{curated} % \bibliography{working}")
        (self.root / "intro.tex").write_text("% \\cite{ignore}\n50\\% \\cite{old,new}")
        output = self.check(1, "main.tex", "intro.tex")
        self.assertIn("intro.tex:2 -> new", output)
        self.assertNotIn("-> ignore", output)
        self.assertNotIn("-> old", output)

    def test_percent_encoded_url_before_citation(self):
        for command in ("url", "nolinkurl", "path", "href", "href[pdfnewwindow]"):
            with self.subTest(command=command):
                self.main.write_text(
                    "\\bibliography{curated}\nSee \\" + command +
                    r"{https://example.org/a%20b}{text} and \cite{ghost}. % \cite{ignored}")
                output = self.check(1, "main.tex")
                self.assertIn("main.tex:2 -> ghost", output)
                self.assertNotIn("-> ignored", output)

    def test_multiple_resources_relative_to_entry_point(self):
        paper = self.root / "paper"
        paper.mkdir()
        for declaration in [r"\bibliography{../curated, ../working.bib}",
                            r"\addbibresource[location=local]{../curated.bib}\addbibresource{../working.bib}"]:
            with self.subTest(declaration=declaration):
                (paper / "submission.tex").write_text(declaration + r"\cite{old,new}")
                output = self.check(0, "paper/submission.tex")
                self.assertIn("against 2 bib file(s)", output)

    def test_different_documents_cannot_supply_each_others_keys(self):
        self.main.write_text(r"\bibliography{curated}\cite{new}")
        (self.root / "other.tex").write_text(r"\bibliography{working}\cite{old}")
        output = self.check(1, "main.tex", "other.tex")
        self.assertIn("main.tex:1 -> new", output)
        self.assertIn("other.tex:1 -> old", output)
        (self.root / "intro.tex").write_text(r"\cite{new}")
        self.check(2, "main.tex", "other.tex", "intro.tex")

    def test_missing_or_dynamic_inputs_do_not_enable_discovery(self):
        for declaration in [r"\bibliography{curated,missing}", r"\bibliography{\refs}"]:
            with self.subTest(declaration=declaration):
                self.main.write_text(declaration + r"\cite{old}")
                self.check(2, "main.tex")
                self.check(0, "--bib", "curated.bib", "main.tex")
        self.check(2, "--bib", "missing.bib", "main.tex")
        self.check(2, "--bib-root", "missing", "main.tex")
        (self.root / "empty").mkdir()
        self.check(1, "--bib-root", "empty", "main.tex")

    def test_explicit_override_and_discovery_identified(self):
        self.main.write_text(r"\cite{old,new}")
        self.assertIn("Discovery only", self.check(0, "main.tex"))
        self.main.write_text(r"\bibliography{curated}\cite{old,new}")
        self.check(1, "main.tex")
        self.check(0, "--bib", "working.bib", "--bib", "curated.bib", "main.tex")
        self.assertIn("Discovery only", self.check(0, "--bib-root", ".", "main.tex"))
