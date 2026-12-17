# -*- coding: utf-8 -*-
"""
把 src/Data/Uniques/*.lua 里的全部 Unique 名（1311 个）写入 I18n/zh_CN/Uniques.lua 词典模块。
译文表在 uniques_zh_data.py（PoE 简中通行译名 + 音译），精确整名匹配，
不依赖词表拼接，避免英文残留。纯显示翻译，不改数据文件。
"""
import re, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uniques_zh_data import ZH
from i18n_dict import target_path, read_all_text, existing_keys, append_entries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIQUES_DIR = os.path.join(ROOT, 'src', 'Data', 'Uniques')
BASES_DIR = os.path.join(ROOT, 'src', 'Data', 'Bases')
I18N = target_path('uniques')

def norm(s):
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower().strip()

# 普通 Unique：[[ 名字 / 基底 / ... ]] 块的首行
names = set()
for fn in os.listdir(UNIQUES_DIR):
    if fn.endswith('.lua'):
        text = open(os.path.join(UNIQUES_DIR, fn), encoding='utf-8').read()
        for block in re.findall(r'\[\[(.*?)\]\]', text, re.S):
            lines = [l.strip() for l in block.strip('\n').split('\n') if l.strip()]
            if not lines:
                continue
            name = lines[0]
            if name and not name.startswith('Item Class:') and name != 'Item':
                names.add(name)

# Generated.lua：连续字符串字面量里「名字 + 基底」的组合
base_keys = set()
for fn in os.listdir(BASES_DIR):
    if fn.endswith('.lua'):
        text = open(os.path.join(BASES_DIR, fn), encoding='utf-8').read()
        base_keys.update(re.findall(r'itemBases\["((?:[^"\\]|\\.)*)"\]', text))
base_by_norm = {norm(b): b for b in base_keys}
gen_path = os.path.join(UNIQUES_DIR, 'Special', 'Generated.lua')
if os.path.exists(gen_path):
    gen_text = open(gen_path, encoding='utf-8').read()
    literals = [s.replace('\\"', '"').replace('\\\\', '\\')
                for s in re.findall(r'"((?:[^"\\]|\\.)*)"', gen_text)]
    for i in range(len(literals) - 1):
        if literals[i] in ZH and norm(literals[i + 1]) in base_by_norm:
            names.add(literals[i])

names = sorted(names)
missing = [n for n in names if n not in ZH]
print('名字总数:', len(names), '译文表:', len(ZH), '缺失:', len(missing))
if missing:
    print('缺:', missing[:20]); sys.exit(1)

def lua_escape(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

existing = existing_keys(read_all_text())
existing_norm = set(k.replace('\\"', '"').replace('\\\\', '\\') for k in existing)
new_lines = ['\n\t-- Unique 物品名 Uniques（2026-11-23 批量翻译）']
added = 0
for en in sorted(names):
    if en in existing_norm:
        continue
    new_lines.append('\t["%s"] = "%s",' % (lua_escape(en), lua_escape(ZH[en])))
    added += 1

if added:
    append_entries('uniques', new_lines)
    print('已写入 I18n/zh_CN/Uniques.lua 词条:', added)
else:
    print('无新增词条')
