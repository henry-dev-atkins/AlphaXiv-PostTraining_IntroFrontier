"""Regression tests for actionable source validation and fail-closed behaviour."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / 'main.tex').read_text(encoding='utf8')
        cls.marker = r'\begin{document}'
        assert cls.marker in cls.source

    def validate(self, injection):
        with tempfile.TemporaryDirectory() as d:
            tex = Path(d) / 'main.tex'
            tex.write_text(self.source.replace(self.marker, self.marker + '\n' + injection, 1), encoding='utf8')
            return subprocess.run(['python', 'scripts/check_source.py', str(tex), str(ROOT / 'bib.bib')],
                                  cwd=ROOT, text=True, capture_output=True)

    def assert_invalid(self, injected_text, diagnostic):
        result = self.validate(injected_text)
        self.assertNotEqual(0, result.returncode)
        self.assertIn(diagnostic, result.stderr)
        self.assertIn('::error file=', result.stderr)
        self.assertRegex(result.stderr, r'line=\d+')

    def test_unknown_command_fails_with_usable_error(self):
        self.assert_invalid(r'\rotatebox{45}{unsupported new feature}', r'Unsupported LaTeX command \rotatebox')

    def test_unsupported_environment_is_rejected(self):
        self.assert_invalid(r'\begin{custombox}Text\end{custombox}', "Unsupported LaTeX environment 'custombox'")

    def test_missing_citation_is_rejected(self):
        self.assert_invalid(r'\cite{THIS_KEY_DOES_NOT_EXIST}', "Citation 'THIS_KEY_DOES_NOT_EXIST' is missing")

    def test_missing_figure_is_rejected(self):
        self.assert_invalid(r'\includegraphics{figures/not-a-real-image.png}', 'Figure asset not found:')

    def test_missing_reference_is_rejected(self):
        self.assert_invalid(r'\ref{this-reference-does-not-exist}', 'Unresolved \\ref{this-reference-does-not-exist}')

    def test_valid_manuscript_passes(self):
        result = subprocess.run(['python', 'scripts/check_source.py', 'main.tex', 'bib.bib'],
                                cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
