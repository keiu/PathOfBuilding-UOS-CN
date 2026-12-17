# -*- coding: utf-8 -*-
"""从 Data/Uniques 提取词缀，并按官方来源补入 StatDescriptionsMain.lua。

优先级：国服天赋树缓存 > poedb Unique_item 中英页面 > cn 目录 CSV。
最后用 Gems.lua 生成 Grants Level / Supported by Level 的通用模板。
"""
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape  # noqa: E402
from extract_uniques_mods import (UNIQUES, from_long_blocks, from_special_tables,  # noqa: E402
                                  load_translator)
from extract_poedb_unique_mods import (build_mapping, concrete_to_template,  # noqa: E402
                                       norm_template)
from fix_stat_descriptions_official import (norm, remap_placeholders,  # noqa: E402
                                            unique_tokens)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'StatDescriptionsMain.lua')
CN = os.path.join(ROOT, 'cn')
QQ = os.path.join(ROOT, 'tools', 'data', 'qq_tree_stats.json')
GEMS = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'Gems.lua')

HAN = re.compile(r'[\u4e00-\u9fff]')
NUM_RE = re.compile(
    r'\(\s*[-+]?[\d.]+\s*-\s*[-+]?[\d.]+\s*\)|[-+]?\d+(?:\.\d+)?')
TOKEN_RE = re.compile(r'\{[^{}]*\}|' + NUM_RE.pattern)
META = re.compile(
    r'^(?:Version|Selected (?:Alt )?Variant|Variant Group|Crafted|Radius|'
    r'Upgrade|League|Source|Requires|Sockets|Implicits|Has (?:Alt )?Variant|'
    r'Item Class|Item Level|Rarity|Foil Unique|Corrupted|Unidentified)\b', re.I)
ENTRY = re.compile(
    r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)


def collect_candidates():
    out = set()
    for path in sorted(glob.glob(os.path.join(UNIQUES, '**', '*.lua'), recursive=True)):
        name = os.path.basename(path)
        if name == 'Generated.lua':
            continue  # 动态拼接，静态字面量没有完整词缀
        gen = from_special_tables(path) if name in (
            'WatchersEye.lua', 'BoundByDestiny.lua') else from_long_blocks(path)
        out.update(gen)
    return out


def canonical(text):
    """把已有占位符和具体数值统一按出现顺序重编号，用于混合模板匹配。"""
    index = [0]

    def repl(m):
        tok = m.group(0)
        sign = '' if tok.startswith('{') or tok.startswith('(') else (
            tok[0] if tok[0] in '+-' else '')
        res = '{%d}' % index[0]
        index[0] += 1
        return sign + res

    return norm_template(TOKEN_RE.sub(repl, text))


def concrete_values(text):
    return [m.group(0) for m in NUM_RE.finditer(text)]


def add_official(out, en, zh, source, override=False):
    """单条或多行官方条目；多行按行号拆开，匹配 Uniques 数据中的换行词缀。"""
    en_lines = en.split('\\n') if '\\n' in en else [en]
    zh_lines = zh.split('\\n') if '\\n' in zh else [zh]
    pairs = list(zip(en_lines, zh_lines)) if len(en_lines) == len(zh_lines) else [(en, zh)]
    for key, value in pairs:
        keys = (norm(key), canonical(key))
        for k in keys:
            if override or k not in out:
                out[k] = (key, value, source)


def load_official():
    """{归一化英文: (官方英文, 官方中文, 来源)}，后者覆盖前者。"""
    out = {}
    for fp in sorted(glob.glob(os.path.join(CN, '*.csv'))):
        with open(fp, encoding='utf-8-sig', newline='', errors='replace') as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[0].strip() and row[1].strip():
                    add_official(out, row[0], row[1], 'cn')
    for en, zh in build_mapping().items():
        if zh.strip():
            add_official(out, en, zh, 'poedb', override=True)
    if os.path.exists(QQ):
        with open(QQ, encoding='utf-8') as fh:
            qq = json.load(fh)
        for en, zh in qq.items():
            if isinstance(zh, str) and zh.strip():
                add_official(out, en, zh, 'qq', override=True)
    return out


def gem_templates():
    """从 Gems.lua 生成任意等级的赋予/辅助模板。"""
    text = open(GEMS, encoding='utf-8').read()
    gems = {unescape(k): unescape(v) for k, v in re.findall(
        r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', text, re.M)}
    out = {}
    for en, zh in gems.items():
        plain = zh[:-3] if zh.endswith('（辅）') else zh
        if not plain:
            continue
        names = [en] if en.endswith(' Support') else [en, en + ' Support']
        for name in names:
            out['Grants Level {0} ' + name] = '赋予 {0} 级' + plain
            out['Socketed Gems are Supported by Level {0} ' + name] = (
                '插槽中的宝石被 {0} 级的' + plain)
    return out


def restore_signs(zh, official_key, target_key):
    """poedb 把正负号放进值里，PoB 模板把符号留在占位符外。"""
    for i in range(target_key.count('{')):
        m = re.search(r'([+-])\{%d\}' % i, target_key)
        if not m:
            continue
        if re.search(r'([+-])\{%d\}' % i, official_key):
            continue
        zh = zh.replace('{%d}' % i, m.group(1) + '{%d}' % i, 1)
    return zh


def translate_line(s, official, gems):
    tmpl = concrete_to_template(s)
    tried = set()
    for key in (norm(s), norm(tmpl), norm_template(tmpl), canonical(s), canonical(tmpl)):
        if key in tried:
            continue
        tried.add(key)
        hit = official.get(key)
        if not hit:
            continue
        en, zh, _source = hit
        mapped = remap_placeholders(zh, en, tmpl)
        if mapped and set(unique_tokens(mapped)) == set(unique_tokens(tmpl)):
            return tmpl, restore_signs(mapped, en, tmpl)
        # 官方英文里部分数字固定、译文也不含对应占位符时，退化为整行精确词条
        values = concrete_values(s)
        tokens = unique_tokens(en)
        if len(tokens) <= len(values):
            concrete_zh = zh
            for tok, val in zip(tokens, values):
                concrete_zh = concrete_zh.replace(tok, val)
            if HAN.search(concrete_zh):
                return s, concrete_zh
    if tmpl in gems:
        return tmpl, gems[tmpl]
    return None, None


def main():
    T = load_translator()
    official = load_official()
    gems = gem_templates()

    translations = {}
    sources = {}
    for s in sorted(collect_candidates()):
        if META.match(s) or T(s) != s:
            continue
        tmpl, zh = translate_line(s, official, gems)
        if not tmpl or not zh or not HAN.search(zh):
            continue
        if unique_tokens(tmpl) != unique_tokens(zh):
            continue
        translations.setdefault(tmpl, zh)

    text = open(DICT, encoding='utf-8').read()
    replaced = [0]

    def repl(m):
        key = unescape(m.group(2))
        if key not in translations:
            return m.group(0)
        new = translations[key]
        if unescape(m.group(3)) == new:
            return m.group(0)
        replaced[0] += 1
        return m.group(1) + lua_escape(new) + m.group(4)

    text = ENTRY.sub(repl, text)
    added = sorted(k for k in translations if k not in {
        unescape(m) for m in re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=', text, re.M)})
    if added:
        lines = ['\t-- Unique 装备词缀：国服天赋树 > poedb Unique_item > cn 目录']
        lines += ['\t["%s"] = "%s",' % (lua_escape(k), lua_escape(translations[k]))
                  for k in added]
        idx = text.rfind('\n}\n')
        if idx < 0:
            raise RuntimeError('找不到词典结尾标记')
        text = text[:idx] + '\n' + '\n'.join(lines) + text[idx:]

    with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('Uniques 未译词缀模板: %d，写入译文: %d（新增 %d，替换 %d）'
          % (len(translations), len(translations), len(added), replaced[0]))


if __name__ == '__main__':
    main()
