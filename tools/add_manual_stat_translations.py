# -*- coding: utf-8 -*-
"""写入用户人工校对的新机制词缀译名（幂等）。"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'StatDescriptionsMain.lua')

TRANSLATIONS = {
    'Birthed an additional Foulborn Currency (level 75+)':
        '额外孕育一枚污秽通货（物品等级 75+）',
    '{0}% chance to Birth an additional Foulborn Currency (level 75+)':
        '有 {0}% 的几率额外孕育一枚秽生通货（物品等级 75+）',
    '{0:+d}% Surpassing Chance for Remnants to have an additional Suffix Modifier':
        '{0:+d}%  满溢机率至先祖秘藏残骸拥有额外后缀。',
    'Deified': '神性',
}

ENTRY = re.compile(
    r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)


def tokens(text):
    return re.findall(r'\{[^{}]*\}', text)


def main():
    text = open(DICT, encoding='utf-8').read()
    existing = {unescape(k) for k in re.findall(
        r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=', text, re.M)}

    for en, zh in TRANSLATIONS.items():
        assert tokens(en) == tokens(zh), '占位符不一致: %s' % en

    replaced = [0]

    def repl(m):
        key = unescape(m.group(2))
        if key not in TRANSLATIONS:
            return m.group(0)
        new = TRANSLATIONS[key]
        if unescape(m.group(3)) == new:
            return m.group(0)
        replaced[0] += 1
        return m.group(1) + lua_escape(new) + m.group(4)

    text = ENTRY.sub(repl, text)
    added = sorted(k for k in TRANSLATIONS if k not in existing)
    if added:
        lines = ['\t-- 人工校对：新机制词缀（用户提供的官方译名）']
        lines += ['\t["%s"] = "%s",' % (lua_escape(k), lua_escape(TRANSLATIONS[k]))
                  for k in added]
        idx = text.rfind('\n}\n')
        if idx < 0:
            raise RuntimeError('找不到词典结尾标记')
        text = text[:idx] + '\n' + '\n'.join(lines) + text[idx:]

    with open(DICT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    print('人工校对词缀: %d，替换: %d，新增: %d'
          % (len(TRANSLATIONS), replaced[0], len(added)))


if __name__ == '__main__':
    main()
