# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/curse_skill_stat_descriptions.lua 的 text 模板。

诅咒技能描述与 skill/aura 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/CurseSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；CURSE_TERMS 覆盖诅咒/标记专属词汇。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_curse_skill_stat_descriptions.py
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

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'curse_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'CurseSkillStatDescriptions.lua')

# 诅咒技能专名
CURSE_TERMS = {
    'curse': '诅咒', 'curses': '诅咒', 'cursed': '被诅咒的',
    'cursed enemies': '被诅咒敌人', 'cursed enemy': '被诅咒敌人',
    'curse expiry rate': '诅咒到期速率', 'expiry': '到期', 'expire': '结束',
    'debilitated': '虚弱', 'debilitate': '虚弱',
    'maim': '残废', 'hinder': '阻碍', 'aggravate bleeding': '加剧流血',
    'knockback': '击退', 'stunned': '被眩晕', 'stun': '眩晕',
    'frenzy charge': '狂怒球', 'power charge': '暴击球', 'endurance charge': '耐力球',
    'rage': '怒火', 'action speed': '行动速度',
    'evasion rating': '闪避值', 'accuracy rating': '命中值',
    'critical strike chance': '暴击率', 'critical strike multiplier': '暴击伤害倍率',
    'physical damage reduction': '物理伤害减免', 'elemental resistances': '元素抗性',
    'chaos resistance': '混沌抗性', 'cold resistance': '冰霜抗性',
    'fire resistance': '火焰抗性', 'lightning resistance': '闪电抗性',
    'damage over time': '持续伤害', 'extra damage from critical strikes': '暴击额外伤害',
    'flask charge': '药剂充能', 'flask charges': '药剂充能',
    'life flask charge': '生命药剂充能', 'life flask charges': '生命药剂充能',
    'mana flask charge': '魔力药剂充能', 'mana flask charges': '魔力药剂充能',
    'overkill damage': '溢出伤害', 'killing blows': '致命一击',
    'reflected': '反射', 'mark': '印记',
    'doom blast': '厄运爆发', 'doom': '厄运',
    'area of effect': '范围效果', 'elemental ailments': '元素异常状态',
    'bleeding': '流血', 'freeze': '冻结', 'ignite': '点燃', 'shock': '感电',
    'nearby enemies': '附近敌人', 'slain': '被击杀', 'hit': '击中', 'hits': '击中',
    'low life': '低生命', 'normal and magic': '普通与魔法', 'rare and unique': '稀有与传奇',
    'more': '额外提高', 'less': '额外降低',
}


# 人工润色：key 必须与原始模板完全一致。
CURSE_OVERRIDES = {
    'Adds {0} to {1} Chaos Damage to Hits against Cursed Enemies': '对被诅咒敌人的击中附加 {0} 到 {1} 点混沌伤害',
    'Adds {0} to {1} Physical Damage to Hits against Cursed Enemies': '对被诅咒敌人的击中附加 {0} 到 {1} 点物理伤害',
    'Ailments inflicted on Cursed Enemies deal Damage {0}% Faster': '施加于被诅咒敌人的异常状态造成伤害的速度提高 {0}%',
    'Attack Hits against Cursed Enemies have {0}% chance to Aggravate Bleeding': '对被诅咒敌人的攻击有 {0}% 几率加剧流血',
    'Attack Hits against Cursed Enemies have {0}% chance to inflict Bleeding': '对被诅咒敌人的攻击有 {0}% 几率造成流血',
    'Attack Hits have {0}% chance to Maim Cursed Enemies for 4 seconds': '攻击击中有 {0}% 几率使被诅咒敌人残废 4 秒',
    'Curse expiry rate cannot be modified': '诅咒的到期速率无法被修改',
    'Curse lasts {0} seconds': '诅咒持续 {0} 秒',
    'Cursed Enemies are Debilitated for {0:+d} Seconds when they Hit': '被诅咒敌人击中时会被虚弱 {0:+d} 秒',
    'Cursed Enemies are Debilitated for {0} Seconds when they Hit': '被诅咒敌人击中时会被虚弱 {0} 秒',
    'Cursed Enemies grant a Frenzy Charge when Hit': '被诅咒敌人被击中时授予一个狂怒球',
    'Cursed Enemies grant a Power Charge when Hit': '被诅咒敌人被击中时授予一个暴击球',
    'Cursed Enemies grant an Endurance Charge when Hit': '被诅咒敌人被击中时授予一个耐力球',
    'Cursed Enemies grant {0} Rage Regenerated over 1 second when Stunned': '被诅咒敌人被眩晕时，在 1 秒内授予 {0} 点怒火',
    'Cursed Enemies grant {0} Rage when Stunned': '被诅咒敌人被眩晕时授予 {0} 点怒火',
    'Cursed Enemies have a {0}% chance to grant a Frenzy Charge when Hit': '被诅咒敌人被击中时有 {0}% 几率授予一个狂怒球',
    'Cursed Enemies have a {0}% chance to grant a Power Charge when Hit': '被诅咒敌人被击中时有 {0}% 几率授予一个暴击球',
    'Cursed Enemies have a {0}% chance to grant an Endurance Charge when Hit': '被诅咒敌人被击中时有 {0}% 几率授予一个耐力球',
    'Cursed Enemies have an additional {0}% chance to be Stunned': '被诅咒敌人被眩晕的几率额外提高 {0}%',
    'Cursed Enemies take {0}% increased Damage while on Low Life': '处于低生命状态的被诅咒敌人受到的伤害提高 {0}%',
    'Cursed Enemies take {0}% reduced Damage while on Low Life': '处于低生命状态的被诅咒敌人受到的伤害降低 {0}%',
    'Cursed Normal and Magic Enemies have {0}% less Action Speed': '被诅咒的普通与魔法敌人的行动速度降低 {0}%',
    'Cursed Normal and Magic Enemies have {0}% more Action Speed': '被诅咒的普通与魔法敌人的行动速度额外提高 {0}%',
    'Cursed Normal or Magic enemies deal {0}% less Damage': '被诅咒的普通或魔法敌人造成的伤害降低 {0}%',
    'Cursed Normal or Magic enemies deal {0}% more Damage': '被诅咒的普通或魔法敌人造成的伤害额外提高 {0}%',
    'Cursed Rare and Unique Enemies have {0}% less Action Speed': '被诅咒的稀有与传奇敌人的行动速度降低 {0}%',
    'Cursed Rare and Unique Enemies have {0}% more Action Speed': '被诅咒的稀有与传奇敌人的行动速度额外提高 {0}%',
    'Cursed Rare or Unique enemies deal {0}% less Damage': '被诅咒的稀有或传奇敌人造成的伤害降低 {0}%',
    'Cursed Rare or Unique enemies deal {0}% more Damage': '被诅咒的稀有或传奇敌人造成的伤害额外提高 {0}%',
    'Cursed enemies grant {0} Life when Hit by Attacks': '被诅咒敌人被攻击击中时授予 {0} 点生命',
    'Cursed enemies grant {0} Life when Killed': '被诅咒敌人被击杀时授予 {0} 点生命',
    'Cursed enemies grant {0} Mana when Hit by Attacks': '被诅咒敌人被攻击击中时授予 {0} 点魔力',
    'Cursed enemies grant {0} Mana when Killed': '被诅咒敌人被击杀时授予 {0} 点魔力',
    'Cursed enemies grant {0}% Energy Shield Leech when Hit': '被诅咒敌人被击中时授予 {0}% 能量护盾偷取',
    'Cursed enemies grant {0}% Life Leech when Hit': '被诅咒敌人被击中时授予 {0}% 生命偷取',
    'Cursed enemies grant {0}% Life Leech when Hit by Attacks': '被诅咒敌人被攻击击中时授予 {0}% 生命偷取',
    'Cursed enemies grant {0}% Mana Leech when Hit': '被诅咒敌人被击中时授予 {0}% 魔力偷取',
    'Cursed enemies grant {0}% Mana Leech when Hit by Attacks': '被诅咒敌人被攻击击中时授予 {0}% 魔力偷取',
    'Cursed enemies grant {0}% increased Flask Charges': '被诅咒敌人授予的药剂充能提高 {0}%',
    'Cursed enemies have a {0}% chance to grant a Frenzy Charge when slain': '被诅咒敌人被击杀时有 {0}% 几率授予一个狂怒球',
    'Cursed enemies have a {0}% chance to grant a Power Charge when slain': '被诅咒敌人被击杀时有 {0}% 几率授予一个暴击球',
    'Cursed enemies have a {0}% chance to grant an Endurance Charge when slain': '被诅咒敌人被击杀时有 {0}% 几率授予一个耐力球',
    'Cursed enemies have {0:+d}% to Chaos Resistance': '被诅咒敌人的混沌抗性提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Cold Resistance': '被诅咒敌人的冰霜抗性提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Critical Strike Multiplier': '被诅咒敌人的暴击伤害倍率提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Elemental Resistances': '被诅咒敌人的元素抗性提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Fire Resistance': '被诅咒敌人的火焰抗性提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Lightning Resistance': '被诅咒敌人的闪电抗性提高 {0:+d}%',
    'Cursed enemies have {0:+d}% to Physical Damage Reduction': '被诅咒敌人的物理伤害减免提高 {0:+d}%',
    'Cursed enemies have {0}% increased Accuracy Rating': '被诅咒敌人的命中值提高 {0}%',
    'Cursed enemies have {0}% increased Critical Strike Chance': '被诅咒敌人的暴击率提高 {0}%',
    'Cursed enemies have {0}% increased Stun and Block Recovery': '被诅咒敌人的眩晕与格挡恢复速度提高 {0}%',
    'Cursed enemies have {0}% less Evasion Rating': '被诅咒敌人的闪避值降低 {0}%',
    'Cursed enemies have {0}% more Evasion Rating': '被诅咒敌人的闪避值额外提高 {0}%',
    'Cursed enemies have {0}% reduced Accuracy Rating': '被诅咒敌人的命中值降低 {0}%',
    'Cursed enemies have {0}% reduced Critical Strike Chance': '被诅咒敌人的暴击率降低 {0}%',
    'Cursed enemies have {0}% reduced Stun and Block Recovery': '被诅咒敌人的眩晕与格挡恢复速度降低 {0}%',
    'Cursed enemies take {0}% increased Damage': '被诅咒敌人受到的伤害提高 {0}%',
    'Cursed enemies take {0}% increased Damage from Damage Over Time effects': '被诅咒敌人受到的持续伤害效果伤害提高 {0}%',
    'Cursed enemies take {0}% increased Damage from Projectile Hits': '被诅咒敌人受到的投射物击中伤害提高 {0}%',
    'Cursed enemies take {0}% increased Extra Damage from Critical Strikes': '被诅咒敌人受到的暴击额外伤害提高 {0}%',
    'Cursed enemies take {0}% increased Physical Damage': '被诅咒敌人受到的物理伤害提高 {0}%',
    'Cursed enemies take {0}% increased Physical Damage from Damage Over Time': '被诅咒敌人受到的持续物理伤害提高 {0}%',
    'Cursed enemies take {0}% reduced Damage': '被诅咒敌人受到的伤害降低 {0}%',
    'Cursed enemies take {0}% reduced Extra Damage from Critical Strikes': '被诅咒敌人受到的暴击额外伤害降低 {0}%',
    'Cursed enemies take {0}% reduced Physical Damage from Damage Over Time': '被诅咒敌人受到的持续物理伤害降低 {0}%',
    'Freezes on Cursed enemies have {0}% increased Duration': '被诅咒敌人身上的冻结持续时间提高 {0}%',
    'Freezes on Cursed enemies have {0}% reduced Duration': '被诅咒敌人身上的冻结持续时间降低 {0}%',
    'Gain {0} Flask Charge when you Hit a Cursed Enemy, no more than once every 3 seconds': '当你击中一个被诅咒敌人时获得 {0} 点药剂充能，每 3 秒最多触发一次',
    'Gain {0} Flask Charges when you Hit a Cursed Enemy, no more than once every 3 seconds': '当你击中一个被诅咒敌人时获得 {0} 点药剂充能，每 3 秒最多触发一次',
    'Hits against Cursed Enemies have {0:+d}% chance to Freeze': '对被诅咒敌人的击中有 {0:+d}% 几率冻结',
    'Hits against Cursed Enemies have {0:+d}% chance to Ignite': '对被诅咒敌人的击中有 {0:+d}% 几率点燃',
    'Hits against Cursed Enemies have {0:+d}% chance to Shock': '对被诅咒敌人的击中有 {0:+d}% 几率感电',
    'Hits against Cursed Enemies have {0:+d}% to Critical Strike Chance': '对被诅咒敌人的击中的暴击率提高 {0:+d}%',
    'Hits against Cursed Enemies have {0:+d}% to Critical Strike Multiplier': '对被诅咒敌人的击中的暴击伤害倍率提高 {0:+d}%',
    'Hits against Cursed Enemies have {0}% chance to double Stun Duration': '对被诅咒敌人的击中有 {0}% 几率使眩晕持续时间翻倍',
    'Hits on Cursed Enemies have an additional {0}% chance to Knockback': '对被诅咒敌人的击中的击退几率额外提高 {0}%',
    'Ignite on Cursed enemies has {0}% increased Duration': '被诅咒敌人身上的点燃持续时间提高 {0}%',
    'Ignite on Cursed enemies has {0}% reduced Duration': '被诅咒敌人身上的点燃持续时间降低 {0}%',
    'Other effects on Cursed enemies expire {0}% faster': '被诅咒敌人身上的其他效果结束速度提高 {0}%',
    'Other effects on Cursed enemies expire {0}% slower': '被诅咒敌人身上的其他效果结束速度降低 {0}%',
    'Projectiles Pierce Cursed Enemies': '投射物穿透被诅咒敌人',
    'Projectiles which Hit Cursed Enemies Split towards {0} additional targets': '击中诅咒敌人的投射物分裂至额外的 {0} 个目标',
    'Shocks on Cursed enemies have {0}% increased Duration': '被诅咒敌人身上的感电持续时间提高 {0}%',
    'Shocks on Cursed enemies have {0}% reduced Duration': '被诅咒敌人身上的感电持续时间降低 {0}%',
    'Spell Hits have {0}% chance to Hinder Cursed Enemies': '法术击中有 {0}% 几率阻碍被诅咒敌人',
    'This Curse is Cast as an Aura applying to nearby Enemies': '此诅咒作为光环施放，作用于附近敌人',
    'Trigger Doom Blast when Curse ends': '诅咒结束时触发厄运爆发',
    'You cannot Cast this Spell directly': '你无法直接施放此法术',
    'You gain a Life Flask Charge when you Hit Cursed Enemy, no more\nthan once every 0.5 seconds': '当你击中被诅咒敌人时获得一个生命药剂充能，\n每 0.5 秒最多触发一次',
    'You gain a Mana Flask Charge when you Hit Cursed Enemy, no more\nthan once every 0.5 seconds': '当你击中被诅咒敌人时获得一个魔力药剂充能，\n每 0.5 秒最多触发一次',
    'You gain {0} Life Flask Charges when you Hit Cursed Enemy, no more\nthan once every 0.5 seconds': '当你击中被诅咒敌人时获得 {0} 个生命药剂充能，\n每 0.5 秒最多触发一次',
    'You gain {0} Mana Flask Charges when you Hit Cursed Enemy, no more\nthan once every 0.5 seconds': '当你击中被诅咒敌人时获得 {0} 个魔力药剂充能，\n每 0.5 秒最多触发一次',
    '{0}% increased Area of Effect': '范围效果提高 {0}%',
    '{0}% increased Duration of Bleeding on Cursed Enemies': '被诅咒敌人身上的流血持续时间提高 {0}%',
    '{0}% increased Duration of Elemental Ailments on Cursed enemies': '被诅咒敌人身上的元素异常状态持续时间提高 {0}%',
    '{0}% increased Effect of Mark': '印记效果提高 {0}%',
    '{0}% less Effect of Curse': '诅咒效果降低 {0}%',
    '{0}% more Effect of Curse': '诅咒效果额外提高 {0}%',
    '{0}% of Overkill Damage from Killing Blows on Cursed Enemies is Reflected to other Enemies as Physical Damage': '对被诅咒敌人致命一击造成的溢出伤害有 {0}% 作为物理伤害反射给其他敌人',
    '{0}% reduced Area of Effect': '范围效果降低 {0}%',
    '{0}% reduced Duration of Bleeding on Cursed Enemies': '被诅咒敌人身上的流血持续时间降低 {0}%',
    '{0}% reduced Duration of Elemental Ailments on Cursed enemies': '被诅咒敌人身上的元素异常状态持续时间降低 {0}%',
    '{0}% reduced Effect of Mark': '印记效果降低 {0}%',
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
    engine.TERMS.update(CURSE_TERMS)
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
        if en in skip and en not in CURSE_OVERRIDES:
            continue
        zh = CURSE_OVERRIDES.get(en) or engine.translate_template(en)
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: curse_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_curse_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
