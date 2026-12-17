# -*- coding: utf-8 -*-
"""按官方 > 已缓存 poedb > cn 目录的优先级，统一修正所有 I18n 词典。

只替换能在三级来源中命中的词条；三级都未命中时保留原译文。
来源：
  1) 官方：腾讯国服天赋树缓存 tools/data/qq_tree_stats.json
  2) poedb：Unique_item 精确配对 + Unique_item 模板对照 + Modifiers 页面
  3) cn：cn/*.csv
"""
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape  # noqa: E402
from extract_poedb_unique_mods import US as P_UNIQUE_US, CN as P_UNIQUE_CN  # noqa: E402
from extract_poedb_unique_mods import build_mapping as poedb_unique_mapping  # noqa: E402
from fill_mods_from_poedb_modifiers import parse_mods as parse_poedb_mods  # noqa: E402
from fill_mods_from_poedb_modifiers import US as P_MOD_US, CN as P_MOD_CN  # noqa: E402
from fill_unique_mods_from_official import TOKEN_RE, canonical  # noqa: E402
from fix_machine_translations_official import (HAN_RE, NUM_RE, bad,  # noqa: E402
                                               dash, leading_sign, nums)
from fix_stat_descriptions_official import norm, remap_placeholders, unique_tokens  # noqa: E402
from fix_unique_poedb_exact import (build_translations as poedb_exact_mapping,  # noqa: E402
                                    to_template)
from i18n_dict import DICT_DIR, ROOT  # noqa: E402

QQ = os.path.join(ROOT, 'tools', 'data', 'qq_tree_stats.json')
CN_DIR = os.path.join(ROOT, 'cn')

MANUAL = {
    'Birthed an additional Foulborn Currency (level 75+)',
    '{0}% chance to Birth an additional Foulborn Currency (level 75+)',
    '{0:+d}% Surpassing Chance for Remnants to have an additional Suffix Modifier',
    'Deified',
}
ENTRY_RE = re.compile(
    r'^(\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)


def add_mapping(layer, en, zh):
    """按原文和归一化模板两种键登记。"""
    if not en or not zh or not HAN_RE.search(zh):
        return
    for key in (en, norm(en), canonical(en)):
        if key:
            layer.setdefault(key, (en, zh))


def load_cn_layer():
    out = {}
    for path in sorted(glob.glob(os.path.join(CN_DIR, '*.csv'))):
        with open(path, encoding='utf-8-sig', newline='', errors='replace') as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[0].strip() and row[1].strip():
                    add_mapping(out, row[0].strip(), row[1].strip())
    return out


def load_poedb_layer():
    out = {}
    # Unique_item 模板对照（先放，精确配对随后覆盖）
    for en, zh in poedb_unique_mapping().items():
        add_mapping(out, en, zh)
    # Unique_item 同物品同序号精确配对
    for en, zh in poedb_exact_mapping().items():
        add_mapping(out, en, zh)
    # Modifiers 页面按行配对
    en_mods = parse_poedb_mods(P_MOD_US)
    zh_mods = parse_poedb_mods(P_MOD_CN)
    if len(en_mods) == len(zh_mods):
        for en, zh in zip(en_mods, zh_mods):
            if 'spawn weights' in en.lower() or 'Result for' in en:
                continue
            add_mapping(out, en, zh)
    return out


def load_official_layer():
    out = {}
    with open(QQ, encoding='utf-8') as fh:
        data = json.load(fh)
    for en, zh in data.items():
        if isinstance(zh, str):
            add_mapping(out, en, zh)
    return out


def build_merged():
    """后加载的层覆盖先加载的层：官方最高，poedb 次之，cn 最低。"""
    merged = {}
    for layer in (load_cn_layer(), load_poedb_layer(), load_official_layer()):
        for key, value in layer.items():
            merged[key] = value
    return merged


def translate_value(key, merged):
    hit = None
    for k in (key, norm(key), canonical(key)):
        if k in merged:
            hit = merged[k]
            break
    if not hit:
        return None
    en, zh = hit
    mapped = remap_placeholders(zh, en, key)
    if not mapped and not unique_tokens(en):
        # 官方数据是具体数值（+10% ...），词典用 {0:+d} 等模板：先转成模板再对齐
        en_t = to_template(en)
        zh_t = to_template(zh)
        if len(unique_tokens(en_t)) == len(unique_tokens(key)):
            mapped = remap_placeholders(zh_t, en_t, key)
            # {0:+d} 自带正负号，去掉译文里重复的 +/- 前缀
            for tok in unique_tokens(key):
                if '+' in tok:
                    mapped = re.sub(r'([+-])\s*' + re.escape(tok), tok, mapped)
    if not mapped:
        key_tokens = [m.group(0) for m in TOKEN_RE.finditer(key)]
        en_tokens = unique_tokens(en)
        if len(key_tokens) != len(en_tokens):
            return None
        mapped = zh
        for tok, value in zip(en_tokens, key_tokens):
            mapped = mapped.replace(tok, value, 1)
    if set(unique_tokens(mapped)) != set(unique_tokens(key)):
        return None
    if '{' not in key and '{' not in en and nums(key) != nums(en):
        return None
    s_en, s_key = leading_sign(en), leading_sign(key)
    if s_key and s_en and s_key != s_en:
        return None
    if s_key == '-' and not s_en:
        return None
    if not HAN_RE.search(mapped):
        return None
    return mapped


def main():
    merged = build_merged()
    print('合并来源词条（含归一化键）:', len(merged))
    total = 0
    for path in sorted(glob.glob(os.path.join(DICT_DIR, '*.lua'))):
        text = open(path, encoding='utf-8').read()
        changed = []

        def repl(m):
            key, old = unescape(m.group(2)), unescape(m.group(3))
            if key in MANUAL:
                return m.group(0)
            new = translate_value(key, merged)
            if not new or new == old:
                return m.group(0)
            changed.append((key, old, new))
            return m.group(1) + lua_escape(new) + m.group(4)

        text = ENTRY_RE.sub(repl, text)
        if changed:
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
            print('%-42s 修正 %d' % (os.path.basename(path), len(changed)))
            for key, old, new in changed[:3]:
                print('   ', key, '=>', new)
        total += len(changed)
    print('合计修正:', total)


if __name__ == '__main__':
    main()
