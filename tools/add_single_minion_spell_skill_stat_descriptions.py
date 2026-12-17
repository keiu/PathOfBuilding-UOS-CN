# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/single_minion_spell_skill_stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/SingleMinionSpellSkillStatDescriptions.lua

该 scope 共 70 条模板（单一召唤物法术技能），采用与源文件排序模板
一一对应的人工译文表 SINGLE_MINION_ZH，生成时校验数量、占位符集合与英文残留。
StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须原样保留 {0} / {0:+d} / {1} 占位符。

运行：python tools/add_single_minion_spell_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions',
                   'single_minion_spell_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'SingleMinionSpellSkillStatDescriptions.lua')


def read_templates():
    raw = open(SRC, encoding='utf-8').read()
    vals = sorted(set(re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    return [engine.unescape(v) for v in vals]


SINGLE_MINION_ZH = [
    '当敌人被召唤物的击中感电时冰缓它们，按感电效果降低其行动速度',
    '由召唤物施加的伤害型异常状态造成伤害的速度提高 {0}%',
    '当召唤物击中稀有或传奇敌人时获得一次狂暴击杀',
    '召唤物将 {0}% 物理伤害转化为混沌伤害',
    '召唤物将 {0}% 物理伤害转化为冰霜伤害',
    '召唤物将 {0}% 物理伤害转化为火焰伤害',
    '召唤物偷取伤害的 {0}% 作为生命',
    '召唤物偷取元素伤害的 {0}% 作为生命',
    '召唤物击中时回复 {0}% 生命',
    '召唤物感电敌人时视为造成的伤害降低 {0}%',
    '召唤物感电敌人时视为造成的伤害额外提高 {0}%',
    '如可能，召唤物始终以猎物为目标',
    '召唤物无法嘲讽敌人',
    '召唤物无法造成流血',
    '召唤物每秒对其附近的敌人造成 {0} 点基础火焰伤害',
    '若召唤物最近消耗过尸体，其造成的伤害提高 {0}%',
    '召唤物造成的持续伤害提高 {0}%',
    '召唤物对低生命敌人的击中伤害提高 {0}%',
    '召唤物造成的伤害降低 {0}%',
    '召唤物对猎物的击中伤害与异常状态伤害降低 {0}%',
    '召唤物造成的流血伤害降低 {0}%',
    '召唤物造成的元素伤害降低 {0}%',
    '召唤物的最大攻击伤害降低 {0}%',
    '召唤物的最小攻击伤害降低 {0}%',
    '召唤物造成的物理伤害降低 {0}%',
    '召唤物造成的伤害额外提高 {0}%',
    '召唤物对猎物的击中伤害与异常状态伤害额外提高 {0}%',
    '召唤物造成的流血伤害额外提高 {0}%',
    '召唤物造成的元素伤害额外提高 {0}%',
    '召唤物的最大攻击伤害额外提高 {0}%',
    '召唤物的最小攻击伤害额外提高 {0}%',
    '召唤物造成的物理伤害额外提高 {0}%',
    '若召唤物最近消耗过尸体，其造成的伤害降低 {0}%',
    '召唤物造成的持续伤害降低 {0}%',
    '召唤物获得的附加伤害降低 {0}%',
    '召唤物获得的附加伤害额外提高 {0}%',
    '召唤物对猎物的暴击伤害倍率提高 {0:+d}%',
    '召唤物拥有 {0} 点最大生命',
    '召唤物击中有 {0}% 几率嘲讽敌人',
    '召唤物的攻击与施法速度提高 {0}%',
    '召唤物对猎物的暴击率提高 {0}%',
    '召唤物的攻击速度降低 {0}%',
    '召唤物的持续时间降低 {0}%',
    '召唤物的攻击速度额外提高 {0}%',
    '召唤物的持续时间额外提高 {0}%',
    '召唤物的攻击与施法速度降低 {0}%',
    '召唤物对猎物的暴击率降低 {0}%',
    '召唤物持续 {0} 秒',
    '召唤物每秒承受相当于其最大生命 {0}% 的火焰伤害',
    '召唤物的攻击有 {0}% 几率造成流血',
    '召唤物的攻击造成流血',
    '召唤物造成致命一击时消耗尸体回复 {0} 点生命',
    '召唤物造成致命一击时消耗尸体回复 {0} 点生命和 {1} 点魔力',
    '召唤物造成致命一击时消耗尸体回复 {1} 点魔力',
    '召唤物等级与你相同',
    '召唤物等级与你相同，最高为 {0} 级',
    '最近每使用该技能施加一个点燃，召唤物技能造成的伤害降低 {0}%，最多 {1}%',
    '最近每使用该技能施加一个点燃，召唤物技能造成的点燃伤害降低 {0}%',
    '最近每使用该技能施加一个点燃，召唤物技能造成的伤害额外提高 {0}%',
    '最近每使用该技能施加一个点燃，召唤物技能造成的点燃伤害额外提高 {0}%，最多 {1}%',
    '收割者使你的非收割者召唤物造成的伤害降低 {0}%',
    '收割者使你的非收割者召唤物造成的伤害额外提高 {0}%',
    '收割者使你的非收割者召唤物的最大生命降低 {0}%',
    '收割者使你的非收割者召唤物的最大生命额外提高 {0}%',
    '当敌人被召唤物的击中冰缓时感电它们，按冰缓效果提高受到的伤害',
    '召唤物击中稀有或传奇敌人时有 {0}% 几率获得一次狂暴击杀',
    '召唤物施加的异常状态持续时间提高 {0}%',
    '召唤物施加的异常状态持续时间降低 {0}%',
    '召唤物施加的异常状态持续时间额外提高 {0}%',
    '召唤物施加的异常状态持续时间降低 {0}%',
]


def main():
    templates = read_templates()
    if len(templates) != len(SINGLE_MINION_ZH):
        raise SystemExit('模板数 %d 与译文数 %d 不一致' % (len(templates), len(SINGLE_MINION_ZH)))
    rows = []
    for en, zh in zip(templates, SINGLE_MINION_ZH):
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            print('占位符不一致:\n  EN:', repr(en), '\n  ZH:', repr(zh))
            raise SystemExit(1)
        rows.append((en, zh))
    residue = [en for en, zh in rows if re.search(r'[A-Za-z]{3,}', zh)]
    if residue:
        print('英文残留 %d 条:' % len(residue))
        for en in residue:
            print(' ', en)
        raise SystemExit(1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/Data/StatDescriptions/single_minion_spell_skill_stat_descriptions.lua 的中文模板\n')
        f.write('-- 由 tools/add_single_minion_spell_skill_stat_descriptions.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
