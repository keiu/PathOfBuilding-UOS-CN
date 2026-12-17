#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为 Unique 装备专属词缀（StatDescriptions 与数字归一化都未覆盖的）生成词典模块。

策略：
  1. 收集所有词典模块作为术语来源（技能名、辅助名、属性术语）。
  2. 对结构化词缀（"Socketed Gems are Supported by Level N X Support"、
     "Grants Level N X"、"Variant: X"）用规则 + 技能名映射生成。
  3. 其余用增强的句式规则 + TERMS 术语表翻译。
  4. 只保留「无英文残留」且「字体覆盖」的译文；其余跳过保持英文原文
     （PoB 对这些不支持计算的词缀本来就显示英文，跳过不会更差）。

输出：src/Modules/I18n/zh_CN/unique_mods.lua
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import add_stat_descriptions as engine

I18N_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')
OUT = os.path.join(I18N_DIR, 'unique_mods.lua')
SRC_JSON = os.path.join(ROOT, 'tools', 'data', 'unique_mods_to_translate.json')
BBD_LUA = os.path.join(ROOT, 'src', 'Data', 'Uniques', 'Special', 'BoundByDestiny.lua')
FORBIDDEN_JSON = os.path.join(ROOT, 'tools', 'data', 'forbidden_notables.json')
WATCHERS_JSON = os.path.join(ROOT, 'tools', 'data', 'watchers_eye_variants.json')
IMPOSSIBLE_JSON = os.path.join(ROOT, 'tools', 'data', 'impossible_escape_keystones.json')
TGF = os.path.join(ROOT, 'runtime', 'SimpleGraphic', 'Fonts', 'Liberation Sans.tgf')

JEWEL_CLASS_ZH = {
    'Duelist': '决斗者', 'Marauder': '野蛮人', 'Ranger': '游侠',
    'Shadow': '暗影刺客', 'Templar': '圣堂武僧', 'Witch': '女巫',
    'Scion': '贵族',
}


def load_all_dict():
    d = {}
    for fn in sorted(os.listdir(I18N_DIR)):
        if not fn.endswith('.lua'):
            continue
        s = open(os.path.join(I18N_DIR, fn), encoding='utf-8').read()
        for k, v in re.findall(r'\["((?:[^"\\]|\\.)*)"\] = "((?:[^"\\]|\\.)*)"', s):
            k = k.replace('\\"', '"').replace('\\\\', '\\')
            v = v.replace('\\"', '"').replace('\\\\', '\\')
            d[k] = v
    return d


def font_chars():
    s = open(TGF, encoding='utf-8', errors='ignore').read()
    return set(int(x, 16) for x in re.findall(r'U\+([0-9A-Fa-f]{4})', s))


def lua_escape(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')


# ---- 结构化词缀的规则翻译 ----
def trans_supported(m, D):
    """Socketed Gems are Supported by Level N X Support"""
    mm = re.match(r'^Socketed Gems are Supported by Level (\d+) (.+) Support$', m)
    if not mm:
        return None
    lvl, name = mm.group(1), mm.group(2)
    zh = D.get(name + ' Support') or D.get(name)
    if not zh:
        return None
    zh = zh.replace('（辅）', '').replace('(辅)', '')
    return '插槽中的宝石被 %s 级的%s辅助' % (lvl, zh)


def trans_grants_level(m, D):
    """Grants Level N X"""
    mm = re.match(r'^Grants Level (\d+) (.+)$', m)
    if not mm:
        return None
    lvl, name = mm.group(1), mm.group(2)
    zh = D.get(name)
    if not zh:
        return None
    return '赋予 %s 级%s' % (lvl, zh)


def trans_grants_summon(m, D):
    """Grants Summon [Greater] Harbinger of X"""
    mm = re.match(r'^Grants Summon (Greater )?Harbinger of (.+)$', m)
    if not mm:
        return None
    greater, name = mm.group(1), mm.group(2)
    name_map = {
        'Brutality': '残暴', 'Directions': '指引', 'Focus': '专注',
        'Storms': '风暴', 'Time': '时间', 'the Arcane': '奥术',
    }
    nzh = name_map.get(name)
    if not nzh:
        return None
    prefix = '高等' if greater else ''
    return '赋予召唤%s先驱之%s' % (prefix, nzh)


def trans_variant(m):
    mm = re.match(r'^Variant: (.+)$', m)
    if not mm:
        return None
    name = mm.group(1)
    vmap = {
        'Current': '当前版本', 'Pre 3.26.0': '3.26.0 之前',
        'Blind': '致盲', 'Crushed': '碾压', 'Quantity': '数量',
        'Skill Effect Duration': '技能效果持续时间', 'Cooldown Recovery': '冷却回复',
        'Curse Effect': '诅咒效果', 'Malediction': '恶咒', 'Aura Effect': '光环效果',
        'Additional Projectile': '额外投射物', 'Minimum Charges': '最低充能',
        'Mana Cost + Reservation': '魔力消耗与保留', '+2 Gems': '+2 宝石',
        # Bound by Destiny（命运相连）变体
        'Crusader 2: Consecrated Ground Stationary': '圣战者 2：静止时产生奉献地面',
        'Crusader 2: Percentage Intelligence': '圣战者 2：智慧加成',
        'Crusader 2: Unaffected By Shock': '圣战者 2：不受感电影响',
        'Elder 2: Maximum Life Increase Percent': '裂界者 2：生命上限提高',
        'Elder 2: Nearby Enemies Are Unnerved': '裂界者 2：附近敌人被恐惧',
        'Elder 2: Phys ES Leech ': '裂界者 2：物理伤害偷取为能量护盾',
        'Hunter 2: Additional Pierce': '狩猎者 2：额外穿透',
        'Hunter 2: Regenerate Life Over 1 Second': '狩猎者 2：在 1 秒内回复生命',
        'Hunter 2: Unaffected By Poison': '狩猎者 2：不受中毒影响',
        'Redeemer 2: Nearby Enemies Are Blinded': '救赎者 2：附近敌人被致盲',
        'Redeemer 2: Percentage Dexterity': '救赎者 2：敏捷加成',
        'Redeemer 2: Unaffected By Chill': '救赎者 2：不受冰缓影响',
        'Shaper 2: Ele ES Leech ': '塑界者 2：元素伤害偷取为能量护盾',
        'Shaper 2: Global Cooldown Recovery': '塑界者 2：冷却回复速度',
        'Shaper 2: Maximum Mana Increase Percent': '塑界者 2：魔力上限提高',
        'Warlord 2: Nearby Enemies Are Intimidated': '督军 2：附近敌人被威吓',
        'Warlord 2: Percentage Strength': '督军 2：力量加成',
        'Warlord 2: Unaffected By Ignite': '督军 2：不受点燃影响',
        'Crusader 4: Maximum Lightning Resistance': '圣战者 4：闪电抗性上限',
        'Crusader 4: Phys Damage Taken As Lightning Percent': '圣战者 4：受到物理伤害转化为闪电伤害',
        'Crusader 4: Power Charge On Hit': '圣战者 4：击中时获得暴击球',
        'Elder 4: Additional Crit Strike Chance With Attacks': '裂界者 4：攻击暴击几率加成',
        'Elder 4: Maximum Block Chance': '裂界者 4：最大攻击伤害格挡几率',
        'Elder 4: Phys Reflect Immune': '裂界者 4：不受反射物理伤害',
        'Hunter 4: Ele Damage Taken As Chaos': '狩猎者 4：受到元素伤害转化为混沌伤害',
        'Hunter 4: Maximum Chaos Resistance': '狩猎者 4：混沌抗性上限',
        'Hunter 4: Movement Speed': '狩猎者 4：移动速度',
        'Redeemer 4: Frenzy Charge On Hit Chance': '救赎者 4：击中时获得狂怒球几率',
        'Redeemer 4: Maximum Cold Resist': '救赎者 4：冰霜抗性上限',
        'Redeemer 4: Phys Damage Taken As Cold': '救赎者 4：受到物理伤害转化为冰霜伤害',
        'Shaper 4: Additional Crit Strike Chance With Spells': '塑界者 4：法术暴击几率加成',
        'Shaper 4: Ele Reflect Immune': '塑界者 4：不受反射元素伤害',
        'Shaper 4: Maximum Spell Block Chance': '塑界者 4：最大法术伤害格挡几率',
        'Warlord 4: Endurance Charge If Hit Recently': '督军 4：近期被击中时获得耐力球',
        'Warlord 4: Maximum Fire Resist': '督军 4：火焰抗性上限',
        'Warlord 4: Phys Damage Taken As Fire Percent': '督军 4：受到物理伤害转化为火焰伤害',
        'Crusader 6: Global Lightning Gem Level': '圣战者 6：所有闪电技能宝石等级',
        'Crusader 6: Inc Maximum Power Charges': '圣战者 6：暴击球数量上限提高',
        'Crusader 6: Phys Damage Prevented As ES Regen': '圣战者 6：近期阻挡的物理伤害再生为能量护盾',
        'Elder 6: Cannot Be Stunned': '裂界者 6：无法被晕眩',
        'Elder 6: Global Phys Gem Level': '裂界者 6：所有物理技能宝石等级',
        'Elder 6: Percentage All Attributes': '裂界者 6：全属性加成',
        'Hunter 6: Additional Curse On Enemies': '狩猎者 6：额外施加一个诅咒',
        'Hunter 6: Additional Projectile': '狩猎者 6：额外投射物',
        'Hunter 6: Global Chaos Gem Level': '狩猎者 6：所有混沌技能宝石等级',
        'Redeemer 6: Cannot Be Frozen': '救赎者 6：无法被冻结',
        'Redeemer 6: Global Cold Gem Level': '救赎者 6：所有冰霜技能宝石等级',
        'Redeemer 6: Maximum Frenzy Charges': '救赎者 6：狂怒球数量上限',
        'Shaper 6: Global Support Gem Level': '塑界者 6：所有非卓越辅助宝石等级',
        'Shaper 6: Maximum Ele Resistance': '塑界者 6：所有元素抗性上限',
        'Shaper 6: Phys Added As Each Element': '塑界者 6：物理伤害附加为每种元素伤害',
        'Warlord 6: Fortify On Melee Hit': '督军 6：近战击中获得护体',
        'Warlord 6: Global Fire Gem Level': '督军 6：所有火焰技能宝石等级',
        'Warlord 6: Maximum Endurance Charges': '督军 6：耐力球数量上限',
    }
    zh = vmap.get(name)
    return zh if zh else None


def bound_by_destiny_variants():
    """复刻 Generated.lua 生成命运相连变体名，确保下拉框与 tooltip 都能命中词典。"""
    src = open(BBD_LUA, encoding='utf-8').read()
    rows = re.findall(r'\["([^"]+)"\]\s*=\s*\{\s*type = "([^"]+)"', src)
    out = []
    for ident, mod_type in rows:
        head = re.sub(r'(\d+)([A-Za-z]+)',
                      lambda m: m.group(2) + ' ' + m.group(1) + ':', mod_type)
        name = ident
        for en, short in (('Increased', 'Inc'), ('Reduced', 'Red.'), ('Critical', 'Crit'),
                          ('Physical', 'Phys'), ('Elemental', 'Ele'),
                          ('Multiplier', 'Mult'), ('EnergyShield', 'ES')):
            name = name.replace(en, short)
        pos = name.find(mod_type)
        if pos >= 0:
            name = name[:pos]
        name = name.replace('New', '')
        name = re.sub(r'[A-Z0-9]', lambda m: ' ' + m.group(0), name)
        name = name.replace('_', '').replace('E S', 'ES')
        name = name.replace('Velocity', 'Speed').replace('Permyriad', '')
        out.append('Variant: ' + head + name)
    return out


def jewel_variant_rows():
    """禁断之火/肉、守望之眼的变体名（下拉框与 tooltip 两套 key）。

    禁断珠宝的天赋名优先取腾讯国服天赋树缓存（tools/data/qq_tree_names.json），
    由 tools/data/forbidden_notables.json 固化；守望之眼按 poedb 中文页逐条校对。
    """
    rows = []
    if os.path.exists(FORBIDDEN_JSON):
        by_class = json.load(open(FORBIDDEN_JSON, encoding='utf-8'))
        for cls, entries in by_class.items():
            class_zh = JEWEL_CLASS_ZH.get(cls, cls)
            for en, zh in entries.items():
                key = 'Variant: (%s) %s' % (cls, en)
                val = '（%s）%s' % (class_zh, zh)
                rows.extend(((key, val), (key[len('Variant: '):], val)))
    if os.path.exists(WATCHERS_JSON):
        variants = json.load(open(WATCHERS_JSON, encoding='utf-8'))
        for key, zh in variants.items():
            rows.extend((('Variant: ' + key, zh), (key, zh)))
    return rows


def impossible_escape_rows():
    """无所遁形：每个关键天赋变体的 tooltip 整句。

    天赋名取腾讯国服官方天赋树缓存（tools/data/qq_tree_names.json），
    由 tools/data/impossible_escape_keystones.json 固化；句式取 cn 目录
    statDescriptions.csv 的官方写法「范围内的天赋技能无需连接到你的天赋树即可配置」。
    """
    if not os.path.exists(IMPOSSIBLE_JSON):
        return []
    names = json.load(open(IMPOSSIBLE_JSON, encoding='utf-8'))
    return [(
        'Passive Skills in radius of %s can be allocated without being connected to your tree' % en,
        '%s范围内的天赋技能无需连接到你的天赋树即可配置' % zh,
    ) for en, zh in names.items()]


def main():
    D = load_all_dict()
    have = font_chars()
    items = json.load(open(SRC_JSON, encoding='utf-8')) if os.path.exists(SRC_JSON) else []
    items.extend(bound_by_destiny_variants())
    extra = jewel_variant_rows()
    extra.extend(impossible_escape_rows())

    # 只用结构化规则翻译（Grants Level / Supported by / Variant / Harbinger），
    # 这些译文质量可靠。其余长句机翻生硬，反而误导，保持英文原文由 PoB 展示。
    rows = []
    for m in items:
        zh = (trans_variant(m) or trans_supported(m, D) or
              trans_grants_level(m, D) or trans_grants_summon(m, D))
        if not zh:
            continue
        if re.search(r'[A-Za-z]{3,}', zh):
            continue
        if any(ord(c) >= 0x80 and ord(c) not in have for c in zh):
            continue
        rows.append((m, zh))
        # 变体下拉框里 PoB 会剥掉 "Variant: " 前缀，因此两个 key 都要收录。
        if m.startswith('Variant: '):
            rows.append((m[len('Variant: '):], zh))

    for en, zh in extra:
        if re.search(r'[A-Za-z]{3,}', zh):
            continue
        if any(ord(c) >= 0x80 and ord(c) not in have for c in zh):
            continue
        rows.append((en, zh))

    rows.sort(key=lambda x: x[0])
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('-- Unique 装备专属词缀（StatDescriptions 与数字归一化未覆盖的）\n')
        f.write('-- 由 tools/add_unique_mods.py 生成；仅收录结构化、可可靠翻译的条目\n')
        f.write('--（Grants Level / Supported by / Variant / Harbinger）\n')
        f.write('return {\n')
        for en, zh in rows:
            f.write('\t["%s"] = "%s",\n' % (lua_escape(en), lua_escape(zh)))
        f.write('}\n')
    print('生成 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
