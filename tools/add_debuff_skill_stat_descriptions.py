# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/debuff_skill_stat_descriptions.lua 的 text 模板。

减益技能描述与 skill/curse 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/DebuffSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；DEBUFF_OVERRIDES 对全部模板做人工润色。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_debuff_skill_stat_descriptions.py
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

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'debuff_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'DebuffSkillStatDescriptions.lua')

# 减益技能专名
DEBUFF_TERMS = {
    'debuff': '减益', 'debuffs': '减益',
    'secondary debuff': '次级减益',
    'debuff effect': '减益效果', 'debuff duration': '减益持续时间',
    'exposure': '暴露', 'cold exposure': '冰霜暴露',
    'fire exposure': '火焰暴露', 'lightning exposure': '闪电暴露',
    'spore pod': '孢子荚', 'spore pods': '孢子荚',
    'soul gain prevention': '灵魂获得预防',
    'wall': '墙体', 'beams': '光束', 'beam': '光束',
    'bleeding': '流血', 'burning damage': '点燃伤害',
    'action speed': '行动速度', 'movement speed': '移动速度',
    'trap or mine': '陷阱或地雷', 'trap': '陷阱', 'mine': '地雷',
    'extra fire damage': '额外火焰伤害',
    'damage taken': '受到的伤害',
    'affected enemy': '受影响的敌人', 'affected enemies': '受影响的敌人',
    'nearby enemies': '附近敌人',
    'more': '额外提高', 'less': '降低',
}


# 人工润色：key 必须与原始模板完全一致。
DEBUFF_OVERRIDES = {
    'Applies beams to the closest {0:+d} Enemies': '将光束施加到最近的 {0:+d} 个敌人',
    'Applies beams to the closest {0} Enemies': '将光束施加到最近的 {0} 个敌人',
    'Applies beams to the closest {0} nearby Bleeding Enemies': '将光束施加到最近的 {0} 个附近流血敌人',
    'Buff grants {0}% increased Fire Damage': '增益使火焰伤害提高 {0}%',
    'Buff grants {0}% less Spell Fire Damage': '增益使法术火焰伤害降低 {0}%',
    'Buff grants {0}% more Spell Fire Damage': '增益使法术火焰伤害额外提高 {0}%',
    'Buff grants {0}% of your Physical Damage as Extra Fire Damage': '增益使你的物理伤害有 {0}% 作为额外火焰伤害',
    'Cold Exposure applies {0:+d}% to Cold Resistance': '冰霜暴露使冰霜抗性提高 {0:+d}%',
    'Debuff Lasts {0} seconds': '减益持续 {0} 秒',
    'Debuff applies {0:+d}% to all Resistances': '减益使所有抗性提高 {0:+d}%',
    'Each Spore Pod applies {0}% less Movement Speed to nearby Enemies, to a maximum of {1}%': '每个孢子荚使附近敌人的移动速度降低 {0}%，最多降低 {1}%',
    'Enemies get {0:+d}% to Chaos Resistance': '敌人获得 {0:+d}% 混沌抗性',
    'Enemies have {0}% chance to Explode on Death, dealing a quarter of their maximum Life as Chaos Damage': '敌人有 {0}% 几率在死亡时爆炸，造成相当于其最大生命四分之一的混沌伤害',
    'Enemies have {0}% increased Action Speed': '敌人的行动速度提高 {0}%',
    'Enemies have {0}% less Movement Speed when the Debuff starts': '减益开始时，敌人的移动速度降低 {0}%',
    'Enemies have {0}% more Movement Speed when the Debuff starts': '减益开始时，敌人的移动速度额外提高 {0}%',
    'Enemies have {0}% reduced Action Speed': '敌人的行动速度降低 {0}%',
    'Enemies take {0}% increased Damage from Trap or Mine Hits': '敌人受到陷阱或地雷击中的伤害提高 {0}%',
    'Enemies take {0}% reduced Damage from Trap or Mine Hits': '敌人受到陷阱或地雷击中的伤害降低 {0}%',
    'Fire Exposure applies {0:+d}% to Fire Resistance': '火焰暴露使火焰抗性提高 {0:+d}%',
    'Grants {0}% increased Damage Taken for each affected Enemy': '每个受影响的敌人使受到的伤害提高 {0}%',
    'Grants {0}% reduced Damage Taken for each affected Enemy': '每个受影响的敌人使受到的伤害降低 {0}%',
    'Lightning Exposure applies {0:+d}% to Lightning Resistance': '闪电暴露使闪电抗性提高 {0:+d}%',
    "Modifiers to Debuff Duration also apply to this Skill's Soul Gain Prevention": '影响减益持续时间的修正也会作用于此技能的灵魂获得预防',
    'Projectiles which pass through the wall deal {0} to {1} Added Fire Damage': '穿过墙体的投射物造成 {0} 到 {1} 点附加火焰伤害',
    'Regenerate {0} Life per second for each affected Enemy': '每个受影响的敌人每秒回复 {0} 点生命',
    'Regenerate {0} Life per second while any Enemy is affected': '当任意敌人受到影响时，每秒回复 {0} 点生命',
    'Regenerate {0} Mana per second for each affected Enemy': '每个受影响的敌人每秒回复 {0} 点魔力',
    'Regenerate {0} Mana per second while any Enemy is affected': '当任意敌人受到影响时，每秒回复 {0} 点魔力',
    'Regenerate {0}% of Energy Shield per second for each affected Enemy': '每个受影响的敌人每秒回复 {0}% 能量护盾',
    'Secondary Debuff Lasts {0} seconds': '次级减益持续 {0} 秒',
    '{0}% increased Debuff Effect': '减益效果提高 {0}%',
    '{0}% less Burning Damage': '点燃伤害降低 {0}%',
    '{0}% more Burning Damage': '点燃伤害额外提高 {0}%',
    '{0}% reduced Debuff Effect': '减益效果降低 {0}%',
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
    engine.TERMS.update(DEBUFF_TERMS)
    engine.read_other_dict_text = read_other_dict_text
    engine.PHRASES = engine.build_phrases()

    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(engine.unescape(v) for v in
                           re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        # 本模块有人工润色时覆盖其它模块的相同模板（来源模块均在本模块之前加载）。
        if en in skip and en not in DEBUFF_OVERRIDES:
            continue
        zh = DEBUFF_OVERRIDES.get(en) or engine.translate_template(en)
        # 占位符必须与原文完全一致，否则 StatDescriber 会显示 {0} 或报错。
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: debuff_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_debuff_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
