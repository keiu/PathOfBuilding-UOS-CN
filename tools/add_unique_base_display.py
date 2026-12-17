# -*- coding: utf-8 -*-
"""
给 I18n/zh_CN/Uniques.lua 补上「传奇名, 基底名」整串词条。

背景：
  ImportTab 把传奇装备的显示名拼成 item.title .. ", " .. item.baseName，
  例如 "Bloodsoaked Medallion, Amber Amulet"。ItemListControl / 下拉框
  直接绘制这个整串（前面可能带 ^xFF7700 颜色码，后面可能带 ^9 使用状态），
  而 I18n 只做了精确整串匹配，所以现有的「传奇名」「基底名」两条单独词条
  不会命中。本脚本按 Uniques 数据里的实际配对，生成合成显示名词条。

只改显示词典，不改任何数据文件。重复运行会跳过已有词条。
"""
import os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uniques_zh_data import ZH
from i18n_dict import target_path, read_all_text, existing_keys, append_entries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = target_path('uniques')
BASES_DIR = os.path.join(ROOT, 'src', 'Data', 'Bases')
UNIQUES_DIR = os.path.join(ROOT, 'src', 'Data', 'Uniques')


def unescape(s):
    return s.replace('\\"', '"').replace('\\\\', '\\').replace('\\n', '\n')


def lua_escape(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


def norm(s):
    """去变音符、大小写归一，用来匹配 Maelström Staff / Maelstrom Staff 这类差异。"""
    s = unicodedata.normalize('NFKD', s)
    return ''.join(c for c in s if not unicodedata.combining(c)).lower().strip()


# ---- 1. 读 I18n 现有词典 -----------------------------------------------
lua = read_all_text()
pairs_in_dict = re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', lua)
DICT = {unescape(k): unescape(v) for k, v in pairs_in_dict}

# ---- 2. 基底 key 集合（只用于从 Uniques 块里认出哪一行是基底）---------
base_keys = set()
for fn in os.listdir(BASES_DIR):
    if fn.endswith('.lua'):
        text = open(os.path.join(BASES_DIR, fn), encoding='utf-8').read()
        base_keys.update(re.findall(r'itemBases\["((?:[^"\\]|\\.)*)"\]', text))
base_by_norm = {norm(b): b for b in base_keys}

# ---- 3. 从每个 Unique 块里提取 (传奇名, 基底名) ------------------------
combos = []
for fn in os.listdir(UNIQUES_DIR):
    if not fn.endswith('.lua'):
        continue
    text = open(os.path.join(UNIQUES_DIR, fn), encoding='utf-8').read()
    for block in re.findall(r'\[\[(.*?)\]\]', text, re.S):
        lines = [l.rstrip() for l in block.strip('\n').split('\n') if l.strip()]
        if len(lines) < 2:
            continue
        name = lines[0].strip()
        if not name or name.startswith('Item Class:') or name == 'Item':
            continue
        base = None
        # 元数据里有 League:/Source:/Variant: 等干扰行，只认真正存在的基底 key
        for line in lines[1:6]:
            candidate = re.sub(r'^\{[^}]*\}', '', line.strip())
            if norm(candidate) in base_by_norm:
                base = base_by_norm[norm(candidate)]
                break
        if base:
            combos.append((name, base))

# Generated.lua 不用 [[...]] 块，而是把名字/基底作为连续字符串字面量写进 Lua 表
gen_path = os.path.join(UNIQUES_DIR, 'Special', 'Generated.lua')
if os.path.exists(gen_path):
    gen_text = open(gen_path, encoding='utf-8').read()
    literals = [s.replace('\\"', '"').replace('\\\\', '\\')
                for s in re.findall(r'"((?:[^"\\]|\\.)*)"', gen_text)]
    for i in range(len(literals) - 1):
        name, candidate = literals[i], literals[i + 1]
        if name in ZH and norm(candidate) in base_by_norm:
            combos.append((name, base_by_norm[norm(candidate)]))

combos = sorted(set(combos))
print('唯一组合:', len(combos))

missing = []
new_lines = ['\n\t-- 传奇显示名「传奇名, 基底名」（列表/下拉框整串绘制）']
added = 0
for name, base in combos:
    key = '%s, %s' % (name, base)
    if key in DICT:
        continue
    name_zh = ZH.get(name)
    base_zh = DICT.get(base)
    if not name_zh or not base_zh:
        missing.append((key, name_zh, base_zh))
        continue
    new_lines.append('\t["%s"] = "%s，%s",' % (lua_escape(key), lua_escape(name_zh), lua_escape(base_zh)))
    added += 1

if missing:
    print('无法翻译:', len(missing))
    for row in missing[:20]:
        print(' ', row)
    sys.exit(1)

if added:
    append_entries('uniques', new_lines)
print('已写入词条:', added)
