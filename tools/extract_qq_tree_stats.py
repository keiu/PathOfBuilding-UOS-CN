# -*- coding: utf-8 -*-
"""
从国服官方天赋树页面缓存中提取 nodes.stats 的简体中文译文。

数据源：tools/_qq_tree.html（https://poe.game.qq.com/fullscreen-passive-skill-tree
页面内嵌的 passiveSkillTreeData）。国服节点以 skill ID 为键，PoB 的
src/TreeData/3_30/tree.lua 也保留了同一 ID，因此按 ID 对齐两侧 stats 数组。

为避免国服数据版本较旧导致错配，only 接受中英文数字集合一致的候选；
同一英文 stat 出现在多个节点时取出现次数最多的译文。

输出：tools/data/qq_tree_stats.json
运行：python tools/extract_qq_tree_stats.py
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
OUT = os.path.join(HERE, 'data', 'qq_tree_stats.json')

NUM_RE = re.compile(r'\d+(?:\.\d+)?')


def load_qq_nodes():
    s = open(QQ_HTML, encoding='utf-8', errors='replace').read()
    marker = 'var passiveSkillTreeData = '
    i = s.index(marker) + len(marker)
    obj, _ = json.JSONDecoder().raw_decode(s[i:])
    return obj['nodes']


def read_pob_nodes():
    """返回 {节点ID: [(粘连key, [续行片段...]), ...]}。"""
    s = open(SRC, encoding='utf-8').read()
    nodes = {}
    for m in re.finditer(r'\n\t\t\[(\d+)\] = \{(.*?)\n\t\t\},', s, re.S):
        nid = m.group(1)
        block = m.group(2)
        sm = re.search(r'\["stats"\]\s*=\s*\{(.*?)\}', block, re.S)
        if not sm:
            continue
        items = []
        for raw in re.findall(r'"((?:[^"\\]|\\.)*)"', sm.group(1), re.S):
            segs = [engine.unescape(x) for x in re.split(r'\\\r?\n[ \t]*', raw)]
            glued = engine.unescape(re.sub(r'\\\r?\n[ \t]*', '', raw))
            items.append((glued, segs))
        nodes[nid] = items
    return nodes


def nums(s):
    return sorted(NUM_RE.findall(s))


def num_ok(en, zh):
    """数字多重集一致才接受；国服译文中数字均为阿拉伯数字。"""
    return nums(en) == nums(zh)


def clean_zh(s):
    s = s.replace('\r\n', '\n').replace('\r', '\n')
    # 国服页面少量文案带内部标记 [Key|显示文本]，只保留显示文本
    s = re.sub(r'\[[A-Za-z][^|\]]*\|([^\]]*)\]', r'\1', s)
    return '\n'.join(line.strip() for line in s.split('\n')).strip()


def collect():
    qq = load_qq_nodes()
    pob = read_pob_nodes()
    votes = collections.defaultdict(collections.Counter)
    matched_nodes = 0
    candidates = 0
    rejected = 0
    for nid, en_items in pob.items():
        node = qq.get(nid)
        if not node:
            continue
        zh_stats = node.get('stats') or []
        if len(en_items) != len(zh_stats):
            continue
        matched_nodes += 1
        for (glued, segs), zh_raw in zip(en_items, zh_stats):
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
                if num_ok(en, zh_line):
                    votes[en][zh_line] += 1
                    candidates += 1
                else:
                    rejected += 1
    result = {}
    conflicts = []
    for en, counter in votes.items():
        zh, count = counter.most_common(1)[0]
        result[en] = zh
        if len(counter) > 1:
            conflicts.append((en, dict(counter)))
    print('PoB 节点 %d，国服可对齐节点 %d' % (len(pob), matched_nodes))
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
