import os, re, sys
from lupa import LuaRuntime

R = os.path.dirname(os.getcwd()).replace('\\','/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('package.path="%s/src/?.lua;"..package.path; ROOT="%s"; function ConPrintf(...) end; function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end; colorCodes=setmetatable({},{__index=function() return "^7" end}); I=require("Modules.I18n")' % (R,R))
T = lua.globals().I.T

def load(path):
    return open(path, encoding='utf-8').read()

def strings_from_lua(path):
    t = load(path)
    dns = re.findall(r'\["dn"\] = "((?:[^"\\]|\\.)*)"', t)
    sds = []
    for m in re.finditer(r'\["sd"\] = \{(.*?)\n\t\t\t\}', t, re.S):
        sds += re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))
    return set(dns), set(sds)

dns, sds = strings_from_lua('../src/Data/TimelessJewelData/LegionPassives.lua')
abyss = set()
m = re.search(r'return \{(.*)\}', load('../src/Data/TimelessJewelData/AbyssNotableNames.lua'), re.S)
if m:
    abyss = set(re.findall(r'\["[^"]+"\] = "((?:[^"\\]|\\.)*)"', m.group(1)))
print('LegionPassives dn unique:', len(dns), 'sd unique:', len(sds), 'AbyssNotableNames:', len(abyss))

def untranslated(vals):
    out = []
    for s in sorted(vals):
        if not re.search(r'[A-Za-z]', s):
            continue
        r = T(s)
        if r == s or re.search(r'[A-Za-z]{3,}', r):
            out.append((s, r))
    return out

for label, vals in [('dn', dns), ('sd', sds), ('abyss', abyss)]:
    miss = untranslated(vals)
    print('\n=== %s 未翻译 %d / %d ===' % (label, len(miss), len(vals)))
    for s, r in miss[:80]:
        print('  ', repr(s), '->', repr(r))
    if len(miss) > 80:
        print('   ... 还有', len(miss)-80)

# 检查 cn CSV 的覆盖率
def csv_map(path):
    d = {}
    for line in load(path).splitlines():
        if ',' not in line: continue
        parts = line.split(',', 1)
        k = parts[0].strip('"').replace('""','"')
        v = parts[1].strip('"').replace('""','"') if len(parts)>1 else ''
        if k and v: d[k] = v
    return d

dn_cn = csv_map('../cn/tree_dn.csv')
sd_cn = csv_map('../cn/tree_sd.csv')
stat_cn = csv_map('../cn/statDescriptions.csv')

def num_norm(s):
    # 把 (a-b) 和裸数字替换为 {n}，用于和 statDescriptions 模板比对
    idx = [0]
    def rep(m):
        idx[0]+=1
        return '{%d}' % (idx[0]-1)
    s = re.sub(r'\(\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*\)', rep, s)
    s = re.sub(r'-?\d+(?:\.\d+)?', rep, s)
    return s

for label, vals in [('dn', dns), ('sd', sds), ('abyss', abyss)]:
    exact = sum(1 for s in vals if s in dn_cn or s in sd_cn or s in stat_cn)
    print('\n%s 在 cn CSV 精确命中: %d' % (label, exact))
    if label == 'sd':
        norm_hit = sum(1 for s in vals if num_norm(s) in stat_cn)
        print('sd 数值归一化后在 statDescriptions 命中:', norm_hit)
        samples = [s for s in sorted(vals) if num_norm(s) in stat_cn][:8]
        for s in samples:
            print('  ', repr(s), '=>', num_norm(s), '->', stat_cn[num_norm(s)])
