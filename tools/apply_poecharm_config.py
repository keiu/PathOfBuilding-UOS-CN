# -*- coding: utf-8 -*-
"""用 PoeCharm2 的 ConfigOptions.csv 对齐 PoB 的 ConfigOptions 词典。

策略：
- CSV 中译文可用的 key 覆盖现有译文；
- 现有独有 key 保持原样；
- CSV 独有 key 补入（排除与 tree_stats.lua 冲突的 key）；
- 弯引号 “ ” 替换为字体支持的 「 」，避免乱码。
"""
import csv
import glob
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = r'H:/poe/PoeCharm2/Data/Translate/zh-rCN/ConfigOptions.csv'
TARGET = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'ConfigOptions.lua')
DICT_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')

PAIR_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')


def read_csv():
    with io.open(CSV_PATH, encoding='utf-8-sig', newline='') as f:
        rows = [r for r in csv.reader(f) if len(r) >= 2]
    ref = {}
    for key, value in rows:
        ref[key] = value  # 重复 key 取最后一条
    return ref


FONT_FIXES = [
    ('\u201c', '\u300c'),  # “ -> 「
    ('\u201d', '\u300d'),  # ” -> 」
    ('\u53c3', '\u53c2'),  # 參 -> 参
    ('\u5bf0\u5b87', '\u73af\u5b87'),  # 寰宇 -> 环宇
    ('灵柩', '灵棺'),
    ('霰弹', '散弹'),
    ('\u98d3\u98ce', '\u75be\u98ce'),  # 飓风 -> 疾风
    ('\u63b7\u9ab0', '\u63b7\u7b7e'),  # 掷骰 -> 掷签
    ('\u795e\u9f9b', '\u795e\u6bbf'),  # 神龛 -> 神殿
]


def normalize(value):
    for bad, good in FONT_FIXES:
        value = value.replace(bad, good)
    return value


def usable(value):
    # 纯 ASCII 译文视为未翻译，不覆盖现有词条
    return bool(re.search(r'[^\x00-\x7f]', value))


def other_module_keys():
    keys = {}
    for path in glob.glob(os.path.join(DICT_DIR, '*.lua')):
        name = os.path.basename(path)
        if name == 'ConfigOptions.lua':
            continue
        text = io.open(path, encoding='utf-8').read()
        for key, _ in PAIR_RE.findall(text):
            keys.setdefault(key, []).append(name)
    return keys


def quote_lua(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')


def main():
    ref = read_csv()
    current_text = io.open(TARGET, encoding='utf-8').read()
    current = PAIR_RE.findall(current_text)

    current_keys = [k for k, _ in current]
    other = other_module_keys()

    overridden = []
    added = []
    skipped_conflict = []

    new_pairs = []
    for key, old_value in current:
        if key in ref and usable(ref[key]):
            value = normalize(ref[key])
            if value != old_value:
                overridden.append((key, old_value, value))
            new_pairs.append((key, value))
        else:
            new_pairs.append((key, old_value))

    seen = set(current_keys)
    for key, value in ref.items():
        if key in seen:
            continue
        if not usable(value):
            continue
        if key in other:
            skipped_conflict.append((key, other[key]))
            continue
        new_pairs.append((key, normalize(value)))
        added.append(key)
        seen.add(key)

    header = (
        '-- Path of Building - I18n dictionary: ConfigOptions.lua 配置选项与提示\n'
        '-- 由 I18n.lua 拆分；只返回词条表，由 Modules/I18n.lua 统一装载。\n'
        '-- 译文参考 PoeCharm2 Data/Translate/zh-rCN/ConfigOptions.csv 对齐（2026-11-25）。\n'
        '\nreturn {\n'
        '\t-- ConfigOptions.lua（配置选项；CSV 优先，现有独有词条保留）\n'
    )
    body = ''.join('\t["%s"] = "%s",\n' % (quote_lua(k), quote_lua(v)) for k, v in new_pairs)
    io.open(TARGET, 'w', encoding='utf-8', newline='\n').write(header + body + '}\n')

    # 校验占位符一致性
    def placeholders(s):
        return re.findall(r'\{[^}]*\}', s)

    ph_bad = [(k, v) for k, v in new_pairs if placeholders(k) != placeholders(v)]

    print('CSV 行数:', len(ref))
    print('现有词条:', len(current), '-> 新词条:', len(new_pairs))
    print('覆盖改写:', len(overridden), 'CSV 新增:', len(added))
    print('跳过跨模块冲突:', len(skipped_conflict))
    for key, mods in skipped_conflict:
        print('  !', key[:80], mods)
    print('占位符不一致:', len(ph_bad))
    for key, value in ph_bad[:10]:
        print('  !', key, '=>', value)
    print('弯引号替换:', sum(1 for _, _, v in overridden if '\u201c' in v or '\u201d' in v))
    print('重复 key:', len(new_pairs) - len(seen))


if __name__ == '__main__':
    main()
