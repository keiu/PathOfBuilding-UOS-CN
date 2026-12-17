# -*- coding: utf-8 -*-
"""
翻译 src/TreeData/3_30/tree.lua 的 ["nodes"].name（天赋节点名称）。

译名来源：国服官方天赋树 https://poe.game.qq.com/fullscreen-passive-skill-tree
按节点 ID 对照国服 passiveSkillTreeData.nodes[].name，提取 1850 条官方译名，
保存于 tools/data/qq_tree_names.json。剩余 78 条（Mastery/职业/血统/新节点）
由 MANUAL_NAMES 补齐。

生成的词典模块：src/Modules/I18n/zh_CN/tree_names.lua

运行：python tools/add_tree_names.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'TreeData', '3_30', 'tree.lua')
QQ_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'qq_tree_names.json')
OUT = os.path.join(DICT_DIR, 'tree_names.lua')

# 国服译名中的缺字替换为字体已覆盖的同义字，避免重新生成字体
QQ_FIXES = {
    'Adjacent Animosity': '邻近之恨',
    'Armour and Energy Shield, Shrine Buff Effect': '护甲和能量护盾，神殿增益效果',
    'Avidity': '熟练',
    'Bodyguards': '护卫',
    'Brewed for Potency': '力量提取',
    'Brinkmanship': '牵制',
    'Cold to the Core': '冻彻心神',
    'Cooked Alive': '汤锅',
    'Corpse Life': '灵棺生命',
    'Corpse Pact': '灵棺契约',
    'Creeping Lobotomy': '惊惧切除',
    'Damage if Consumed a Corpse': '消耗灵棺伤害',
    "Doedre's Gluttony": '德瑞的贪食',
    'Essence Extraction': '精华提取',
    'Feasting Fiends': '贪食群魔',
    'Finesse': '熟练',
    'Hired Killer': '生命采集',
    'Hulking Corpses': '肿胀灵棺',
    'Lead By Example': '循迹而行',
    'Lord of Drought': '旱灾之灵',
    'Loyal Bodyguard': '忠诚护卫',
    'Militarism': '好战成性',
    'Persistence': '坚持不懈',
    'Practised Reapplication': '熟练涂抹',
    'Precise Retaliation': '有仇必报',
    'Priest of Yaomac': '妖马克的祭司',
    'Prism Weave': '光彩交织',
    'Pure Aptitude': '天赋卓绝',
    'Quick Getaway': '迅速逃离',
    'The Agnostic': '盲信者',
    'Thrill of Battle': '激战热血',
    'Vast Power': '无尽之力',
    'War of Attrition': '持久激战',
}

# 国服数据版本较旧，PoB 3_30 新增的节点名按国服术语体系补齐
MANUAL_NAMES = {
    # 职业起点
    'Duelist': '决斗者', 'Marauder': '野蛮人', 'Ranger': '游侠', 'Scion': '贵族',
    'Shadow': '暗影刺客', 'Templar': '圣堂武僧', 'Witch': '女巫',
    # Mastery（专精）
    'Accuracy Mastery': '命中专精', 'Armour Mastery': '护甲专精',
    'Armour and Energy Shield Mastery': '护甲与能量护盾专精',
    'Armour and Evasion Mastery': '护甲与闪避专精', 'Attack Mastery': '攻击专精',
    'Attributes Mastery': '属性专精', 'Axe Mastery': '斧专精', 'Banner Mastery': '战旗专精',
    'Bleeding Mastery': '流血专精', 'Blind Mastery': '致盲专精', 'Block Mastery': '格挡专精',
    'Bow Mastery': '弓专精', 'Brand Mastery': '烙印专精', 'Caster Mastery': '施法者专精',
    'Chaos Mastery': '混沌专精', 'Charge Mastery': '充能专精', 'Claw Mastery': '爪专精',
    'Cold Mastery': '冰霜专精', 'Critical Mastery': '暴击专精', 'Curse Mastery': '诅咒专精',
    'Dagger Mastery': '匕首专精', 'Damage Over Time Mastery': '持续伤害专精',
    'Dual Wielding Mastery': '双持专精', 'Duration Mastery': '持续时间专精',
    'Elemental Mastery': '元素专精', 'Energy Shield Mastery': '能量护盾专精',
    'Evasion Mastery': '闪避专精', 'Evasion and Energy Shield Mastery': '闪避与能量护盾专精',
    'Fire Mastery': '火焰专精', 'Flask Mastery': '药剂专精', 'Fortify Mastery': '坚毅专精',
    'Impale Mastery': '穿刺专精', 'Leech Mastery': '偷取专精', 'Life Mastery': '生命专精',
    'Lightning Mastery': '闪电专精', 'Link Mastery': '连接专精', 'Mace Mastery': '锤专精',
    'Mana Mastery': '魔力专精', 'Mark Mastery': '印记专精', 'Mine Mastery': '地雷专精',
    'Minion Defence Mastery': '召唤生物防御专精', 'Minion Offence Mastery': '召唤生物攻击专精',
    'Physical Mastery': '物理专精', 'Poison Mastery': '中毒专精',
    'Projectile Mastery': '投射物专精', 'Protection Mastery': '防护专精',
    'Rage Mastery': '怒火专精', 'Recovery Mastery': '回复专精',
    'Reservation Mastery': '保留专精', 'Retaliation Mastery': '反击专精',
    'Shield Mastery': '盾牌专精', 'Spell Suppression Mastery': '法术抑制专精',
    'Staff Mastery': '长杖专精', 'Stun Mastery': '眩晕专精', 'Sword Mastery': '剑专精',
    'Tincture Mastery': '酊剂专精', 'Totem Mastery': '图腾专精', 'Trap Mastery': '陷阱专精',
    'Two Hand Mastery': '双手专精', 'Wand Mastery': '法杖专精', 'Warcry Mastery': '战吼专精',
    # 血统
    'Breachlord Bloodline': '裂隙领主血脉', 'Delirious Bloodline': '迷雾血脉',
    'Saresh Bloodline': '萨瑞斯血脉',
    # 其它新增节点
    'Fatal Flourish': '致命华彩', 'Fury of Nature': '自然之怒',
    'Harness the Void': '驾驭虚空', 'Indomitable Resolve': '不屈意志',
    'Nine Lives': '九命', 'Searing Purity': '灼热纯净', 'Unleashed Potential': '释放潜能',
}


def read_templates():
    s = open(SRC, encoding='utf-8').read()
    return sorted(set(re.findall(r'\["name"\]\s*=\s*"((?:[^"\\]|\\.)*)"', s)))


def main():
    qq = json.load(open(QQ_JSON, encoding='utf-8'))
    qq.update(QQ_FIXES)
    templates = read_templates()
    rows = []
    missing = []
    for en in templates:
        zh = qq.get(en) or MANUAL_NAMES.get(en)
        if not zh:
            missing.append(en)
            continue
        rows.append((en, zh))
    if missing:
        print('未翻译 %d 条:' % len(missing))
        for en in missing:
            print(' ', en)
        raise SystemExit(1)
    residue = [(en, zh) for en, zh in rows if re.search(r'[A-Za-z]{2,}', zh)]
    if residue:
        print('英文残留 %d 条:' % len(residue))
        for en, zh in residue[:20]:
            print(' ', en, '=>', zh)
        raise SystemExit(1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/TreeData/3_30/tree.lua 的 ["nodes"].name（天赋节点名称）译文\n')
        f.write('-- 译名参考国服官方天赋树，由 tools/add_tree_names.py 生成\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
