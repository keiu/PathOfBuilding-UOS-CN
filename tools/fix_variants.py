#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量补齐 Unique 变体下拉框译文。

数据源优先级：cn 目录官方 CSV > 腾讯国服天赋树缓存 > 现有词典 > 人工术语表。
只输出带 "Variant: " 前缀的 key，避免通用词污染全局词典。

用法：
  python fix_variants.py            # 生成 tools/data/variant_corrections.json
  python fix_variants.py --check    # 只报告残留英文条数
"""
import argparse
import csv
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')
REPORT = os.path.join(ROOT, 'tools', 'data', 'untranslated_variants.json')
OUT = os.path.join(ROOT, 'tools', 'data', 'variant_corrections.json')

# ---------------------------------------------------------------- 术语来源
def load_sources():
    d = {}
    # 现有词典（低优先级，先装）
    for p in sorted(glob.glob(os.path.join(I18N, '*.lua'))):
        s = open(p, encoding='utf-8', errors='replace').read()
        for k, v in re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', s):
            k = k.replace('\\"', '"').replace('\\\\', '\\')
            v = v.replace('\\"', '"').replace('\\\\', '\\')
            d.setdefault(k, v)
    # 腾讯国服天赋树缓存
    for fn in ('qq_tree_names.json', 'qq_tree_stats.json', 'qq_tree_reminder.json'):
        p = os.path.join(ROOT, 'tools', 'data', fn)
        if os.path.exists(p):
            for k, v in json.load(open(p, encoding='utf-8')).items():
                d.setdefault(k.strip(), v.strip())
    # cn 目录官方 CSV（最高优先级）
    for p in sorted(glob.glob(os.path.join(ROOT, 'cn', '*.csv')) +
                    glob.glob(os.path.join(ROOT, 'cn', '*.csv.bak'))):
        with open(p, encoding='utf-8-sig', errors='replace', newline='') as f:
            for row in csv.reader(f):
                if len(row) >= 2 and row[0] and row[1]:
                    d[row[0].strip()] = row[1].strip()
    return d

# ---------------------------------------------------------------- 人工术语表
# 键为英文原文，值为官方/通用中文。只对词典未命中或词典译法不适合变体语境的生效。
TERMS = {
    # 版本号
    'Current': '当前版本', 'Pre': '之前版本',
    # 属性 / 词缀
    'Accuracy Rating': '命中值', 'Accuracy': '命中',
    'Chaos Damage': '混沌伤害', 'Elemental Damage': '元素伤害',
    'Fire Damage': '火焰伤害', 'Cold Damage': '冰霜伤害', 'Lightning Damage': '闪电伤害',
    'Physical Damage': '物理伤害', 'Spell Damage': '法术伤害',
    'Area Damage': '范围伤害', 'Area of Effect': '范围效果',
    'Attack Damage': '攻击伤害', 'Damage': '伤害',
    'Damage over Time Multiplier': '持续伤害加成',
    'Minion Damage over Time Multiplier': '召唤生物持续伤害加成',
    'Crit Multiplier': '暴击伤害加成', 'Crit Multi': '暴击伤害加成',
    'Critical Strike Multiplier': '暴击伤害加成',
    'Crit Chance': '暴击几率', 'Critical Strike Chance': '暴击率',
    'Global Crit Chance': '全域暴击几率', 'Global Physical Damage': '全域物理伤害',
    'Attack Speed': '攻击速度', 'Cast Speed': '施法速度',
    'Attack/Cast Speed': '攻击与施法速度', 'Attack and Cast Speed': '攻击与施法速度',
    'Minion Attack and Cast Speed': '召唤生物攻击与施法速度',
    'Movement Speed': '移动速度', 'Action Speed': '行动速度',
    'Life': '生命', 'Mana': '魔力', 'Energy Shield': '能量护盾',
    'Armour': '护甲', 'Evasion Rating': '闪避值',
    'Armour and Evasion Rating': '护甲与闪避值',
    'Evasion Rating and Energy Shield': '闪避值与能量护盾',
    'Global Defences': '全域防御',
    'Life Regen': '生命回复', 'Mana Regen': '魔力回复',
    'Energy Shield Regen': '能量护盾回复',
    'Life and Mana Regen': '生命与魔力回复',
    'Life + Mana Regen': '生命与魔力回复', 'Mana + Life Regen': '魔力与生命回复',
    'Life on Kill': '击杀时获得生命', 'Mana on Kill': '击杀时获得魔力',
    'ES on Kill': '击杀时获得能量护盾',
    'Strength': '力量', 'Dexterity': '敏捷', 'Intelligence': '智慧',
    'Attributes': '全属性', 'Strength and Dexterity': '力量与敏捷',
    'Strength and Intelligence': '力量与智慧',
    'Dexterity and Intelligence': '敏捷与智慧',
    'Dexterity/Strength': '敏捷与力量', 'Intelligence/Dexterity': '智慧与敏捷',
    'Strength/Intelligence': '力量与智慧',
    'Dexterity and Quality': '敏捷与品质', 'Intelligence and Quality': '智慧与品质',
    'Strength and Quality': '力量与品质',
    'Resistance': '抗性', 'Elemental Resistances': '元素抗性',
    'Chaos Resistance': '混沌抗性', 'Fire Resistance': '火焰抗性',
    'Cold Resistance': '冰霜抗性', 'Lightning Resistance': '闪电抗性',
    'Max Resistance': '抗性上限', 'Maximum Cold Resistance': '冰霜抗性上限',
    'Maximum Fire Resistance': '火焰抗性上限', 'Maximum Lightning Resistance': '闪电抗性上限',
    'Fire and Chaos Resistances': '火焰与混沌抗性',
    'Cold and Chaos Resistances': '冰霜与混沌抗性',
    'Lightning and Chaos Resistances': '闪电与混沌抗性',
    'Cold and Lightning Damage': '冰霜与闪电伤害',
    'Fire and Cold Damage': '火焰与冰霜伤害',
    'Fire and Lightning Damage': '火焰与闪电伤害',
    'Fire/Cold': '火焰/冰霜', 'Cold/Lightning': '冰霜/闪电',
    'Fire/Lightning': '火焰/闪电',
    'Cold taken as Fire': '受到的冰霜伤害转化为火焰伤害',
    'Cold taken as Lightning': '受到的冰霜伤害转化为闪电伤害',
    'Fire taken as Cold': '受到的火焰伤害转化为冰霜伤害',
    'Fire taken as Lightning': '受到的火焰伤害转化为闪电伤害',
    'Lightning taken as Cold': '受到的闪电伤害转化为冰霜伤害',
    'Lightning taken as Fire': '受到的闪电伤害转化为火焰伤害',
    'Cold and Lightning taken as Fire': '受到的冰霜与闪电伤害转化为火焰伤害',
    'Penetration': '穿透', 'Proliferation': '扩散',
    'Fire Penetration': '火焰穿透', 'Cold Penetration': '冰霜穿透',
    'Lightning Penetration': '闪电穿透', 'No Enemy Pen': '无敌人穿透',
    'Damage Reduction': '伤害减免', 'Physical Damage Reduction': '物理伤害减免',
    'Reduced Extra Damage from Crits': '降低暴击额外伤害',
    'Reduced Reflected Damage Taken': '降低所受反射伤害',
    'Reduced Curse Effect': '降低诅咒效果',
    'Ignore resistances': '无视抗性',
    'Ignore Physical Damage Reduction': '无视物理伤害减免',
    'Ignore Phys. Dmg. Reduction': '无视物理伤害减免',
    'Physical Damage can Ignite': '物理伤害可以点燃',
    'Damage Taken is Leeched as Life': '所受伤害偷取为生命',
    'Enemies Cannot Leech Life': '敌人无法偷取生命',
    'Charges cannot be stolen': '充能球无法被窃取',
    'Avoid Chained Projectiles': '避免连锁投射物',
    'Avoid Elemental Damage': '避免元素伤害',
    'Chance to avoid Ailments': '避免异常状态几率',
    'Reflect Immune': '反射伤害免疫',
    'Burning Ground Immune': '燃烧地面免疫', 'Chilled Ground Immune': '冰缓地面免疫',
    'Desecrated Ground Immune': '亵渎地面免疫', 'Shocked Ground Immune': '感电地面免疫',
    'Unaffected by Ignite': '不受点燃影响',
    'Attacks Cannot Be Blocked': '攻击无法被格挡',
    'No Monster Suppress': '怪物无法压制',
    'Item Quantity': '物品数量', 'Item Rarity': '物品稀有度',
    'Effect Duration': '效果持续时间', 'Duration of Curses': '诅咒持续时间',
    'Buff Effect': '增益效果', 'Skill Reservation': '技能保留',
    'Skill Cost': '技能消耗', 'Area Skill': '范围技能',
    'Soul Gain Prevention Duration': '灵魂获取封锁持续时间',
    'Armour during Soul Gain Prevention': '灵魂获取封锁期间护甲',
    'Level of Socketed Support Gems': '插槽中辅助宝石等级',
    'Skill Gem Levels': '技能宝石等级', 'Skill Gem Quality': '技能宝石品质',
    'Herald Gem Levels': '捷宝石等级',
    'Utility Flask Charges': '功效药剂充能',
    'Extra Pierces': '额外穿透', 'Proj. Speed': '投射物速度',
    'Projectile Speed': '投射物速度', 'Pierce': '穿透',
    'Additional Curse': '额外诅咒', 'Additional Exerted Attack': '额外加持攻击',
    'Additional Minions + Minion Life': '额外召唤生物与召唤生物生命',
    'Animated Weapons': '活化武器', 'Holy Armaments': '神圣武装',
    'Sentinels of Absolution': '赦免哨兵', 'Sentinels of Dominance': '支配哨兵',
    'Sentinels of Purity': '纯净哨兵', 'Sentinel Damage': '哨兵伤害',
    'Greater Freezing': '强效冻结', 'Greater Shocking': '强效感电',
    'Greater Skeletal': '强效 skeletal', 'Summoned Golems': '召唤的魔像',
    'Summoned Holy Relics': '召唤的神圣遗物', 'Summoned Phantasms': '召唤的幻灵',
    'Summoned Raging Spirits': '召唤的狂怒之灵', 'Summoned Reapers': '召唤的收割者',
    'Summoned Skeletons': '召唤的骷髅', 'Summoned Spectral Wolves': '召唤的幽魂之狼',
    'Raised Zombies': '复活的僵尸', 'Raised Spectres': '复活的灵体',
    'Raised Spiders': '复活的蜘蛛',
    'Attack Damage per Zombie': '每只僵尸的攻击伤害',
    'Life Regen per Zombie': '每只僵尸的生命回复',
    'Mana Regen per Spectre': '每只灵体的魔力回复',
    'Minion Damage per Spectre': '每只灵体的召唤生物伤害',
    'Block per Skeleton': '每只骷髅的格挡几率',
    'Spell Damage per Skeleton': '每只骷髅的法术伤害',
    'Speed per Raging Spirit': '每只狂怒之灵的速度',
    'Inc Corpse Life': '提高尸体生命', 'Damage if consumed corpse': '吞噬尸体时的伤害',
    'Attack/Cast Speed if consumed corpse': '吞噬尸体时的攻击与施法速度',
    'Minion Damage affects you': '召唤生物伤害影响你',
    'Minion Attack Speed affects you': '召唤生物攻击速度影响你',
    'Minion Cast Speed affects you': '召唤生物施法速度影响你',
    'Minions are Aggressive': '召唤生物具有攻击性',
    'Minions Accuracy Rating': '召唤生物命中值',
    'Spectre Additional Projectiles': '灵体额外投射物',
    'Spectre Flat Crit': '灵体附加暴击率',
    'Spectre Increased AoE': '灵体范围效果提高',
    'Spectre Max Resistances': '灵体抗性上限',
    'Maximum Number of Spectres': '灵体数量上限', 'Maximum Spectres': '灵体数量上限',
    'Maximum number of Raised Zombies': '复活僵尸数量上限',
    'One Abyssal Socket': '一个深渊插槽', 'Two Abyssal Socket': '两个深渊插槽',
    'Two Abyssal Sockets': '两个深渊插槽', 'Three Abyssal Sockets': '三个深渊插槽',
    'One Modifier remaining': '保留一条词缀', 'Two Modifiers remaining': '保留两条词缀',
    'Endurance Charge': '耐力球', 'Frenzy Charge': '狂怒球', 'Power Charge': '暴击球',
    'Endurance Charges': '耐力球', 'Frenzy Charges': '狂怒球', 'Power Charges': '暴击球',
    'Min Endurance Charge': '最低耐力球数量', 'Min Frenzy Charge': '最低狂怒球数量',
    'Min Power Charge': '最低暴击球数量',
    'Minimum Endurance Charges': '最低耐力球数量',
    'Minimum Frenzy Charges': '最低狂怒球数量',
    'Minimum Power Charges': '最低暴击球数量',
    'Maximum Endurance Charges': '耐力球数量上限',
    'Maximum Frenzy Charges': '狂怒球数量上限',
    'Maximum Power Charges': '暴击球数量上限',
    'Endurance Charge on Kill': '击杀时获得耐力球',
    'Frenzy Charge on Kill': '击杀时获得狂怒球',
    'Power Charge on Kill': '击杀时获得暴击球',
    'Grant Elusive': '赋予闪避', 'Mark Effect': '印记效果',
    'Freeze': '冻结', 'Shock': '感电', 'Ignite': '点燃',
    'Freeze Enemies when Hit': '击中时冻结敌人',
    'Ignite Leech': '点燃偷取', 'Ignite Spread': '点燃扩散',
    'Ignited enemies have Malediction': '被点燃的敌人带有恶咒',
    'Focus Shock Nearby Enemies': '专注时感电附近敌人',
    'Focus Spell Trigger': '专注法术触发',
    'Focus Ailment Duration': '专注异常状态持续时间',
    'Lucky Damage': '幸运伤害', 'Lucky Crit Chance while Focused': '专注时幸运暴击几率',
    'Impale Chance': '穿刺几率', 'Impale Effect': '穿刺效果',
    'Impale Overwhelm': '穿刺压制', 'Overwhelm': '压制',
    'Inc Evasion while Focused': '专注时闪避值提高',
    'Physical Damage Reduction while Focused': '专注时物理伤害减免',
    'Take no Crit Damage if Recharge': '充能时不受暴击伤害',
    'Regain Souls': '恢复灵魂', 'Less souls': '更少灵魂',
    'Gain Physical as random Element': '将物理伤害转化为随机元素伤害',
    'More Damage': '更多伤害', 'Attack Damage': '攻击伤害',
    'Damage over Time': '持续伤害', 'Spell Damage': '法术伤害',
    'Brittle': '脆裂', 'Scorch': '焦灼', 'Sap': '削弱',
    'Withered Effect': '凋萎效果', 'Tailwind': '提速尾流',
    'Intimidate': '威吓', 'Impenetrable': '无畏', 'Echoing': '回声',
    'Replenishing': '回复', 'Resonating': '共鸣', 'Gloom': '昏暗', 'Terror': '恐惧',
    'Brutal': '残酷', 'Massive': '威猛', 'Acceleration': '加速',
    'Agony': '苦痛', 'Ecstasy': '狂喜',
    'Agony Damage': '苦痛伤害', 'Agony: Agony Damage': '苦痛：苦痛伤害',
    'Agony: Buff Effect': '苦痛：增益效果', 'Agony: Chaos Damage': '苦痛：混沌伤害',
    'Agony: Chaos Resistance': '苦痛：混沌抗性',
    'Agony: Skill Reservationwatcher': '苦痛：技能保留',
    'Ash': '灰烬', 'Ash: Ash: Skill Reservation': '灰烬：灰烬：技能保留',
    'Ash: Buff Effect': '灰烬：增益效果', 'Ash: Fire Damage': '灰烬：火焰伤害',
    'Ash: Fire Resistance': '灰烬：火焰抗性', 'Ash: Max Resistance': '灰烬：抗性上限',
    'Ice': '冰', 'Ice: Buff Effect': '冰：增益效果', 'Ice: Cold Damage': '冰：冰霜伤害',
    'Ice: Cold Resistance': '冰：冰霜抗性', 'Ice: Max Resistance': '冰：抗性上限',
    'Ice: Skill Reservation': '冰：技能保留',
    'Thunder': '雷', 'Thunder: Buff Effect': '雷：增益效果',
    'Thunder: Lightning Damage': '雷：闪电伤害', 'Thunder: Lightning Resistance': '雷：闪电抗性',
    'Thunder: Max Resistance': '雷：抗性上限', 'Thunder: Skill Reservation': '雷：技能保留',
    'Purity': '净化', 'Purity: Buff Effect': '净化：增益效果',
    'Purity: Damage Reduction': '净化：伤害减免', 'Purity: Physical Damage': '净化：物理伤害',
    'Purity: Sentinel Damage': '净化：哨兵伤害', 'Purity: Skill Reservation': '净化：技能保留',
    'Murderous': '凶残', 'Murderous: Fortify': '凶残：护体',
    'Murderous: Intimidate': '凶残：威吓', 'Murderous: Rage': '凶残：怒火',
    'Searching': '搜寻', 'Searching: Blind': '搜寻：致盲',
    'Searching: Maim': '搜寻：瘫痪', 'Searching: Onslaught': '搜寻：猛攻',
    'Proliferation': '扩散',
    # 光环
    'Anger Aura Effect': '愤怒光环效果', 'Determination Aura Effect': '坚定光环效果',
    'Discipline Aura Effect': '纪律光环效果', 'Grace Aura Effect': '优雅光环效果',
    'Hatred Aura Effect': '憎恨光环效果', 'Malevolence Aura Effect': '怨毒光环效果',
    'Wrath Aura Effect': '雷霆光环效果', 'Non-Curse Aura Effect': '非诅咒光环效果',
    'Envy': '嫉妒', 'Envy Aura Effect': '嫉妒光环效果',
    # 基底
    'Axe': '斧', 'Claw': '爪', 'Dagger': '匕首', 'Mace': '锤', 'Sword': '剑',
    'Diamond': '钻石',
    'Grand Ring': '华贵戒指', 'Large Ring': '大型戒指', 'Medium Ring': '中型戒指',
    'Small Ring': '小型戒指', 'Very Large Ring': '超大型戒指',
    'Massive Ring': '巨大戒指', 'Massive Ring (Uber)': '巨大戒指（终极）',
    'Massive Ring (Uber': '巨大戒指（终极',
    'Prismatic Ring]]': '三相戒指]]',
    'Ruby Ring': '红玉戒指', 'Sapphire Ring': '蓝玉戒指', 'Topaz Ring': '黄玉戒指',
    'Two-Stone Ring (Cold/Lightning)': '双石戒指（冰霜/闪电）',
    'Two-Stone Ring (Fire/Cold)': '双石戒指（火焰/冰霜）',
    'Two-Stone Ring (Fire/Lightning)': '双石戒指（火焰/闪电）',
    'Two-Toned Boots': '异色鞋',
    'Two-Toned Boots (Armour/Energy Shield)': '异色鞋（护甲/能量护盾）',
    'Two-Toned Boots (Armour/Evasion)': '异色鞋（护甲/闪避）',
    'Two-Toned Boots (Evasion/Energy Shield)': '异色鞋（闪避/能量护盾）',
    'Armour/ES + ES': '护甲/能量护盾 + 能量护盾',
    'Armour/ES + Life': '护甲/能量护盾 + 生命',
    'Armour/Evasion': '护甲/闪避', 'Armour/Evasion/ES': '护甲/闪避/能量护盾',
    'Evasion/ES + ES': '闪避/能量护盾 + 能量护盾',
    'Evasion/ES + Life': '闪避/能量护盾 + 生命',
    'Life/ES': '生命/能量护盾', 'Life/Mana': '生命/魔力', 'Mana/ES': '魔力/能量护盾',
    # 专名
    'Kaom': '冈姆', 'Doryani': '多里亚尼', 'Kiloava': '基洛瓦',
    'Akoya': '阿科亚', 'Asenath': '艾瑟娜', 'Avarius': '阿瓦里乌斯',
    'Balbala': '巴尔巴拉', 'Cadiro': '卡迪罗', 'Caspiro': '卡斯皮罗',
    'Chitus': '奇图斯', 'Deshret': '德休特', 'Dominus': '多明纳斯',
    'Maxarius': '马克萨里乌斯', 'Mazcotl': '马兹科特尔', 'Medved': '梅德维德',
    'Nasima': '纳西玛', 'Rakiata': '拉奇亚塔', 'Uhtred': '乌特雷德',
    'Venarius': '维纳里乌斯', 'Victario': '维多里奥', 'Vorana': '沃拉娜',
    'Xibaqua': '希巴夸', 'Zerphi': '泽佛伊',
    'Maven': '贤主', 'Sirus': '希鲁斯', 'Searing Exarch': '焚界者',
    'The Eater of Worlds': '吞噬世界之虫', 'Uber Elder': '终极裂界者',
    'Shaper': '塑界者', 'Elder': '裂界者',
    'Shaper\'s Despair': '塑界者的绝望', 'Shaper\'s Devastation': '塑界者的蹂躏',
    'Shaper\'s Ire': '塑界者的愤怒',
    # 永恒珠宝天赋名（cn 官方）
    'Strength of Blood': '鲜血之力', 'Corrupted Soul': '腐化的灵魂',
    'Glancing Blows': '斗转星移', 'Power of Purpose': '决心之力',
    'The Traitor': '叛徒', 'Supreme Decadence': '无上衰败',
    'Supreme Ostentation': '无上宣示', 'Supreme Ego': '无上自我',
    'Supreme Grandstanding': '无上之秀', 'Black Scythe Training': '黑镰训练',
    'Wind Dancer': '风舞者', 'Chainbreaker': '破枷除锁',
    'Inner Conviction': '内在信念', 'Transcendence': '超然飞升',
    'Immortal Ambition': '不朽野望', 'The Unbreaking Circle': '不朽之环',
    'Second Sight': '慧眼', 'Divine Flesh': '神圣血肉',
    'Tempered by War': '战争锤炼', 'Eternal Youth': '青春永驻',
    'Celestial Mathematics': '星体算术', 'The Agnostic': '惘信者',
    'Dance with Death': '与亡共舞',
    'Incarnation of Dread': '恐惧化身', 'Incarnation of Fear': '惊惧化身',
    'Incarnation of Neglect': '疏忽化身', 'Random Shrine': '随机神殿',
    'Moonfall': '月落', '+1 Poison': '+1 中毒',
    'Rhoa': '罗亚', 'Snake': '蛇', 'Ursa': '熊',
    'Rhoa Current': '罗亚（当前）', 'Snake Current': '蛇（当前）', 'Ursa Current': '熊（当前）',
    'Rhoa Pre 3.26': '罗亚（3.26 之前）', 'Snake Pre 3.26': '蛇（3.26 之前）',
    'Ursa Pre 3.26': '熊（3.26 之前）',
    # 其他
    '+2 AoE Gems + inc AoE': '+2 范围宝石与范围效果提高',
    '+2 Melee Gems + Strike Range': '+2 近战宝石与打击范围',
    '+2 Proj Gems + Pierce': '+2 投射物宝石与穿透',
    'Adds 1 Small Passive Skill': '增加 1 个小型天赋点',
    'Adds 3 Small Passive Skills': '增加 3 个小型天赋点',
    'Adds 5 Small Passive Skills': '增加 5 个小型天赋点',
    'Adds 7 Small Passive Skills': '增加 7 个小型天赋点',
    'Body Transfiguration': '肉身变形', 'Mind Transfiguration': '心智变形',
    'Soul Transfiguration': '灵魂变形',
    'Triple Damage': '三倍伤害', 'Random Extra Damage': '随机额外伤害',
    'Full Life Leech': '满生命偷取', 'Purity of Fire: Cold': '火焰净化：冰霜',
    'Purity of Fire: Fire': '火焰净化：火焰', 'Purity of Fire: Lightning': '火焰净化：闪电',
    'Purity of Ice: Cold': '冰霜净化：冰霜', 'Purity of Ice: Fire': '冰霜净化：火焰',
    'Purity of Ice: Lightning': '冰霜净化：闪电',
    'Purity of Lightning: Cold': '闪电净化：冰霜', 'Purity of Lightning: Fire': '闪电净化：火焰',
    'Purity of Lightning: Lightning': '闪电净化：闪电',
    'Dexterity: Grace': '敏捷：优雅', 'Dexterity: Haste': '敏捷：疾速',
    'Dexterity: Hatred': '敏捷：憎恨', 'Dexterity: Purity of Ice': '敏捷：冰霜净化',
    'Intelligence: Clarity': '智慧：清晰', 'Intelligence: Discipline': '智慧：纪律',
    'Intelligence: Malevolence': '智慧：怨毒',
    'Intelligence: Purity of Elements': '智慧：元素净化',
    'Intelligence: Purity of Lightning': '智慧：闪电净化',
    'Intelligence: Wrath': '智慧：雷霆', 'Intelligence: Zealotry': '智慧：奋锐',
    'Strength: Anger': '力量：愤怒', 'Strength: Determination': '力量：坚定',
    'Strength: Pride': '力量：尊严', 'Strength: Purity of Fire': '力量：火焰净化',
    'Strength: Vitality': '力量：活力',
    'Searing Exarch: Triple Damage': '焚界者：三倍伤害',
    'The Eater of Worlds: Frenzy Charge': '吞噬世界之虫：狂怒球',
    'Uber Elder: Random Extra Damage': '终极裂界者：随机额外伤害',
    'Maven: Lucky Damage': '贤主：幸运伤害',
    'Shaper: +1 Projectile': '塑界者：+1 投射物',
    'Sirus: Body Transfiguration': '希鲁斯：肉身变形',
    'Sirus: Mind Transfiguration': '希鲁斯：心智变形',
    'Sirus: Soul Transfiguration': '希鲁斯：灵魂变形',
    'Incarnation of Dread: Random Shrine': '恐惧化身：随机神殿',
    'Incarnation of Fear: Moonfall': '惊惧化身：月落',
    'Incarnation of Neglect: +1 Poison': '疏忽化身：+1 中毒',
    'Attack Speed during Flask Effect': '药剂效果期间攻击速度',
    'Cast Speed during Flask Effect': '药剂效果期间施法速度',
    'Crit Chance during Flask Effect': '药剂效果期间暴击几率',
    'Crit Multi during Flask Effect': '药剂效果期间暴击伤害加成',
    'Movement Speed during Flask Effect': '药剂效果期间移动速度',
    'Cast Speed with Minion Skills': '召唤技能施法速度',
    'Chance to Freeze, Shock and Ignite': '冻结、感电与点燃几率',
    'Channelling Damage': '引导伤害', 'Brand Damage': '烙印伤害',
    'Totem Damage': '图腾伤害', 'Trap Throwing Speed': '陷阱投掷速度',
    'Mine Laying Speed': '地雷布置速度', 'Skill Cost': '技能消耗',
    'Impale Chance (Current)': '穿刺几率（当前版本）',
    'Impale Chance (Pre 3.13.0)': '穿刺几率（3.13.0 之前）',
    'Impale Effect (Current)': '穿刺效果（当前版本）',
    'Impale Effect (Pre 3.13.0)': '穿刺效果（3.13.0 之前）',
    'Impale Overwhelm (Current)': '穿刺压制（当前版本）',
    'Impale Overwhelm (Pre 3.13.0)': '穿刺压制（3.13.0 之前）',
    'Minion Crit Multi': '召唤生物暴击伤害加成',
    'Greater Skeletal': '强效骸骨',
    'Attacks': '攻击', 'Spells': '法术', 'Conversion': '转化',
    'Maximum Life': '生命上限', 'Elemental Resistances': '元素抗性',
    'Light and Chaos Resistances': '闪电与混沌抗性',
    'Effect of non-Damaging Ailments': '非伤害性异常状态效果',
    'Life as Extra Armour': '生命额外转化为护甲',
    'Mana and Life Regen': '魔力与生命回复',
    'Power': '能量球', 'Stun Avoidance': '避免晕眩',
    'Movement Speed/Stun Avoidance': '移动速度/避免晕眩',
    'Magic Item': '魔法物品', 'Any Item': '任意物品',
}

KEEP = set('DPS DNT ES PVP PvP pvp PoB BD Ctrl Shift JSON PvE FPS API URL ID UI BOSS Boss boss buff BUFF DoT EE hitbox FullDPS PC ms NPC ASCII CWDT KF Tvalue ctrl-m Maxroll MCM Duelist Marauder Ranger Scion Shadow Templar Witch Uber AoE'.split())

# 括号里的版本标记
VER_RE = re.compile(r'^(?:Pre[.\s]*)?(\d+(?:\.\d+)*)$', re.I)

def version_zh(seg):
    s = seg.strip()
    if s.lower() == 'current':
        return '当前版本'
    m = VER_RE.match(s)
    if not m:
        return None
    if s.lower().startswith('pre') or s.startswith('Pre'):
        return m.group(1) + ' 之前版本'
    return m.group(1) + ' 版本'

def translate_seg(seg, D):
    seg = seg.strip()
    if not seg:
        return ''
    v = version_zh(seg)
    if v:
        return v
    if seg in D:
        return D[seg]
    if seg in TERMS:
        return TERMS[seg]
    # 递归拆分
    if '/' in seg:
        parts = [translate_seg(x, D) for x in seg.split('/')]
        if all(parts):
            return '/'.join(parts)
    if ' + ' in seg:
        parts = [translate_seg(x, D) for x in seg.split(' + ')]
        if all(parts):
            return ' + '.join(parts)
    return ''

def translate_body(name, D):
    """翻译不含版本标记的一段，支持嵌套括号/冒号/斜杠/and/+。"""
    name = name.strip()
    if not name:
        return ''
    if name in TERMS:
        return TERMS[name]
    if name in D and not re.search(r'[A-Za-z]{3,}', D[name]):
        return D[name]
    # 括号：主体（子项）
    m = re.match(r'^(.*?)\s*\(([^)]+)\)$', name)
    if m:
        a = translate_body(m.group(1), D)
        b = translate_body(m.group(2), D)
        if b and (a or not m.group(1).strip()):
            return (a + '（' + b + '）') if a else b
    # 冒号
    if ': ' in name:
        parts = [translate_body(x, D) for x in name.split(': ')]
        if all(parts):
            return '：'.join(parts)
    # Current - xxx / xxx - yyy
    if ' - ' in name:
        parts = [translate_body(x, D) for x in name.split(' - ')]
        if all(parts):
            return ' - '.join(parts)
    # 斜杠
    if '/' in name:
        parts = [translate_body(x, D) for x in name.split('/')]
        if all(parts):
            return '/'.join(parts)
    # + 连接
    if ' + ' in name:
        parts = [translate_body(x, D) for x in name.split(' + ')]
        if all(parts):
            return ' + '.join(parts)
    # and 连接
    if ' and ' in name:
        parts = [translate_body(x, D) for x in name.split(' and ')]
        if all(parts):
            return '与'.join(parts)
    return ''


def translate(key, D):
    name = key[len('Variant: '):].strip()
    # 先整体匹配
    if name in TERMS:
        return TERMS[name]
    if name in D and not re.search(r'[A-Za-z]{3,}', D[name]):
        return D[name]
    # 剥离尾部版本标记：(Pre X.Y.Z) / (Current) / Pre X.Y.Z（无括号）
    tail = ''
    m = re.search(r'\s*\((Pre\s*[\d.]+|Current|3\.\d+(?:\.\d+)*)\)\s*$', name)
    if m:
        tail = '（' + (version_zh(m.group(1)) or m.group(1)) + '）'
        name = name[:m.start()].strip()
    else:
        m = re.search(r'\s+Pre[.\s]*\d+(?:\.\d+)*\s*$', name)
        if m:
            tail = '（' + (version_zh(m.group(0).strip()) or '') + '）'
            name = name[:m.start()].strip()
    # 剥离头部版本标记：Pre X.Y.Z / 3.16.0 单独成词
    head = ''
    m = re.match(r'^(Pre[.\s]*\d+(?:\.\d+)*)\s+(.+)$', name)
    if m:
        head = (version_zh(m.group(1)) or '') + ' '
        name = m.group(2).strip()
    # 纯版本号
    if version_zh(name):
        return version_zh(name)
    zh = translate_body(name, D)
    if zh:
        return head + zh + tail
    return ''

def leftover(zh):
    s = re.sub(r'\{[^}]*\}', '', zh)
    return sorted(set(re.findall(r"[A-Za-z][A-Za-z'\-]{1,}", s)) - KEEP)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    D = load_sources()
    vs = json.load(open(REPORT, encoding='utf-8'))
    out = {}
    miss = []
    for x in vs:
        zh = translate(x['key'], D)
        if not zh or leftover(zh):
            miss.append((x['key'], zh, leftover(zh)))
        else:
            out[x['key']] = zh
    print('total', len(vs), 'translated', len(out), 'missing/bad', len(miss))
    for k, zh, w in miss[:80]:
        print(' ', w, '|', k, '=>', repr(zh))
    if not args.check:
        json.dump({'unique_mods.lua': out}, open(OUT, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print('wrote', OUT)
    return 0

if __name__ == '__main__':
    sys.exit(main())
