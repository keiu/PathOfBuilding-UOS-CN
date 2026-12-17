# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/buff_skill_stat_descriptions.lua 的 text 模板。

增益技能描述与 skill/aura 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/BuffSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；BUFF_TERMS 覆盖增益/链接目标专属词汇。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_buff_skill_stat_descriptions.py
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

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'buff_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'BuffSkillStatDescriptions.lua')

# 增益技能专名
BUFF_TERMS = {
    'buff': '增益', 'buffs': '增益',
    'linked target': '被链接目标', "linked target's": '被链接目标的',
    'link': '链接', 'links': '链接', 'linked': '被链接的',
    'low life': '低生命', 'full life': '满生命',
    'maximum total life recovery per second from leech': '偷取生命每秒总回复上限',
    'life recovery': '生命回复', 'life leech': '生命偷取',
    'life loss': '生命损失', 'half life': '半生命',
    'prevented': '阻止', 'prevent': '阻止',
    'recouped as mana': '转化为魔力回复', 'recoup': '回复',
    'shock duration': '感电持续时间', 'stealth': '隐匿',
    'stun threshold': '眩晕阈值',
    'temporal chains': '时空锁链',
    'energy blades': '能量之刃',
    'added attack cold damage': '附加攻击冰霜伤害',
    'added attack lightning damage': '附加攻击闪电伤害',
    'added spell cold damage': '附加法术冰霜伤害',
    'added spell lightning damage': '附加法术闪电伤害',
    'added fire damage': '附加火焰伤害',
    'added lightning damage': '附加闪电伤害',
    'shield quality': '盾牌品质',
    'mana regeneration rate': '魔力回复速度',
    'mana regeneration': '魔力回复',
    'energy shield regeneration': '能量护盾回复',
    'block spell damage': '格挡法术伤害',
    'holding a shield': '持盾时',
    'endurance charge': '耐力球',
    'not on low life': '不在低生命状态时',
    'base life cost': '基础生命消耗',
    'base mana cost': '基础魔力消耗',
    'line of sight': '视线',
    'from any source': '来自任何来源',
    'you die if': '若…则你死亡',
    'unaffected by': '不受…影响',
    'immunity to bleeding': '免疫流血',
    'immunity to freeze': '免疫冻结',
    'immunity to shock': '免疫感电',
    'phasing': '相位',
    'rage effect': '怒火效果',
    'buff effect': '增益效果',
}


# 人工润色：覆盖自动直译的语序，key 必须与原始模板完全一致。
BUFF_OVERRIDES = {
    'Buff Grants {0}% chance to Shock enemies': '增益赋予 {0}% 几率感电敌人',
    'Buff Grants {0}% increased Spell Damage': '增益使法术伤害提高 {0}%',
    'Buff Grants {0}% reduced Spell Damage': '增益使法术伤害降低 {0}%',
    'Buff causes Damage to Penetrate {0}% of Cold Resistance against Chilled Enemies': '增益使伤害穿透冰缓敌人 {0}% 的冰霜抗性',
    'Buff grants Immunity to Bleeding': '增益赋予流血免疫',
    'Buff grants Immunity to Freeze': '增益赋予冻结免疫',
    'Buff grants Immunity to Shock': '增益赋予感电免疫',
    'Buff grants Phasing': '增益赋予相位状态',
    'Buff grants have {0}% reduced Critical Strike Chance': '增益使暴击率降低 {0}%',
    'Buff grants {0:+d} to Armour': '增益赋予 {0:+d} 点护甲',
    'Buff grants {0:+d}% Chance to Block Spell Damage while holding a Shield': '持盾时，增益赋予 {0:+d}% 格挡法术伤害几率',
    'Buff grants {0:+d}% chance to Shock enemies': '增益赋予 {0:+d}% 几率感电敌人',
    'Buff grants {0:+d}% increased effect of Chill': '增益使冰缓效果提高 {0:+d}%',
    'Buff grants {0:+d}% to Maximum total Life Recovery per second from Leech': '增益使偷取生命的每秒总回复上限提高 {0:+d}%',
    'Buff grants {0:+d}% to all Elemental Resistances per Endurance Charge': '每有一点耐力球，增益赋予所有元素抗性 {0:+d}%',
    'Buff grants {0:+d}% to all Resistances': '增益赋予所有抗性 {0:+d}%',
    'Buff grants {0} Energy Shield Regeneration per second': '增益赋予每秒 {0} 点能量护盾回复',
    'Buff grants {0} to {1} Added Attack Cold Damage': '增益赋予 {0} 到 {1} 点附加攻击冰霜伤害',
    'Buff grants {0} to {1} Added Attack Lightning Damage': '增益赋予 {0} 到 {1} 点附加攻击闪电伤害',
    'Buff grants {0} to {1} Added Spell Cold Damage': '增益赋予 {0} 到 {1} 点附加法术冰霜伤害',
    'Buff grants {0} to {1} Added Spell Lightning Damage': '增益赋予 {0} 到 {1} 点附加法术闪电伤害',
    'Buff grants {0} to {1} Added Spell Physical Damage per 1% Shield Quality': '每 1% 盾牌品质，增益赋予 {0} 到 {1} 点附加法术物理伤害',
    'Buff grants {0}% additional Physical Damage Reduction per Endurance Charge': '每有一点耐力球，增益赋予 {0}% 额外物理伤害减免',
    'Buff grants {0}% chance to Freeze': '增益赋予 {0}% 几率冻结',
    'Buff grants {0}% increased Armour': '增益使护甲提高 {0}%',
    'Buff grants {0}% increased Attack Speed': '增益使攻击速度提高 {0}%',
    'Buff grants {0}% increased Attack and Cast Speed': '增益使攻击与施法速度提高 {0}%',
    'Buff grants {0}% increased Cold Damage': '增益使冰霜伤害提高 {0}%',
    'Buff grants {0}% increased Critical Strike Chance': '增益使暴击率提高 {0}%',
    'Buff grants {0}% increased Damage': '增益使伤害提高 {0}%',
    'Buff grants {0}% increased Damage taken': '增益使受到的伤害提高 {0}%',
    'Buff grants {0}% increased Lightning Damage': '增益使闪电伤害提高 {0}%',
    'Buff grants {0}% increased Shock Duration': '增益使感电持续时间提高 {0}%',
    'Buff grants {0}% increased Stealth': '增益使隐匿效果提高 {0}%',
    'Buff grants {0}% less Chance to Block Attack and Spell Damage': '增益使格挡攻击与法术伤害的几率降低 {0}%',
    'Buff grants {0}% less Mana Cost of Skills': '增益使技能魔力消耗降低 {0}%',
    'Buff grants {0}% less Maximum Energy Shield': '增益使最大能量护盾降低 {0}%',
    'Buff grants {0}% less Spell Damage': '增益使法术伤害降低 {0}%',
    'Buff grants {0}% more Armour': '增益使护甲额外提高 {0}%',
    'Buff grants {0}% more Chance to Block Attack and Spell Damage': '增益使格挡攻击与法术伤害的几率额外提高 {0}%',
    'Buff grants {0}% more Mana Cost of Skills': '增益使技能魔力消耗额外提高 {0}%',
    'Buff grants {0}% more Maximum Energy Shield': '增益使最大能量护盾额外提高 {0}%',
    'Buff grants {0}% more Spell Damage': '增益使法术伤害额外提高 {0}%',
    'Buff grants {0}% reduced Armour': '增益使护甲降低 {0}%',
    'Buff grants {0}% reduced Attack Speed': '增益使攻击速度降低 {0}%',
    'Buff grants {0}% reduced Attack and Cast Speed': '增益使攻击与施法速度降低 {0}%',
    'Buff grants {0}% reduced Damage': '增益使伤害降低 {0}%',
    'Buff grants {0}% reduced Damage taken': '增益使受到的伤害降低 {0}%',
    'Buff grants {0}% reduced Shock Duration': '增益使感电持续时间降低 {0}%',
    'Buff grants {0}% reduced Stealth': '增益使隐匿效果降低 {0}%',
    'Buff makes you Unaffected by Temporal Chains': '增益使你不受时空锁链影响',
    'Energy Blades have {0} to {1} Lightning Damage': '能量之刃具有 {0} 到 {1} 点闪电伤害',
    "Life Leech effects are not removed at Full Life\nLife Leech effects apply Recovery Linked Target instead of you\nLinked target's Maximum total Life Recovery per second from Leech is equal to yours":
        '生命偷取效果在满生命时不会被移除\n生命偷取效果改为作用于被链接目标而非你\n被链接目标偷取生命的每秒总回复上限与你相同',
    "Life Recovery other than Flasks cannot Recover Life to above Low Life\nWhen taking Damage from Hits, {0}% of Life loss below half Life is Prevented, then {1}% of Life loss prevented this way is lost over 4 seconds":
        '药剂以外的生命回复无法将生命回复至低生命状态以上\n受到击中伤害时，低于半生命的生命损失有 {0}% 被阻止，随后以此方式阻止的生命损失有 {1}% 在 4 秒内失去',
    'Link breaks if target leaves range or line of sight for 4 seconds\nMaximum 1 Link from any source per target\nYou die if Linked target dies':
        '若目标离开范围或视线达 4 秒，链接中断\n每个目标最多有一个来自任何来源的链接\n若被链接目标死亡，你也会死亡',
    'Link breaks if target leaves range or line of sight for 8 seconds\nMaximum 1 Link from any source per target\nYou die if Linked target dies':
        '若目标离开范围或视线达 8 秒，链接中断\n每个目标最多有一个来自任何来源的链接\n若被链接目标死亡，你也会死亡',
    'Linked target Recovers {0} Life when they Block': '被链接目标格挡时回复 {0} 点生命',
    'Linked target deals {0}% increased Damage when on Full Life': '被链接目标处于满生命时造成的伤害提高 {0}%',
    'Linked target deals {0}% reduced Damage when on Full Life': '被链接目标处于满生命时造成的伤害降低 {0}%',
    'Linked target has {0:+d}% to Critical Strike Multiplier': '被链接目标的暴击伤害倍率提高 {0:+d}%',
    'Linked target has {0}% chance to Ignite': '被链接目标有 {0}% 几率点燃敌人',
    'Linked target has {0}% increased Accuracy Rating': '被链接目标的命中值提高 {0}%',
    'Linked target has {0}% increased Mana Regeneration Rate': '被链接目标的魔力回复速度提高 {0}%',
    'Linked target has {0}% increased Stun Threshold': '被链接目标的眩晕阈值提高 {0}%',
    'Linked target has {0}% reduced Accuracy Rating': '被链接目标的命中值降低 {0}%',
    'Linked target has {0}% reduced Mana Regeneration Rate': '被链接目标的魔力回复速度降低 {0}%',
    'Linked target has {0}% reduced Stun Threshold': '被链接目标的眩晕阈值降低 {0}%',
    'Linked target takes {0}% less Damage': '被链接目标受到的伤害降低 {0}%',
    'Linked target takes {0}% more Damage': '被链接目标受到的伤害额外提高 {0}%',
    "Linked target's Chance to Block Attack Damage is equal to yours\nLinked target's Maximum Chance to Block Attack Damage is equal to yours":
        '被链接目标格挡攻击伤害的几率与你相同\n被链接目标格挡攻击伤害的最大几率与你相同',
    "Linked target's Main Hand Critical Strike Chance is equal to yours": '被链接目标主手的暴击率与你相同',
    'Skills gain a Base Life Cost equal to {0}% of Base Mana Cost while not on Low Life': '当不处于低生命状态时，技能获得等于基础魔力消耗 {0}% 的基础生命消耗',
    'When taking Damage from Hits, {0:+d}% of Life loss below half Life is Prevented': '受到击中伤害时，低于半生命的生命损失有 {0:+d}% 被阻止',
    'When taking Damage from Hits, {0:+d}% of Life loss below half Life is Prevented\n{1:+d}% of Life loss prevented this way is lost over 4 seconds':
        '受到击中伤害时，低于半生命的生命损失有 {0:+d}% 被阻止\n以此方式阻止的生命损失有 {1:+d}% 在 4 秒内失去',
    'You lose {0} Energy Shield per second': '你每秒失去 {0} 点能量护盾',
    '{0}% of Damage from Hits against target is taken from your Energy Shield before them': '对目标造成的击中伤害有 {0}% 会先由你的能量护盾承担',
    '{1:+d}% of Life loss prevented is lost over 4 seconds': '{1:+d}% 被阻止的生命损失会在 4 秒内失去',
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
    engine.TERMS.update(BUFF_TERMS)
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
        zh = BUFF_OVERRIDES.get(en) or engine.translate_template(en)
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: buff_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_buff_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
