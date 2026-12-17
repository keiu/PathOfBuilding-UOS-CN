# -*- coding: utf-8 -*-
"""用官方来源（腾讯天赋树 > poedb > cn 目录）替换明显的机翻词条。

只处理带英文残词或典型机翻句式的词条，并要求数值、正负号、占位符一致，
避免把不同数值的同模板词条串到同一条译文上。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_stat_descriptions import lua_escape, unescape  # noqa: E402
from fill_unique_mods_from_official import (TOKEN_RE, canonical,  # noqa: E402
                                            load_official)
from fix_stat_descriptions_official import norm, remap_placeholders, unique_tokens  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICTS = [
    os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'StatDescriptionsMain.lua'),
    os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'StatDescriptions.lua'),
]
NUM_RE = re.compile(r'\(\s*[-+]?[\d.]+\s*-\s*[-+]?[\d.]+\s*\)|[-+]?\d+(?:\.\d+)?')
BAD_RE = re.compile(
    r'(?i)\b(nothing|unallocated|allocated|radius|through|via|with|grant|instead|'
    r'apply|whichever|accompanied|allow|adapt|complete|lead|suffering)\b|'
    r'在半径|授予所有|的通过|代替|为翻倍|到最大效果|被影响的通过|授予 nothing')
ENG_RE = re.compile(r'\b[A-Za-z]{4,}\b')
HAN_RE = re.compile(r'[\u4e00-\u9fff]')
ENTRY_RE = re.compile(
    r'^(\t\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(",\s*)$', re.M)
MANUAL = {
    'Birthed an additional Foulborn Currency (level 75+)',
    '{0}% chance to Birth an additional Foulborn Currency (level 75+)',
    '{0:+d}% Surpassing Chance for Remnants to have an additional Suffix Modifier',
    'Deified',
}
OVERRIDES = {
    'Allocated Notable Passive Skills in Radius grant nothing':
        '范围内配置的核心天赋技能不会提供任何加成',
    'Adds 1 Small Passive Skill which grants nothing':
        '增加 1 个无特殊效果的小天赋',
    '-{0} to Accuracy Rating per 10 Dexterity on Unallocated Passives in Radius':
        '范围内每有 10 点未配置的敏捷，便 -{0} 命中值',
    'Heist Chests have {0}% chance to contain nothing':
        '珍宝箱有 {0}% 的几率什么都没有',
}


def dash(s):
    return s.replace('—', '-').replace('–', '-')


def nums(s):
    return sorted(dash(x) for x in NUM_RE.findall(s))


def leading_sign(s):
    m = re.match(r'\s*(?:([+-])?)?(?:\{|\()|\s*([+-])?\d', s)
    if not m:
        return ''
    return m.group(1) or m.group(2) or ''


def bad(value):
    return bool(BAD_RE.search(value) or ENG_RE.search(value))


def official_value(key, official):
    hit = OVERRIDES.get(key)
    if hit:
        return hit, 'poedb'
    for k in (norm(key), canonical(key)):
        if k in official:
            en, zh, src = official[k]
            mapped = remap_placeholders(zh, en, key)
            if not mapped:
                # 官方英文把固定数值也写成占位符时，按出现顺序对齐到 PoB key
                key_tokens = [m.group(0) for m in TOKEN_RE.finditer(key)]
                en_tokens = unique_tokens(en)
                if len(key_tokens) != len(en_tokens):
                    return None
                mapped = zh
                for tok, value in zip(en_tokens, key_tokens):
                    mapped = mapped.replace(tok, value, 1)
            if set(unique_tokens(mapped)) != set(unique_tokens(key)):
                return None
            # 具体数值词缀不能串到别的数值上
            if '{' not in key and '{' not in en and nums(key) != nums(en):
                return None
            # PoB 的负号不能被官方模板的正号吞掉
            s_en, s_key = leading_sign(en), leading_sign(key)
            if s_key and s_en and s_key != s_en:
                return None
            if s_key == '-' and not s_en:
                return None
            if not HAN_RE.search(mapped):
                return None
            return mapped, src
    return None


def main():
    official = load_official()
    total = 0
    for path in DICTS:
        text = open(path, encoding='utf-8').read()
        changed = []

        def repl(m):
            key, old = unescape(m.group(2)), unescape(m.group(3))
            if key in MANUAL or not bad(old):
                return m.group(0)
            hit = official_value(key, official)
            if not hit:
                return m.group(0)
            new, _src = hit
            if new == old:
                return m.group(0)
            changed.append((key, old, new))
            return m.group(1) + lua_escape(new) + m.group(4)

        text = ENTRY_RE.sub(repl, text)
        if changed:
            with open(path, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
        print(os.path.basename(path), '修正', len(changed))
        for key, old, new in changed[:10]:
            print('\n', key, '\n 旧:', old, '\n 新:', new)
        total += len(changed)
    print('合计修正', total)


if __name__ == '__main__':
    main()
