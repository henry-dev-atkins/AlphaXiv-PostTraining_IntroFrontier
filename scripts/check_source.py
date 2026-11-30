#!/usr/bin/env python3
"""Strict, actionable LaTeX compatibility checks for Pandoc exports.

This is deliberately a SUPPORTED SUBSET, not a promise to parse arbitrary
TeX. Add new macros only after implementing and testing the export path.
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

ALLOWED_COMMANDS = set('''
maketitle newcolumntype item textbf textit textsc texttt emph textbf cite
begin end caption label ref href includegraphics verb
section subsection subsubsection paragraph appendix printbibliography
centering footnotesize small scriptsize normalsize clearpage
setlength renewcommand arraystretch tabcolsep raggedright arraybackslash
PTLandscapeHeader PTLandscapeEnd begingroup endgroup sloppy
linewidth textwidth textheight midrule top rule bottomrule toprule bottomrule
hline addlinespace endfirsthead endhead endfoot endlastfoot
multicolumn thetable allowbreak underbrace overbrace text operatorname
mathbb mathcal mathrm frac sum log min nabla theta rho eta
epsilon varepsilon beta pm hat not implies mid left right
quad times sim dots in to rightarrow leftarrow
'''.split())
# These escaped symbols and commands appear in normal LaTeX prose/math.
ALLOWED_COMMANDS.update({'-', 'normalsize', 'arraybackslash'})
ALLOWED_ENVS = set('''document figure table tabular tabularx xltabular longtable
landscape equation itemize enumerate quote lstlisting'''.split())
HINTS = {
    'tikzpicture': 'Export the TikZ diagram to PNG/SVG in figures/ and use \\includegraphics.',
    'include': 'Inline the file before export, or extend the build to resolve \\input/\\include.',
    'input': 'Inline the file before export, or extend the build to resolve \\input/\\include.',
    'rotatebox': 'Use a pre-rendered image for rotated content or implement a tested exporter.',
    'resizebox': 'Use an ordinary tabular/longtable or implement an explicit conversion rule.',
    'newcommand': 'User-defined body macros require a matching converter rule and regression test.',
    'tcolorbox': 'Use a supported quote/environment or add a tested converter rule.',
}


def latex_without_comments(s: str) -> str:
    # Preserve newlines and positions; remove listings so code text is not
    # interpreted as commands, and remove inline \verb delimiters.
    s = re.sub(r'\\begin\{lstlisting\}(?:\[[\s\S]*?\])?[\s\S]*?\\end\{lstlisting\}', lambda m: '\n'*m.group(0).count('\n'), s)
    s = re.sub(r'\\verb(.)(.*?)\1', lambda m: ' '*len(m.group(0)), s, flags=re.S)
    return re.sub(r'(?m)(?<!\\)%[^\n]*', '', s)


def annotate(path: Path, line: int, message: str):
    safe = message.replace('%', '%25').replace('\n', '%0A').replace('\r', '%0D')
    print(f'::error file={path.as_posix()},line={line}::{safe}', file=sys.stderr)
    print(f'{path}:{line}: ERROR: {message}', file=sys.stderr)


def main(argv=None):
    args = argv or sys.argv[1:]
    if len(args) != 2:
        print('Usage: python scripts/check_source.py main.tex bib.bib', file=sys.stderr)
        return 2
    tex_path, bib_path = map(Path, args)
    original = tex_path.read_text(encoding='utf8')
    clean = latex_without_comments(original)
    if r'\begin{document}' not in clean:
        annotate(tex_path, 1, 'Missing \\begin{document}.');return 1
    body = clean.split(r'\begin{document}',1)[1]
    offset = clean[:clean.index(r'\begin{document}')].count('\n') + 1
    errors=[]
    for m in re.finditer(r'\\([A-Za-z@]+)', body):
        cmd=m.group(1)
        if cmd not in ALLOWED_COMMANDS:
            line=offset+body[:m.start()].count('\n')
            extra=HINTS.get(cmd, 'This export uses a strict allowlist. Replace it with supported LaTeX or add a converter rule + test.')
            errors.append((line,f'Unsupported LaTeX command \\{cmd}. {extra}'))
    for m in re.finditer(r'\\begin\{([^{}]+)\}', body):
        env=m.group(1)
        if env not in ALLOWED_ENVS:
            line=offset+body[:m.start()].count('\n')
            errors.append((line,f'Unsupported LaTeX environment {env!r}. Try figure/table/longtable/equation or add a tested conversion rule.'))
    labels=set(re.findall(r'\\label\{([^}]+)\}',body))
    for m in re.finditer(r'\\ref\{([^}]+)\}',body):
        if m.group(1) not in labels:
            errors.append((offset+body[:m.start()].count('\n'), f'Unresolved \\ref{{{m.group(1)}}}; add a matching \\label or fix the name.'))
    bib=bib_path.read_text(encoding='utf8')
    keys=set(re.findall(r'(?m)^\s*@\w+\s*\{\s*([^,\s]+)\s*,', bib))
    for m in re.finditer(r'\\cite(?:\[[^]]*\])*\{([^}]+)\}',body):
        for key in m.group(1).split(','):
            if key.strip() not in keys:
                errors.append((offset+body[:m.start()].count('\n'),f'Citation {key.strip()!r} is missing from {bib_path}.'))
    for m in re.finditer(r'\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}',body):
        name=m.group(1).strip()
        if not any(p.exists() for p in [tex_path.parent/name,tex_path.parent/'figures'/name]):
            errors.append((offset+body[:m.start()].count('\n'),f'Figure asset not found: {name!r}. Add it to the repository or correct its path.'))
    # Catch end environments without an opening tag, including accidental
    # typos such as \end{tabulax}.
    openings = re.findall(r'\\begin\{([^}]+)\}',body)
    closings = re.findall(r'\\end\{([^}]+)\}',body)
    for env in set(openings+closings):
        if env == 'document':
            continue  # opening delimiter was intentionally excluded from body
        if openings.count(env)!=closings.count(env):
            errors.append((offset+1,f'Unbalanced {env} environment: {openings.count(env)} begin vs {closings.count(env)} end.'))
    for line,msg in sorted(set(errors)):
        annotate(tex_path,line,msg)
    if errors:
        print(f'Validation failed: {len(errors)} issue(s). Conversion was stopped before producing incomplete output.',file=sys.stderr)
        return 1
    print(f'Source validated: {len(labels)} labels, {len(re.findall(r"\\cite\{", body))} citation groups, {body.count("includegraphics")} figures.')
    return 0

if __name__=='__main__':
    sys.exit(main())
