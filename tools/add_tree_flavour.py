# -*- coding: utf-8 -*-
"""
翻译 src/TreeData/3_30/tree.lua 的 ["nodes"].flavourText（天赋节点风味文本）。

生成的词典模块：src/Modules/I18n/zh_CN/tree_flavour.lua

这些文本由 PassiveTreeView 用 colorCodes.UNIQUE 前缀绘制，I18n 核心 T()
会剥离前缀查词，所以按原文整串作为 key 即可。

运行：python tools/add_tree_flavour.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR

SRC = os.path.join(ROOT, 'src', 'TreeData', '3_30', 'tree.lua')
OUT = os.path.join(DICT_DIR, 'tree_flavour.lua')

# 与 read_templates() 排序后的原文一一对应
FLAVOUR_ZH = [
    '每日浅尝一口毒药，便可让死亡的阴影退避三舍。',
    '一具木质造物，又哑又瞎。',
    '所有人都会以这样或那样的方式受邀赴他的宴席。',
    '奥术纹路锁住秘密，盲目的真身在谎言中碎裂。',
    '万事贵在平衡，魔法领域尤甚。',
    '焚烧灵魂，以赋予肉身生机。',
    '但且畏惧那被束缚心智的怒火。',
    '令他们寒入骨髓，从此再不知温暖为何物。',
    '拥抱禁忌，让黑暗之力将你笼罩。',
    '拥抱痛苦，将它一饮而尽。',
    '即便死后，他们亦有其用处，只需稍加鼓励。',
    '即使在折磨的领域，亦存在精妙的奥义。',
    '勿惧那将一万种招式各练一次的战士。',
    '当惧那将一招练了一万次的战士。',
    '随我来，我将向你展示何为力量！',
    '为追求伟大而放弃一切，乃至生命本身。',
    '伟大的战术家懂得，稳定往往胜过潜力。',
    '此言只消听一次，便会在你的噩梦中永远回响。',
    '我给了你们一切，我的宠物们。我的信任、我的力量、我的安危。别让我失望。',
    '我会披上你的幽魂，你将死两次：死于我手，也为我而死。',
    '强盛时迎敌，衰弱时避敌；',
    '预知何时会挨打，便几乎感觉不到疼痛。',
    '切开你的血管，从自己流出的生命中汲取力量。',
    '只护住你最致命的要害，孩子。我们的钢铁不多，',
    '传说中有强横的弓，唯有巨人方能拉开。',
    '传说中有强大的咒语，唯有巨人方能吟诵。',
    '莫让任何人告诉你并非如此。',
    '让箭矢与石块的呼啸成为你的乐曲。',
    '轻盈而无饰，如风掠水面，你亦将如此。',
    '刺穿敌人之前，先直视他的双眼，享受他的恐惧。',
    '我先祖的契约已然封印。从此，我将汲取养分',
    '我的刀刃唱得如此甜美，你的身体不禁落泪。',
    '我的信仰便是我的盾牌。',
    '永不挑起战争，但务必要终结它。',
    '不浪费一丝力气，不浪费一刻光阴。',
    '以暴君般的残酷惩罚你的敌人，',
    '将信念寄托于智慧，而非神秘主义。',
    '将你的敌人献祭于你至尊的柴堆之上。',
    '有些事太过重要，无法托付他人。',
    '站稳脚跟，孩子，保持清醒。',
    '让死者环绕在你身边，',
    '污秽之血是必须分享的礼物。',
    '撕裂我的血肉，粉碎我的骨头，你也永远无法摧毁我的意志。',
    '痛苦转瞬即逝，胜利永存不朽。',
    '要化解秘术攻击，你必须绝对静止。',
    '认识自己即是理解存在，而理解带来掌控。',
    '要主宰竞技场，你必须对一切有所准备。',
    '到我这里来，勇敢的伙伴们！感受我的光辉流经你们！',
    '要想获胜，你只需比对手活得更久。',
    '对防御的绝对信任将释放终极潜能。',
    '当我的敌人化为灰烬与碎片时，我何须防御？',
    '当胜利成为唯一，你会用尽一切手段。',
    '你所踏之处，天空为之暗淡。',
    '只要心智不灭，肉身亦将长存。',
    '我何必躲避那些我并不畏惧的打击？',
    '你并非转瞬即逝的火花，而是静待燃起燎原大火的余烬。',
    '你是帝国的心脏，光芒万丈，令所有人因你的光辉而升华。',
    '你能感觉到真菌在颅骨中生长，',
    '你的敌人将承受十倍于你的痛苦。',
    '你的敌人不会乞求可怜的性命，而会祈求迅速而仁慈的死亡。',
    '"我在梦中见到一位伟大的战士，他的皮肤烧得焦黑，双拳燃烧。"',
    '"昔日的巨兽生来便有两种胜过任何利剑的武器。你亦是如此。"，玛拉凯西谚语',
    '化为灰烬与碎片？',
    '带来的不是痛苦，而是宗教般的狂喜。',
    '但我们愿意流血，这就是我们将获胜的原因。',
    '只来自我敌人被摧残的血肉。',
    '以免你也加入他们之列。',
    '随风暴降临而出击。',
    '然后毫不犹豫地继续前行。',
]


def read_templates():
    s = open(SRC, encoding='utf-8').read()
    vals = set()
    for block in re.findall(r'\["flavourText"\]\s*=\s*\{([^}]*)\}', s, re.S):
        for v in re.findall(r'"((?:[^"\\]|\\.)*)"', block, re.S):
            v = engine.unescape(v)
            if v.strip():
                vals.add(v)
    return sorted(vals)


def main():
    templates = read_templates()
    if len(templates) != len(FLAVOUR_ZH):
        print('数量不一致: 原文 %d / 译文 %d' % (len(templates), len(FLAVOUR_ZH)))
        for i, en in enumerate(templates[len(FLAVOUR_ZH):], len(FLAVOUR_ZH) + 1):
            print('  多出原文 %d: %s' % (i, en))
        for i, zh in enumerate(FLAVOUR_ZH[len(templates):], len(templates) + 1):
            print('  多出译文 %d: %s' % (i, zh))
        raise SystemExit(1)
    residue = [(en, zh) for en, zh in zip(templates, FLAVOUR_ZH) if re.search(r'[A-Za-z]{2,}', zh)]
    if residue:
        print('英文残留 %d 条:' % len(residue))
        for en, zh in residue:
            print(' ', en, '=>', zh)
        raise SystemExit(1)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/TreeData/3_30/tree.lua 的 ["nodes"].flavourText（天赋节点风味文本）译文\n')
        f.write('-- 由 tools/add_tree_flavour.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in zip(templates, FLAVOUR_ZH):
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(templates), OUT))


if __name__ == '__main__':
    main()
