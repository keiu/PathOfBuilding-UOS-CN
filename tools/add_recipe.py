# -*- coding: utf-8 -*-
"""
翻译 src/TreeData/3_30/tree.lua 的 ["nodes"].recipe（涂油配方）。

生成的词典模块：src/Modules/I18n/zh_CN/recipe.lua

Tooltip.lua 绘制配方时会把 "GoldenOil" 这样的 ID 去掉 "Oil" 后缀，
绘制短名 "Golden"；NotableDBControl 等处也可能用到完整 ID。
因此每个油名同时收录短名与完整 ID 两个 key。

运行：python tools/add_recipe.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'TreeData', '3_30', 'tree.lua')
OUT = os.path.join(DICT_DIR, 'recipe.lua')

# 油名译文（PoE 简中通行译名）
OILS = {
    'Amber': '琥珀',
    'Azure': '天蓝',
    'Black': '乌黑',
    'Clear': '透明',
    'Crimson': '猩红',
    'Golden': '金色',
    'Indigo': '靛蓝',
    'Opalescent': '乳白',
    'Prismatic': '棱彩',
    'Sepia': '棕褐',
    'Silver': '银色',
    'Teal': '青绿',
    'Verdant': '翠绿',
    'Violet': '紫罗兰',
}


def read_recipe_ids():
    s = open(SRC, encoding='utf-8').read()
    ids = set()
    for block in re.findall(r'\["recipe"\]\s*=\s*\{([^}]*)\}', s, re.S):
        ids.update(re.findall(r'"((?:[^"\\]|\\.)*)"', block))
    return sorted(ids)


def main():
    ids = read_recipe_ids()
    rows = []
    for oil in ids:
        if oil.endswith('Oil') and oil[:-3] in OILS:
            rows.append((oil[:-3], OILS[oil[:-3]]))
            rows.append((oil, OILS[oil[:-3]] + '油'))
        elif oil in OILS:
            rows.append((oil, OILS[oil]))
        else:
            raise SystemExit('未收录的配方 ID: %s' % oil)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/TreeData/3_30/tree.lua 的 ["nodes"].recipe（涂油配方）译文\n')
        f.write('-- 由 tools/add_recipe.py 生成，请修改生成器后重新运行\n')
        f.write('-- Tooltip.lua 绘制配方时会去掉 "Oil" 后缀，因此短名与完整 ID 都要收录\n')
        f.write('local M = {\n')
        for en, zh in rows:
            f.write('\t["%s"] = "%s",\n' % (en, zh))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
