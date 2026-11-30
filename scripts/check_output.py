#!/usr/bin/env python3
"""Fail closed if HTML/DOCX silently lose structural content."""
from pathlib import Path
from bs4 import BeautifulSoup
import sys, zipfile, json, re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
def die(msg):
    print('::error::Converted output is incomplete: '+msg,file=sys.stderr)
    raise SystemExit('OUTPUT VALIDATION FAILED: '+msg)

def nodes(x,typ):
    if isinstance(x,dict): return (int(x.get('t')==typ)+sum(nodes(v,typ) for v in x.values()))
    if isinstance(x,list): return sum(nodes(v,typ) for v in x)
    return 0

html=Path(sys.argv[1]); docx=Path(sys.argv[2]);s=BeautifulSoup(html.read_text(encoding='utf8'),'html.parser')
source=(ROOT/'main.tex').read_text(encoding='utf8')
article=json.loads((ROOT/'build/article.json').read_text(encoding='utf8'))
expected_tables=nodes(article['blocks'],'Table')
expected_figures=len(re.findall(r'\\includegraphics(?:\[[^]]*\])?\{[^}]+\}',source))
expected_code=len(re.findall(r'\\begin\{lstlisting\}',source))
used_cites={k.strip() for group in re.findall(r'\\cite(?:\[[^]]*\])*\{([^}]+)\}',source) for k in group.split(',') if k.strip()}
all_tables=s.find_all('table');imgs=s.find_all('img');refs=s.select('.csl-entry')
if len(all_tables)!=expected_tables: die(f'expected {expected_tables} tables, found {len(all_tables)}')
if len(imgs)!=expected_figures: die(f'expected {expected_figures} figures, found {len(imgs)}')
if not all(x.get('src','').startswith('data:') for x in imgs): die('one or more HTML images are not embedded')
if len(refs)!=len(used_cites): die(f'expected {len(used_cites)} bibliography entries, found {len(refs)}')
if len(s.find_all('pre'))<expected_code: die('one or more code listings disappeared')
ids={x.get('id') for x in s.select('[id]')}
bad_links=sorted({a.get('href') for a in s.select('a[href^="#"]') if a.get('href','')[1:] not in ids})
if bad_links: die(f'broken cross-references: {bad_links[:10]}')
with zipfile.ZipFile(docx) as z:
    tree=ET.fromstring(z.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    ntable=len(tree.findall('.//w:tbl',ns))
    media=[n for n in z.namelist() if n.startswith('word/media/')]
    if ntable<expected_tables: die(f'expected at least {expected_tables} DOCX tables; found {ntable}')
    if len(media)<expected_figures: die(f'expected {expected_figures} DOCX figures; found {len(media)}')
print(f'Output validated: {len(all_tables)} HTML tables, {len(imgs)} embedded figures, {len(refs)} cited entries; {ntable} DOCX tables, {len(media)} DOCX images; no broken local links.')
