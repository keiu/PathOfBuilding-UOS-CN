# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/banner_aura_skill_stat_descriptions.lua 的 text 模板。

战旗光环描述与 aura/skill 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/BannerAuraSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；BANNER_TERMS 覆盖战旗/勇武专属词汇。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_banner_aura_skill_stat_descriptions.py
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

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'banner_aura_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'BannerAuraSkillStatDescriptions.lua')

# 战旗光环专名
BANNER_TERMS = {
    'banner': '战旗', 'banners': '战旗', 'placed banner': '已放置的战旗',
    'valour': '勇武', 'valour consumed': '消耗的勇武',
    'you and allies': '你与盟友',
    'armour and evasion rating': '护甲与闪避值',
    'critical strike chance': '暴击率',
    'accuracy rating': '命中值',
    'area of effect': '范围效果',
    'aura effect': '光环效果',
    'damage over time multiplier': '持续伤害倍率',
    'bleeding': '流血',
    'suppress spell damage': '压制法术伤害',
    'suppressed hits': '被压制的击中',
    'each damage type': '每种伤害类型',
    'impale effect': '穿刺效果',
    'melee skills': '近战技能',
    'movement speed': '移动速度',
    'when blocking': '格挡时',
    'incr': '提高',
}


# 人工润色：覆盖自动直译的语序，保持 PoE 简中习惯。key 必须与原始模板完全一致。
BANNER_OVERRIDES = {
    'While you have no placed Banner, you can gain Valour': '当你没有已放置的战旗时，你可以获得勇武',
    'You can gain Valour': '你可以获得勇武',
    'Banner grants {0}% increased Armour and Evasion Rating to You and Allies': '战旗使你与盟友的护甲与闪避值提高 {0}%',
    'Banner grants {0}% reduced Armour and Evasion Rating to You and Allies': '战旗使你与盟友的护甲与闪避值降低 {0}%',
    'Banner applies {0}% increased Critical Strike Chance to Enemies': '战旗使敌人的暴击率提高 {0}%',
    'Banner applies {0}% reduced Critical Strike Chance to Enemies': '战旗使敌人的暴击率降低 {0}%',
    'Banner applies {0}% more Accuracy Rating to Enemies': '战旗使敌人的命中值额外提高 {0}%',
    'Banner applies {0}% less Accuracy Rating to Enemies': '战旗使敌人的命中值额外降低 {0}%',
    'Banner applies {0}% more Damage to Enemies': '战旗使敌人的伤害额外提高 {0}%',
    'Banner applies {0}% less Damage to Enemies': '战旗使敌人的伤害额外降低 {0}%',
    'Banner lasts {0} seconds': '战旗持续 {0} 秒',
    '{0}% more Area of Effect per Valour consumed': '每消耗一点勇武，范围效果额外提高 {0}%',
    '{0}% less Area of Effect per Valour consumed': '每消耗一点勇武，范围效果额外降低 {0}%',
    '{0}% more Aura effect per Valour consumed': '每消耗一点勇武，光环效果额外提高 {0}%',
    '{0}% less Aura effect per Valour consumed': '每消耗一点勇武，光环效果额外降低 {0}%',
    'Banner grants {0}% increased Accuracy Rating to You and Allies': '战旗使你与盟友的命中值提高 {0}%',
    'Banner grants {0}% reduced Accuracy Rating to You and Allies': '战旗使你与盟友的命中值降低 {0}%',
    'Banner grants {0:+d}% Chance to Block Attack Damage to You and Allies': '战旗使你与盟友格挡攻击伤害的几率提高 {0:+d}%',
    'Banner grants {0}% increased Movement Speed to You and Allies': '战旗使你与盟友的移动速度提高 {0}%',
    'Banner grants {0}% reduced Movement Speed to You and Allies': '战旗使你与盟友的移动速度降低 {0}%',
    'Banner grants {0:+d}% chance to Suppress Spell Damage to You and Allies': '战旗使你与盟友压制法术伤害的几率提高 {0:+d}%',
    'Banner grants {0:+d}% to Damage over Time Multiplier for Bleeding to You and Allies': '战旗使你与盟友的流血持续伤害倍率提高 {0:+d}%',
    'Banner grants {0:+d} Damage taken of each Damage Type from Suppressed Hits to You and Allies': '战旗使你与盟友从被压制的击中受到的每种伤害类型伤害提高 {0:+d}',
    'Banner grants {0}% increased Impale Effect to You and Allies': '战旗使你与盟友的穿刺效果提高 {0}%',
    'Banner grants {0}% reduced Impale Effect to You and Allies': '战旗使你与盟友的穿刺效果降低 {0}%',
    'Banner causes you and Allies to Recover {0} Life when Blocking': '战旗使你与盟友在格挡时回复 {0} 点生命',
    'Banner grants {0}% more Physical Damage with Melee Skills to You and Allies': '战旗使你与盟友使用近战技能时的物理伤害额外提高 {0}%',
    'Banner grants {0}% less Physical Damage with Melee Skills to You and Allies': '战旗使你与盟友使用近战技能时的物理伤害额外降低 {0}%',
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
    engine.TERMS.update(BANNER_TERMS)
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
        zh = BANNER_OVERRIDES.get(en) or engine.translate_template(en)
        # 占位符必须与原文完全一致，否则 StatDescriber 会显示 {0} 或报错。
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: banner_aura_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_banner_aura_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
