# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/minion_spell_skill_stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/MinionSpellSkillStatDescriptions.lua

该 scope 仅 10 条模板，采用与源文件排序模板一一对应的人工译文表
MINION_SPELL_SKILL_ZH，生成时校验数量、占位符集合与英文残留。
StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须原样保留 {0} 占位符与 \n 换行。

运行：python tools/add_minion_spell_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions',
                   'minion_spell_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'MinionSpellSkillStatDescriptions.lua')


def read_templates():
    raw = open(SRC, encoding='utf-8').read()
    # 先按原文排序，再反转义，保证与人工译文表顺序一致
    vals = sorted(set(re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    return [engine.unescape(v) for v in vals]


MINION_SPELL_SKILL_ZH = [
    '召唤物的近战打击技能对周围目标造成仅火焰溅射伤害',
    '此技能与召唤物有 {0}% 几率最多额外投掷 1 个陷阱或地雷',
    '此技能与召唤物有 {0}% 几率最多额外投掷 2 个陷阱或地雷',
    '此技能与召唤物有 {0}% 几率最多额外投掷 3 个陷阱或地雷',
    '此法术与召唤物的施法速度提高 {0}%',
    '此法术与召唤物处于低生命时施法速度提高 {0}%',
    '此法术与召唤物的施法速度降低 {0}%',
    '此法术与召唤物的施法速度额外提高 {0}%',
    '此法术与召唤物的施法速度降低 {0}%',
    '此法术与召唤物处于低生命时施法速度降低 {0}%',
]


def main():
    templates = read_templates()
    if len(templates) != len(MINION_SPELL_SKILL_ZH):
        raise SystemExit('模板数 %d 与译文数 %d 不一致' % (len(templates), len(MINION_SPELL_SKILL_ZH)))
    rows = []
    for en, zh in zip(templates, MINION_SPELL_SKILL_ZH):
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
        f.write('-- src/Data/StatDescriptions/minion_spell_skill_stat_descriptions.lua 的中文模板\n')
        f.write('-- 由 tools/add_minion_spell_skill_stat_descriptions.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
