# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/brand_skill_stat_descriptions.lua 的 text 模板。

烙印技能描述与 skill/aura 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/BrandSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；BRAND_OVERRIDES 对全部模板做人工润色。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_brand_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
import add_stat_descriptions_main as main_engine
import add_gem_stat_descriptions as gem_engine
import add_aura_skill_stat_descriptions as aura_engine
from i18n_dict import ROOT, DICT_DIR, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'brand_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'BrandSkillStatDescriptions.lua')

# 烙印技能专名
BRAND_TERMS = {
    'brand': '烙印', 'brands': '烙印', 'branded': '被烙印的',
    'attach': '附着', 'attached': '附着的', 'attaches': '附着',
    'detach': '分离', 'detached': '分离的',
    'activate': '激活', 'activates': '激活', 'activating': '激活',
    'destroyed': '摧毁', 'destroy': '摧毁',
    'beam': '光束', 'beams': '光束',
    'debuff': '减益', 'debuffs': '减益',
    'duration': '持续时间', 'base debuff duration': '基础减益持续时间',
    'enemy': '敌人', 'enemies': '敌人',
    'hits': '击中', 'hit': '击中',
    'more': '额外提高', 'less': '额外降低',
}

# 人工润色：key 必须与原始模板完全一致。
BRAND_OVERRIDES = {
    'Activates every second while Attached': '附着期间每秒激活一次',
    'Activates every {0} seconds while Attached': '附着期间每 {0} 秒激活一次',
    'Activates once when Attached, then is Destroyed': '附着时激活一次，随后被摧毁',
    'Base Debuff Duration is {0} seconds': '基础减益持续时间为 {0} 秒',
    'Can be Attached for a total Duration of {0} seconds': '可附着的总持续时间为 {0} 秒',
    'Can be Detached for a total Duration of {0} seconds': '可分离的总持续时间为 {0} 秒',
    'Can have {0} Brand Attached to an Enemy': '每个敌人可附着 {0} 个烙印',
    'Can have {0} Brands Attached to an Enemy': '每个敌人可附着 {0} 个烙印',
    'Deals {0:+d}% more Damage with Hits against Branded Enemy': '对被烙印敌人的击中伤害额外提高 {0:+d}%',
    'Deals {0}% less Damage with Hits against Branded Enemy': '对被烙印敌人的击中伤害额外降低 {0}%',
    'Deals {0}% more Damage with Hits against Branded Enemy': '对被烙印敌人的击中伤害额外提高 {0}%',
    'Debuff Lasts {0} seconds': '减益持续 {0} 秒',
    'Sends a beam to the Branded Enemy': '向被烙印的敌人发射光束',
    'Sends beams to {0:+d} Enemies': '向 {0:+d} 个敌人发射光束',
    'Sends beams to {0:+d} Enemy': '向 {0:+d} 个敌人发射光束',
    'Sends beams to {0} Enemies, including the Branded Enemy': '向 {0} 个敌人发射光束，包括被烙印的敌人',
    '{0}% chance for Brands to Attach to a new Enemy each time they Activate': '烙印每次激活时有 {0}% 几率附着到新敌人上',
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
    engine.TERMS.update(aura_engine.AURA_TERMS)
    engine.TERMS.update(BRAND_TERMS)
    engine.read_other_dict_text = read_other_dict_text
    engine.PHRASES = engine.build_phrases()

    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(engine.unescape(v) for v in
                           re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        # 本模块有人工润色时优先覆盖其它模块的相同模板（这些来源模块都在本模块之前加载）。
        if en in skip and en not in BRAND_OVERRIDES:
            continue
        zh = BRAND_OVERRIDES.get(en) or engine.translate_template(en)
        # 占位符必须与原文完全一致，否则 StatDescriber 会显示 {0} 或报错。
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: brand_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_brand_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
