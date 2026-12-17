# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/monster_stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/MonsterStatDescriptions.lua

该 scope 共 38 条模板（怪物词缀/机制说明），采用与源文件排序模板
一一对应的人工译文表 MONSTER_ZH，生成时校验数量、占位符集合与英文残留。
StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须原样保留 {0} 占位符。

运行：python tools/add_monster_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'monster_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'MonsterStatDescriptions.lua')


def read_templates():
    raw = open(SRC, encoding='utf-8').read()
    vals = sorted(set(re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    return [engine.unescape(v) for v in vals]


MONSTER_ZH = [
    '免疫冰缓',
    '免疫冻结',
    '免疫点燃',
    '免疫感电',
    '冲锋时格挡投射物',
    '死亡时灼烧地面',
    '可以复活魔法怪物',
    '可以复活稀有或魔法怪物',
    '可以复活传奇、稀有或魔法怪物',
    '无法被冰缓',
    '无法被冻结',
    '无法被点燃',
    '无法被生命偷取',
    '无法被感电',
    '无法被减速',
    '无法被完全减速',
    '施放火焰新星',
    '施放闪电新星',
    '造成流血',
    '死亡时冰缓地面',
    '免疫诅咒',
    '已被神圣祝福',
    '敌人受到时空锁链影响',
    '敌人使用位移技能时受到伤害',
    '敌人受到的伤害提高',
    '低生命时狂怒',
    '免疫诅咒',
    '死亡时释放冰矛',
    '无视召唤塔',
    '移除药剂充能',
    '对冰霜塔有抗性',
    '对火焰塔有抗性',
    '对闪电塔有抗性',
    '对物理塔有抗性',
    '死亡时空刺',
    '死亡时扩散腐蚀地面',
    '死亡时扩散焦油',
    '在血祭坛被献祭时有 {0}% 几率不被消耗',
]


def main():
    templates = read_templates()
    if len(templates) != len(MONSTER_ZH):
        raise SystemExit('模板数 %d 与译文数 %d 不一致' % (len(templates), len(MONSTER_ZH)))
    rows = []
    for en, zh in zip(templates, MONSTER_ZH):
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
        f.write('-- src/Data/StatDescriptions/monster_stat_descriptions.lua 的中文模板\n')
        f.write('-- 由 tools/add_monster_stat_descriptions.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
