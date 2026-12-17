# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/aura_skill_stat_descriptions.lua 的 text 模板。

光环技能描述，与技能/辅助/物品描述走同一条 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/AuraSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语
（add_stat_descriptions_main.py 的 EXTRA_TERMS）与辅助宝石术语
（add_gem_stat_descriptions.py 的 GEM_TERMS），保证术语一致。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_aura_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
import add_stat_descriptions_main as main_engine
import add_gem_stat_descriptions as gem_engine
from i18n_dict import ROOT, DICT_DIR, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'aura_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'AuraSkillStatDescriptions.lua')

# 光环技能专名
AURA_TERMS = {
    'blessing': '祝福', 'non-blessing': '非祝福',
    'vaal soul': '瓦尔灵魂', 'vaal souls': '瓦尔灵魂',
    'reserved mana': '保留魔力', 'reserve mana': '保留魔力',
    'aura': '光环', 'auras': '光环',
    'unlucky': '不幸', 'lucky': '幸运',
    'ignored': '无视', 'ignore': '无视',
    'expire': '结束', 'expires': '结束',
    'faster': '更快', 'slower': '更慢',
    'heals': '治疗', 'heal': '治疗',
    'changed stance': '改变姿态', 'stance': '姿态',
    'buffs': '增益', 'buff': '增益',
    'allies': '盟友', 'ally': '盟友',
    'disables': '禁用', 'disable': '禁用',
    'taking': '承受', 'raise': '提高', 'raising': '提高',
    'stay': '停留', 'stays': '停留',
}


def read_other_dict_text():
    """除本模块外的所有词典文本，用于查重和短语取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


def main():
    engine.TERMS.update(main_engine.EXTRA_TERMS)
    engine.TERMS.update(gem_engine.GEM_TERMS)
    engine.TERMS.update(AURA_TERMS)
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
        fh.write('-- Path of Building - I18n dictionary: aura_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_aura_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
