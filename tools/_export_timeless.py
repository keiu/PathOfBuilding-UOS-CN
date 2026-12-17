import os, re, json
from lupa import LuaRuntime

R = os.path.dirname(os.getcwd()).replace('\\','/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('package.path="%s/src/?.lua;"..package.path; ROOT="%s"; function ConPrintf(...) end; function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end; colorCodes=setmetatable({},{__index=function() return "^7" end}); I=require("Modules.I18n")' % (R,R))
T = lua.globals().I.T

def load(path): return open(path, encoding='utf-8').read()

def csv_map(path):
    d={}
    for line in load(path).splitlines():
        if ',' not in line: continue
        parts=line.split(',',1)
        k=parts[0].strip('"').replace('""','"')
        v=parts[1].strip('"').replace('""','"') if len(parts)>1 else ''
        if k and v: d[k]=v
    return d

def num_norm(s):
    idx=[0]
    def rep(m):
        idx[0]+=1; return '{%d}'%(idx[0]-1)
    s=re.sub(r'\(\s*-?\d+(?:\.\d+)?\s*-\s*-?\d+(?:\.\d+)?\s*\)', rep, s)
    s=re.sub(r'-?\d+(?:\.\d+)?', rep, s)
    return s

dn_cn=csv_map('../cn/tree_dn.csv'); sd_cn=csv_map('../cn/tree_sd.csv'); stat_cn=csv_map('../cn/statDescriptions.csv')
all_cn={}
for d in (stat_cn, sd_cn, dn_cn):
    for k,v in d.items(): all_cn.setdefault(k,v)

t=load('../src/Data/TimelessJewelData/LegionPassives.lua')
dns=sorted(set(re.findall(r'\["dn"\] = "((?:[^"\\]|\\.)*)"', t)))
sds=[]
for m in re.finditer(r'\["sd"\] = \{(.*?)\n\t\t\t\}', t, re.S):
    sds+=re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))
sds=sorted(set(sds))
m=re.search(r'return \{(.*)\}', load('../src/Data/TimelessJewelData/AbyssNotableNames.lua'), re.S)
abyss=sorted(set(re.findall(r'\["[^"]+"\] = "((?:[^"\\]|\\.)*)"', m.group(1))))

def has_en(s): return bool(re.search(r'[A-Za-z]{2,}', s))

def build(vals):
    out=[]
    for s in vals:
        if not has_en(s): continue
        cur=T(s)
        translated = (cur != s and not re.search(r'[A-Za-z]{3,}', cur))
        cn_exact=all_cn.get(s,'')
        cn_norm=all_cn.get(num_norm(s),'')
        if not translated:
            out.append({'src':s,'cur':cur,'cn':cn_exact or cn_norm})
    return out

data={'dn':build(dns),'sd':build(sds),'abyss':build(abyss)}
open('_timeless_work.json','w',encoding='utf-8').write(json.dumps(data,ensure_ascii=False,indent=1))
for k,v in data.items(): print(k,'待译',len(v))

# dn 分类
print('\n=== DN 待译（非 Notable N）===')
for o in data['dn']:
    if re.match(r'^Notable \d+$',o['src']): continue
    print(('%s\t=> cn:%s'%(o['src'],o['cn'])) if o['cn'] else o['src'])
