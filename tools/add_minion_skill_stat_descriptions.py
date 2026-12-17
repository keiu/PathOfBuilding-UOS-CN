# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/minion_skill_stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/MinionSkillStatDescriptions.lua

该 scope 有 515 条模板，多数是 "Minions deal/have ..." 的高度重复句式。
策略：规则化生成 + MINION_SKILL_ZH 人工覆盖表（专名、特殊句式、语序修正）。
StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须原样保留 {0} / {} / {0:+d} / {0:d} / {1} / {2} 占位符与 \n 换行。

运行：python tools/add_minion_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'minion_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'MinionSkillStatDescriptions.lua')

PH = r'\{[^}]*\}'


def read_templates():
    raw = open(SRC, encoding='utf-8').read()
    return sorted(set(engine.unescape(v) for v in re.findall(
        r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))


def read_other_dict_text():
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


# ---------------------------------------------------------------------------
# 短语表：长词优先，避免被短词拆散
# ---------------------------------------------------------------------------
PHRASES = {
    'physical damage with melee attacks': '近战物理伤害',
    'physical projectile attack damage': '物理投射物攻击伤害',
    'elemental damage with attack skills': '攻击技能元素伤害',
    'elemental damage with weapons': '武器元素伤害',
    'damage with hits and ailments': '击中伤害与异常状态伤害',
    'damage with hits': '击中伤害',
    'damage with ailments': '异常状态伤害',
    'damage with weapon': '武器伤害',
    'damage with weapons': '武器伤害',
    'damage with poison': '中毒伤害',
    'damage with ignite': '点燃伤害',
    'damage over time': '持续伤害',
    'cold damage over time': '冰霜持续伤害',
    'area damage': '范围伤害',
    'melee area damage': '近战范围伤害',
    'melee physical damage': '近战物理伤害',
    'melee damage': '近战伤害',
    'maximum attack damage': '最大攻击伤害',
    'minimum attack damage': '最小攻击伤害',
    'trap and mine damage': '陷阱与地雷伤害',
    'attack and cast speed': '攻击与施法速度',
    'melee attack speed': '近战攻击速度',
    'projectile attack speed': '投射物攻击速度',
    'area of effect': '范围效果',
    'aura area of effect': '光环范围效果',
    'melee splash area of effect': '近战溅射范围效果',
    'critical strike chance': '暴击率',
    'critical strike multiplier': '暴击伤害倍率',
    'accuracy rating': '命中值',
    'attack speed': '攻击速度',
    'cast speed': '施法速度',
    'movement speed': '移动速度',
    'projectile speed': '投射物速度',
    'knockback distance': '击退距离',
    'stun duration': '眩晕持续时间',
    'freeze duration': '冻结持续时间',
    'ignite duration': '点燃持续时间',
    'shock duration': '感电持续时间',
    'chill duration': '冰缓持续时间',
    'poison duration': '中毒持续时间',
    'burning damage': '燃烧伤害',
    'physical damage': '物理伤害',
    'fire damage': '火焰伤害',
    'cold damage': '冰霜伤害',
    'lightning damage': '闪电伤害',
    'chaos damage': '混沌伤害',
    'elemental damage': '元素伤害',
    'damage': '伤害',
    'attack damage': '攻击伤害',
    'spell damage': '法术伤害',
    'projectile damage': '投射物伤害',
    'life': '生命',
    'mana': '魔力',
    'energy shield': '能量护盾',
    'maximum life': '最大生命',
    'added damage': '附加伤害',
    'added attack physical damage': '附加攻击物理伤害',
    'fire resistance': '火焰抗性',
    'rarity of items': '物品稀有度',
    'quantity of items': '物品数量',
    'chance': '几率',
    'duration': '持续时间',
    'effect': '效果',
    'radius': '半径',
    'duration of cruelty': '残忍持续时间',
    'duration of skills and duration of damaging ailments': '技能持续时间与伤害型异常状态持续时间',
    'duration of skills and damaging ailments': '技能持续时间与伤害型异常状态持续时间',
    'effect of cold ailments': '冰霜异常状态效果',
    'effect of lightning ailments': '闪电异常状态效果',
    'effect of non-damaging ailments on enemies': '敌人身上非伤害型异常状态效果',
    'effect of their auras': '其光环效果',
    'enemy stun threshold': '敌人眩晕阈值',
    'critical strike chance against blinded enemies': '对致盲敌人的暴击率',
    'critical strike chance against the prey': '对猎物的暴击率',
    'critical strike multiplier against the prey': '对猎物的暴击伤害倍率',
    'accuracy rating': '命中值',
    'mine throwing speed': '地雷投掷速度',
    'trap throwing speed': '陷阱投掷速度',
    'cruelty': '残忍',
    'momentum': '动量',
    'rage': '怒火',
    'power charge': '暴击球',
    'frenzy charge': '狂怒球',
    'endurance charge': '耐力球',
    'inspiration charge': '灵感球',
    'prey': '猎物',
    'blinding': '致盲',
    'blind': '致盲',
}

WORD_FALLBACK = {
    'and': '与', 'or': '或', 'the': '', 'a': '', 'an': '', 'of': '的',
    'with': '使用', 'to': '至', 'on': '在', 'in': '在', 'against': '对',
    'per': '每', 'for': '持续', 'at': '在', 'by': '通过', 'from': '从',
    'their': '其', 'them': '它们', 'they': '它们', 'it': '它', 'its': '其',
    'this': '此', 'that': '该', 'near': '附近', 'nearby': '附近',
    'enemies': '敌人', 'enemy': '敌人', 'monster': '怪物', 'monsters': '怪物',
    'melee': '近战', 'attack': '攻击', 'attacks': '攻击', 'skill': '技能',
    'skills': '技能', 'hit': '击中', 'hits': '击中', 'cause': '造成',
    'caused': '造成的', 'causes': '造成', 'inflict': '施加',
    'inflicted': '施加的', 'by': '由', 'when': '当', 'while': '当',
    'not': '不', 'cannot': '无法', 'always': '始终', 'never': '从不',
    'chilled': '冰缓的', 'shocked': '感电的', 'ignited': '点燃的',
    'bleeding': '流血', 'poison': '中毒', 'freeze': '冻结',
    'shock': '感电', 'ignite': '点燃', 'chill': '冰缓', 'withered': '枯萎',
    'corpse': '尸体', 'corpses': '尸体', 'recently': '最近',
    'increased': '提高', 'reduced': '降低', 'less': '降低',
    'more': '额外提高', 'additional': '额外', 'added': '附加',
    'fire': '火焰', 'cold': '冰霜', 'lightning': '闪电', 'chaos': '混沌',
    'elemental': '元素', 'physical': '物理', 'chaos': '混沌',
    'area': '区域', 'attack': '攻击', 'damage': '伤害',
    'without': '无', 'as': '作为', 'if': '如果', 'possible': '可能',
    'seconds': '秒', 'second': '秒', 'metre': '米', 'metres': '米',
    'times': '次', 'time': '次', 'use': '使用', 'uses': '使用',
    'damaging': '伤害型', 'ailment': '异常状态', 'ailments': '异常状态',
    'active': '激活的', 'on': '在', 'off': '离开', 'each': '每',
    'every': '每', 'up': '最多', 'only': '仅', 'near': '附近',
    'your': '你的', 'you': '你', 'of': '的', 'all': '所有',
}


def tr_term(s):
    """把英文短语翻译成中文术语，尽量保持 PoB 中文习惯语序。"""
    s = s.strip()
    for en, zh in sorted(PHRASES.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(r'\b' + re.escape(en) + r'\b', zh, s, flags=re.I)
    s = re.sub(r'\b[A-Za-z]+\b', lambda m: WORD_FALLBACK.get(
        m.group(0).lower(), engine.TERMS.get(m.group(0).lower(), m.group(0))), s)
    s = s.replace('  ', ' ')
    s = re.sub(r'(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])', '', s)
    return s.strip()


LEVEL = {'increased': '提高', 'less': '降低', 'reduced': '降低', 'more': '额外提高'}

PATTERNS = [
    # ---- Minions deal ----
    (rf'Minions deal ({PH})% (increased|less|more|reduced) (.+)',
     lambda m: '召唤物造成的%s%s %s%%' % (tr_term(m.group(3)), LEVEL[m.group(2)], m.group(1))),
    (rf'Minions deal ({PH}) to ({PH}) (?:added|additional) (.+)',
     lambda m: '召唤物造成 %s 到 %s 点附加%s' % (m.group(1), m.group(2), tr_term(m.group(3)))),
    (rf'Minions deal ({PH})% of (.+) as Extra (.+)',
     lambda m: '召唤物将%s的 %s%% 作为额外%s' % (tr_term(m.group(2)), m.group(1), tr_term(m.group(3)))),
    (r'Minions deal no (.+)', lambda m: '召唤物不造成%s' % tr_term(m.group(1))),
    # ---- Minions have ----
    (rf'Minions have ({PH})% (increased|less|more|reduced) (.+)',
     lambda m: '召唤物的%s%s %s%%' % (tr_term(m.group(3)), LEVEL[m.group(2)], m.group(1))),
    (rf'Minions have ({PH})% to (.+)',
     lambda m: '召唤物的%s提高 %s%%' % (tr_term(m.group(2)), m.group(1))),
    (rf'Minions have ({PH})% chance to (.+)',
     lambda m: '召唤物有 %s%% 几率%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Minions have ({PH})% reduced chance to (.+)',
     lambda m: '召唤物有 %s%% 更低几率%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Minions have ({PH})% of (.+) Leeched as (.+)',
     lambda m: '召唤物偷取%s的 %s%% 作为%s' % (tr_term(m.group(2)), m.group(1), tr_term(m.group(3)))),
    (rf'Minions have ({PH}) to ({PH}) added (.+)',
     lambda m: '召唤物拥有 %s 到 %s 点附加%s' % (m.group(1), m.group(2), tr_term(m.group(3)))),
    (rf'Minions have ({PH}) additional (.+)',
     lambda m: '召唤物额外拥有 %s 点%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Minions have ({PH}) maximum (.+)',
     lambda m: '召唤物拥有 %s 点最大%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Minions have ({PH})% increased (.+)',
     lambda m: '召唤物的%s提高 %s%%' % (tr_term(m.group(2)), m.group(1))),
    (rf'Minions have ({PH})\+d% to (.+)',
     lambda m: '召唤物的%s提高 %s%%' % (tr_term(m.group(2)), m.group(1))),
    # ---- 其它通用模式 ----
    (rf'Maximum ({PH}) (.+)', lambda m: '最多 %s 个%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Summons ({PH}) (.+)', lambda m: '召唤 %s 个%s' % (m.group(1), tr_term(m.group(2)))),
    (rf'Enemies ({PH}) by Minions take ({PH})% (increased|less|more|reduced) (.+)',
     lambda m: '被召唤物%s的敌人%s%s %s%%' % (
         tr_term(m.group(1)), tr_term(m.group(4)), LEVEL[m.group(3)], m.group(2))),
]


def auto_translate(en):
    for pat, rep in PATTERNS:
        m = re.fullmatch(pat, en)
        if m:
            return rep(m)
    return None


# ---------------------------------------------------------------------------
# 人工覆盖表：专名、特殊句式、规则语序修正
# ---------------------------------------------------------------------------
MINION_SKILL_ZH = {
    # 苦痛爬行者 / 活化刀刃 / 机械蜘蛛
    'Agony Crawler has {0}% chance to inflict Withered for 2 seconds on Hit':
        '苦痛爬行者击中有 {0}% 几率施加持续 2 秒的枯萎',
    'Agony Crawler inflicts Withered for 2 seconds on Hit':
        '苦痛爬行者击中时施加持续 2 秒的枯萎',
    'Animated Lingering Blades deal {0} to {1} Added Attack Physical Damage':
        '活化余刃造成 {0} 到 {1} 点附加攻击物理伤害',
    "Chilling Skitterbot's Aura Chills Enemies near it":
        '冰缓机械蜘蛛的光环冰缓其附近的敌人',
    "Scorching Skitterbot's Aura Scorches Enemies near it":
        '灼烧机械蜘蛛的光环灼烧其附近的敌人',
    "Shocking Skitterbot's Aura Shocks Enemies near it":
        '感电机械蜘蛛的光环感电其附近的敌人',
    'Maximum {0} Summoned Skitterbot of each type':
        '每种召唤的机械蜘蛛最多 {0} 个',
    'Skitterbots grant {0}% less Trap and Mine Damage':
        '机械蜘蛛使陷阱与地雷伤害降低 {0}%',
    'Skitterbots grant {0}% more Trap and Mine Damage':
        '机械蜘蛛使陷阱与地雷伤害额外提高 {0}%',
    'Bleeding expires {0}% less quickly per Rupture from Minions on targets':
        '目标身上每层由召唤物造成的破裂使流血结束速度降低 {0}%',
    'Bleeding expires {0}% more quickly per Rupture from Minions on targets':
        '目标身上每层由召唤物造成的破裂使流血结束速度提高 {0}%',
    'Buff grants {0} to {1} Added Attack Physical Damage':
        '增益授予 {0} 到 {1} 点附加攻击物理伤害',
    'Buff grants {0}% increased Attack and Cast Speed':
        '增益授予攻击与施法速度提高 {0}%',
    'Buff grants {0}% increased Critical Strike Chance':
        '增益授予暴击率提高 {0}%',
    'Chill enemies when they are Shocked by Hits from Minions, reducing Action Speed by Shock Effect':
        '当敌人被召唤物的击中感电时冰缓它们，按感电效果降低其行动速度',
    'Damaging Ailments inflicted by Minions deal damage {0}% faster':
        '由召唤物施加的伤害型异常状态造成伤害的速度提高 {0}%',
    'Elemental Ailments caused by Minions also spread to nearby enemies':
        '由召唤物造成的元素异常状态会扩散至附近的敌人',
    'Enemies Chilled by Minions have Cold Damage taken increased by Chill Effect':
        '被召唤物冰缓的敌人受到的冰霜伤害按冰缓效果提高',
    'Enemies Chilled by Minions take {0}% increased Cold Damage over Time':
        '被召唤物冰缓的敌人受到的冰霜持续伤害提高 {0}%',
    'Enemies Chilled by Minions take {0}% reduced Cold Damage over Time':
        '被召唤物冰缓的敌人受到的冰霜持续伤害降低 {0}%',
    'Enemies Maimed by Minions take {0}% increased Physical Damage':
        '被召唤物残废的敌人受到的物理伤害提高 {0}%',
    'Enemies Maimed by Minions take {0}% reduced Physical Damage':
        '被召唤物残废的敌人受到的物理伤害降低 {0}%',
    'Enemies Shocked by Minions have {0}% increased Movement Speed':
        '被召唤物感电的敌人移动速度提高 {0}%',
    'Enemies Shocked by Minions have {0}% reduced Movement Speed':
        '被召唤物感电的敌人移动速度降低 {0}%',
    'Enemies Shocked by Minions take {0}% increased Physical Damage':
        '被召唤物感电的敌人受到的物理伤害提高 {0}%',
    'Enemies Shocked by Minions take {0}% reduced Physical Damage':
        '被召唤物感电的敌人受到的物理伤害降低 {0}%',
    'Enemies Ignited by Minions have {0:+d}% to Fire Resistance':
        '被召唤物点燃的敌人火焰抗性提高 {0:+d}%',
    'Enemies have -{0}% chance to Block Attack or Spell Damage from Minions':
        '敌人格挡来自召唤物的攻击或法术伤害的几率降低 {0}%',
    "Enemies in Chilling Areas from Minion's Skills have Cold Damage taken increased by Chill Effect":
        '处于召唤物技能冰缓区域内的敌人受到的冰霜伤害按冰缓效果提高',
    "Enemies in Chilling Areas from Minion's Skills take {0}% increased Cold Damage over Time":
        '处于召唤物技能冰缓区域内的敌人受到的冰霜持续伤害提高 {0}%',
    "Enemies in Chilling Areas from Minion's Skills take {0}% reduced Cold Damage over Time":
        '处于召唤物技能冰缓区域内的敌人受到的冰霜持续伤害降低 {0}%',
    "Every third use of Minion's Attacks deals a Ruthless Blow with Melee Hits":
        '召唤物攻击每第三次使用会以近战击中造成残暴一击',
    'Gain a Rampage Kill when Minions Hit a Rare or Unique Enemy':
        '当召唤物击中稀有或传奇敌人时获得一次狂暴击杀',
    'Hits from Minions have {0}% chance to treat Enemy Monster Elemental Resistance values as inverted':
        '召唤物的击中有 {0}% 几率将敌人怪物的元素抗性数值视为反转',
    'Hits from Minions treat Enemy Monster Elemental Resistance values as inverted':
        '召唤物的击中会将敌人怪物的元素抗性数值视为反转',
    'Ignites caused by Minions spread to other nearby Enemies':
        '由召唤物造成的点燃会扩散至其他附近的敌人',
    'Impale Damage dealt to Enemies Impaled by Minions Overwhelms {0}% Physical Damage Reduction':
        '对被召唤物穿刺的敌人造成的穿刺伤害压倒 {0}% 物理伤害减免',
    'Increases and Reductions to Damage with Bows also apply to Minions':
        '对弓类伤害的提高与降低同样作用于召唤物',
    'Minimum 1 Summoned Harbinger':
        '最多 1 个召唤的先驱',
    'Maximum 1 Summoned Harbinger':
        '最多 1 个召唤的先驱',
    'Maximum {0} Summoned Harbinger':
        '最多 {0} 个召唤的先驱',
    'Maximum {0} Hiveborn':
        '最多 {0} 个巢生体',
    'Maximum {0} Visiting Harbinger of Focus':
        '最多 {0} 个到访的专注先驱',
    'Maximum {0} Visiting Harbinger of Time':
        '最多 {0} 个到访的时间先驱',
    'Maximum {0} Visiting Harbinger of the Arcane':
        '最多 {0} 个到访的秘术先驱',
    'Maximum {0} Visiting Harbingers of Focus':
        '最多 {0} 个到访的专注先驱',
    'Maximum {0} Visiting Harbingers of Time':
        '最多 {0} 个到访的时间先驱',
    'Maximum {0} Visiting Harbingers of the Arcane':
        '最多 {0} 个到访的秘术先驱',
    'Minion Hits cannot kill Enemies':
        '召唤物的击中无法击杀敌人',
    'Minion Killing Blows cause Enemies to Explode, dealing a tenth of their maximum Life as Damage of a Random Element':
        '召唤物造成致命一击时使敌人爆炸，造成相当于其最大生命十分之一的随机元素伤害',
    'Minion Killing Blows cause Enemies to have a {0}% chance to Explode, dealing a tenth of their maximum Life as Damage of a Random Element':
        '召唤物造成致命一击时使敌人有 {0}% 几率爆炸，造成相当于其最大生命十分之一的随机元素伤害',
    "Minion's Attack Skills Leech {0}% of Damage as Mana":
        '召唤物的攻击技能偷取伤害的 {0}% 作为魔力',
    "Minion's Attacks deal {0}% less Damage with Bleeding":
        '召唤物的攻击造成的流血伤害降低 {0}%',
    "Minion's Attacks deal {0}% more Damage with Bleeding":
        '召唤物的攻击造成的流血伤害额外提高 {0}%',
    "Minion's Final Repeat deals {0}% less Damage":
        '召唤物最后一次重复造成的伤害降低 {0}%',
    "Minion's Final Repeat deals {0}% more Damage":
        '召唤物最后一次重复造成的伤害额外提高 {0}%',
    "Minion's Melee Attack's First Repeat deals {0}% less Damage":
        '召唤物近战攻击的第一次重复造成的伤害降低 {0}%',
    "Minion's Melee Attack's First Repeat deals {0}% more Damage":
        '召唤物近战攻击的第一次重复造成的伤害额外提高 {0}%',
    "Minion's Melee Attack's Second Repeat deals {0}% less Damage":
        '召唤物近战攻击的第二次重复造成的伤害降低 {0}%',
    "Minion's Melee Attack's Second Repeat deals {0}% more Damage":
        '召唤物近战攻击的第二次重复造成的伤害额外提高 {0}%',
    "Minion's Melee Attack's Third Repeat deals {0}% less Damage":
        '召唤物近战攻击的第三次重复造成的伤害降低 {0}%',
    "Minion's Melee Attack's Third Repeat deals {0}% more Damage":
        '召唤物近战攻击的第三次重复造成的伤害额外提高 {0}%',
    "Minion's Melee Attacks have {0}% increased Area of Effect per Repeat":
        '召唤物的近战攻击每次重复使范围效果提高 {0}%',
    "Minion's Melee Attacks have {0}% reduced Area of Effect per Repeat":
        '召唤物的近战攻击每次重复使范围效果降低 {0}%',
    "Minion's Melee Attacks repeat {0} additional times":
        '召唤物的近战攻击额外重复 {0} 次',
    "Minion's Melee Strike Skills deal Splash Damage to Surrounding Targets":
        '召唤物的近战打击技能对周围目标造成溅射伤害',
    "Minion's Projectiles Fork": '召唤物的投射物分叉',
    "Minion's Projectiles Fork {0} times": '召唤物的投射物分叉 {0} 次',
    "Minion's Projectiles Pierce an additional Target":
        '召唤物的投射物额外穿透一个目标',
    "Minion's Projectiles Pierce {0} additional Targets":
        '召唤物的投射物额外穿透 {0} 个目标',
    "Minion's Ruthless Blows deal {0}% more Damage with Ailments caused by Melee Hits":
        '召唤物的残暴一击使近战击中造成的异常状态伤害额外提高 {0}%',
    "Minion's Ruthless Blows deal {0}% more Melee Damage":
        '召唤物的残暴一击造成的近战伤害额外提高 {0}%',
    "Minion's Ruthless Blows have a base Stun Duration of {0} seconds":
        '召唤物的残暴一击基础眩晕持续时间为 {0} 秒',
    "Minion's Spells Repeat an additional time":
        '召唤物的法术额外重复一次',
    "Minion's Spells Repeat an additional {0} times":
        '召唤物的法术额外重复 {0} 次',
    'Minions Attacks always Maim on Hit':
        '召唤物攻击击中时始终残废敌人',
    'Minions Attacks have {0}% chance to Maim on Hit':
        '召唤物攻击击中有 {0}% 几率残废敌人',
    'Minions Convert {0}% of Physical Damage to Chaos Damage':
        '召唤物将 {0}% 物理伤害转化为混沌伤害',
    'Minions Convert {0}% of Physical Damage to Cold Damage':
        '召唤物将 {0}% 物理伤害转化为冰霜伤害',
    'Minions Convert {0}% of Physical Damage to Fire Damage':
        '召唤物将 {0}% 物理伤害转化为火焰伤害',
    'Minions Convert {0}% of Physical Damage to Lightning Damage':
        '召唤物将 {0}% 物理伤害转化为闪电伤害',
    'Minions Cover Enemies in Frost on Hit':
        '召唤物击中时使敌人覆霜',
    'Minions Crush for 2 seconds on Hit':
        '召唤物击中时使敌人粉碎 2 秒',
    'Minions Explode on Death, dealing {0}% of their maximum Life as Damage of their chosen Element':
        '召唤物死亡时爆炸，造成相当于其最大生命 {0}% 的所选元素伤害',
    'Minions Have {0}% increased Effect of Cold Ailments':
        '召唤物的冰霜异常状态效果提高 {0}%',
    'Minions Have {0}% reduced Effect of Cold Ailments':
        '召唤物的冰霜异常状态效果降低 {0}%',
    'Minions Killing a Rare Monster with a Hit from a Strike Skill with a Melee Weapon gain one of its Modifiers for a base Duration of {0} seconds':
        '召唤物使用近战武器的打击技能击中稀有怪物并击杀时，获得其一条词缀，基础持续 {0} 秒',
    'Minions Leech {0}% of Damage as Energy Shield':
        '召唤物偷取伤害的 {0}% 作为能量护盾',
    'Minions Leech {0}% of Damage as Life':
        '召唤物偷取伤害的 {0}% 作为生命',
    'Minions Leech {0}% of Elemental Damage as Life':
        '召唤物偷取元素伤害的 {0}% 作为生命',
    'Minions Overwhelm {0}% Physical Damage Reduction':
        '召唤物压倒 {0}% 物理伤害减免',
    'Minions Penetrate {0}% Chaos Resistance':
        '召唤物穿透 {0}% 混沌抗性',
    'Minions Penetrate {0}% Cold Resistance':
        '召唤物穿透 {0}% 冰霜抗性',
    'Minions Penetrate {0}% Elemental Resistances':
        '召唤物穿透 {0}% 元素抗性',
    'Minions Penetrate {0}% Fire Resistance':
        '召唤物穿透 {0}% 火焰抗性',
    'Minions Penetrate {0}% Lightning Resistance':
        '召唤物穿透 {0}% 闪电抗性',
    'Minions Poison Enemies on Hit':
        '召唤物击中时使敌人中毒',
    'Minions Recover {0}% of Life when you Stun an Enemy':
        '当你眩晕敌人时召唤物回复 {0}% 生命',
    'Minions Shock Enemies as though dealing {0}% less Damage':
        '召唤物感电敌人时视为造成的伤害降低 {0}%',
    'Minions Shock Enemies as though dealing {0}% more Damage':
        '召唤物感电敌人时视为造成的伤害额外提高 {0}%',
    'Minions Skills have {0}% reduced Attack Speed while they have at least 20 Rage':
        '召唤物拥有至少 20 层怒火时技能的攻击速度降低 {0}%',
    'Minions also fire Projectiles from up to {0} point on each side of them':
        '召唤物还会从其两侧最多 {0} 个点发射投射物',
    'Minions always Freeze Enemies':
        '召唤物始终冻结敌人',
    'Minions always Poison on Hit':
        '召唤物击中时始终使敌人中毒',
    'Minions always target the Prey if possible':
        '如可能，召唤物始终以猎物为目标',
    'Minions can have an additional Mine placed at a time':
        '召唤物可同时额外放置一个地雷',
    'Minions can have an additional Trap placed at a time':
        '召唤物可同时额外放置一个陷阱',
    'Minions can have {0} additional Mines placed at a time':
        '召唤物可同时额外放置 {0} 个地雷',
    'Minions can have {0} additional Traps placed at a time':
        '召唤物可同时额外放置 {0} 个陷阱',
    'Minions cannot Taunt Enemies':
        '召唤物无法嘲讽敌人',
    'Minions cannot cause Bleeding':
        '召唤物无法造成流血',
    'Minions cannot inflict Elemental Ailments':
        '召唤物无法施加元素异常状态',
    'Minions consume all Fortification on Melee Attack, dealing {0}% less Damage with\nAilments per 3 Fortification consumed':
        '召唤物近战攻击时消耗所有筑城层数，\n每消耗 3 层筑城使异常状态伤害降低 {0}%',
    'Minions consume all Fortification on Melee Attack, dealing {0}% more Damage with\nAilments per 3 Fortification consumed':
        '召唤物近战攻击时消耗所有筑城层数，\n每消耗 3 层筑城使异常状态伤害额外提高 {0}%',
    'Minions deal no Chaos Damage': '召唤物不造成混沌伤害',
    'Minions deal no Elemental Damage': '召唤物不造成元素伤害',
    'Minions deal up to {0}% more Melee Damage to Enemies, based on proximity':
        '根据距离，召唤物对敌人造成的近战伤害最多额外提高 {0}%',
    'Minions deal {0} Base Fire Damage per second to Enemies near them':
        '召唤物每秒对其附近的敌人造成 {0} 点基础火焰伤害',
    'Minions deal {0} to {1} added Fire Damage against Burning Enemies':
        '召唤物对燃烧的敌人造成 {0} 到 {1} 点附加火焰伤害',
    'Minions deal {0}% increased Damage if they have Consumed a corpse Recently':
        '若召唤物最近消耗过尸体，其造成的伤害提高 {0}%',
    'Minions deal {0}% increased Damage while Leeching Energy Shield':
        '召唤物偷取能量护盾时造成的伤害提高 {0}%',
    'Minions deal {0}% increased Damage while Leeching Life':
        '召唤物偷取生命时造成的伤害提高 {0}%',
    'Minions deal {0}% increased Damage while Leeching Mana':
        '召唤物偷取魔力时造成的伤害提高 {0}%',
    'Minions deal {0}% increased Damage with Hits against Enemies that are on Low Life':
        '召唤物对低生命敌人的击中伤害提高 {0}%',
    'Minions deal {0}% increased Damage with Hits and Ailments per Curse on Enemy':
        '敌人身上每层诅咒使召唤物的击中伤害与异常状态伤害提高 {0}%',
    'Minions deal {0}% increased Damage with Hits and Ailments per Freeze, Shock or Ignite on Enemy':
        '敌人身上每有一个冻结、感电或点燃使召唤物的击中伤害与异常状态伤害提高 {0}%',
    'Minions deal {0}% increased Elemental Damage':
        '召唤物造成的元素伤害提高 {0}%',
    'Minions deal {0}% increased Elemental Damage with Weapons':
        '召唤物使用武器造成的元素伤害提高 {0}%',
    'Minions deal {0}% increased Fire Damage':
        '召唤物造成的火焰伤害提高 {0}%',
    'Minions deal {0}% increased Lightning Damage':
        '召唤物造成的闪电伤害提高 {0}%',
    'Minions deal {0}% increased Melee Damage against Bleeding Enemies':
        '召唤物对流血敌人的近战伤害提高 {0}%',
    'Minions deal {0}% increased Physical Damage':
        '召唤物造成的物理伤害提高 {0}%',
    'Minions deal {0}% increased Physical Damage with Melee Attacks':
        '召唤物近战攻击造成的物理伤害提高 {0}%',
    'Minions deal {0}% increased Projectile Damage':
        '召唤物造成的投射物伤害提高 {0}%',
    'Minions deal {0}% increased Spell Damage':
        '召唤物造成的法术伤害提高 {0}%',
    'Minions deal {0}% less Damage': '召唤物造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage over Time':
        '召唤物造成的持续伤害降低 {0}%',
    'Minions deal {0}% less Damage per Power Charge':
        '每有一个暴击球使召唤物造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage to the Prey with Hits and Ailments':
        '召唤物对猎物的击中伤害与异常状态伤害降低 {0}%',
    'Minions deal {0}% less Damage while Leeching Energy Shield':
        '召唤物偷取能量护盾时造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage while on Full Energy Shield':
        '召唤物能量护盾全满时造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage while they are on Low Life':
        '召唤物处于低生命时造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage with Ailments':
        '召唤物造成的异常状态伤害降低 {0}%',
    'Minions deal {0}% less Damage with Ailments caused by Melee Hits':
        '召唤物近战击中造成的异常状态伤害降低 {0}%',
    'Minions deal {0}% less Damage with Attack Skills while on Full Life':
        '召唤物生命全满时攻击技能造成的伤害降低 {0}%',
    'Minions deal {0}% less Damage with Bleeding and Poison caused by Melee Hits':
        '召唤物近战击中造成的流血与中毒伤害降低 {0}%',
    'Minions deal {0}% less Damage with Hits':
        '召唤物造成的击中伤害降低 {0}%',
    'Minions deal {0}% less Damage with Hits and Ailments against Chilled Enemies':
        '召唤物对冰缓敌人的击中伤害与异常状态伤害降低 {0}%',
    'Minions deal {0}% less Damage with Hits and Ailments against Enemies on Low Life':
        '召唤物对低生命敌人的击中伤害与异常状态伤害降低 {0}%',
    'Minions deal {0}% less Damage with Hits for each Poison on the Enemy, up to {1}':
        '敌人身上每层中毒使召唤物的击中伤害降低 {0}%，最多 {1} 层',
    'Minions deal {0}% less Damage with Ignite':
        '召唤物造成的点燃伤害降低 {0}%',
    'Minions deal {0}% less Damage with Poison':
        '召唤物造成的中毒伤害降低 {0}%',
    'Minions deal {0}% less Elemental Damage':
        '召唤物造成的元素伤害降低 {0}%',
    'Minions deal {0}% less Elemental Damage with Attack Skills':
        '召唤物使用攻击技能造成的元素伤害降低 {0}%',
    'Minions deal {0}% less Fire Damage':
        '召唤物造成的火焰伤害降低 {0}%',
    'Minions deal {0}% less Maximum Attack Damage':
        '召唤物的最大攻击伤害降低 {0}%',
    'Minions deal {0}% less Melee Area Damage':
        '召唤物造成的近战范围伤害降低 {0}%',
    'Minions deal {0}% less Melee Damage':
        '召唤物造成的近战伤害降低 {0}%',
    'Minions deal {0}% less Melee Physical Damage':
        '召唤物造成的近战物理伤害降低 {0}%',
    'Minions deal {0}% less Melee Physical Damage against Bleeding Enemies':
        '召唤物对流血敌人的近战物理伤害降低 {0}%',
    'Minions deal {0}% less Minimum Attack Damage':
        '召唤物的最小攻击伤害降低 {0}%',
    'Minions deal {0}% less Physical Damage':
        '召唤物造成的物理伤害降低 {0}%',
    'Minions deal {0}% less Physical Projectile Attack Damage':
        '召唤物造成的物理投射物攻击伤害降低 {0}%',
    'Minions deal {0}% less Projectile Damage':
        '召唤物造成的投射物伤害降低 {0}%',
    'Minions deal {0}% less Spell Damage':
        '召唤物造成的法术伤害降低 {0}%',
    'Minions deal {0}% less Trap and Mine Damage':
        '召唤物造成的陷阱与地雷伤害降低 {0}%',
    'Minions deal {0}% more Damage': '召唤物造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage over Time':
        '召唤物造成的持续伤害额外提高 {0}%',
    'Minions deal {0}% more Damage per Power Charge':
        '每有一个暴击球使召唤物造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage to the Prey with Hits and Ailments':
        '召唤物对猎物的击中伤害与异常状态伤害额外提高 {0}%',
    'Minions deal {0}% more Damage while Leeching Energy Shield':
        '召唤物偷取能量护盾时造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage while on Full Energy Shield':
        '召唤物能量护盾全满时造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage while they are on Low Life':
        '召唤物处于低生命时造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Ailments':
        '召唤物造成的异常状态伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Ailments caused by Melee Hits':
        '召唤物近战击中造成的异常状态伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Attack Skills while on Full Life':
        '召唤物生命全满时攻击技能造成的伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Bleeding and Poison caused by Melee Hits':
        '召唤物近战击中造成的流血与中毒伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Hits':
        '召唤物造成的击中伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Hits and Ailments against Chilled Enemies':
        '召唤物对冰缓敌人的击中伤害与异常状态伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Hits and Ailments against Enemies on Low Life':
        '召唤物对低生命敌人的击中伤害与异常状态伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Hits for each Poison on the Enemy, up to {1}':
        '敌人身上每层中毒使召唤物的击中伤害额外提高 {0}%，最多 {1} 层',
    'Minions deal {0}% more Damage with Ignite':
        '召唤物造成的点燃伤害额外提高 {0}%',
    'Minions deal {0}% more Damage with Poison':
        '召唤物造成的中毒伤害额外提高 {0}%',
    'Minions deal {0}% more Elemental Damage':
        '召唤物造成的元素伤害额外提高 {0}%',
    'Minions deal {0}% more Elemental Damage with Attack Skills':
        '召唤物使用攻击技能造成的元素伤害额外提高 {0}%',
    'Minions deal {0}% more Fire Damage':
        '召唤物造成的火焰伤害额外提高 {0}%',
    'Minions deal {0}% more Maximum Attack Damage':
        '召唤物的最大攻击伤害额外提高 {0}%',
    'Minions deal {0}% more Melee Area Damage':
        '召唤物造成的近战范围伤害额外提高 {0}%',
    'Minions deal {0}% more Melee Damage':
        '召唤物造成的近战伤害额外提高 {0}%',
    'Minions deal {0}% more Melee Physical Damage':
        '召唤物造成的近战物理伤害额外提高 {0}%',
    'Minions deal {0}% more Melee Physical Damage against Bleeding Enemies':
        '召唤物对流血敌人的近战物理伤害额外提高 {0}%',
    'Minions deal {0}% more Minimum Attack Damage':
        '召唤物的最小攻击伤害额外提高 {0}%',
    'Minions deal {0}% more Physical Damage':
        '召唤物造成的物理伤害额外提高 {0}%',
    'Minions deal {0}% more Physical Projectile Attack Damage':
        '召唤物造成的物理投射物攻击伤害额外提高 {0}%',
    'Minions deal {0}% more Projectile Damage':
        '召唤物造成的投射物伤害额外提高 {0}%',
    'Minions deal {0}% more Spell Damage':
        '召唤物造成的法术伤害额外提高 {0}%',
    'Minions deal {0}% more Trap and Mine Damage':
        '召唤物造成的陷阱与地雷伤害额外提高 {0}%',
    'Minions deal {0}% of Physical Damage as Extra Lightning Damage':
        '召唤物将物理伤害的 {0}% 作为额外闪电伤害',
    'Minions deal {0}% of their Physical Damage as Extra Chaos Damage':
        '召唤物将其物理伤害的 {0}% 作为额外混沌伤害',
    'Minions deal {0}% of their Physical Damage as Extra Fire Damage':
        '召唤物将其物理伤害的 {0}% 作为额外火焰伤害',
    'Minions deal {0}% reduced Damage while Leeching Energy Shield':
        '召唤物偷取能量护盾时造成的伤害降低 {0}%',
    'Minions deal {0}% reduced Damage while Leeching Life':
        '召唤物偷取生命时造成的伤害降低 {0}%',
    'Minions deal {0}% reduced Damage while Leeching Mana':
        '召唤物偷取魔力时造成的伤害降低 {0}%',
    'Minions deal {0}% reduced Damage if they have Consumed a corpse Recently':
        '若召唤物最近消耗过尸体，其造成的伤害降低 {0}%',
    'Minions deal {0}% reduced Damage with Hits and Ailments  per Freeze, Shock or Ignite on Enemy':
        '敌人身上每有一个冻结、感电或点燃使召唤物的击中伤害与异常状态伤害降低 {0}%',
    'Minions deal {0}% reduced Damage with Hits and Ailments per Curse on Enemy':
        '敌人身上每层诅咒使召唤物的击中伤害与异常状态伤害降低 {0}%',
    'Minions deal {0}% reduced Melee Damage against Bleeding Enemies':
        '召唤物对流血敌人的近战伤害降低 {0}%',
    'Minions fire Projectiles from up to {0} points on each side of them':
        '召唤物从其两侧最多 {0} 个点发射投射物',
    'Minions fire {0} additional Projectile':
        '召唤物额外发射 {0} 个投射物',
    'Minions fire {0} additional Projectiles':
        '召唤物额外发射 {0} 个投射物',
    'Minions gain 1 Momentum when they Attack\nMinions gain 1 Momentum every {0} seconds while Channelling an Attack\nMinions lose all Momentum if they Move':
        '召唤物攻击时获得 1 层动量\n召唤物引导攻击时每 {0} 秒获得 1 层动量\n若召唤物移动则失去所有动量',
    'Minions gain Cruelty on Hit': '召唤物击中时获得残忍',
    'Minions gain a Frenzy Charge on Killing Blow against Enemies with at least 5 Poisons':
        '召唤物对身上至少有 5 层中毒的敌人造成致命一击时获得一个狂怒球',
    'Minions gain a Power Charge on Critical Strike':
        '召唤物暴击时获得一个暴击球',
    'Minions gain an Endurance Charge when they Stun an Enemy with a Melee Hit':
        '召唤物近战击中眩晕敌人时获得一个耐力球',
    'Minions gain {0} Life per Enemy they Hit':
        '召唤物每击中一个敌人回复 {0} 点生命',
    'Minions gain {0}% less Added Damage':
        '召唤物获得的附加伤害降低 {0}%',
    'Minions gain {0}% more Added Damage':
        '召唤物获得的附加伤害额外提高 {0}%',
    'Minions have Culling Strike': '召唤物拥有终结一击',
    'Minions have Point Blank': '召唤物拥有近距离射击',
    'Minions have an additional {0}% chance to Knock Enemies Back on Hit':
        '召唤物击中时额外有 {0}% 几率击退敌人',
    'Minions have {0:+d} metre to Radius of their Burning Effect':
        '召唤物燃烧效果半径增加 {0:+d} 米',
    'Minions have {0:+d} metres to Radius of their Burning Effect':
        '召唤物燃烧效果半径增加 {0:+d} 米',
    'Minions have {0:+d}% to Critical Strike Chance':
        '召唤物暴击率提高 {0:+d}%',
    'Minions have {0:+d}% to Critical Strike Multiplier':
        '召唤物暴击伤害倍率提高 {0:+d}%',
    'Minions have {0:+d}% to Critical Strike Multiplier against the Prey':
        '召唤物对猎物的暴击伤害倍率提高 {0:+d}%',
    'Minions have {0:d}% chance to Freeze Enemies which are Chilled':
        '召唤物有 {0:d}% 几率冻结被冰缓的敌人',
    'Minions have {0} additional Accuracy Rating':
        '召唤物额外拥有 {0} 点命中值',
    'Minions have {0} maximum Life':
        '召唤物拥有 {0} 点最大生命',
    'Minions have {0} to {1} added Cold Damage per Frenzy Charge':
        '每有一个狂怒球，召唤物拥有 {0} 到 {1} 点附加冰霜伤害',
    'Minions have {0}% chance to Blind enemies on hit':
        '召唤物击中有 {0}% 几率致盲敌人',
    'Minions have {0}% chance to Cover Enemies in Frost on Hit':
        '召唤物击中有 {0}% 几率使敌人覆霜',
    'Minions have {0}% chance to Freeze enemies':
        '召唤物有 {0}% 几率冻结敌人',
    'Minions have {0}% chance to Ignite enemies':
        '召唤物有 {0}% 几率点燃敌人',
    'Minions have {0}% chance to Knock Enemies Back with Hits at Close Range':
        '召唤物近距离击中有 {0}% 几率击退敌人',
    'Minions have {0}% chance to Poison on Hit':
        '召唤物击中有 {0}% 几率使敌人中毒',
    'Minions have {0}% chance to Shock enemies':
        '召唤物有 {0}% 几率感电敌人',
    'Minions have {0}% chance to cause Monsters to Flee when Hit':
        '召唤物被击中有 {0}% 几率使怪物逃跑',
    'Minions have {0}% chance to gain Onslaught for {1} seconds when they Hit a Unique Enemy':
        '召唤物击中传奇敌人时有 {0}% 几率获得持续 {1} 秒的猛攻',
    'Minions have {0}% chance to gain Onslaught for {2} seconds on\ndealing a Killing Blow':
        '召唤物造成致命一击时有 {0}% 几率获得持续 {2} 秒的猛攻',
    'Minions have {0}% chance to gain a Frenzy Charge on Killing Blow against Enemies with at least 5 Poisons':
        '召唤物对身上至少有 5 层中毒的敌人造成致命一击时有 {0}% 几率获得一个狂怒球',
    'Minions have {0}% chance to gain a Power Charge on Critical Strike':
        '召唤物暴击时有 {0}% 几率获得一个暴击球',
    'Minions have {0}% chance to gain a Power Charge on Killing Blow':
        '召唤物造成致命一击时有 {0}% 几率获得一个暴击球',
    'Minions have {0}% chance to inflict Cold Exposure on Hit':
        '召唤物击中有 {0}% 几率施加冰霜暴露',
    'Minions have {0}% chance to inflict Fire Exposure on Hit':
        '召唤物击中有 {0}% 几率施加火焰暴露',
    'Minions have {0}% chance to inflict Lightning Exposure on Hit':
        '召唤物击中有 {0}% 几率施加闪电暴露',
    'Minions have {0}% chance to inflict Withered on Hit':
        '召唤物击中有 {0}% 几率施加枯萎',
    'Minions have {0}% chance to refresh Duration of their granted Modifier by up to 5 seconds on Hitting a Rare or Unique Enemy':
        '召唤物击中稀有或传奇敌人时有 {0}% 几率将其授予的修正持续时间刷新最多 5 秒',
    'Minions have {0}% increased Accuracy Rating':
        '召唤物的命中值提高 {0}%',
    'Minions have {0}% increased Area of Effect':
        '召唤物的范围效果提高 {0}%',
    'Minions have {0}% increased Attack Speed':
        '召唤物的攻击速度提高 {0}%',
    'Minions have {0}% increased Attack Speed per Momentum':
        '每层动量使召唤物的攻击速度提高 {0}%',
    'Minions have {0}% increased Attack Speed when on Low Life':
        '召唤物处于低生命时攻击速度提高 {0}%',
    'Minions have {0}% increased Attack Speed while they have at least 20 Rage':
        '召唤物拥有至少 20 层怒火时攻击速度提高 {0}%',
    'Minions have {0}% increased Attack and Cast Speed':
        '召唤物的攻击与施法速度提高 {0}%',
    'Minions have {0}% increased Aura Area of Effect':
        '召唤物的光环范围效果提高 {0}%',
    'Minions have {0}% increased Blinding duration':
        '召唤物的致盲持续时间提高 {0}%',
    'Minions have {0}% increased Burning Damage':
        '召唤物造成的燃烧伤害提高 {0}%',
    'Minions have {0}% increased Cast Speed':
        '召唤物的施法速度提高 {0}%',
    'Minions have {0}% increased Cast Speed when on Low Life':
        '召唤物处于低生命时施法速度提高 {0}%',
    'Minions have {0}% increased Chill Duration on enemies':
        '召唤物对敌人的冰缓持续时间提高 {0}%',
    'Minions have {0}% increased Chill Effect':
        '召唤物的冰缓效果提高 {0}%',
    'Minions have {0}% increased Critical Strike Chance':
        '召唤物的暴击率提高 {0}%',
    'Minions have {0}% increased Critical Strike Chance against Blinded Enemies':
        '召唤物对致盲敌人的暴击率提高 {0}%',
    'Minions have {0}% increased Critical Strike Chance against the Prey':
        '召唤物对猎物的暴击率提高 {0}%',
    'Minions have {0}% increased Damage with Poison':
        '召唤物造成的中毒伤害提高 {0}%',
    'Minions have {0}% increased Duration':
        '召唤物的持续时间提高 {0}%',
    'Minions have {0}% increased Duration of Cruelty':
        '召唤物的残忍持续时间提高 {0}%',
    'Minions have {0}% increased Duration of Skills and Duration of Damaging Ailments':
        '召唤物的技能持续时间与伤害型异常状态持续时间提高 {0}%',
    'Minions have {0}% increased Effect of Lightning Ailments':
        '召唤物的闪电异常状态效果提高 {0}%',
    'Minions have {0}% increased Effect of non-Damaging Ailments on Enemies':
        '召唤物施加于敌人的非伤害型异常状态效果提高 {0}%',
    'Minions have {0}% increased Enemy Stun Threshold':
        '召唤物的敌人眩晕阈值提高 {0}%',
    'Minions have {0}% increased Freeze Duration on enemies':
        '召唤物对敌人的冻结持续时间提高 {0}%',
    'Minions have {0}% increased Ignite Duration on enemies':
        '召唤物对敌人的点燃持续时间提高 {0}%',
    'Minions have {0}% increased Knockback Distance':
        '召唤物的击退距离提高 {0}%',
    'Minions have {0}% increased Movement Speed':
        '召唤物的移动速度提高 {0}%',
    'Minions have {0}% increased Poison Duration':
        '召唤物的中毒持续时间提高 {0}%',
    'Minions have {0}% increased Projectile Speed':
        '召唤物的投射物速度提高 {0}%',
    'Minions have {0}% increased Shock Duration on enemies':
        '召唤物对敌人的感电持续时间提高 {0}%',
    'Minions have {0}% increased Shock Effect':
        '召唤物的感电效果提高 {0}%',
    'Minions have {0}% increased Stun Duration on enemies':
        '召唤物对敌人的眩晕持续时间提高 {0}%',
    'Minions have {0}% increased distance between Firing Points':
        '召唤物发射点之间的距离提高 {0}%',
    'Minions have {0}% increased effect of their Auras':
        '召唤物的光环效果提高 {0}%',
    'Minions have {0}% less Area of Effect':
        '召唤物的范围效果降低 {0}%',
    'Minions have {0}% less Attack Speed':
        '召唤物的攻击速度降低 {0}%',
    'Minions have {0}% less Cast Speed':
        '召唤物的施法速度降低 {0}%',
    'Minions have {0}% less Critical Strike Chance':
        '召唤物的暴击率降低 {0}%',
    'Minions have {0}% less Duration':
        '召唤物的持续时间降低 {0}%',
    'Minions have {0}% less Melee Attack Speed':
        '召唤物的近战攻击速度降低 {0}%',
    'Minions have {0}% less Melee Splash Area of Effect':
        '召唤物的近战溅射范围效果降低 {0}%',
    'Minions have {0}% less Projectile Attack Speed':
        '召唤物的投射物攻击速度降低 {0}%',
    'Minions have {0}% more Area of Effect':
        '召唤物的范围效果额外提高 {0}%',
    'Minions have {0}% more Attack Speed':
        '召唤物的攻击速度额外提高 {0}%',
    'Minions have {0}% more Cast Speed':
        '召唤物的施法速度额外提高 {0}%',
    'Minions have {0}% more Critical Strike Chance':
        '召唤物的暴击率额外提高 {0}%',
    'Minions have {0}% more Duration':
        '召唤物的持续时间额外提高 {0}%',
    'Minions have {0}% more Melee Attack Speed':
        '召唤物的近战攻击速度额外提高 {0}%',
    'Minions have {0}% more Melee Splash Area of Effect':
        '召唤物的近战溅射范围效果额外提高 {0}%',
    'Minions have {0}% more Projectile Attack Speed':
        '召唤物的投射物攻击速度额外提高 {0}%',
    'Minions have {0}% of Chaos Damage Leeched as Life':
        '召唤物将混沌伤害的 {0}% 偷取为生命',
    'Minions have {0}% reduced Accuracy Rating':
        '召唤物的命中值降低 {0}%',
    'Minions have {0}% reduced Area of Effect':
        '召唤物的范围效果降低 {0}%',
    'Minions have {0}% reduced Attack Speed':
        '召唤物的攻击速度降低 {0}%',
    'Minions have {0}% reduced Attack Speed per Momentum':
        '每层动量使召唤物的攻击速度降低 {0}%',
    'Minions have {0}% reduced Attack Speed when on Low Life':
        '召唤物处于低生命时攻击速度降低 {0}%',
    'Minions have {0}% reduced Attack and Cast Speed':
        '召唤物的攻击与施法速度降低 {0}%',
    'Minions have {0}% reduced Aura Area of Effect':
        '召唤物的光环范围效果降低 {0}%',
    'Minions have {0}% reduced Blinding duration':
        '召唤物的致盲持续时间降低 {0}%',
    'Minions have {0}% reduced Burning Damage':
        '召唤物造成的燃烧伤害降低 {0}%',
    'Minions have {0}% reduced Cast Speed':
        '召唤物的施法速度降低 {0}%',
    'Minions have {0}% reduced Cast Speed when on Low Life':
        '召唤物处于低生命时施法速度降低 {0}%',
    'Minions have {0}% reduced Chill Duration on enemies':
        '召唤物对敌人的冰缓持续时间降低 {0}%',
    'Minions have {0}% reduced Chill Effect':
        '召唤物的冰缓效果降低 {0}%',
    'Minions have {0}% reduced Critical Strike Chance':
        '召唤物的暴击率降低 {0}%',
    'Minions have {0}% reduced Critical Strike Chance against Blinded Enemies':
        '召唤物对致盲敌人的暴击率降低 {0}%',
    'Minions have {0}% reduced Critical Strike Chance against the Prey':
        '召唤物对猎物的暴击率降低 {0}%',
    'Minions have {0}% reduced Damage with Poison':
        '召唤物造成的中毒伤害降低 {0}%',
    'Minions have {0}% reduced Duration':
        '召唤物的持续时间降低 {0}%',
    'Minions have {0}% reduced Duration of Cruelty':
        '召唤物的残忍持续时间降低 {0}%',
    'Minions have {0}% reduced Duration of Skills and Damaging Ailments':
        '召唤物的技能持续时间与伤害型异常状态持续时间降低 {0}%',
    'Minions have {0}% reduced Effect of Lightning Ailments':
        '召唤物的闪电异常状态效果降低 {0}%',
    'Minions have {0}% reduced Effect of non-Damaging Ailments on Enemies':
        '召唤物施加于敌人的非伤害型异常状态效果降低 {0}%',
    'Minions have {0}% reduced Enemy Stun Threshold':
        '召唤物的敌人眩晕阈值降低 {0}%',
    'Minions have {0}% reduced Freeze Duration on enemies':
        '召唤物对敌人的冻结持续时间降低 {0}%',
    'Minions have {0}% reduced Ignite Duration on enemies':
        '召唤物对敌人的点燃持续时间降低 {0}%',
    'Minions have {0}% reduced Knockback Distance':
        '召唤物的击退距离降低 {0}%',
    'Minions have {0}% reduced Movement Speed':
        '召唤物的移动速度降低 {0}%',
    'Minions have {0}% reduced Poison Duration':
        '召唤物的中毒持续时间降低 {0}%',
    'Minions have {0}% reduced Projectile Speed':
        '召唤物的投射物速度降低 {0}%',
    'Minions have {0}% reduced Shock Duration on enemies':
        '召唤物对敌人的感电持续时间降低 {0}%',
    'Minions have {0}% reduced Shock Effect':
        '召唤物的感电效果降低 {0}%',
    'Minions have {0}% reduced Stun Duration on enemies':
        '召唤物对敌人的眩晕持续时间降低 {0}%',
    'Minions have {0}% reduced distance between Firing Points':
        '召唤物发射点之间的距离降低 {0}%',
    'Minions have {0}% reduced effect of their Auras':
        '召唤物的光环效果降低 {0}%',
    'Minions have {1}% chance to gain an Endurance Charge when they Stun an Enemy with a Melee Hit':
        '召唤物近战击中眩晕敌人时有 {1}% 几率获得一个耐力球',
    'Minions have {}% chance to Crush for 2 seconds on Hit':
        '召唤物击中有 {}% 几率使敌人粉碎 2 秒',
    'Minions inflict Cold Exposure on Hit':
        '召唤物击中时施加冰霜暴露',
    'Minions inflict Decay on Hit, dealing {0} Chaos Damage per second for 8 seconds':
        '召唤物击中时施加腐朽，在 8 秒内每秒造成 {0} 点混沌伤害',
    'Minions inflict Fire Exposure on Hit':
        '召唤物击中时施加火焰暴露',
    'Minions inflict Fire, Cold, and Lightning Exposure on Hit':
        '召唤物击中时同时施加火焰、冰霜与闪电暴露',
    'Minions inflict Lightning Exposure on Hit':
        '召唤物击中时施加闪电暴露',
    'Minions inflict Overpowered for a base Duration of {0} seconds when Their Hits are Blocked':
        '召唤物的击中遭格挡时施加基础持续 {0} 秒的压制',
    'Minions inflict Withered on Hit':
        '召唤物击中时施加枯萎',
    'Minions kill Normal and Magic Rarity Enemies that have {0}% Life or lower when Hit':
        '召唤物击中生命低于 {0}% 的普通与魔法稀有度敌人时将其击杀',
    'Minions knock Enemies Back on Hit':
        '召唤物击中时击退敌人',
    'Minions lose {0} Accuracy Rating':
        '召唤物失去 {0} 点命中值',
    'Minions lose {0} Life per Enemy they Hit':
        '召唤物每击中一个敌人失去 {0} 点生命',
    'Minions never deal Critical Strikes':
        '召唤物无法造成暴击',
    'Minions recover {0}% of Life on Hit':
        '召唤物击中时回复 {0}% 生命',
    'Minions take {0}% of their Maximum Life as Fire Damage per second':
        '召唤物每秒承受相当于其最大生命 {0}% 的火焰伤害',
    'Minions that Poison non-Poisoned Enemies inflict an additional Poison':
        '召唤物使未中毒的敌人中毒时额外施加一个中毒',
    'Minions that Poison non-Poisoned Enemies inflict {0} additional Poisons':
        '召唤物使未中毒的敌人中毒时额外施加 {0} 个中毒',
    'Minions throw up to 1 additional Mine':
        '召唤物最多额外投掷 1 个地雷',
    'Minions throw up to 1 additional Trap':
        '召唤物最多额外投掷 1 个陷阱',
    'Minions throw up to {0} additional Mines':
        '召唤物最多额外投掷 {0} 个地雷',
    'Minions throw up to {0} additional Traps':
        '召唤物最多额外投掷 {0} 个陷阱',
    "Minions' Attacks always Impale Enemies on Hit":
        '召唤物的攻击击中时始终穿刺敌人',
    "Minions' Attacks cause Bleeding":
        '召唤物的攻击造成流血',
    "Minions' Attacks deal {0} to {1} additional Physical Damage":
        '召唤物的攻击造成 {0} 到 {1} 点额外物理伤害',
    "Minions' Attacks have {0}% chance to Impale Enemies on Hit":
        '召唤物的攻击击中有 {0}% 几率穿刺敌人',
    "Minions' Attacks have {0}% chance to cause Bleeding":
        '召唤物的攻击有 {0}% 几率造成流血',
    "Minions' Attacks have {0}% increased Impale Effect":
        '召唤物的攻击穿刺效果提高 {0}%',
    "Minions' Attacks have {0}% reduced Impale Effect":
        '召唤物的攻击穿刺效果降低 {0}%',
    "Minions' Critical Strikes that inflict Bleeding also inflict Rupture":
        '召唤物造成流血的暴击也会施加破裂',
    "Minions' Hits can't be Evaded":
        '召唤物的击中无法被闪避',
    "Minions' Killing Blows Consume corpses to Recover {0} Life":
        '召唤物造成致命一击时消耗尸体回复 {0} 点生命',
    "Minions' Killing Blows Consume corpses to Recover {0} Life and {1} Mana":
        '召唤物造成致命一击时消耗尸体回复 {0} 点生命与 {1} 点魔力',
    "Minions' Killing Blows Consume corpses to Recover {1} Mana":
        '召唤物造成致命一击时消耗尸体回复 {1} 点魔力',
    "Minions' Level is equal to yours":
        '召唤物等级与你相同',
    "Minions' Level is equal to yours, up to a maximum of {0}":
        '召唤物等级与你相同，最高为 {0} 级',
    "Minions' Melee Hits Fortify":
        '召唤物的近战击中赋予护体',
    "Minions' Melee Hits have {0}% chance to Fortify":
        '召唤物的近战击中有 {0}% 几率赋予护体',
    "Minions' Projectiles Return to them":
        '召唤物的投射物返回召唤物',
    "Minions' Projectiles Split towards {0} additional targets":
        '召唤物的投射物朝额外 {0} 个目标分裂',
    "Minions' Projectiles deal {0}% increased Damage with Hits to nearby Enemies":
        '召唤物的投射物对附近敌人的击中伤害提高 {0}%',
    "Minions' Projectiles deal {0}% less Damage with Hits and Ailments while Returning":
        '召唤物的投射物返回时击中与异常状态伤害降低 {0}%',
    "Minions' Projectiles deal {0}% more Damage with Hits and Ailments while Returning":
        '召唤物的投射物返回时击中与异常状态伤害额外提高 {0}%',
    "Minions' Projectiles deal {0}% reduced Damage with Hits to nearby Enemies":
        '召唤物的投射物对附近敌人的击中伤害降低 {0}%',
    "Minions' Projectiles have {0}% chance to Return to you an additional Time":
        '召唤物的投射物有 {0}% 几率额外返回你一次',
    "Minions' Projectiles have {1}% chance to Return to them":
        '召唤物的投射物有 {1}% 几率返回召唤物',
    "Minions' Projectiles that have Pierced deal {0}% increased Damage":
        '召唤物已穿透的投射物造成的伤害提高 {0}%',
    "Minions' Projectiles that have Pierced deal {0}% reduced Damage":
        '召唤物已穿透的投射物造成的伤害降低 {0}%',
    "Minions' Returning Projectiles Pierce all Targets":
        '召唤物返回的投射物穿透所有目标',
    "Minions' Skills Chain {0:+d} Times":
        '召唤物的技能连锁次数增加 {0:+d} 次',
    "Minions' Skills Cost Life instead of Mana":
        '召唤物的技能消耗生命代替魔力',
    "Minions' Skills Reserve Life instead of Mana":
        '召唤物的技能保留生命代替魔力',
    "Minions' Skills deal {0}% less Damage for each Ignite inflicted with that Skill Recently, up to a maximum of {1}%":
        '最近每使用该技能施加一个点燃，召唤物技能造成的伤害降低 {0}%，最多 {1}%',
    "Minions' Skills deal {0}% less Damage with Ignite for each Ignite inflicted with that Skill Recently":
        '最近每使用该技能施加一个点燃，召唤物技能造成的点燃伤害降低 {0}%',
    "Minions' Skills deal {0}% more Damage for each Ignite inflicted with that Skill Recently":
        '最近每使用该技能施加一个点燃，召唤物技能造成的伤害额外提高 {0}%',
    "Minions' Skills deal {0}% more Damage with Ignite for each Ignite inflicted with that Skill Recently, up to a maximum of {1}%":
        '最近每使用该技能施加一个点燃，召唤物技能造成的点燃伤害额外提高 {0}%，最多 {1}%',
    "Minions' Skills have {0:+d}% to Critical Strike Multiplier per Power Charge when used by Traps":
        '地雷使用时每有一个暴击球，召唤物技能的暴击伤害倍率提高 {0:+d}%',
    "Minions' Skills have {0}% increased Critical Strike Chance per Power Charge if used by Mines":
        '若由地雷使用，每有一个暴击球召唤物技能的暴击率提高 {0}%',
    "Minions' Skills have {0}% reduced Critical Strike Chance per Power Charge if used by Mines":
        '若由地雷使用，每有一个暴击球召唤物技能的暴击率降低 {0}%',
    "Minions's Attacks deal {0}% more Damage with Bleeding and Poison caused by Projectile Hits":
        '召唤物的攻击使投射物击中造成的流血与中毒伤害额外提高 {0}%',
    'Modifiers to Claw Critical Strike Chance also apply to Minions':
        '对爪类暴击率的修正同样作用于召唤物',
    'Modifiers to Claw Critical Strike Multiplier also apply to Minions':
        '对爪类暴击伤害倍率的修正同样作用于召唤物',
    'Projectiles Fired by Minions Cannot Pierce Enemies':
        '召唤物发射的投射物无法穿透敌人',
    'Projectiles Fired by Minions Pierce all Targets within {0} metre':
        '召唤物发射的投射物穿透 {0} 米内的所有目标',
    'Projectiles Fired by Minions Pierce all Targets within {0} metres':
        '召唤物发射的投射物穿透 {0} 米内的所有目标',
    'Projectiles Fired by Minions have {0}% chance not to Pierce Enemies':
        '召唤物发射的投射物有 {0}% 几率不穿透敌人',
    'Projectiles Fired by Minions have {0}% increased Projectile spread':
        '召唤物发射的投射物扩散范围提高 {0}%',
    'Projectiles Fired by Minions have {0}% reduced Projectile spread':
        '召唤物发射的投射物扩散范围降低 {0}%',
    'Reapers cause your Non-Reaper Minions to deal {0}% less Damage':
        '收割者使你的非收割者召唤物造成的伤害降低 {0}%',
    'Reapers cause your Non-Reaper Minions to deal {0}% more Damage':
        '收割者使你的非收割者召唤物造成的伤害额外提高 {0}%',
    'Reapers cause your Non-Reaper Minions to have {0}% less Maximum Life':
        '收割者使你的非收割者召唤物的最大生命降低 {0}%',
    'Reapers cause your Non-Reaper Minions to have {0}% more Maximum Life':
        '收割者使你的非收割者召唤物的最大生命额外提高 {0}%',
    'Shock enemies when they are Chilled by Hits from Minions, increasing Damage taken by Chill Effect':
        '当敌人被召唤物的击中冰缓时感电它们，按冰缓效果提高受到的伤害',
    'Summon a Phantasm when Non-Phantasm Minions Hit a Rare or Unique Enemy':
        '非幻影召唤物击中稀有或传奇敌人时召唤一个幻影',
    'Summon a Phantasm when Non-Phantasm Minions deal a Killing Blow':
        '非幻影召唤物造成致命一击时召唤一个幻影',
    'Targets take {0}% less Damage from Bleeding per Rupture on them from Minions':
        '目标身上每层由召唤物造成的破裂使其受到的流血伤害降低 {0}%',
    'Targets take {0}% more Damage from Bleeding per Rupture on them from Minions':
        '目标身上每层由召唤物造成的破裂使其受到的流血伤害提高 {0}%',
    'This Skill and Minions Spend Life instead of Mana for Skill Effects':
        '此技能与召唤物消耗生命代替魔力来产生技能效果',
    'This Skill and Minions gain a Frenzy Charge when a Mine is Detonated targeting an Enemy':
        '地雷以敌人为目标引爆时此技能与召唤物获得一个狂怒球',
    'This Skill and Minions gain a Power Charge when a Mine is Detonated targeting an Enemy':
        '地雷以敌人为目标引爆时此技能与召唤物获得一个暴击球',
    'This Skill and Minions gain a Power Charge when your Trap is triggered by an Enemy':
        '你的陷阱被敌人触发时此技能与召唤物获得一个暴击球',
    'This Skill and Minions have gain a Frenzy Charge when your Trap is triggered by an Enemy':
        '你的陷阱被敌人触发时此技能与召唤物获得一个狂怒球',
    'This Skill and Minions have {0}% chance to gain a Frenzy Charge when a Mine is Detonated targeting an Enemy':
        '地雷以敌人为目标引爆时此技能与召唤物有 {0}% 几率获得一个狂怒球',
    'This Skill and Minions have {0}% chance to gain a Frenzy Charge when your Trap is triggered by an Enemy':
        '你的陷阱被敌人触发时此技能与召唤物有 {0}% 几率获得一个狂怒球',
    'This Skill and Minions have {0}% chance to gain a Power Charge when a Mine is Detonated targeting an Enemy':
        '地雷以敌人为目标引爆时此技能与召唤物有 {0}% 几率获得一个暴击球',
    'This Skill and Minions have {0}% chance to gain a Power Charge when your Trap is triggered by an Enemy':
        '你的陷阱被敌人触发时此技能与召唤物有 {0}% 几率获得一个暴击球',
    'This Skill and Minions have {0}% increased Mine Throwing Speed':
        '此技能与召唤物的地雷投掷速度提高 {0}%',
    'This Skill and Minions have {0}% increased Mine Throwing Speed per Frenzy Charge':
        '每有一个狂怒球，此技能与召唤物的地雷投掷速度提高 {0}%',
    'This Skill and Minions have {0}% increased Trap Throwing Speed per Frenzy Charge':
        '每有一个狂怒球，此技能与召唤物的陷阱投掷速度提高 {0}%',
    'This Skill and Minions have {0}% reduced Mine Throwing Speed':
        '此技能与召唤物的地雷投掷速度降低 {0}%',
    'This Skill and Minions have {0}% reduced Mine Throwing Speed per Frenzy Charge':
        '每有一个狂怒球，此技能与召唤物的地雷投掷速度降低 {0}%',
    'This Skill and Minions have {0}% reduced Trap Throwing Speed per Frenzy Charge':
        '每有一个狂怒球，此技能与召唤物的陷阱投掷速度降低 {0}%',
    'This Skill has {0}% increased Critical Strike Chance per Inspiration Charge':
        '每有一个灵感球，此技能的暴击率提高 {0}%',
    'This Skill has {0}% less Elemental Damage per Inspiration Charge':
        '每有一个灵感球，此技能的元素伤害降低 {0}%',
    'This Skill has {0}% more Elemental Damage per Inspiration Charge':
        '每有一个灵感球，此技能的元素伤害额外提高 {0}%',
    'This Skill has {0}% reduced Critical Strike Chance per Inspiration Charge':
        '每有一个灵感球，此技能的暴击率降低 {0}%',
    'Traps are thrown randomly': '陷阱随机投掷',
    'When Minions reach {2} Momentum, they lose all Momentum and gain Swiftness for a Base Duration of {0} seconds':
        '当召唤物达到 {2} 层动量时，失去所有动量并获得基础持续 {0} 秒的迅捷',
    'Withered inflicted by Minions has a base duration of {0} second':
        '由召唤物施加的枯萎基础持续时间为 {0} 秒',
    'Withered inflicted by Minions has a base duration of {0} seconds':
        '由召唤物施加的枯萎基础持续时间为 {0} 秒',
    '{0:+d} to maximum number of Animated Weapons':
        '活化武器数量上限增加 {0:+d}',
    '{0:+d}% to Rarity of Items Dropped by enemies Slain by Minions':
        '被召唤物击杀的敌人掉落物品稀有度提高 {0:+d}%',
    '{0}% chance to Summon a Phantasm when Non-Phantasm Minions Hit a Rare or Unique Enemy':
        '非幻影召唤物击中稀有或传奇敌人时有 {0}% 几率召唤一个幻影',
    '{0}% chance to Summon a Phantasm when Non-Phantasm Minions deal a Killing Blow':
        '非幻影召唤物造成致命一击时有 {0}% 几率召唤一个幻影',
    '{0}% chance to gain a Rampage Kill when Minions Hit a Rare or Unique Enemy':
        '召唤物击中稀有或传奇敌人时有 {0}% 几率获得一次狂暴击杀',
    '{0}% increased Duration of Ailments inflicted by Minions':
        '召唤物施加的异常状态持续时间提高 {0}%',
    '{0}% increased Effect of Cruelty granted by Minions':
        '召唤物授予的残忍效果提高 {0}%',
    '{0}% increased Effect of Shocks Minions inflict with Critical Strikes':
        '召唤物暴击施加的感电效果提高 {0}%',
    '{0}% increased Mine Throwing Speed':
        '地雷投掷速度提高 {0}%',
    '{0}% increased Quantity of Items Dropped by enemies Slain by Minions':
        '被召唤物击杀的敌人掉落物品数量提高 {0}%',
    '{0}% increased Trap Throwing Speed':
        '陷阱投掷速度提高 {0}%',
    '{0}% less Duration of Ailments inflicted by Minions':
        '召唤物施加的异常状态持续时间降低 {0}%',
    '{0}% more Duration of Ailments inflicted by Minions':
        '召唤物施加的异常状态持续时间额外提高 {0}%',
    '{0}% of Minion Cold Damage Converted to Fire Damage':
        '召唤物冰霜伤害的 {0}% 转化为火焰伤害',
    '{0}% reduced Duration of Ailments inflicted by Minions':
        '召唤物施加的异常状态持续时间降低 {0}%',
    '{0}% reduced Effect of Cruelty granted by Minions':
        '召唤物授予的残忍效果降低 {0}%',
    '{0}% reduced Effect of Shocks Minions inflict with Critical Strikes':
        '召唤物暴击施加的感电效果降低 {0}%',
    '{0}% reduced Mine Throwing Speed':
        '地雷投掷速度降低 {0}%',
    '{0}% reduced Quantity of Items Dropped by enemies Slain by Minions':
        '被召唤物击杀的敌人掉落物品数量降低 {0}%',
    '{0}% reduced Trap Throwing Speed':
        '陷阱投掷速度降低 {0}%',
    'Summons {0} Arbalist': '召唤 {0} 名弩手',
    'Summons {0} Arbalists': '召唤 {0} 名弩手',
    'Summons {0} Skeleton Archer': '召唤 {0} 名骷髅弓手',
    'Summons {0} Skeleton Archers': '召唤 {0} 名骷髅弓手',
    'Summons {0} Skeleton General': '召唤 {0} 名骷髅将军',
    'Summons {0} Skeleton Generals': '召唤 {0} 名骷髅将军',
    'Summons {0} Skeleton Mage': '召唤 {0} 名骷髅法师',
    'Summons {0} Skeleton Mages': '召唤 {0} 名骷髅法师',
    'Summons {0} Skeleton Soldiers': '召唤 {0} 名骷髅战士',
    'Summons {0} Skeleton Warrior': '召唤 {0} 名骷髅战士',
    'Summons {0} Skeleton Warriors': '召唤 {0} 名骷髅战士',
    'Summons {1} Skeleton Soldiers': '召唤 {1} 名骷髅战士',
    'Summons {1} Skeleton Warrior': '召唤 {1} 名骷髅战士',
    'Summons {1} Skeleton Warriors': '召唤 {1} 名骷髅战士',
    'Maximum {0} Animated Weapon': '最多 {0} 个活化武器',
    'Maximum {0} Animated Weapons': '最多 {0} 个活化武器',
    'Maximum {0} Raised Spectre': '最多 {0} 个复活的幽魂',
    'Maximum {0} Raised Spectres': '最多 {0} 个复活的幽魂',
    'Maximum {0} Raised Spiders': '最多 {0} 只复活的蜘蛛',
    'Maximum {0} Raised Zombie': '最多 {0} 个复活的僵尸',
    'Maximum {0} Raised Zombies': '最多 {0} 个复活的僵尸',
    'Maximum {0} Summoned Bestial Minion': '最多 {0} 个召唤的野兽召唤物',
    'Maximum {0} Summoned Golem': '最多 {0} 个召唤的魔像',
    'Maximum {0} Summoned Golems': '最多 {0} 个召唤的魔像',
    'Maximum {0} Summoned Raging Spirit': '最多 {0} 个召唤的狂怒之灵',
    'Maximum {0} Summoned Raging Spirits': '最多 {0} 个召唤的狂怒之灵',
    'Maximum {0} Summoned Skeleton': '最多 {0} 个召唤的骷髅',
    'Maximum {0} Summoned Skeletons': '最多 {0} 个召唤的骷髅',
    'Maximum {0} Summoned Spectral Tiger': '最多 {0} 只召唤的幽灵虎',
    'Maximum {0} Summoned Spectral Tigers': '最多 {0} 只召唤的幽灵虎',
    'Maximum {0} Summoned Spectral Wolf': '最多 {0} 只召唤的幽灵狼',
    'Maximum {0} Summoned Spectral Wolves': '最多 {0} 只召唤的幽灵狼',
}


def main():
    templates = read_templates()
    missing_ph = []
    rows = []
    for en in templates:
        zh = MINION_SKILL_ZH.get(en) or auto_translate(en)
        if not zh:
            raise SystemExit('未翻译模板: %r' % en)
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            missing_ph.append((en, zh))
        rows.append((en, zh))
    if missing_ph:
        print('占位符不一致 %d 条:' % len(missing_ph))
        for en, zh in missing_ph[:60]:
            print('  EN:', repr(en))
            print('  ZH:', repr(zh))
        raise SystemExit(1)
    residue = [en for en, zh in rows if re.search(r'[A-Za-z]{3,}', zh)]
    if residue:
        print('英文残留 %d 条:' % len(residue))
        for en in residue[:60]:
            print(' ', en)
        raise SystemExit(1)
    # 本模块译文按本 scope 语境逐条润色，覆盖其它模块的同 key 旧译文
    fresh = rows
    print('模板 %d 条，全部写入（含覆盖同 key 旧译文）' % len(rows))
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/Data/StatDescriptions/minion_skill_stat_descriptions.lua 的中文模板\n')
        f.write('-- 由 tools/add_minion_skill_stat_descriptions.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in fresh:
            f.write('\t[%s] = %s,\n' % (engine.lua_quote(en) if hasattr(engine, 'lua_quote') else '"' + en.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"',
                                        '"' + zh.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'))
        f.write('}\n\nreturn M\n')
    print('已写入', OUT)


if __name__ == '__main__':
    main()
