# -*- coding: utf-8 -*-
"""
翻译 src/TreeData/3_30/tree.lua 的 reminderText（天赋提示说明）。

译文优先来自国服官方天赋树（tools/data/qq_tree_reminder.json，由
tools/extract_qq_tree_reminder.py 按节点 / Mastery 效果 ID 提取）；
国服数据未覆盖的少量条目由 MANUAL_REMINDER_ZH 按国服术语补齐。

输出：src/Modules/I18n/zh_CN/tree_reminder.lua
运行：python tools/extract_qq_tree_reminder.py
      python tools/add_tree_reminder.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from extract_qq_tree_reminder import read_pob_nodes, read_pob_mastery
from i18n_dict import ROOT, DICT_DIR

QQ_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       'data', 'qq_tree_reminder.json')
OUT = os.path.join(DICT_DIR, 'tree_reminder.lua')

# 国服文案里不在当前字体包中的字符，沿用既有同义/等义替换
REMINDER_FIXES = {
    '\xa0': ' ',
    '神龛': '神殿',
    '飓风': '疾风',
    '灵柩': '灵棺',
    '“': '「',
    '”': '」',
}

# 国服数据版本未覆盖的条目，按国服术语补齐
MANUAL_REMINDER_ZH = {
    '(Being Blinded causes 20% less Accuracy Rating and Evasion Rating, for 4 seconds)':
        '（被致盲时命中和闪避在接下来 4 秒总降 20%）',
    '(Cold Exposure applies -10% to Cold Resistance for 4 seconds)':
        '（冰霜暴露使冰霜抗性降低 10%，持续 4 秒）',
    '(Crushed lowers Physical Damage Reduction by 15% for 4 seconds)':
        '（碾压使物理伤害减免降低 15%，持续 4 秒）',
    '(Elemental Ailments are Ignited, Scorched, Chilled, Frozen, Brittled, Shocked, and Sapped)':
        '(被点燃、烧灼、冰缓、冰冻、脆弱、感电和精疲力尽统称为元素异常状态)',
    '(Enemies that are Debilitated have 20% less Movement Speed and deal 10% less damage)':
        '（被削弱的敌人移动速度降低 20%，造成的伤害降低 10%）',
    '(Fire Exposure applies -10% to Fire Resistance for 4 seconds)':
        '（火焰暴露使火焰抗性降低 10%，持续 4 秒）',
    '(Lightning Exposure applies -10% to Lightning Resistance for 4 seconds)':
        '（闪电暴露使闪电抗性降低 10%，持续 4 秒）',
    '(Lucky things are rolled twice and the best result used)':
        '（幸运事物的结果会掷两次并取最好的一次）',
    '(Unlucky things are rolled twice and the worst result used)':
        '（不幸事物的结果会掷两次并取最差的一次）',
    'Hallowing Flame lasts for six seconds and cannot benefit the one who inflicted it)':
        '圣焰持续 6 秒，且施加者无法从中获益。）',
}


def fix(zh):
    for bad, good in REMINDER_FIXES.items():
        zh = zh.replace(bad, good)
    return zh


def read_all_keys():
    keys = set()
    for items in list(read_pob_nodes().values()) + list(read_pob_mastery().values()):
        for glued, segs in items:
            keys.add(glued)
            keys.update(segs)
    return keys


def main():
    qq = json.load(open(QQ_JSON, encoding='utf-8')) if os.path.exists(QQ_JSON) else {}
    keys = read_all_keys()
    keys.update(qq)
    keys.update(MANUAL_REMINDER_ZH)

    rows = []
    missing = []
    for en in sorted(keys):
        zh = qq.get(en) or MANUAL_REMINDER_ZH.get(en)
        if not zh:
            missing.append(en)
            continue
        zh = fix(zh)
        rows.append((en, zh))
    if missing:
        print('未翻译 %d 条:' % len(missing))
        for en in missing:
            print(' ', en)
        raise SystemExit(1)

    bad_placeholder = []
    for en, zh in rows:
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            bad_placeholder.append((en, zh))
    if bad_placeholder:
        print('占位符不一致 %d 条:' % len(bad_placeholder))
        for en, zh in bad_placeholder[:20]:
            print(' ', repr(en), '=>', repr(zh))
        raise SystemExit(1)

    residue = [(en, zh) for en, zh in rows if re.search(r'[A-Za-z]{2,}', zh)]
    if residue:
        print('英文残留 %d 条:' % len(residue))
        for en, zh in residue[:20]:
            print(' ', repr(en), '=>', repr(zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/TreeData/3_30/tree.lua 的 reminderText（天赋提示说明）译文\n')
        f.write('-- 译文参考国服官方天赋树，由 tools/add_tree_reminder.py 生成\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s（国服 %d，人工补齐 %d）' %
          (len(rows), OUT, len(qq), len(MANUAL_REMINDER_ZH)))


if __name__ == '__main__':
    main()
