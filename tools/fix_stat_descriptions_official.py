# -*- coding: utf-8 -*-
"""用国服官方译文修正 I18n/zh_CN/StatDescriptions.lua。

优先级：国服天赋树缓存 tools/data/qq_tree_stats.json > cn/statDescriptions.csv。
两边占位符编号可能不同（PoB 用 {1}，官方用 {0}），匹配时把占位符按出现顺序
归一化，写入译文时再映射回 PoB 原文里的占位符写法（含 {0:+d} 这类格式）。
匹配不到的条目保持原译文不变。

运行：python tools/fix_stat_descriptions_official.py
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape
from i18n_dict import ROOT, DICT_DIR

DICT = os.path.join(DICT_DIR, 'StatDescriptions.lua')
QQ = os.path.join(os.path.dirname(__file__), 'data', 'qq_tree_stats.json')
CN = os.path.join(ROOT, 'cn', 'statDescriptions.csv')


def norm(s):
    """占位符按首次出现顺序重编号，空白折叠，用于跨数据源对齐。"""
    mapping = {}

    def sub(m):
        tok = m.group(0)
        if tok not in mapping:
            mapping[tok] = '{%d}' % len(mapping)
        return mapping[tok]

    s = re.sub(r'\{[^{}]*\}', sub, s)
    return re.sub(r'\s+', ' ', s).strip().lower()


def unique_tokens(s):
    out = []
    for tok in re.findall(r'\{[^{}]*\}', s):
        if tok not in out:
            out.append(tok)
    return out


def remap_placeholders(zh, official_key, pob_key):
    """把官方译文的占位符换成 PoB 模板里对应的写法。"""
    src = unique_tokens(official_key)
    dst = unique_tokens(pob_key)
    if len(src) != len(dst):
        return None
    for tok in sorted(src, key=len, reverse=True):
        zh = zh.replace(tok, dict(zip(src, dst))[tok])
    # 保留官方译文字样；缺字由重新生成字体包解决
    return zh


def load_official():
    """{归一化key: (官方英文key, 官方中文译文)}，按优先级后者覆盖前者。"""
    out = {}
    for row in csv.reader(open(CN, encoding='utf-8-sig', newline='')):
        if len(row) >= 2 and row[0].strip():
            out.setdefault(norm(row[0]), (row[0], row[1]))
    if os.path.exists(QQ):
        qq = json.load(open(QQ, encoding='utf-8'))
        for en, zh in qq.items():
            if isinstance(zh, str) and zh.strip():
                out[norm(en)] = (en, zh)
    return out


def main():
    official = load_official()
    text = open(DICT, encoding='utf-8').read()
    pattern = re.compile(r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)

    stats = {'total': 0, 'changed': 0, 'qq': 0, 'csv': 0, 'skipped': 0}

    def repl(m):
        stats['total'] += 1
        key = unescape(m.group(2))
        hit = official.get(norm(key))
        if not hit:
            stats['skipped'] += 1
            return m.group(0)
        official_key, official_zh = hit
        new_zh = remap_placeholders(official_zh, official_key, key)
        if new_zh is None or unescape(m.group(3)) == new_zh:
            stats['skipped'] += 1
            return m.group(0)
        stats['changed'] += 1
        if en_in_qq(key, official_key):
            stats['qq'] += 1
        else:
            stats['csv'] += 1
        return m.group(1) + lua_escape(new_zh) + m.group(4)

    qq_norm = set()
    if os.path.exists(QQ):
        qq_norm = {norm(k) for k in json.load(open(QQ, encoding='utf-8'))}

    def en_in_qq(key, official_key):
        return norm(key) in qq_norm

    text = pattern.sub(repl, text)
    with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('条目总数: {total} 已修正: {changed} (天赋树 {qq} / cn 文件 {csv}) 未改: {skipped}'.format(**stats))


if __name__ == '__main__':
    main()
