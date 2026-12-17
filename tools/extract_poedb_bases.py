# -*- coding: utf-8 -*-
"""从 poedb.tw/cn 装备分类页提取白色基底物品的中文名。

页面缓存在 tools/data/poedb/*.html，由 curl 从 https://poedb.tw/cn/<category>
抓取。页面里的 `<a class="whiteitem ..." href="Slug">中文名</a>` 即基底物品。

输出：tools/data/poedb_bases.json（slug -> 中文名）
运行：python tools/extract_poedb_bases.py
"""
import collections
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_DIR = os.path.join(HERE, 'data', 'poedb')
OUT = os.path.join(HERE, 'data', 'poedb_bases.json')

ANCHOR_RE = re.compile(
    r'<a\s+class="whiteitem[^"]*"[^>]*?href="([^"]+)"[^>]*>([^<]+)</a>', re.I)


def slug_from_href(href):
    href = html.unescape(href)
    href = href.rstrip('/')
    href = href.split('/')[-1]
    return href.split('#')[0].split('?')[0]


def english_variants(slug):
    s = html.unescape(slug)
    out = [s.replace('_', ' ')]
    out.append(out[0].replace('-', ' '))
    out.append(out[0].replace("'", ''))
    out.append(out[0].replace('-', ' ').replace("'", ''))
    return list(dict.fromkeys(out))


def slug_variants(key):
    s = key.replace(' ', '_')
    out = [s, s.replace("'", ''), s.replace('-', '_'),
           s.replace('-', '_').replace("'", '')]
    return list(dict.fromkeys(out))


def main():
    votes = collections.defaultdict(collections.Counter)
    files = sorted(f for f in os.listdir(PAGE_DIR) if f.endswith('.html'))
    for name in files:
        text = open(os.path.join(PAGE_DIR, name), encoding='utf-8', errors='replace').read()
        for href, zh in ANCHOR_RE.findall(text):
            slug = slug_from_href(href)
            zh = html.unescape(zh).strip()
            if not slug or not zh:
                continue
            if re.search(r'\d', zh):
                continue
            votes[slug][zh] += 1
    result = {}
    for slug, counter in votes.items():
        result[slug] = counter.most_common(1)[0][0]
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(result.items())), f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('页面 %d，唯一 slug %d -> %s' % (len(files), len(result), OUT))


if __name__ == '__main__':
    main()
