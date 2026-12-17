# -*- coding: utf-8 -*-
"""应用天赋树译文对齐：严格对齐替换 + 术语级修正。"""
import re, glob, os, collections, sys
sys.path.insert(0, os.path.dirname(__file__))
from align_tree_terms import norm_key, convert_tree_zh_to_template, mine_glossary

I18N_DIR = 'src/Modules/I18n/zh_CN'
PAIR_RE = re.compile(r'(\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)(")')
KEY_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')

def load_all():
    mods={}
    for f in glob.glob(os.path.join(I18N_DIR,'*.lua')):
        mods[os.path.basename(f)]=dict(KEY_RE.findall(open(f,encoding='utf-8').read()))
    return mods

def main(dry=True):
    mods=load_all()
    tree=mods['tree_stats.lua']
    glossary=mine_glossary(tree)
    # 索引天赋树
    tidx=collections.defaultdict(list)
    for k,v in tree.items(): tidx[norm_key(k)].append((k,v))
    ENG=re.compile(r'\b[A-Za-z][A-Za-z\-]{2,}\b')
    def residual(tv):
        clean=re.sub(r'\{[^}]*\}','',tv)
        return [w for w in ENG.findall(clean) if w not in ('DPS','PvP','KF','ES','AoE','Life','Mana','vs')]
    changed=collections.Counter(); detailed=[]
    for fn,d in sorted(mods.items()):
        if fn.startswith('tree_') or fn in ('recipe.lua','Ascendancy_Class.lua'): continue
        path=os.path.join(I18N_DIR,fn)
        src=open(path,encoding='utf-8').read()
        new_src=src
        for tk,tv in sorted(d.items(),key=lambda x:-len(x[0])):
            if not residual(tv): continue
            newtv=tv
            # 策略1：严格对齐
            if norm_key(tk) in tidx:
                opts=[]
                for kk,kv in tidx[norm_key(tk)]:
                    nv=convert_tree_zh_to_template(tk,kk,kv)
                    if nv and not residual(nv): opts.append(nv)
                if opts: newtv=opts[0]
            # 策略2：术语级修正（剩余仍有英文时）
            if newtv==tv or residual(newtv):
                for en,zh in glossary.items():
                    newtv=re.sub(r'\b'+re.escape(en)+r'\b',zh,newtv)
                # 清理术语替换后中文相邻处的多余空格
                newtv=re.sub(r'([\u4e00-\u9fff])\s+([\u4e00-\u9fff])',r'\1\2',newtv)
                newtv=re.sub(r'\s+([，。、：；！？%）])',r'\1',newtv)
                newtv=re.sub(r'([（（])\s+',r'\1',newtv)
            if newtv!=tv:
                # 精确替换该词条（用完整 pair 匹配避免误伤）
                pattern=re.compile(r'(\["'+re.escape(tk)+r'"\]\s*=\s*")'+re.escape(tv)+r'(")')
                new_src, n=pattern.subn(lambda m: m.group(1)+newtv.replace('\\','\\\\')+m.group(2), new_src)
                if n>0:
                    changed[fn]+=n
                    if len(detailed)<40: detailed.append((fn,tk,tv,newtv))
        if not dry and changed[fn]>0:
            open(path,'w',encoding='utf-8').write(new_src)
    print('DRY' if dry else 'APPLIED')
    print('总改动:',sum(changed.values()))
    for fn,c in sorted(changed.items(),key=lambda x:-x[1]): print(' ',fn,c)
    print()
    for fn,tk,tv,ntv in detailed[:25]:
        print('[%s] %s'%(fn[:18],tk[:52])); print('  旧:',tv[:60]); print('  新:',ntv[:60])
    return changed

if __name__=='__main__':
    main(dry='--apply' not in sys.argv)
