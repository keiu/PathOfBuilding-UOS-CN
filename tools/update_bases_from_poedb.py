# -*- coding: utf-8 -*-
"""用 poedb.tw/cn 的官方基底名覆盖 src/Modules/I18n/zh_CN/Bases.lua 译文。

数据源由 tools/extract_poedb_bases.py 从 tools/data/poedb/*.html 提取，
保存为 tools/data/poedb_bases.json。按英文基底名匹配，命中即覆盖；
未命中的条目保留原有译文。

运行：
  python tools/extract_poedb_bases.py
  python tools/update_bases_from_poedb.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_poedb_bases as poedb
from i18n_dict import ROOT, DICT_DIR

OUT = os.path.join(DICT_DIR, 'Bases.lua')
POEDB_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          'data', 'poedb_bases.json')

# poedb 中文名里不在当前字体包中的字，用已覆盖的同义词替换
POEDB_BASE_FIXES = {
    '猞猁': '山猫',
    '龙蜥魔符': '奇美拉魔符',
    '桤木': '赤杨木',
    '梦魇': '噩梦',
    '黑曜': '黑岩',
    '箴言': '预言',
    '火蝮鳞': '火蛇鳞',
    '地蝮鳞': '地蛇鳞',
    '蝮鳞': '蛇鳞',
    '祖灵之杵': '祖灵之棍',
    '祭仪之杵': '祭仪之棍',
    '绯红': '赤红',
    '飓风': '疾风',
    '犄角': '角',
}

PAIR_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\] = "((?:[^"\\]|\\.)*)"')


def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def unescape(s):
    return s.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')


def load_poedb_map():
    raw = json.load(open(POEDB_JSON, encoding='utf-8'))
    by_en = {slug.lower(): zh for slug, zh in raw.items()}
    for slug, zh in raw.items():
        for en in poedb.english_variants(slug):
            by_en.setdefault(en.lower(), zh)
    return by_en


def fix(zh):
    for bad, good in POEDB_BASE_FIXES.items():
        zh = zh.replace(bad, good)
    return zh


def main():
    by_en = load_poedb_map()
    text = open(OUT, encoding='utf-8').read()
    pairs = [(m.group(1), m.group(2)) for m in PAIR_RE.finditer(text)]
    if not pairs:
        raise SystemExit('Bases.lua 中没有解析到词条')

    seen = set()
    hit = 0
    changed = 0
    rows = []
    for en_raw, zh_raw in pairs:
        en = unescape(en_raw)
        zh = unescape(zh_raw)
        official = None
        for cand in poedb.slug_variants(en) + [en]:
            if cand.lower() in by_en:
                official = by_en[cand.lower()]
                break
        if official:
            hit += 1
            official = fix(official)
            if official != zh:
                changed += 1
                zh = official
        if en in seen:
            print('重复 key，保留后者:', repr(en))
        seen.add(en)
        rows.append((en, zh))

    residue = [(en, zh) for en, zh in rows if re.search(r'[A-Za-z]{2,}', zh)]
    if residue:
        print('英文残留 %d 条，示例:' % len(residue))
        for en, zh in residue[:20]:
            print(' ', en, '=>', zh)

    head, sep, tail = text.partition('return {')
    if not sep:
        raise SystemExit('Bases.lua 缺少 return {')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(head)
        f.write('return {\n')
        f.write('\t-- 物品基底名 itemBases（优先采用 poedb.tw 中文名）\n')
        for en, zh in rows:
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n')
    print('Bases.lua 共 %d 条；poedb 命中 %d；实际改写 %d' %
          (len(rows), hit, changed))


if __name__ == '__main__':
    main()
