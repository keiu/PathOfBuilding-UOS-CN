import os, re, json
from lupa import LuaRuntime

R = os.path.dirname(os.getcwd()).replace('\\','/')
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('package.path="%s/src/?.lua;"..package.path; ROOT="%s"; function ConPrintf(...) end; function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end; colorCodes=setmetatable({},{__index=function() return "^7" end}); I=require("Modules.I18n")' % (R,R))
T = lua.globals().I.T

w=json.load(open('_timeless_work.json',encoding='utf-8'))
sw=json.load(open('_sd_work.json',encoding='utf-8'))

def has_en(s): return bool(re.search(r'[A-Za-z]{3,}', s))

def check(label, tests):
    bad=[]
    for src in tests:
        out=T(src)
        if has_en(str(out)):
            bad.append((src,out))
    print('%s: 共 %d 条, 仍有英文 %d 条' % (label, len(tests), len(bad)))
    for s,o in bad[:30]: print('   ',repr(s),'->',repr(o))
    return len(bad)

# dn：原样绘制（含 Notable N）
dnbad=check('dn', [o['src'] for o in w['dn']])
# abyss：原样绘制
abbad=check('abyss', [o['src'] for o in w['abyss']])

# sd：替换为具体数值后的形态。构造几种具体值来验证模板命中
# 用 Python 复刻把 (a-b) 换成具体值
def concrete(src):
    # 把 (n-m) -> 取 n；裸数字保留；测试用
    s=re.sub(r'\(-?\d+(\.\d+)?\)-?-?\d+(\.\d+)?\)', lambda m:m.group(0)[1:].split('-')[0]+')', src)  # noop-ish
    return s

# 直接对每个 sd 的归一化 key，反推一个具体渲染串：用 _sd_work 的 src，把范围替换为中值
def make_render(src):
    def rep(m):
        whole=m.group(0); inner=whole[1:-1]
        parts=inner.split('-',1)
        if len(parts)==2:
            try:
                lo=float(parts[0]); hi=float(parts[1]); v=(lo+hi)/2
                return str(int(v)) if v==int(v) else str(v)
            except: return parts[0]
        return parts[0]
    return re.sub(r'\(-?\d+(?:\.\d+)?\)-?-?\d+(?:\.\d+)?\)', rep, src)

renders=[make_render(o['src']) for o in w['sd']]
sdbad=check('sd(渲染后)', renders)

total=dnbad+abbad+sdbad
print('\n总残留英文:',total)
