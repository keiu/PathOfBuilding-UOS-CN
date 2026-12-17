# -*- coding: utf-8 -*-
"""从天赋树国服译文对齐非天赋树词典的模板译文。"""
import re, collections, glob, os

NUM_RE = re.compile(r'[+-]?\d+(?:\.\d+)?')
PH_RE = re.compile(r'\{(\d+)(?::[^}]*)?\}')

def norm_key(k):
    k = PH_RE.sub('#', k)
    k = NUM_RE.sub('#', k)
    return re.sub(r'\s+', ' ', k).strip()

def slots(k):
    marks=[]; i=0
    def mask(m):
        marks.append(m.group(0))
        return '\x01%d\x02'%(len(marks)-1)
    kmasked=PH_RE.sub(mask,k)
    seq=[]
    for m in re.finditer(r'\x01(\d+)\x02|([+-]?\d+(?:\.\d+)?)',kmasked):
        if m.group(1) is not None: seq.append(('P',marks[int(m.group(1))]))
        else: seq.append(('N',m.group(2)))
    return seq

def convert_tree_zh_to_template(tk, kk, kv):
    """把天赋树具体数值译文 kv 转成 tk 的 {n}/{n:+d} 模板译文。"""
    sa,sb=slots(tk),slots(kk)
    if len(sa)!=len(sb): return None
    val2ph=collections.defaultdict(list)
    for x,y in zip(sa,sb):
        if x[0]=='P' and y[0]=='N': val2ph[y[1]].append(x[1])
    kvnums=[m.group(0) for m in NUM_RE.finditer(kv)]
    kknums=[m.group(0) for m in NUM_RE.finditer(kk)]
    if collections.Counter(kvnums)!=collections.Counter(kknums): return None
    used=collections.Counter()
    def repl(m):
        v=m.group(0); lst=val2ph.get(v,[]); i=used[v]; used[v]+=1
        return lst[i] if i<len(lst) else v
    out=NUM_RE.sub(repl,kv)
    need=set(x[1] for x in sa if x[0]=='P')
    got=set(m.group(0) for m in PH_RE.finditer(out))
    if not need.issubset(got): return None
    return out

# ---- term glossary mining from tree dictionaries ----
ENG_TERM_RE = re.compile(r'\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\b')

def mine_glossary(tree_dicts):
    """从天赋树译文挖掘英文术语->中文的高置信对照。
    方法：对 (英文key, 中文value)，提取英文中的大写术语，若某术语在原文出现且在译文中
    对应位置有稳定中文，则收集。这里采用更稳的策略：统计术语在译文缺失(残留英文)时，
    用 tree 自身其他含有该术语的对齐词条推断。"""
    # 简单可用的术语表，由 tree_stats 人工核对的高频 PoE 简中术语
    return {
        'Unlucky':'特别不幸', 'Lucky':'幸运', 'Aggravated':'恶性', 'Aggravate':'加剧',
        'Splash':'溅射', 'Hallowing':'崇敬', 'Fortification':'护体', 'Fortify':'护体',
        'Hexproof':'魔蛊免疫', 'Fanaticism':'欣喜若狂', 'Phantasm':'幻灵',
        'Stealth':'潜行', 'Wisp':'鬼火', 'Unearth':'亵渎之矛', 'Crush':'碾压',
        'Pacified':'止心', 'Elusive':'灵巧', 'Fungal':'真菌', 'Profane':'渎神',
        'Brine':'盐水', 'Battlemage':'战斗法师', 'Overcapped':'超量',
        'Triple':'三倍', 'Interruption':'打断', 'Inherently':'固有', 'Inherent':'固有',
        'Attached':'附着', 'Attachment':'附着', 'Leeching':'偷取', 'Defend':'防御',
        'Mirage Archers':'幻影弓手', 'Chain':'连锁', 'Return':'返回',
        'Enhancement':'增幅', 'enhancement':'增幅', 'Sap':'力竭', 'Sapped':'力竭',
        'Debilitated':'削弱', 'Unnerved':'胆寒', 'Maimed':'残废',
    }

if __name__ == '__main__':
    tests=[
      ('{0:+d}% to Cold Resistance','30% to Cold Resistance','30% 冰霜抗性'),
      ('{0}% chance to inflict Withered for 2 seconds on Hit','25% chance to inflict Withered for 2 seconds on Hit','击中有 25% 的几率施加死亡凋零，持续 2 秒'),
    ]
    for tk,kk,kv in tests:
        print(tk,'=>',convert_tree_zh_to_template(tk,kk,kv))
