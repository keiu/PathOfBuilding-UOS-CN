# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/gem_stat_descriptions.lua 的 text 模板。

辅助宝石描述（Supported Skills ...），与技能/物品描述走同一条
StatDescriber.lua 翻译钩子，因此只需提供该 scope 的模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/GemStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，并叠加物品系统补充术语表
（来自 add_stat_descriptions_main.py 的 EXTRA_TERMS），保证术语一致。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_gem_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
import add_stat_descriptions_main as main_engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'gem_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'GemStatDescriptions.lua')

# 辅助宝石专名：Supported Skills / Ancestrally Boosted 等高频短语
GEM_TERMS = {
    'supported skills': '被辅助技能', 'supported skill': '被辅助技能',
    'supported by': '被辅助', 'not supported by': '未被辅助',
    'this skill': '此技能', 'the skill': '该技能',
    'ancestrally boosted': '受先祖加持', 'ancestral boost': '先祖加持',
    'upfront cost': '前置消耗', 'upfront costs': '前置消耗',
    'travel skill': '位移技能', 'travel skills': '位移技能',
    'close combat': '近身战斗', 'swiftness': '迅捷', 'momentum': '动量',
    'rupture': '破裂', 'remote mine': '远程地雷', 'remote mines': '远程地雷',
    'combat rush': '战斗冲刺', 'ailing': '病弱', 'ailments': '异常状态',
    'exerted': '施加的', 'exert': '施加',
    # 剩余残留词（按词频）
    'resonance': '共鸣', 'prey': '猎物', 'dnt': '', 'splash': '溅射',
    'activation': '激活', 'ruthless': '残暴', 'lifetap': '生命汲取',
    'crush': '碾压', 'flux': '通量', 'hallowing': '神圣',
    'malignant': '恶性', 'overloaded': '过载', 'transfer': '转移',
    'tenth': '十分之一', 'return': '返回', 'contributes': '贡献',
    'contribute': '贡献', 'attached': '附加的', 'overpowered': '压制',
    'quickly': '迅速', 'losing': '失去', 'toad': '蟾蜍', 'ms': '毫秒',
    'upfront': '前置', 'hexproof': '诅咒免疫', 'overwhelm': '压倒',
    'overwhelms': '压倒', 'treat': '视为', 'inverted': '反转',
    'infusion': '灌注', 'direct': '直接', 'pierced': '穿透的',
    'well': '充分', 'recalled': '召回', 'foulgrasp': '污秽之握',
    'hiveborn': '蜂巢之子', 'excommunicate': '逐出', 'reserve': '保留',
    'pyre': '火葬', 'ash': '灰烬', 'main': '主要',
    'reoccurring': '反复', 'channelled': '引导', 'payload': '载荷',
    'maw': '巨口', 'creating': '产生', 'flee': '逃离',
    'crystal': '水晶', 'delay': '延迟', 'detached': '分离的',
    'seize': '抓住', 'flesh': '血肉', 'valour': '勇武',
    'coming': '来自', 'nightblade': '夜刃', 'further': '更远',
    'away': '之外', 'aggressive': '激进的', 'defensive': '防御的',
    'templar': '圣殿骑士', 'windburst': '风爆', 'moved': '移动',
    'longer': '更长', 'shorter': '更短', 'nothing': '无',
    'mirrored': '镜像的', 'sequentially': '依次', 'but': '但',
    'voidstorm': '虚空风暴', 'voidstorms': '虚空风暴',
    'exceeds': '超过', 'limit': '上限', 'proximity': '接近',
    'air': '空中', 'lands': '落地', 'generate': '产生',
    'coin': '硬币', 'shower': '阵雨', 'decay': '衰变',
    'damageable': '可受伤的', 'permanent': '永久', 'reoccur': '再次发生',
    'unsealed': '未解封的', 'immediately': '立即', 'teleport': '传送',
    'avenging': '复仇的', 'doom': '厄运', 'temptation': '诱惑',
    'required': '需要',
}


def read_other_dict_text():
    """除本模块外的所有词典文本，用于查重和短语取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


def main():
    # 合并三份术语表：技能引擎 + 物品补充 + 辅助宝石专名
    engine.TERMS.update(main_engine.EXTRA_TERMS)
    engine.TERMS.update(GEM_TERMS)
    engine.read_other_dict_text = read_other_dict_text
    engine.PHRASES = engine.build_phrases()

    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(engine.unescape(v) for v in
                           re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    # 查重：跳过其它模块已有的 key
    from i18n_dict import existing_keys
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        if en in skip:
            continue
        zh = engine.translate_template(en)
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: gem_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_gem_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
        for en, zh in rows:
            fh.write('\t["%s"] = "%s",\n' % (engine.lua_escape(en), engine.lua_escape(zh)))
        fh.write('}\n')

    print('模板总数:', len(templates), '跳过已有:', len(templates) - len(rows), '写入:', len(rows))
    print('仍有英文残留:', len(residue))
    for en, zh in residue[:40]:
        print('  EN:', repr(en[:120]))
        print('  ZH:', repr(zh[:120]))


if __name__ == '__main__':
    main()
