import os, re, json

def load(p): return open(p,encoding='utf-8').read()

# 复刻 scanNumTokens：token={sign,digits}，digits 为 "(a-b)" 或裸数字
def scan(s):
    toks=[]; parts=[]; pos=0; start=0; n=len(s)
    while pos<n:
        ch=s[pos]; sign=''; ns=pos
        if ch in '+-': sign=ch; ns=pos+1
        c=s[ns] if ns<n else ''
        digits=None; nxt=None
        if c=='(':
            m=re.match(r'(-?\d+\.?\d*)', s[ns+1:])
            if m:
                lo=m.group(0); dash=ns+1+len(lo)
                if dash<n and s[dash]=='-':
                    m2=re.match(r'(-?\d+\.?\d*)', s[dash+1:])
                    if m2:
                        hi=m2.group(0); close=dash+1+len(hi)
                        if close<n and s[close]==')':
                            digits='('+lo+'-'+hi+')'; nxt=close+1
        elif c and re.match(r'\d',c):
            m=re.match(r'(\d+\.?\d*)', s[ns:])
            if m: digits=m.group(0); nxt=ns+len(digits)
        if digits:
            parts.append(s[start:pos]); toks.append((sign,digits)); parts.append('\x01%d\x02'%(len(toks)-1))
            pos=nxt; start=nxt
        else:
            pos+=1
    parts.append(s[start:])
    return toks, ''.join(parts)

def variants(toks,masked):
    # 生成 (key, nph) 变体：全部占位 + 每个 token 保留原样；signed true/false
    out=[]
    count=len(toks)
    lits=[{}]+[{i:True} for i in range(count)]
    for lit in lits:
        for signed in (False,True):
            idx=[0]; nph=[0]
            def rep(m):
                i=int(m.group(1)); sign,dig=toks[i]
                if i in lit: return sign+dig
                nph[0]+=1; k=nph[0]-1
                if signed and sign: return '{%d:+d}'%k
                return sign+'{%d}'%k
            key=re.sub(r'\x01(\d+)\x02',rep,masked)
            out.append((key,nph[0]))
    return out

def cnmap(p):
    d={}
    for line in load(p).splitlines():
        if ',' not in line: continue
        k,v=line.split(',',1); k=k.strip('"'); v=v.strip('"')
        if k and v: d.setdefault(k,v)
    return d

stat=cnmap('../cn/statDescriptions.csv')
sd_cn=cnmap('../cn/tree_sd.csv')
for k,v in sd_cn.items(): stat.setdefault(k,v)

def haszh(s): return bool(re.search(r'[\u4e00-\u9fff]',s))

w=json.load(open('_timeless_work.json',encoding='utf-8'))
out=[]
for o in w['sd']:
    src=o['src'].strip()
    toks,masked=scan(src)
    vs=variants(toks,masked)
    best=None
    for key,nph in vs:
        if key in stat and haszh(stat[key]):
            best=(key,stat[key],nph); break
    out.append({'src':src,'key':best[0] if best else vs[0][0],'cn':best[1] if best else '','nph':best[2] if best else vs[0][1],'cur':o['cur']})

open('_sd_work.json','w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False,indent=1))
print('sd 共',len(out),'cn模板命中',sum(1 for o in out if o['cn']))
for o in out:
    print('KEY:',o['key'])
    print('  CN:',o['cn'] or '(无)')
    print('  CUR:',o['cur'])
