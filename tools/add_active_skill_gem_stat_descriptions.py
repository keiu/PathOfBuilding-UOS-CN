# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/active_skill_gem_stat_descriptions.lua 的 text 模板。

主动技能宝石描述，与技能/辅助/物品描述走同一条 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/ActiveSkillGemStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语
（add_stat_descriptions_main.py 的 EXTRA_TERMS）与辅助宝石术语
（add_gem_stat_descriptions.py 的 GEM_TERMS），保证术语一致。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_active_skill_gem_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
import add_stat_descriptions_main as main_engine
import add_gem_stat_descriptions as gem_engine
from i18n_dict import ROOT, DICT_DIR, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'active_skill_gem_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'ActiveSkillGemStatDescriptions.lua')

# 主动技能专名
ACTIVE_TERMS = {
    'volley': '齐射', 'aftershock': '余震', 'attached': '附加的',
    'valour': '勇武', 'banner': '战旗', 'stages': '阶段', 'stage': '阶段',
    'reminder': '提示', 'maximum stages': '最大阶段',
    # 剩余残留词
    'dominance': '支配', 'jolt': '电击', 'geyser': '间歇泉', 'geysers': '间歇泉',
    'spectral': '幽魂的', 'rotates': '旋转', 'rotation': '旋转',
    'activates': '激活', 'activating': '激活', 'attaches': '附加',
    'imbued': '灌注的', 'mortars': '迫击炮', 'raging': '狂怒的',
    'new': '新的', 'spike': '尖刺', 'clone': '分身', 'clones': '分身',
    'changed': '改变', 'radiant': '晶莹的', 'combined': '结合的',
    'bolt': '闪电弹', 'bolts': '闪电弹',
}


def read_other_dict_text():
    """除本模块外的所有词典文本，用于查重和短语取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


def main():
    # 合并术语表：技能引擎 + 物品补充 + 辅助宝石 + 主动技能专名
    engine.TERMS.update(main_engine.EXTRA_TERMS)
    engine.TERMS.update(gem_engine.GEM_TERMS)
    engine.TERMS.update(ACTIVE_TERMS)
    engine.read_other_dict_text = read_other_dict_text
    engine.PHRASES = engine.build_phrases()

    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(engine.unescape(v) for v in
                           re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        if en in skip:
            continue
        zh = engine.translate_template(en)
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: active_skill_gem_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_active_skill_gem_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
        for en, zh in rows:
            fh.write('\t["%s"] = "%s",\n' % (engine.lua_escape(en), engine.lua_escape(zh)))
        fh.write('}\n')

    print('模板总数:', len(templates), '跳过已有:', len(templates) - len(rows), '写入:', len(rows))
    print('仍有英文残留:', len(residue))
    for en, zh in residue[:40]:
        print('  EN:', repr(en[:120]))
        print('  ZH:', repr(zh[:120]))


if __name__ == '__main__':
    main()
