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

    def test_example_environments_and_verb_ignored_preserving_lines(self):
        self.main.write_text(
            "\\bibliography{curated}\n"
            "\\begin{verbatim}\n"
            "\\cite{v1}\n"
            "\\bibliography{working}\n"
            "\\end{verbatim}\n"
            "\\begin{verbatim*}\n"
            "\\cite{v2}\n"
            "\\end{verbatim*}\n"
            "\\begin{lstlisting}[language=TeX]\n"
            "\\cite{l1}\n"
            "\\bibliography{working}\n"
            "\\end{lstlisting}\n"
            "\\begin{comment}\n"
            "\\iffalse\n"
            "\\end{document}\n"
            "\\cite{c1}\n"
            "\\bibliography{working}\n"
            "\\end{comment}\n"
            "% \\begin{verbatim} \\end{document} \\cite{pct}\n"
            "Use \\verb|\\cite{inline1} \\bibliography{working} \\end{document}| and "
            "\\verb*|\\cite{inline2} \\iffalse|.\n"
            "Real \\cite{old,new}.\n"
        )
        output = self.check(1, "main.tex")
        self.assertIn("against 1 bib file(s)", output)
        self.assertIn("main.tex:21 -> new", output)
        for ignored in ("v1", "v2", "l1", "c1", "pct", "inline1", "inline2", "old"):
            self.assertNotIn(f"-> {ignored}", output)

    def test_iffalse_and_else_branches_preserving_lines(self):
        self.main.write_text(
            "\\newif\\ifdraft\n"
            "\\bibliography{curated}\n"
            "\\iffalse\n"
            "\\bibliography{working}\n"
            "\\iftrue\n"
            "\\cite{skip1}\n"
            "\\else\n"
            "\\cite{skip2}\n"
            "\\fi\n"
            "\\cite{skip3}\n"
            "\\else\n"
            "\\cite{kept_else}\n"
            "\\fi\n"
            "\\ifstrequal{a}{b}{\\iffalse \\cite{skip4} \\fi}{\\cite{kept_eq}}\n"
            "\\ifdraft \\cite{kept_draft} \\fi\n"
        )
        output = self.check(1, "main.tex")
        self.assertIn("against 1 bib file(s)", output)
        self.assertIn("main.tex:12 -> kept_else", output)
        self.assertIn("main.tex:14 -> kept_eq", output)
        self.assertIn("main.tex:15 -> kept_draft", output)
        for ignored in ("skip1", "skip2", "skip3", "skip4"):
            self.assertNotIn(f"-> {ignored}", output)

    def test_conditional_end_does_not_hide_appendix_citations(self):
        for stop in (r"\ifshort\end{document}\fi", r"\iffull\else\end{document}\fi",
                     r"\ifdefined\shortversion\end{document}\fi",
                     r"\ifshort\iftrue\end{document}\fi\fi",
                     r"\newcommand{\stopnow}{\end{document}}"):
            with self.subTest(stop=stop):
                self.main.write_text(r"\bibliography{curated}\cite{old}" + stop +
                                     "\n" + r"\cite{new}\end{document}\cite{after}")
                for args in ((), ("--bib", "curated.bib")):
                    output = self.check(1, *args, "main.tex")
                    self.assertIn("main.tex:2 -> new", output)
                    self.assertNotIn("-> after", output)
        self.main.write_text(r"\bibliography{curated}\cite{old}\iftrue\end{document}\fi\cite{after}")
        self.check(0, "main.tex")

    def test_math_iff_does_not_open_a_conditional(self):
        self.main.write_text(r"\bibliography{curated}\cite{old}\iffalse Old proof: $a \iff b$.\fi")
        self.check(0, "main.tex")
        self.main.write_text(r"\bibliography{curated}\cite{new} $a \iff b$ \end{document}\bibliography{working}")
        self.assertIn("-> new", self.check(1, "main.tex"))
        self.main.write_text(r"\bibliography{curated}\ifdraft \iftrue $a \iff b$ \fi \else \cite{ghost}\fi")
        self.assertIn("-> ghost", self.check(1, "main.tex"))

    def test_conditional_operands_are_not_branch_openers(self):
        for test in (r"\ifx\ifdraft\iffalse", r"\ifx\foo\iftrue", r"\ifdefined\iffalse",
                     r"\unless\ifx\ifdraft\iffalse", r"\unless\ifdefined\iftrue"):
            with self.subTest(test=test):
                self.main.write_text(r"\bibliography{curated}" + test + r"\cite{left}\else\cite{right}\fi")
                output = self.check(1, "main.tex")
                self.assertIn("-> left", output)
                self.assertIn("-> right", output)
        self.main.write_text(r"\bibliography{curated}\unless\iffalse\cite{ghost}\else\cite{dead}\fi")
        output = self.check(1, "main.tex")
        self.assertIn("-> ghost", output)
        self.assertNotIn("-> dead", output)

    def test_text_after_end_document_ignored(self):
        self.main.write_text(
            "\\bibliography{curated}\n"
            "% \\end{document}\n"
            "\\iffalse \\end{document} \\fi\n"
            "\\begin{verbatim}\\end{document}\\end{verbatim}\n"
            "\\cite{old}\n"
            "\\end{document} \\cite{after_same_line}\n"
            "\\bibliography{working}\n"
            "\\cite{new}\n"
        )
        output = self.check(0, "main.tex")
        self.assertIn("against 1 bib file(s)", output)
        self.assertIn("Checked 1 citation uses", output)

    def test_escape_parity_in_comments_and_iffalse(self):
        self.main.write_text(
            "\\bibliography{curated}\n"
            "Line \\\\% \\cite{ignored_even}\n"
            "50\\% \\cite{ghost_odd}\n"
            "\\\\\\% \\cite{ghost_three}\n"
            "\\iffalse\n"
            "\\\\% \\fi\n"
            "\\cite{still_hidden}\n"
            "\\fi\n"
            "\\cite{after_fi}\n"
        )
        output = self.check(1, "main.tex")
        self.assertIn("main.tex:3 -> ghost_odd", output)
        self.assertIn("main.tex:4 -> ghost_three", output)
        self.assertIn("main.tex:9 -> after_fi", output)
        self.assertNotIn("-> ignored_even", output)
        self.assertNotIn("-> still_hidden", output)

    def test_identical_resolved_bib_sets_allow_shared_section(self):
        sub = self.root / "sub"
        sub.mkdir()
        self.main.write_text(r"\bibliography{curated, working}\cite{old}")
        (sub / "supp.tex").write_text(r"\bibliography{../working.bib, ../curated}\cite{new}")
        (self.root / "shared.tex").write_text(r"\cite{old,new,ghost}")
        output = self.check(1, "main.tex", "sub/supp.tex", "shared.tex")
        self.assertIn("against 2 bib file(s)", output)
        self.assertIn("shared.tex:1 -> ghost", output)
        self.assertNotIn("-> old", output)
        self.assertNotIn("-> new", output)

    def test_biblatex_glob_and_remote_fail_closed(self):
        for declaration in (
            r"\addbibresource[location=remote]{https://example.org/refs.bib}",
            r"\addbibresource[glob=true]{*.bib}",
            r"\addbibresource{*.bib}",
        ):
            with self.subTest(declaration=declaration):
                self.main.write_text(declaration + r"\cite{old}")
                self.check(2, "main.tex")
                self.check(0, "--bib", "curated.bib", "main.tex")
        self.main.write_text(r"\addbibresource[glob=false]{curated.bib}\cite{old}")
        self.check(0, "main.tex")

    def test_entry_point_symlink_preserves_build_directory(self):
        shared = self.root / "shared"
        shared.mkdir()
        template = shared / "template.tex"
        template.write_text(r"\bibliographystyle{plain}\bibliography{curated}\cite{old}")
        try:
            self.main.symlink_to(template)
        except OSError as exc:
            self.skipTest(str(exc))
        self.check(0, "main.tex")
        self.check(0, str(self.main))

    def test_scoped_resources_require_explicit_build_target(self):
        for scope in (r"\newrefsection[working.bib]", r"\bibliographyapp{working}",
                      r"\documentclass[main.tex]{subfiles}\bibliography{working}"):
            with self.subTest(scope=scope):
                self.main.write_text(scope + r"\cite{new}")
                self.check(2, "main.tex")
                self.check(1, "--bib", "curated.bib", "main.tex")

    def test_iftrue_excludes_dead_resources_and_cites(self):
        self.main.write_text(
            r"\iftrue \bibliography{curated}" "\n"
            r"\else \bibliography{working} \cite{removed}\fi" "\n"
            r"\cite{new}")
        output = self.check(1, "main.tex")
        self.assertIn("main.tex:3 -> new", output)
        self.assertNotIn("-> removed", output)

    def test_macro_body_cannot_hide_citations_until_an_unrelated_fi(self):
        for definition in (r"\def\ifdraft{\iftrue}", r"\gdef\hide{\iffalse}", r"\newcommand{\hide}{%" "\n" r"\iffalse}",
                           r"\newcommand{\hide}{\par\iffalse}", r"\DeclareRobustCommand{\hide}{\iffalse}",
                           r"\NewDocumentCommand{\hide}{}{\iffalse}"):
            with self.subTest(definition=definition):
                self.main.write_text(definition + "\n" + r"\bibliography{curated}\cite{ghost}\ifdraft x\fi \cite{old}")
                self.check(2, "main.tex")

    def test_ambiguous_grouped_package_flag_cannot_silently_drop_a_cite(self):
        self.main.write_text(r"\iftrue \ifanon{a}\else \cite{ghost}\fi \fi \bibliography{curated}")
        self.check(2, "main.tex")

    def test_digits_end_tex_control_words(self):
        self.main.write_text(r"\iffalse \ifnum1=1 a\fi \bibliography{working}\fi2 papers" "\n"
                             r"\bibliography{curated}\cite{new}")
        self.assertIn("main.tex:2 -> new", self.check(1, "main.tex"))

    def test_toggle_assignments_cannot_hide_live_citations(self):
        for body in (r"\let\ifdraft\iffalse \cite{ghost}",
                     r"\iftrue \ifanon a\else \cite{ghost}\fi \fi",
                     r"\expandafter\let\csname ifdraft\endcsname\iffalse \cite{ghost}\ifdraft x\fi",
                     r"\iffalse hidden\fi2 papers \cite{ghost}\ifdraft x\fi",
                     r"\let\ifdraft = \iffalse \cite{ghost} \ifdraft a\fi",
                     r"\newif\ifanon \iftrue \ifanon a\else \cite{ghost}\fi \fi"):
            with self.subTest(body=body):
                self.main.write_text(body + r"\bibliography{curated}")
                self.assertIn("-> ghost", self.check(1, "main.tex"))
        self.main.write_text(r"\newif\ifdraft \iffalse \ifdraft a\fi \bibliography{working}\fi "
                             r"\bibliography{curated}\cite{new}")
        self.assertIn("-> new", self.check(1, "main.tex"))
        for body in (r"\newcommand{\hide}{\iffalse}", r"\iffalse"):
            self.main.write_text(body + r"\cite{ghost}")
            self.check(2, "main.tex")
