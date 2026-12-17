# -*- coding: utf-8 -*-
"""
从 poedb Unique_item 页提取英文 Unique ID -> 中文名映射。
HTML 形态：
  <a class="UniqueItem" data-hover="?s=Data\\UniqueItems\\AbberathsHorn" href="/cn/Abberaths_Horn">
    <span class="uniqueName">艾贝拉斯之角</span> <span class="uniqueTypeLine">羊角法杖</span>
  </a>
输出 tools/data/poedb_uniques.json，key 为规范化英文 ID（无空格标点），value 为 {zh, name, base}。
"""
import os
import re
import json
import html as htmlmod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', '_poedb_unique_item.html')
OUT = os.path.join(ROOT, 'tools', 'data', 'poedb_uniques.json')


def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def collect():
    s = open(SRC, encoding='utf-8', errors='replace').read()
    # data-hover 里的反斜杠/斜杠是 URL 编码：Data%5CUniqueItems%2F<ID>
    hover_pat = re.compile(
        r'data-hover="\?s=Data%5CUniqueItems%2F([A-Za-z0-9_]+)"')
    result = {}
    for hm in hover_pat.finditer(s):
        ident = hm.group(1)
        tail = s[hm.end():hm.end() + 1200]
        nm = re.search(r'<span class="uniqueName">(.*?)</span>', tail, re.S)
        bm = re.search(r'<span class="uniqueTypeLine">(.*?)</span>', tail, re.S)
        if not nm:
            continue
        zh_name = htmlmod.unescape(re.sub(r'<[^>]+>', '', nm.group(1))).strip()
        zh_base = htmlmod.unescape(
            re.sub(r'<[^>]+>', '', bm.group(1))).strip() if bm else ''
        if not zh_name:
            continue
        result[norm(ident)] = {'zh': zh_name, 'base': zh_base, 'id': ident}
    return result


if __name__ == '__main__':
    d = collect()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
    print('poedb Unique 条目:', len(d))
    for k in ['abberathshorn', 'aegisaurora', 'lifesprig']:
        print(k, '=>', d.get(k))
