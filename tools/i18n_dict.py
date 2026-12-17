# -*- coding: utf-8 -*-
"""拆分后的 I18n 词典公共读写工具。

词典已按类别放在 src/Modules/I18n/zh_CN/*.lua，每个文件只 return 一张表。
维护脚本统一通过本模块定位目标文件，并在「所有词典」里查重，避免跨模块重复。
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')

TARGETS = {
    'common': 'Common.lua',
    'tabs': 'Tabs.lua',
    'config': 'ConfigOptions.lua',
    'tabextras': 'TabExtras.lua',
    'gems': 'Gems.lua',
    'gemdescriptions': 'GemDescriptions.lua',
    'bases': 'Bases.lua',
    'uniques': 'Uniques.lua',
}


def target_path(name):
    key = name.lower()
    if key not in TARGETS:
        raise KeyError('未知词典模块: %s' % name)
    return os.path.join(DICT_DIR, TARGETS[key])


def read_all_text():
    """拼接所有词典模块文本，用于查重和字体字符提取。"""
    return '\n'.join(open(p, encoding='utf-8').read()
                     for p in sorted(glob.glob(os.path.join(DICT_DIR, '*.lua'))))


def existing_keys(text=None):
    text = read_all_text() if text is None else text
    return set(re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=', text))


def append_entries(name, lines):
    """把若干 Lua 词条行追加到指定词典模块的 return 表末尾（幂等由调用方保证）。"""
    path = target_path(name)
    text = open(path, encoding='utf-8').read()
    marker = '\n}\n'
    idx = text.rfind(marker)
    if idx < 0:
        raise RuntimeError('%s 中找不到词典结尾标记' % path)
    text = text[:idx] + '\n' + '\n'.join(lines) + text[idx:]
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return len(lines)
