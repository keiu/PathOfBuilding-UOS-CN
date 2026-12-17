# -*- coding: utf-8 -*-
"""
翻译 src/TreeData/3_30/tree.lua 的 ["nodes"].stats（天赋节点属性描述）。

生成的词典模块：src/Modules/I18n/zh_CN/tree_stats.lua

这些描述直接以英文原文绘制（Tooltip / 天赋树节点），由 I18n 绘制 hook
按整串查词翻译。因此把每条原文作为 key、中文作为值即可。

策略：优先使用国服官方天赋树 nodes.stats 译文（tools/data/qq_tree_stats.json，
由 tools/extract_qq_tree_stats.py 按节点 ID 提取）；国服数据未覆盖的条目再复用
add_stat_descriptions 的翻译引擎，叠加天赋树专属术语表与句式重排规则；
个别机器翻译生硬/有残留的条目用 TREE_STATS_OVERRIDES 覆盖。

运行：python tools/extract_qq_tree_stats.py（更新国服映射）
      python tools/add_tree_stats.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR
from glued_zh import GLUED_ZH

SRC = os.path.join(ROOT, 'src', 'TreeData', '3_30', 'tree.lua')
OUT = os.path.join(DICT_DIR, 'tree_stats.lua')
QQ_STATS_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             'data', 'qq_tree_stats.json')

# 国服官方译文里 3 个字不在当前字体包中，沿用既有同义替换，避免重新生成字体
QQ_STAT_FIXES = {
    '神龛': '神殿',
    '飓风': '疾风',
    '灵柩': '灵棺',
}


def load_qq_stats():
    if not os.path.exists(QQ_STATS_JSON):
        return {}
    raw = json.load(open(QQ_STATS_JSON, encoding='utf-8'))
    out = {}
    for en, zh in raw.items():
        for bad, good in QQ_STAT_FIXES.items():
            zh = zh.replace(bad, good)
        out[en] = zh
    return out

# 天赋树专属术语：补充引擎术语表缺失的词与复数形式
TREE_TERMS = {
    # 武器
    'sword': '剑', 'swords': '剑', 'bow': '弓', 'bows': '弓',
    'mace': '锤', 'maces': '锤', 'axe': '斧', 'axes': '斧',
    'claw': '爪', 'claws': '爪', 'wand': '法杖', 'wands': '法杖',
    'dagger': '匕首', 'daggers': '匕首', 'staff': '长杖', 'staves': '长杖',
    'sceptre': '权杖', 'sceptres': '权杖', 'quarter staff': '长杖',
    'two handed': '双手', 'one handed': '单手', 'melee weapon': '近战武器',
    'wielding': '持用', 'dual wielding': '双持', 'dual': '双',
    'holding': '持有', 'equipped': '已装备的', 'equip': '装备',
    'body armour': '胸甲', 'helmet': '头盔', 'gloves': '手套', 'boots': '靴子',
    'shield': '盾', 'quiver': '箭袋', 'ring': '戒指', 'amulet': '项链',
    'belt': '腰带', 'slot': '槽位', 'slots': '槽位',
    # 球类复数（引擎短语表只匹配单数）
    'power charges': '暴击球', 'frenzy charges': '狂怒球', 'endurance charges': '耐力球',
    'minimum power charges': '最低暴击球', 'minimum frenzy charges': '最低狂怒球',
    'minimum endurance charges': '最低耐力球',
    'maximum power charges': '最大暴击球', 'maximum frenzy charges': '最大狂怒球',
    'maximum endurance charges': '最大耐力球',
    # 召唤物
    'zombie': '僵尸', 'zombies': '僵尸', 'raised zombies': '复生的僵尸',
    'skeleton': '骷髅', 'skeletons': '骷髅', 'spectre': '幽魂', 'spectres': '幽魂',
    'golem': '魔像', 'golems': '魔像', 'totem': '图腾', 'totems': '图腾',
    'minion': '召唤物', 'minions': '召唤物',
    # 机制词
    'number': '数量', 'maximum number': '最大数量', 'efficiency': '效率',
    'retaliation': '反击', 'avoid': '避免', 'avoidance': '避免',
    'suppress': '抑制', 'suppressed': '抑制的', 'suppression': '抑制',
    'endurance': '耐力', 'valour': '勇气', 'retaliate': '反击',
    'leech': '偷取', 'leeching': '偷取时', 'leeched': '偷取',
    'dealt': '造成', 'taken': '承受', 'recouped': '回复',
    'marked': '被标记的', 'mark': '印记', 'marks': '印记',
    'stunned': '眩晕的', 'stun': '眩晕', 'taunt': '嘲讽', 'taunted': '被嘲讽的',
    'intimidate': '威吓', 'intimidated': '被威吓的',
    'aggravate': '加剧', 'aggravated': '加剧的', 'hinder': '阻碍', 'hindered': '被阻碍的',
    'explode': '爆炸', 'exploded': '爆炸的', 'desecrate': '亵渎',
    'attached': '附着的', 'attachment': '附着', 'placement': '放置',
    'stance': '姿态', 'stance of': '姿态', 'guard': '守护',
    'mastery': '专精', 'masteries': '专精', 'allocate': '分配', 'allocated': '分配的',
    'passive': '天赋', 'passives': '天赋', 'passive skill': '天赋技能',
    'profane': '亵渎', 'hallowing': '圣化', 'hallowed': '神圣的',
    'offerings': '奉献', 'offering': '奉献', 'corrupted': '腐化的',
    'instant': '立即', 'permanently': '永久', 'permanent': '永久的',
    'defend': '防御', 'defences': '防御', 'defence': '防御',
    'fanatic': '狂热', 'mercenary': '佣兵', 'archers': '弓手',
    'wildwood': '荒野林地', 'beast': '野兽', 'unleash': '释放',
    'baryatic': '重压', 'transfiguration': '变形', 'tension': '张力',
    'penance': '忏悔', 'viridian': '翠绿', 'farrul': '法瑞尔',
    'lucky': '幸运', 'unlucky': '不幸', 'provides': '提供', 'provide': '提供',
    'inherently': '固有地', 'inherent': '固有的', 'quantity': '数量',
    'found': '发现', 'higher': '更高', 'lower': '更低',
    'above': '以上', 'below': '以下', 'remain': '保持', 'longer': '更长',
    'ash': '灰烬', 'attributes': '属性', 'die': '死亡', 'dies': '死亡',
    'tenth': '十分之一', 'quarter': '四分之一', 'both': '两者',
    'damaged': '受伤的', 'fortified': '设防的', 'fortification': '筑城',
    'hexproof': '免疫诅咒', 'reserved': '保留的', 'reserve': '保留',
    'penetrate': '穿透', 'overcapped': '超出上限的', 'consecrated': '奉献的',
    'tincture': '酊剂', 'tinctures': '酊剂', 'herald': '先驱', 'banner': '战旗',
    'vaal': '瓦尔', 'burn': '燃烧', 'burning': '燃烧',
    'hold': '持有', 'ever': '曾经', 'never': '从不',
    'immediately': '立即', 'instantly': '立即',
    # 长尾单词（按残留词频补全，确保无英文残留）
    'different': '不同的', 'haven': '未曾', 't': '', 've': '',
    'ignore': '无视', 'ignores': '无视', 'than': '比', 'bonus': '加成', 'bonuses': '加成',
    'impaled': '穿刺的', 'place': '放置', 'eye': '之眼', 'item': '物品', 'items': '物品',
    'foulborn': '腐化', 'whichever': ' whichever', 'shrine': '神殿', 'primal': '原始',
    'wild': '野生', 'warcried': '战吼', 'spirit': '灵魂', 'cover': '覆盖', 'covered': '覆盖的',
    'explicit': '词缀', 'modifier': '词缀', 'modifiers': '词缀', 'magnitude': '幅度',
    'radiance': '光辉', 'relic': '圣物', 'most': '最多', 'gale': '疾风', 'force': '力量',
    'brine': '盐水', 'unbroken': '完整的', 'convergence': '汇聚', 'anger': '愤怒',
    'might': '力量', 'activate': '激活', 'activation': '激活', 'reduce': '降低',
    'reduces': '降低', 'crush': '碾压', 'already': '已经', 'doubled': '双倍的',
    'determination': '坚定', 'discipline': '纪律', 'nightblade': '夜刃',
    'malediction': '恶咒', 'filled': '填满的', 'filling': '填满', 'return': '返回',
    'able': '能够', 'grace': '优雅', 'starfall': '星落', 'feeders': '供给者',
    'spectral': '幽灵的', 'tiger': '猛虎', 'triggerbots': '触发机器人',
    'surging': '涌动', 'torrent': '洪流', 'shatter': '碎裂', 'shattered': '碎裂的',
    'bolt': '闪电', 'hatred': '憎恨', 'immune': '免疫', 'later': '之后',
    'get': '获得', 'recoup': '回复', 'infinite': '无限', 'utility': '功能',
    'death': '死亡', 'debilitate': '削弱', 'could': '可以', 'well': '充分',
    'wrath': '狂怒', 'exceeds': '超过', 'lowest': '最低的', 'attribute': '属性',
    'fishing': '钓鱼', 'line': '线', 'smoke': '烟雾', 'cloud': '云',
    'under': '处于', 'vivid': '鲜艳的', 'skitterbots': '爬虫机器人',
    'red': '红色', 'blue': '蓝色', 'missing': '缺少的', 'raging': '狂怒的',
    'left': '左', 'right': '右', 'global': '全局', 'overkill': '过量伤害',
    'would': '将', 'steal': '偷取', 'open': '打开', 'chests': '箱子',
    'chest': '箱子', 'spellslinger': '法术咏唱者', 'restoration': '恢复',
    'character': '角色', 'size': '尺寸', 'thrown': '投掷的', 'evade': '闪避',
    'nearest': '最近的', 'fewer': '更少的', 'stealth': '潜行', 'having': '拥有',
    'older': '更早的', 'battlemage': '战斗法师', 'recalled': '召回的',
    'attach': '附着', 'new': '新的', 'duelist': '决斗者', 'marauder': '野蛮人',
    'ranger': '游侠', 'shadow': '暗影', 'templar': '圣骑士', 'witch': '女巫',
    'interruption': '打断', 'convocation': '召集', 'spawn': '生成',
    'fungal': '真菌的', 'bypasses': '绕过', 'sixth': '六分之一',
    'proximity': '邻近', 'unearth': '掘墓', 'allowed': '允许',
    'draugurflames': '亡灵之焰', 'drop': '掉落', 'replaced': '替代的',
    'way': '方式', 'unfreeze': '解冻', 'causing': '导致', 'lessen': '减轻',
    'pacified': '安抚的', 'pacify': '安抚', 'display': '显示', 'moved': '移动',
    'unnerved': '威吓的', 'enfeeble': '衰弱', 'rucksack': '背包',
    'inventory': '背包', 'shots': '发射', 'barrage': '齐射', 'allied': '盟友的',
    'ms': '毫秒', 'alchemist': '炼金术士', 'genius': '天才', 'fanaticism': '狂热',
    'infusion': '灌注', 'embrace': '拥抱', 'affliction': '折磨', 'barkskin': '树皮',
    'misty': '薄雾的', 'reflection': '反射', 'ravenous': '贪婪的',
    'effigy': '雕像', 'unbound': '无束缚的', 'avatar': '化身', 'envy': '嫉妒',
    'haste': '急速', 'treat': '视为', 'inverted': '反转的', 'fail': '失败',
    'due': '由于', 'insufficient': '不足的', 'hoarfrost': '白霜', 'owner': '拥有者',
    'penalties': '惩罚', 'damageable': '可受伤的', 'damagable': '可受伤的',
    'long': '长', 'losing': '失去', 'malevolence': '恶意', 'splash': '溅射',
    'land': '落地', 'but': '但', 'monsters': '怪物', 'cluster': '集群',
    'passage': '通道', 'mycelium': '菌丝', 'tree': '树', 'large': '大的',
    'pride': '骄傲', 'chaotic': '混乱的', 'pierced': '穿透的',
    'colliding': '碰撞', 'terrain': '地形', 'punishment': '惩罚',
    'randomly': '随机地', 'farric': '法瑞克', 'fertile': '肥沃的',
    'minimap': '小地图', 'icons': '图标', 'reflects': '反射',
    'attackers': '攻击者', 'uncapped': '未封顶的', 'died': '死亡',
    'ruthless': '残忍的', 'party': '队伍', 'members': '成员',
    'str': '力量', 'dex': '敏捷', 'int': '智慧',
    'zealotry': '狂热',
    # 缩写（撇号形式）
    "you've": '你已', "haven't": '未曾', "you're": '你是', "don't": '不',
    "it's": '它是', "they've": '他们已', "doesn't": '不', "can't": '无法',
    "won't": '不会', "isn't": '不是', "hasn't": '未曾', "hadn't": '未曾',
    "wasn't": '不是', "weren't": '不是', "wouldn't": '不会', "couldn't": '无法',
    'a minimum of': '至少', 'a maximum of': '最多',
}

# 对引擎直译结果仍不理想或需统一措辞的条目做人工覆盖
TREE_STATS_OVERRIDES = {
    '1% increased Critical Strike Chance per point of Strength or Intelligence, whichever is lower':
        '每 1 点力量或智慧（取较低者），暴击率提高 1%',
    '15% increased Cooldown Recovery Rate of Movement Skills': '移动技能的冷却回复速度提高 15%',
    '30% increased Cooldown Recovery Rate of Movement Skills': '移动技能的冷却回复速度提高 30%',
    '4 to 8 added Fire Damage per 100 of Maximum Life or Maximum Mana, whichever is lower':
        '每 100 点最大生命或最大魔力（取较低者），附加 4 至 8 点火焰伤害',
    "40% increased Mana Regeneration if you've used a Movement Skill Recently":
        '如果你最近使用过移动技能，魔力回复速度提高 40%',
    'Every 4 seconds, Recover 1 Life for every 0.1 Life Recovery per second from Regeneration':
        '每 4 秒，每从回复获得 0.1 点每秒生命回复，回复 1 点生命',
    'Projectile Attack Hits deal up to 30% more Damage to targets at the start of their movement, dealing less Damage to targets as the projectile travels farther':
        '投射物攻击击中在目标开始移动时对其造成最多 30% 额外伤害，投射物飞行越远对其造成的伤害越低',
    'Skills Supported by Spell Totem are Crab Totems': '被法术图腾辅助的技能为蟹图腾',
    'Skills from Equipped Body Armour are Supported by Level 20 Fist of War':
        '来自已装备胸甲的技能被 20 级战争之拳辅助',
    'Skills from Equipped Body Armour are Supported by Level 30 Ancestral Call':
        '来自已装备胸甲的技能被 30 级先祖召唤辅助',
    'Spell Critical Strike Chance Bifurcates': '法术暴击率分流',
    'Spells you cast yourself gain Added Physical Damage equal to 75% of Life Cost, if Life Cost is not higher than the maximum you could spend':
        '你自己施放的法术获得附加物理伤害，数值等于生命消耗的 75%，前提是生命消耗不高于你的最大可消耗量',
    'Strike Skills which target additional Enemies can do so from 40% further away':
        '以额外敌人为目标的打击技能可以在远 40% 的距离外如此做',
    'Summon Skitterbots also summons a Scorching Skitterbot': '召唤飞掠者额外召唤一个灼烧飞掠者',
    'Summoned Golems are Resummoned 4 seconds after being Killed': '被召唤的魔像在被击杀 4 秒后重新召唤',
    'Tincture Effects Linger on you for 0.5 seconds per Mana Burn on you when the Tincture was deactivated, up to a maximum of 6 seconds':
        '酊剂停用时，你身上每层法力灼烧使酊剂效果在你身上持续 0.5 秒，最多 6 秒',
    'Tincture Effects also apply to Ranged Weapons': '酊剂效果同样适用于远程武器',
    'Tinctures deactivate when you have 12 or more Mana Burn': '当你拥有 12 层或更多法力灼烧时，酊剂失效',
    'Transfiguration of Body': '肉身变形',
    'Transfiguration of Mind': '心智变形',
    'Triggers Drowning Domain when Allocated': '分配时触发淹没领域',
    'Unsealed Spells gain 5% more Damage each time their effects Reoccur':
        '未封印的法术每次效果再次出现时获得 5% 额外伤害',
    'Vaal Skills deal 1% more Damage per Soul Required': '瓦尔技能每消耗 1 点灵魂，伤害额外提高 1%',
    'Vaal Skills have 20% chance to regain consumed Souls when used':
        '瓦尔技能使用时有 20% 几率重新获得消耗的灵魂',
    'When you take a Savage Hit, lose Baryatic Tension to recover that much Life, up to maximum':
        '当你承受野蛮击中时，失去重压张力以回复等量生命，最多至上限',
    'While affected by Glorious Madness, inflict Mania on Enemies within 6 metres every second':
        '受荣耀疯狂影响时，每秒对 6 米内的敌人施加狂躁',
    'While you have at least 3 Ghastly Eye Jewels socketed:': '当你镶嵌至少 3 个可怖之眼珠宝时：',
    'While you have at least 3 Hypnotic Eye Jewels socketed:': '当你镶嵌至少 3 个催眠之眼珠宝时：',
    'While you have at least 3 Murderous Eye Jewels socketed:': '当你镶嵌至少 3 个杀人之眼珠宝时：',
    'While you have at least 3 Searching Eye Jewels socketed:': '当你镶嵌至少 3 个搜寻之眼珠宝时：',
    'You and nearby Allies have Tailwind': '你与附近的盟友获得顺风',
    'You can hire a Mercenary permanently': '你可以永久雇佣一名佣兵',
    'You have Everlasting Sacrifice if at least 6 Corrupted Items are Equipped':
        '如果装备了至少 6 件腐化物品，你获得永恒牺牲',
    "You have Onslaught if you've changed Stance Recently": '如果你最近切换过姿态，你获得猛攻',
    'You have Shepherd of Souls if at least 4 Corrupted Items are Equipped':
        '如果装备了至少 4 件腐化物品，你获得灵魂牧者',
    'Your Hits ignore Enemy Monster Cold Resistances if all Equipped Rings are Cryonic Rings':
        '如果所有装备的戒指都是冰冷戒指，你的击中无视敌人怪物的冰霜抗性',
    'Your Hits ignore Enemy Monster Lightning Resistances if all Equipped Rings are Synaptic Rings':
        '如果所有装备的戒指都是突触戒指，你的击中无视敌人怪物的闪电抗性',
    'Your Mark Transfers to another Enemy within 3 metres when Marked Enemy dies':
        '被标记的敌人死亡时，你的印记会转移到 3 米内的另一个敌人身上',
    'Your Movement Speed is equal to the highest Movement Speed among Linked Players':
        '你的移动速度等于连接玩家中最高的移动速度',
    'Your Warcries attempt to shake extra items from Corpses': '你的战吼尝试从尸体中抖出额外物品',
}


# 少数「多句粘连」条目的译文行数少于续行片段数，无法按行一一对应，这里单独给出
SPLIT_OVERRIDES = {
    'Never deal Critical Strikes': '无法造成暴击',
    'Every 10 seconds:': '每 10 秒：',
    'Take 50% less Damage from Hits for 5 seconds': '受到的击中伤害降低 50%，持续 5 秒',
    'Take 75% less Damage over Time for 5 seconds': '受到的持续伤害降低 75%，持续 5 秒',
    # 同一续行片段出现在不同数值的 stat 中：数值放到含数字的片段，公共片段用无数值译文
    'Flasks adjacent to active Tinctures gain 2 charges when you Hit an':
        '用近战武器击中敌人时，与激活酊剂相邻的药水获得 2 层充能，',
    'Flasks adjacent to active Tinctures gain 3 charges when you Hit an':
        '用近战武器击中敌人时，与激活酊剂相邻的药水获得 3 层充能，',
    'Enemy with a Melee Weapon, no more than once every second': '每秒最多触发一次',
    'Auras from your Skills grant 2% increased Attack and Cast':
        '你技能的光环使攻击与施法速度加快 2%，',
    'Auras from your Skills grant 3% increased Attack and Cast':
        '你技能的光环使攻击与施法速度加快 3%，',
    'Speed to you and Allies': '且作用于你和友军',
    'Projectiles gain Damage as they travel farther, dealing up': '投射物的伤害随飞行距离提高，',
}


def read_templates():
    s = open(SRC, encoding='utf-8').read()
    vals = set()
    for block in re.findall(r'\["stats"\]\s*=\s*\{([^}]*)\}', s, re.S):
        # 源文件里有 Lua 反斜杠续行（"a\` 换行 `b"），Lua 会把换行和缩进吃掉，
        # 实际绘制的 key 是两句直接粘连。必须 re.S 跨行匹配 + 处理行连接。
        for v in re.findall(r'"((?:[^"\\]|\\.)*)"', block, re.S):
            v = re.sub(r'\\\r?\n[ \t]*', '', v)  # Lua 行连接
            vals.add(engine.unescape(v))
    return sorted(vals)


def read_glued_segments():
    """返回 {粘连key: [续行拆开的原始片段]}。

    tree.lua 里部分节点用 Lua 反斜杠续行把多条 stat 写成一串。实际绘制时
    这些 stat 可能按续行拆开逐条绘制（用户实测拆成独立 key 才能命中），
    所以除粘连 key 外，也把能逐行对应的片段单独写成 key。
    """
    s = open(SRC, encoding='utf-8').read()
    out = {}
    for block in re.findall(r'\["stats"\]\s*=\s*\{([^}]*)\}', s, re.S):
        for v in re.findall(r'"((?:[^"\\]|\\.)*)"', block, re.S):
            if not re.search(r'\\\r?\n', v):
                continue
            segs = [engine.unescape(x) for x in re.split(r'\\\r?\n[ \t]*', v)]
            glued = engine.unescape(re.sub(r'\\\r?\n[ \t]*', '', v))
            out[glued] = segs
    return out


def tree_main(s):
    """把单条天赋描述的主体改成中文语序（条件已先拆走）。"""
    # 每 X，Y —— 放在 increased/chance 之后处理，避免误拆 "for each"
    for pat, rep in [
        (r'^([\d.]+%)\s+chance to\s+(.+)$', r'\2的几率为\1'),
        (r'^([\d.]+%)\s+increased\s+(.+)$', r'\2提高\1'),
        (r'^([\d.]+%)\s+more\s+(.+)$', r'\2额外提高\1'),
        (r'^([\d.]+%)\s+(?:reduced|less)\s+(.+)$', r'\2降低\1'),
        (r'^(.+?)\s+has\s+([\d.]+%)\s+chance to\s+(.+)$', r'\1 \3的几率为\2'),
        (r'^(.+?)\s+have\s+([\d.]+%)\s+chance to\s+(.+)$', r'\1 \3的几率为\2'),
        (r'^(.+?)\s+(?:has|have)\s+([\d.]+%)\s+increased\s+(.+)$', r'\1的\3提高\2'),
        (r'^(.+?)\s+(?:has|have)\s+([\d.]+%)\s+more\s+(.+)$', r'\1的\3额外提高\2'),
        (r'^(.+?)\s+(?:has|have)\s+([\d.]+%)\s+(?:reduced|less)\s+(.+)$', r'\1的\3降低\2'),
        (r'^\+([\d.]+%?)\s+to\s+(.+)$', r'\2 +\1'),
        (r'^(.+?)\s+(?:has|have)\s+\+([\d.]+%?)\s+to\s+(.+)$', r'\1的\3 +\2'),
    ]:
        s2 = re.sub(pat, rep, s, count=1, flags=re.I)
        if s2 != s:
            return s2
    # "X per Y" / "X for each Y" -> "每 Y，X"
    m = re.match(r'^(.+?)\s+(?:per|for each)\s+(.+)$', s, re.I)
    if m and len(m.group(1)) > 3:
        return '每 ' + m.group(2) + '，' + m.group(1)
    return s


def translate(text):
    # 粘连续行 key 与人工覆盖优先（这些是多句连成一串，机器直译会完全错乱）
    if text in GLUED_ZH:
        return GLUED_ZH[text]
    if text in TREE_STATS_OVERRIDES:
        return TREE_STATS_OVERRIDES[text]
    # 条件状语与主体分别翻译，避免引擎句型规则跨越「，」边界错误匹配
    m = re.match(r'^(.+?)\s+(if|while|when)\s+(.+)$', text, re.I | re.S)
    if m and len(m.group(1)) > 4:
        main, conj, cond = m.group(1), m.group(2).lower(), m.group(3)
        head = '如果 ' if conj == 'if' else '当 '
        tail = '' if conj == 'if' else ' 时'
        return head + engine.translate_template(cond) + tail + '，' + engine.translate_template(tree_main(main))
    return engine.translate_template(tree_main(text))


def main():
    engine.TERMS.update(TREE_TERMS)
    engine.PHRASES = engine.build_phrases()
    templates = read_templates()
    rows = []
    index = {}  # key -> rows 下标；拆分的独立 key 优先覆盖旧机器译文
    for en in templates:
        zh = translate(en)
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(zh):
            print('占位符不一致:\n  EN:', repr(en), '\n  ZH:', repr(zh))
            raise SystemExit(1)
        index[en] = len(rows)
        rows.append((en, zh))

    # 国服官方译文优先级最高。粘连 key 一律压平成单行，避免带 \n 的整串不显示；
    # 含 \ 续行的 stat 另外按续行片段写独立 key，因为 PoB 绘制时按片段传入。
    qq_stats = load_qq_stats()
    official_count = 0
    flattened = 0
    for i, (en, zh) in enumerate(rows):
        official = qq_stats.get(en)
        if not official:
            continue
        if engine.PLACEHOLDER_RE.findall(en) != engine.PLACEHOLDER_RE.findall(official):
            print('国服译文占位符不一致，跳过:\n  EN:', repr(en), '\n  ZH:', repr(official))
            continue
        if '\n' in official:
            official = official.replace('\n', '')
            flattened += 1
        rows[i] = (en, official)
        official_count += 1
    print('国服官方译文覆盖: %d 条（映射共 %d 条，粘连 key 压平 %d 条）' %
          (official_count, len(qq_stats), flattened))

    # 所有含 \ 续行的 stat 都写拆分独立 key；拆分译文取带 \n 的国服原文，
    # 与已压平的粘连 key 并存，分别兼容两种绘制方式。
    split_count = 0
    split_owner = {}
    split_conflicts = []
    for glued, segs in read_glued_segments().items():
        zh = qq_stats.get(glued) or GLUED_ZH.get(glued)
        if not zh or '\n' not in zh:
            continue
        lines = zh.split('\n')
        if len(lines) != len(segs):
            continue
        for seg, line in zip(segs, lines):
            if engine.PLACEHOLDER_RE.findall(seg) != engine.PLACEHOLDER_RE.findall(line):
                continue
            if seg in split_owner and split_owner[seg] != glued and rows[index[seg]][1] != line:
                split_conflicts.append((seg, rows[index[seg]][1], line, split_owner[seg], glued))
            if seg in index:
                rows[index[seg]] = (seg, line)
            else:
                index[seg] = len(rows)
                rows.append((seg, line))
            split_owner[seg] = glued
            split_count += 1
    for seg, line in SPLIT_OVERRIDES.items():
        if seg in index:
            rows[index[seg]] = (seg, line)
        else:
            index[seg] = len(rows)
            rows.append((seg, line))
            split_count += 1
    print('额外写入/覆盖拆分的独立 stat key: %d 条' % split_count)
    split_conflicts = [c for c in split_conflicts if c[0] not in SPLIT_OVERRIDES]
    if split_conflicts:
        print('拆分 key 多语境冲突 %d 条（后者覆盖前者）:' % len(split_conflicts))
        for seg, old, new, g1, g2 in split_conflicts[:20]:
            print('  SEG:', repr(seg))
            print('    %s => %s' % (repr(g1), repr(old)))
            print('    %s => %s' % (repr(g2), repr(new)))

    residue = [(en, zh) for en, zh in rows if re.search(r'[A-Za-z]{2,}', zh)]
    if residue:
        print('英文残留 %d 条，示例:' % len(residue))
        for en, zh in residue[:40]:
            print(' ', en, '=>', zh)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('-- src/TreeData/3_30/tree.lua 的 ["nodes"].stats（天赋节点属性）译文\n')
        f.write('-- 由 tools/add_tree_stats.py 生成，请修改生成器后重新运行\n')
        f.write('local M = {\n')
        for en, zh in rows:
            def q(s):
                return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
            f.write('\t[%s] = %s,\n' % (q(en), q(zh)))
        f.write('}\n\nreturn M\n')
    print('已写入 %d 条 -> %s' % (len(rows), OUT))


if __name__ == '__main__':
    main()
