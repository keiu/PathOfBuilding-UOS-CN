# -*- coding: utf-8 -*-
"""补充 src/Modules/I18n/zh_CN/StatDescriptionsMain.lua 中未翻译的词缀。

数据源优先级：国服天赋树缓存 tools/data/qq_tree_stats.json > cn 目录下所有 CSV。
只处理源数据 src/Data/StatDescriptions/stat_descriptions.lua 中仍是英文（或缺失）的条目；
已有中文译文的条目不动。占位符按首次出现顺序对齐后写回 PoB 原始写法。

运行：python tools/fill_stat_descriptions_main_official.py
"""
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape
from fix_stat_descriptions_official import norm, unique_tokens, remap_placeholders
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'stat_descriptions.lua')
DICT = os.path.join(DICT_DIR, 'StatDescriptionsMain.lua')
QQ = os.path.join(os.path.dirname(__file__), 'data', 'qq_tree_stats.json')
CN = os.path.join(ROOT, 'cn')
ENTRY = re.compile(r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)
HAN = re.compile(r'[\u4e00-\u9fff]')


def load_official():
    """{归一化英文: (官方英文, 官方中文)}，后者（天赋树）优先级更高。"""
    out = {}
    for path in sorted(glob.glob(os.path.join(CN, '*.csv'))):
        with open(path, encoding='utf-8-sig', newline='', errors='replace') as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[0].strip() and row[1].strip():
                    out.setdefault(norm(row[0]), (row[0], row[1]))
    if os.path.exists(QQ):
        with open(QQ, encoding='utf-8') as fh:
            qq = json.load(fh)
        for en, zh in qq.items():
            if isinstance(zh, str) and zh.strip():
                out[norm(en)] = (en, zh)
    return out


def main():
    official = load_official()
    src = open(SRC, encoding='utf-8').read()
    texts = sorted(set(unescape(m) for m in re.findall(r'\btext="((?:[^"\\]|\\.)*)"', src)))
    text = open(DICT, encoding='utf-8').read()

    existing = {unescape(k): unescape(v) for k, v in
                re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', text, re.M)}
    candidates = {}
    for en in texts:
        if HAN.search(existing.get(en, en)):
            continue
        hit = official.get(norm(en))
        if not hit:
            continue
        official_key, official_zh = hit
        zh = remap_placeholders(official_zh, official_key, en)
        if zh and HAN.search(zh) and set(unique_tokens(zh)) == set(unique_tokens(en)):
            candidates[en] = zh

    stats = {'replaced': 0, 'added': 0}

    def repl(m):
        key = unescape(m.group(2))
        if key not in candidates:
            return m.group(0)
        stats['replaced'] += 1
        return m.group(1) + lua_escape(candidates[key]) + m.group(4)

    text = ENTRY.sub(repl, text)

    missing_keys = sorted(k for k in candidates if k not in existing)
    if missing_keys:
        lines = ['\t-- 补充国服官方译文（stat_descriptions.lua；优先级：国服天赋树 > cn 目录）']
        lines += ['\t["%s"] = "%s",' % (lua_escape(k), lua_escape(candidates[k])) for k in missing_keys]
        idx = text.rfind('\n}\n')
        if idx < 0:
            raise RuntimeError('找不到词典结尾标记')
        text = text[:idx] + '\n' + '\n'.join(lines) + text[idx:]
        stats['added'] = len(missing_keys)

    with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('源数据条目: %d，可补官方译文: %d，替换: %d，新增: %d'
          % (len(texts), len(candidates), stats['replaced'], stats['added']))
    print('仍为英文（官方数据无对应条目）: %d'
          % sum(1 for t in texts if t not in candidates and not HAN.search(existing.get(t, t))))


if __name__ == '__main__':
    main()
