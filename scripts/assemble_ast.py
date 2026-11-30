#!/usr/bin/env python3
"""Parse tables in isolation and splice into Pandoc's main JSON AST.

Pandoc's LaTeX reader may silently discard otherwise valid longtables when
embedded in a large source document. Parsing them independently avoids that
failure, and allows the validator to verify every captioned table survives.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path


def pandoc_ast(text: str) -> dict:
    cmd = ["pandoc", "--from=latex", "--to=json"]
    p = subprocess.run(cmd, input=text, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(f"Pandoc failed to parse TeX: {p.stderr}")
    return json.loads(p.stdout)


def table_regions(text: str):
    opening = re.compile(r"\\begin\{(table|longtable)\}(?:\[[^]]*\])?")
    for m in list(opening.finditer(text)):
        # Cannot overlap nested matched table top-level spans (we only match
        # table and longtable, not inner tabular environments).
        end = text.find(r"\end{" + m.group(1) + "}", m.end())
        if end < 0:
            raise RuntimeError(f"Unclosed {m.group(1)} environment")
        yield m.start(), end + len(r"\end{" + m.group(1) + "}"), text[m.start():end + len(r"\end{" + m.group(1) + "}")]


def contains_table(node):
    if isinstance(node, dict):
        return node.get("t") == "Table" or any(contains_table(v) for v in node.values())
    if isinstance(node, list):
        return any(contains_table(v) for v in node)
    return False


def replace_markers(blocks, replacements):
    out=[]
    for block in blocks:
        # Search exact text in Para and Plain blocks.
        if block.get('t') in ('Para','Plain'):
            spans=block.get('c',[])
            if len(spans)==1 and spans[0].get('t')=='Str':
                marker=spans[0].get('c')
                if marker in replacements:
                    out.extend(replacements[marker]);continue
        out.append(block)
    return out


def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path)
    args=ap.parse_args();text=args.source.read_text(encoding='utf-8')
    regions=list(table_regions(text)); normalized=[];repls={};current=0
    for i,(start,end,snippet) in enumerate(regions,1):
        marker=f'PANDOCTABLEMARKER{i:03d}'
        normalized.append(text[current:start]);normalized.append('\n\n'+marker+'\n\n');current=end
        standalone=pandoc_ast(snippet)
        blocks=standalone['blocks']
        if not any(contains_table(b) for b in blocks):
            raise RuntimeError(f'{marker}: table could not be parsed independently. Check its syntax.')
        repls[marker]=blocks
    normalized.append(text[current:])
    main_ast=pandoc_ast(''.join(normalized))
    main_ast['blocks']=replace_markers(main_ast['blocks'],repls)
    remaining=json.dumps(main_ast)
    for marker in repls:
        if marker in remaining:
            raise RuntimeError('Failed to replace table marker: '+marker)
    total=0
    def count_tables(x):
        if isinstance(x,dict): return int(x.get('t')=='Table')+sum(count_tables(v) for v in x.values())
        if isinstance(x,list):return sum(count_tables(v) for v in x)
        return 0
    total=count_tables(main_ast['blocks'])
    if total< len(regions):
        raise RuntimeError(f'Table count {total} is below extracted count {len(regions)}')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(main_ast,ensure_ascii=False),encoding='utf-8')
    print(f'Assembled Pandoc AST: {len(regions)} captioned tables, {total} total tables.')

if __name__=='__main__':
    main()
