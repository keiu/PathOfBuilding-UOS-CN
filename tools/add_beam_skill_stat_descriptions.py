# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/beam_skill_stat_descriptions.lua 的 text 模板。

光束技能描述与 skill/aura 描述共用 StatDescriber.lua 翻译钩子，
因此只需提供该 scope 的独立模板词典。

生成的词典模块：src/Modules/I18n/zh_CN/BeamSkillStatDescriptions.lua
复用 add_stat_descriptions.py 的翻译引擎，叠加物品补充术语、辅助宝石术语
和光环术语；BEAM_OVERRIDES 对全部模板做人工润色。

StatDescriber.lua 在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_beam_skill_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
import add_stat_descriptions_main as main_engine
import add_gem_stat_descriptions as gem_engine
import add_aura_skill_stat_descriptions as aura_engine
from i18n_dict import ROOT, DICT_DIR, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'beam_skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'BeamSkillStatDescriptions.lua')

# 光束技能专名
BEAM_TERMS = {
    'beam': '光束', 'beams': '光束',
    'beam splits': '光束分裂', 'splits towards': '分裂至',
    'additional target': '额外目标', 'additional targets': '额外目标',
    'target': '目标', 'targets': '目标',
    'chain': '连锁', 'chains': '连锁', 'chained': '连锁',
    'modifiers': '修正', 'modifier': '修正',
    'instead apply': '改为作用于', 'instead': '改为',
    'number of times': '次数', 'number of targets': '目标数量',
}

# 人工润色：key 必须与原始模板完全一致。
BEAM_OVERRIDES = {
    'Beam Splits towards {0:+d} additional target': '光束分裂至额外的 {0:+d} 个目标',
    'Beam Splits towards {0:+d} additional targets': '光束分裂至额外的 {0:+d} 个目标',
    'Beam Splits towards {0} additional target': '光束分裂至额外的 {0} 个目标',
    'Beam Splits towards {0} additional targets': '光束分裂至额外的 {0} 个目标',
    'Modifiers to the number of times to Chain instead apply\nto the number of targets Beam Splits towards':
        '影响连锁次数的修正改为作用于\n光束分裂到的目标数量',
}


def read_other_dict_text():
    """除本模块外的所有词典文本，用于查重和短语取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


def main():
    engine.TERMS.update(main_engine.EXTRA_TERMS)
    engine.TERMS.update(gem_engine.GEM_TERMS)
    engine.TERMS.update(aura_engine.AURA_TERMS)
    engine.TERMS.update(BEAM_TERMS)
    engine.read_other_dict_text = read_other_dict_text
    engine.PHRASES = engine.build_phrases()

    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(engine.unescape(v) for v in
                           re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        if en in skip:
            continue
        zh = BEAM_OVERRIDES.get(en) or engine.translate_template(en)
        # 占位符必须与原文完全一致，否则 StatDescriber 会显示 {0} 或报错。
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            raise ValueError('placeholder mismatch: %s -> %s' % (en, zh))
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: beam_skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_beam_skill_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
