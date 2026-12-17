# -*- coding: utf-8 -*-
"""
给技能宝石 tooltip 的 description 整行加中文翻译。

数据源：
  - tools/_poedb_gem.html（https://poedb.tw/cn/Gem 的缓存页面）
  - src/Data/Gems.lua（gem name -> grantedEffectId）
  - src/Data/Skills/*.lua（grantedEffectId -> description 英文原文）

产物：
  - tools/data/poedb_gem_descriptions.json（对齐明细，便于复查）
  - src/Modules/I18n/zh_CN/GemDescriptions.lua（英文 description 整串 -> 国服中文）

GemTooltip 用 colorCodes.GEM .. grantedEffect.description 绘制整行，I18n.T
会剥离颜色码后按整串查词，所以这里用未带颜色码的英文 description 作 key。

运行：python tools/add_gem_descriptions.py
"""
import collections
import glob
import html
import json
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_dict import DICT_DIR, ROOT

HTML_PATH = os.path.join(ROOT, 'tools', '_poedb_gem.html')
OUT_PATH = os.path.join(DICT_DIR, 'GemDescriptions.lua')
DATA_PATH = os.path.join(ROOT, 'tools', 'data', 'poedb_gem_descriptions.json')
SKILLS_DIR = os.path.join(ROOT, 'src', 'Data', 'Skills')
GEMS_PATH = os.path.join(ROOT, 'src', 'Data', 'Gems.lua')

CARD_RE = re.compile(
    r'<div class="col"><div class="d-flex border-top rounded">'
    r'<div class="flex-shrink-0"><a class="[^"]*"[^>]*?href="/cn/([^"?]+)"[^>]*><img[^>]*></a></div>'
    r'<div class="flex-grow-1 ms-2"><div><a class="[^"]*"[^>]*?href="/cn/([^"?]+)"[^>]*>([^<]+)</a></div>'
    r'<div class="default">(.*?)</div>(.*?)</div></div></div>',
    re.S,
)

# 与既有国服词典保持一致的用字/字形规避（当前字体包未覆盖这些原字）。
FONT_FIXES = [
    ('灵柩', '灵棺'),
    ('神龛', '神殿'),
    ('飓风', '疾风'),
    ('“', '「'),
    ('”', '」'),
    ('低语呢喃', '低语'),
    ('霰弹', '散弹'),
    ('蜃影武士', '幻影武士'),
    ('回力镖', '回旋飞刃'),
    ('鬣狗', '土狼'),
    ('箴言', '谚语'),
    ('饕餮', '贪食'),
]

# 同一英文 description 在 poedb 上被多个宝石共用，但中文措辞略有差别。
# tooltip 绘制时只能拿到 description 本身，所以必须为整串选一个固定译文。
# 这里优先取基础宝石/出现次数多的版本，并对明显更通顺的版本做人工覆盖。
OVERRIDES = [
    (
        'Supports any skill that hits enemies.',
        '辅助任意能击中敌人的技能。',
    ),
    (
        'Attacks enemies with a melee strike, applying a debuff for a short duration.',
        '近战攻击敌人，在短期内施加一个减益效果。如果非传奇敌人被该效果击败，则会消耗它的灵棺创造一个统御哨兵，具有相同稀有度、前缀和后缀，并持续一段更长的时间。',
    ),
    (
        'Summons a totem that channels to fire a stream of flame',
        '召唤一个图腾，它会持续对附近的敌人喷射火焰，并在图腾周围创造一片奉献地面。',
    ),
    (
        'Summons a short-lived flaming skull',
        '召唤只能存在极短时间的愤怒狂灵，这些火焰魔侍将会冲至敌人身边并快速的进行攻击，将所有物理伤害转化为火焰伤害，敌方生物将不会主动攻击这些狂灵，并可以穿越它们。',
    ),
    (
        'While you channel this skill, it releases pulses of electrical energy',
        '汇聚雷霆之力并从手中快速释放多次闪电，对你面前弧状区域内的所有敌人造成伤害。',
    ),
    (
        'Your melee weapon strikes enemies, converting physical damage to a random element.',
        '使用近战武器打击敌人，将物理伤害转换为随机的元素伤害。根据转换成的元素释放出猛烈的爆炸、弧动的闪电箭或冰霜波。不会连续两次选择相同的元素。',
    ),
    (
        'Supports melee strike skills, causing them to also strike at extra targets',
        '辅助近战打击技能，使该技能可以同时打击额外的目标，额外目标和使用者之间必须保持最小距离。如果用来辅助召唤生物的攻击技能，则该召唤生物不会攻击多个目标。无法辅助瓦尔技能或触发技能。',
    ),
    (
        'Supports melee attack skills. Cannot support triggered attacks',
        '辅助近战攻击技能，无法辅助触发攻击技能、除你之外的生物使用的攻击技能，或能够召唤生物的技能。',
    ),
    (
        'Supports projectile skills, making their projectiles fork into two',
        '辅助投射物技能，使它们的投射物在头两次击中敌人且未穿透时，分裂为两个。',
    ),
    (
        'Supports spell skills that deal damage with hits and have no reservation.',
        '辅助造成击中伤害且无保留效果的法术技能。无法辅助秘术技能、烙印技能、法球技能、瓦尔技能，以及由图腾、陷阱或地雷使用的技能。无法作用于召唤生物的技能。',
    ),
    (
        'Deals chaos damage to a single enemy, dealing more damage if they are Hexed',
        '对单个敌人造成混沌伤害，如果它有魔蛊效果则造成更高伤害，并移除魔蛊。如果这些目标身上也有魔蛊，还会对目标附近的其他敌人造成范围伤害，并且造成更高伤害，还会用相同的方式移除它们的魔蛊。',
    ),
    (
        'This spell consumes multiple cooldown uses to summon icy Statues',
        '此法术消耗多个冷却时间次数来召唤一圈寒冰雕像。每个雕像都会在消失前使用你的冰封横扫攻击。需要斧类、锤类、短杖或长杖。该技能不能被触发或受「施法回响」和「释出」辅助，不能由图腾、陷阱、地雷使用。',
    ),
]


def unescape_lua(value):
    """把 Lua 源码里的转义串还原成运行时实际绘制的字符串。"""
    mapping = {'n': '\n', 't': '\t', 'r': '\r', 'a': '\a', 'b': '\b', 'f': '\f', 'v': '\v'}

    def repl(m):
        ch = m.group(1)
        if ch in mapping:
            return mapping[ch]
        if ch.isdigit():
            return chr(int(ch))
        return ch

    return re.sub(r'\\(.)', repl, value)


def lua_quote(value):
    """生成 Lua 双引号字符串字面量。"""
    out = []
    for ch in value:
        if ch == '\\':
            out.append('\\\\')
        elif ch == '"':
            out.append('\\"')
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\r':
            out.append('\\r')
        elif ch == '\t':
            out.append('\\t')
        else:
            out.append(ch)
    return '"' + ''.join(out) + '"'


def norm(text):
    """用于 slug 兜底匹配：去变音符号、去标点、统一小写。"""
    text = unicodedata.normalize('NFKD', text.lower())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', text)


def read_cards():
    if not os.path.exists(HTML_PATH):
        raise SystemExit('缺少 poedb 页面缓存: %s' % HTML_PATH)
    raw = open(HTML_PATH, encoding='utf-8', errors='replace').read()
    cards = []
    for m in CARD_RE.finditer(raw):
        # poedb 的 slug 会把非 ASCII 字符做 URL 编码（如 Maelstr%C3%B6m），先解码。
        slug = unquote(html.unescape(m.group(1))).strip()
        name = html.unescape(m.group(3)).strip()
        desc = html.unescape(re.sub(r'<[^>]+>', '', m.group(5))).strip()
        desc = re.sub(r'\s+', ' ', desc)
        if slug and name and desc:
            cards.append({'slug': slug, 'name': name, 'desc': desc})
    return cards


def read_pob_gems():
    raw = open(GEMS_PATH, encoding='utf-8', errors='replace').read()
    gems = []
    for blk in re.finditer(r'\n\t\["[^\]]+"\] = \{(.*?)\n\t\},', raw, re.S):
        body = blk.group(1)
        name = re.search(r'\bname\s*=\s*"([^"]+)"', body)
        effect = re.search(r'\bgrantedEffectId\s*=\s*"([^"]+)"', body)
        tags = re.search(r'\btagString\s*=\s*"([^"]+)"', body)
        if name and effect:
            gems.append({
                'name': name.group(1),
                'effectId': effect.group(1),
                'tagString': tags.group(1) if tags else '',
            })
    return gems


def read_skill_descriptions():
    result = {}
    for path in sorted(glob.glob(os.path.join(SKILLS_DIR, '*.lua'))):
        raw = open(path, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'skills\["([^"]+)"\]\s*=\s*\{(.*?)\n\}', raw, re.S):
            sid = m.group(1)
            body = m.group(2)
            dm = re.search(r'\bdescription\s*=\s*"((?:[^"\\]|\\.)*)"', body, re.S)
            if dm:
                result[sid] = unescape_lua(dm.group(1))
    return result


def make_index(cards):
    by_slug = collections.defaultdict(list)
    by_norm = collections.defaultdict(list)
    for card in cards:
        by_slug[card['slug']].append(card)
        by_norm[norm(card['slug'])].append(card)
    return by_slug, by_norm


def lookup_card(name, by_slug, by_norm):
    slug = name.replace(' ', '_')
    candidates = [
        slug,
        slug + '_Support',
        'Old_' + slug,
        'Old_' + slug + '_Support',
    ]
    for candidate in candidates:
        if candidate in by_slug:
            return by_slug[candidate]
    for candidate in [norm(name), norm(name + ' support')]:
        hits = by_norm.get(candidate, [])
        if hits:
            return hits
    return []


def fix_font(value):
    for src, dst in FONT_FIXES:
        value = value.replace(src, dst)
    return value


def choose_translation(en, rows):
    for prefix, zh in OVERRIDES:
        if en.startswith(prefix):
            return zh
    counter = collections.Counter(row['zh'] for row in rows)
    # most_common 已按出现次数降序；同次数按首次出现顺序，结果稳定。
    return counter.most_common(1)[0][0]


def existing_keys():
    keys = set()
    path_re = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=')
    for path in glob.glob(os.path.join(DICT_DIR, '*.lua')):
        if os.path.abspath(path) == os.path.abspath(OUT_PATH):
            continue
        keys.update(path_re.findall(open(path, encoding='utf-8').read()))
    return keys


def main():
    cards = read_cards()
    gems = read_pob_gems()
    skills = read_skill_descriptions()
    by_slug, by_norm = make_index(cards)

    by_en = collections.defaultdict(list)
    pairs = []
    missing = []
    for gem in gems:
        en = skills.get(gem['effectId'])
        if not en:
            missing.append((gem['name'], gem['effectId'], 'no description'))
            continue
        hits = lookup_card(gem['name'], by_slug, by_norm)
        if not hits:
            missing.append((gem['name'], gem['effectId'], en[:80]))
            continue
        seen = set()
        for card in hits:
            if card['desc'] in seen:
                continue
            seen.add(card['desc'])
            if not re.search(r'[\u4e00-\u9fff]', card['desc']):
                continue  # poedb 尚未翻译的条目不收
            row = {
                'gem': gem['name'],
                'effectId': gem['effectId'],
                'en': en,
                'zh': card['desc'],
                'poedbSlug': card['slug'],
                'poedbName': card['name'],
            }
            by_en[en].append(row)
            pairs.append(row)

    mapping = {}
    overridden = 0
    for en, rows in by_en.items():
        zh = fix_font(choose_translation(en, rows))
        mapping[en] = zh
        if any(en.startswith(prefix) for prefix, _ in OVERRIDES):
            overridden += 1

    residue = [en for en, zh in mapping.items() if re.search(r'[A-Za-z]{2,}', zh)]
    dup = sorted(set(mapping) & existing_keys())

    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(
            {
                'source': 'https://poedb.tw/cn/Gem',
                'cards': len(cards),
                'pobGems': len(gems),
                'mappedGems': len(gems) - len(missing),
                'uniqueDescriptions': len(mapping),
                'overridden': overridden,
                'missing': missing,
                'pairs': pairs,
                'dictionary': mapping,
            },
            fh,
            ensure_ascii=False,
            indent=2,
        )
        fh.write('\n')

    lines = [
        '-- Path of Building - I18n dictionary: 技能宝石描述',
        '-- 来源：https://poedb.tw/cn/Gem（按 description 整串对齐 PoB 技能数据）',
        '-- 由 tools/add_gem_descriptions.py 生成；GemTooltip 绘制时带颜色码，核心 I18n.T 会剥离后查词。',
        '',
        'return {',
    ]
    for en in sorted(mapping):
        lines.append('\t[%s] = %s,' % (lua_quote(en), lua_quote(mapping[en])))
    lines.append('}')
    with open(OUT_PATH, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')

    print('poedb 卡片:', len(cards))
    print('PoB 宝石:', len(gems), '已对齐:', len(gems) - len(missing), '缺失:', len(missing))
    print('唯一英文描述:', len(mapping), '人工覆盖:', overridden)
    print('数据文件:', os.path.relpath(DATA_PATH, ROOT))
    print('词典文件:', os.path.relpath(OUT_PATH, ROOT), '词条:', len(mapping))
    if missing:
        print('未对齐条目:')
        for item in missing:
            print('  ', item)
    if residue:
        print('译文中仍有英文字母:', len(residue))
        for en in residue[:20]:
            print('  ', en[:120], '=>', mapping[en][:120])
    if dup:
        print('与其他词典重复的 key:', len(dup))
        for key in dup[:20]:
            print('  ', key[:120])
    print('提示：新增词条含新字形时需重启 PoB 以重新加载字体；否则 F5 即可。')


if __name__ == '__main__':
    main()
