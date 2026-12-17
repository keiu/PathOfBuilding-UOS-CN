# -*- coding: utf-8 -*-
"""
从国服官方天赋树页面缓存中提取 nodes.reminderText 的简体中文译文。

数据源：tools/_qq_tree.html（https://poe.game.qq.com/fullscreen-passive-skill-tree
页面内嵌的 passiveSkillTreeData）。按节点 ID 与 PoB src/TreeData/3_30/tree.lua
的 nodes.reminderText 对齐，数字多重集一致的候选才接受。

输出：tools/data/qq_tree_reminder.json
运行：python tools/extract_qq_tree_reminder.py
"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT

HERE = os.path.dirname(os.path.abspath(__file__))
QQ_HTML = os.path.join(HERE, '_qq_tree.html')
SRC = os.path.join(ROOT, 'src', 'TreeData', '3_30', 'tree.lua')
OUT = os.path.join(HERE, 'data', 'qq_tree_reminder.json')

NUM_RE = re.compile(r'\d+(?:\.\d+)?')


def load_qq_nodes():
    s = open(QQ_HTML, encoding='utf-8', errors='replace').read()
    marker = 'var passiveSkillTreeData = '
    i = s.index(marker) + len(marker)
    obj, _ = json.JSONDecoder().raw_decode(s[i:])
    return obj['nodes']


def parse_items(block):
    items = []
    for raw in re.findall(r'"((?:[^"\\]|\\.)*)"', block, re.S):
        segs = [engine.unescape(x) for x in re.split(r'\\\r?\n[ \t]*', raw)]
        glued = engine.unescape(re.sub(r'\\\r?\n[ \t]*', '', raw))
        items.append((glued, segs))
    return items


def read_pob_nodes():
    """节点级 reminderText，按节点 ID（skill）索引。"""
    s = open(SRC, encoding='utf-8').read()
    nodes = {}
    for m in re.finditer(r'\n\t\t\[(\d+)\] = \{(.*?)\n\t\t\},', s, re.S):
        nid = m.group(1)
        rm = re.search(r'\["reminderText"\]\s*=\s*\{(.*?)\}', m.group(2), re.S)
        if rm:
            nodes[nid] = parse_items(rm.group(1))
    return nodes


def read_pob_mastery():
    """Mastery 效果级 reminderText，按 effect ID 索引。"""
    s = open(SRC, encoding='utf-8').read()
    out = {}
    matches = list(re.finditer(r'\["effect"\]\s*=\s*(\d+),', s))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(s)
        rm = re.search(r'\["reminderText"\]\s*=\s*\{(.*?)\}', s[m.start():end], re.S)
        if rm:
            out[m.group(1)] = parse_items(rm.group(1))
    return out


def load_qq_mastery():
    out = {}
    for node in load_qq_nodes().values():
        for eff in node.get('masteryEffects') or []:
            text = eff.get('reminderText') or []
            if text:
                out[str(eff['effect'])] = text
    return out


def nums(s):
    return sorted(NUM_RE.findall(s))


def clean_zh(s):
    s = s.replace('\r\n', '\n').replace('\r', '\n')
    s = re.sub(r'\[[A-Za-z][^|\]]*\|([^\]]*)\]', r'\1', s)
    return '\n'.join(line.strip() for line in s.split('\n')).strip()


def collect():
    qq = load_qq_nodes()
    qq_mastery = load_qq_mastery()
    pob = read_pob_nodes()
    pob_mastery = read_pob_mastery()
    votes = collections.defaultdict(collections.Counter)
    matched_nodes = 0
    candidates = 0
    rejected = 0

    def add_pairs(en_items, zh_items):
        nonlocal matched_nodes, candidates, rejected
        if not zh_items:
            return
        # 国服版本可能比 PoB 多一条提示（如「近期指 4 秒内」），按位置对齐前 min 条，
        # 数字一致性会过滤掉错位候选。
        matched_nodes += 1
        for (glued, segs), zh_raw in zip(en_items, zh_items):
            zh = clean_zh(zh_raw)
            if not zh:
                continue
            zh_lines = zh.split('\n')
            pairs = []
            if len(segs) > 1 and len(zh_lines) == len(segs):
                pairs.extend(zip(segs, zh_lines))
                pairs.append((glued, zh))
            else:
                pairs.append((glued, zh))
            for en, zh_line in pairs:
                if nums(en) == nums(zh_line):
                    votes[en][zh_line] += 1
                    candidates += 1
                else:
                    rejected += 1

    for nid, en_items in pob.items():
        node = qq.get(nid)
        if node:
            add_pairs(en_items, node.get('reminderText') or [])
    for eid, en_items in pob_mastery.items():
        add_pairs(en_items, qq_mastery.get(eid) or [])

    result = {}
    conflicts = []
    for en, counter in votes.items():
        zh, count = counter.most_common(1)[0]
        result[en] = zh
        if len(counter) > 1:
            conflicts.append((en, dict(counter)))
    print('PoB 节点级 %d + Mastery 级 %d，国服可对齐 %d' %
          (len(pob), len(pob_mastery), matched_nodes))
    print('候选 %d，数字不一致丢弃 %d，唯一 key %d，多译冲突 %d' %
          (candidates, rejected, len(result), len(conflicts)))
    return result, conflicts


def main():
    result, conflicts = collect()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted(result.items())), f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('已写入 %d 条 -> %s' % (len(result), OUT))
    if conflicts:
        print('多译冲突示例（取出现最多者）:')
        for en, c in conflicts[:10]:
            print(' ', en)
            for zh, n in sorted(c.items(), key=lambda x: -x[1])[:3]:
                print('   %dx %s' % (n, zh.replace('\n', '\\n')))


if __name__ == '__main__':
    main()
