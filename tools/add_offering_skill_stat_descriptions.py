# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/offering_skill_stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/OfferingSkillStatDescriptions.lua

该 scope 共 22 条模板（奉献技能），采用与源文件排序模板一一对应的
人工译文表 OFFERING_ZH，生成时校验数量、占位符集合与英文残留。
StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须原样保留 {0} / {0:+d} / {1} 占位符与 \n 换行。

运行：python tools/add_offering_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions',
                   'offering_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'OfferingSkillStatDescriptions.lua')


def read_templates():
    raw = open(SRC, encoding='utf-8').read()
    vals = sorted(set(re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    return [engine.unescape(v) for v in vals]


OFFERING_ZH = [
    '授予召唤物混沌抗性提高 {0}%',
    '授予召唤物格挡攻击伤害的几率提高 {0:+d}%',
    '授予召唤物格挡法术伤害的几率提高 {0:+d}%',
    '授予召唤物攻击速度提高 {0}%',
    '授予召唤物施法速度提高 {0}%',
    '授予召唤物造成的伤害提高 {0}%',
    '授予召唤物移动速度提高 {0}%',
    '授予召唤物偷取伤害的 {0}% 作为生命',
    '若召唤物最近格挡过，每秒回复 {0}% 生命',
    '授予召唤物攻击速度降低 {0}%',
    '授予召唤物施法速度降低 {0}%',
    '授予召唤物造成的伤害降低 {0}%',
    '授予召唤物移动速度降低 {0}%',
    '召唤物所有元素抗性提高 {0:+d}%',
    '每消耗一具尸体，召唤物获得其最大生命的 {0}%\n作为额外最大能量护盾',
    '召唤物将其物理伤害的 {0}% 作为额外混沌伤害',
    '召唤物格挡时回复 {0} 点生命',
    '献祭你 {0}% 的生命\n召唤物每秒回复被献祭生命的 {1}%',
    '奉献效果提高 {0}%',
    '每消耗一具尸体，授予召唤物的生命回复降低 {0}%',
    '每消耗一具尸体，授予召唤物的生命回复额外提高 {0}%',
    '奉献效果降低 {0}%',
]


def main():
    templates = read_templates()
    if len(templates) != len(OFFERING_ZH):
        raise SystemExit('模板数 %d 与译文数 %d 不一致' % (len(templates), len(OFFERING_ZH)))
    rows = []
    for en, zh in zip(templates, OFFERING_ZH):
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
        f.write('-- src/Data/StatDescriptions/offering_skill_stat_descriptions.lua 的中文模板\n')
        f.write('-- 由 tools/add_offering_skill_stat_descriptions.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
