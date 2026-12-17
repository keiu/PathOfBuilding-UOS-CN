# -*- coding: utf-8 -*-
"""最终校验：所有分类词典里的译文字符都被当前安装的字体包覆盖。"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')

lua = '\n'.join(open(p, encoding='utf-8').read()
                for p in sorted(glob.glob(os.path.join(DICT_DIR, '*.lua'))))
pairs = re.findall(r'\["((?:[^"\\]|\\.)*)"\] = "((?:[^"\\]|\\.)*)"', lua)
zh = set(c for k, v in pairs for c in v if ord(c) >= 0x80)
tgf_path = os.path.join(ROOT, 'runtime', 'SimpleGraphic', 'Fonts', 'Liberation Sans.tgf')
tgf = open(tgf_path, encoding='utf-8', errors='ignore').read()
have = set(int(x, 16) for x in re.findall(r'U\+([0-9A-Fa-f]{4})', tgf))
missing = sorted((c, hex(ord(c))) for c in zh if ord(c) not in have)
print('词典模块:', len(glob.glob(os.path.join(DICT_DIR, '*.lua'))))
print('词条数:', len(pairs))
print('译文非ASCII字符:', len(zh))
print('字体包码位:', len(have))
print('缺字:', missing if missing else '无 —— 全部覆盖')
