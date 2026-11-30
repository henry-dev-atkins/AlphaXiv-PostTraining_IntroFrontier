#!/usr/bin/env python3
"""Wrap Pandoc HTML using the established Post-Training LLMs blog presentation."""
import argparse
import base64
import mimetypes
import re
from pathlib import Path
from bs4 import BeautifulSoup


def main():
    p=argparse.ArgumentParser();p.add_argument('html',type=Path);p.add_argument('css',type=Path)
    a=p.parse_args()
    soup=BeautifulSoup(a.html.read_text(encoding='utf8'),'html.parser')
    soup.head.append(soup.new_tag('style'))
    soup.head.style.string=a.css.read_text(encoding='utf8')
    if not any('mathjax' in (tag.get('src') or '').lower() for tag in soup.find_all('script')):
        js=soup.new_tag('script',src='https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js')
        js['async']=''
        soup.head.append(js)
    title_block=soup.find('header', id='title-block-header')
    def metadata_text(selector, default=''):
        node=title_block.select_one(selector) if title_block else None
        return node.get_text(' ',strip=True) if node else default
    article_title=metadata_text('h1.title', 'Post-Training LLMs: From Introduction to Frontier')
    article_author=metadata_text('.author', 'henryat44')
    article_date=metadata_text('.date', 'November 2026')
    body=soup.body
    parts=list(body.contents)
    body.clear()
    top=soup.new_tag('header',id='page-top');top['class']='topline'
    inner=soup.new_tag('div');inner['class']='topline-inner'
    brand=soup.new_tag('span');brand['class']='brand';brand.string='POST-TRAINING LLMS'
    toplabel=soup.new_tag('span');toplabel['class']='topmeta';toplabel.string=article_date.upper()
    inner.extend([brand,toplabel]);top.append(inner);body.append(top)
    page=soup.new_tag('div');page['class']='page';body.append(page)
    aside=soup.new_tag('aside');aside['class']='sidebar';page.append(aside)
    ttl=soup.new_tag('div');ttl['class']='side-title';ttl.string='Contents';aside.append(ttl)
    toc=soup.new_tag('nav');toc['aria-label']='On this page';aside.append(toc)
    ul=soup.new_tag('ul');ul['class']='toc';toc.append(ul)
    content=soup.new_tag('main');content['class']='content';page.append(content)
    hero=soup.new_tag('header');hero['class']='hero';content.append(hero)
    eyebrow=soup.new_tag('p');eyebrow['class']='eyebrow';eyebrow.string='RESEARCH GUIDE · '+article_date.upper();hero.append(eyebrow)
    h=soup.new_tag('h1');h.string=article_title;hero.append(h)
    author=soup.new_tag('p');author['class']='byline';author.string=article_author+' · '+article_date;hero.append(author)
    prose=soup.new_tag('article');prose['class']='prose';content.append(prose)
    for n in parts:
        if getattr(n, 'name', None)=='header' and n.get('id')=='title-block-header':
            continue
        if getattr(n,'name',None)=='nav' and n.get('id')=='TOC':
            continue
        prose.append(n)
    for i,h in enumerate(prose.find_all(re.compile('^h[1-3]$'))):
        if not h.get('id'):
            h['id']=f'section-{i+1}'
        if h.name not in ('h1','h2'):
            continue
        li=soup.new_tag('li');li['class']='toc-level-'+h.name
        anchor=soup.new_tag('a',href='#'+h.get('id'));anchor.string=h.get_text(' ',strip=True)
        li.append(anchor);ul.append(li)
    # Recreate LaTeX-style reference numbers, so \ref{...} renders as
    # a number rather than Pandoc's fallback [tab:...] label text.
    targets={}
    for kind,selector in [('fig','figure[id]'),('tab','div[id]'),('eqn','[id^="eqn:"]')]:
        if kind=='tab':
            nodes=[n for n in prose.select(selector) if n.get('id','').startswith('tab:') and n.find('table')]
        else:
            nodes=[n for n in prose.select(selector) if n.get('id','').startswith(kind+':')]
        for idx,n in enumerate(nodes,1):
            targets[n['id']]=idx
            if kind=='fig':
                cap=n.find('figcaption')
                if cap and not cap.get_text(' ',strip=True).startswith('Figure '):
                    cap.insert(0,f'Figure {idx}. ')
            if kind=='tab':
                cap=n.find('caption')
                if cap and not cap.get_text(' ',strip=True).startswith('Table '):
                    cap.insert(0,f'Table {idx}. ')
    for a_ref in prose.find_all('a',href=True):
        frag=a_ref.get('href','')
        if frag.startswith('#') and frag[1:] in targets:
            a_ref.string=str(targets[frag[1:]])
    for tab in list(prose.find_all('table')):
        wrap=soup.new_tag('div');wrap['class']='table-scroll';tab.wrap(wrap)
    # Give non-figure image children responsive dimensions as well.
    for img in prose.find_all('img'):
        src=img.get('src','')
        if not src.startswith(('data:','http://','https://')):
            local=(Path(__file__).resolve().parents[1]/src)
            if not local.is_file():
                raise FileNotFoundError(f'Cannot embed figure {src!r}; missing {local}')
            mime=mimetypes.guess_type(str(local))[0] or 'application/octet-stream'
            img['src']='data:'+mime+';base64,'+base64.b64encode(local.read_bytes()).decode('ascii')
        img['loading']='lazy';img['style']='max-width:100%;height:auto'
    a.html.write_text(str(soup),encoding='utf8')

if __name__=='__main__':
    main()
