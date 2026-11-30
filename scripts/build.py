#!/usr/bin/env python3
"""One-command, fail-closed Pandoc build of the article."""
import subprocess
import sys
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def manuscript_metadata():
    """Read article metadata from the canonical PDF source, not fixed build strings."""
    source=(ROOT/'main.tex').read_text(encoding='utf-8')
    preamble=source.split(r'\begin{document}',1)[0]
    values={}
    for name in ('title','author','date'):
        match=re.search(r'\\'+name+r'\{([^{}]*)\}',preamble)
        if not match:
            raise SystemExit(f'Missing \\{name}{{...}} in main.tex; cannot generate consistent metadata.')
        values[name]=' '.join(match.group(1).split())
    return values

def run(args):
    print('+', ' '.join(map(str,args)), flush=True)
    p=subprocess.run(list(map(str,args)), cwd=ROOT, capture_output=True, text=True)
    if p.stdout: print(p.stdout, end='')
    if p.stderr: print(p.stderr, end='', file=sys.stderr)
    if p.returncode:
        raise SystemExit(f'Build failed ({p.returncode}): {args[0]}: {p.stderr[-1200:]}')


def main():
    (ROOT/'build').mkdir(exist_ok=True)
    (ROOT/'dist').mkdir(exist_ok=True)
    run([sys.executable, 'scripts/check_source.py','main.tex','bib.bib'])
    run([sys.executable, 'scripts/convert_source.py','main.tex','build/article-portable.tex'])
    run([sys.executable, 'scripts/assemble_ast.py','build/article-portable.tex','build/article.json'])
    metadata=manuscript_metadata()
    common=['pandoc','build/article.json','--from=json','--citeproc','--bibliography=bib.bib',
            '--csl=styles/numeric.csl','--resource-path=.:figures',
            '--metadata=title:'+metadata['title'],
            '--metadata=author:'+metadata['author'],'--metadata=date:'+metadata['date']]
    run(common+['--to=html5','--standalone','--mathjax=https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js','--output=dist/article.html'])
    run([sys.executable,'scripts/style_html.py','dist/article.html','styles/blog.css'])
    run(common+['--to=docx','--output=dist/article.docx'])
    run([sys.executable,'scripts/check_output.py','dist/article.html','dist/article.docx'])
    print('Build complete: dist/article.html + dist/article.docx')

if __name__=='__main__':
    main()
