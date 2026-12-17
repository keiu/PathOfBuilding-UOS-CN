# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/skill_stat_descriptions.lua 的 text 模板。

只生成独立词典模块 src/Modules/I18n/zh_CN/StatDescriptions.lua，不改数据文件。
StatDescriber.lua 在格式化 {0} 占位符之前调用 I18n.T(desc.text)，
因此译文必须保留所有 {0} / {} / {0:+d} 占位符和 \n 换行。

策略：
  1) 占位符先保护成哨兵，避免被词条替换误伤；
  2) 优先复用现有 I18n 词典里的短词条 + 手工 PoE 术语表，按长度倒序整词替换；
  3) 处理 increased / more / reduced / chance / per / while 等句型，把数值放到中文习惯的位置；
  4) 剩余英文单词用词表兜底；无法翻译的保留原词并在统计里报出。
运行：python tools/add_stat_descriptions.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_dict import ROOT, DICT_DIR, read_all_text, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'skill_stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'StatDescriptions.lua')


def read_other_dict_text():
    """读取除本模块外的所有词典文本，避免自我查重/自我取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)

# ---------------------------------------------------------------------------
# 1) 术语表：覆盖 PoE 技能描述高频词。长词在前，短词在后。
# ---------------------------------------------------------------------------
TERMS = {
    # 伤害与属性
    'physical damage': '物理伤害', 'fire damage': '火焰伤害', 'cold damage': '冰霜伤害',
    'lightning damage': '闪电伤害', 'chaos damage': '混沌伤害', 'elemental damage': '元素伤害',
    'damage over time': '持续伤害', 'damage with hits': '击中伤害',
    'damage with ailments': '异常状态伤害', 'attack damage': '攻击伤害',
    'spell damage': '法术伤害', 'minion damage': '召唤物伤害',
    'critical strike chance': '暴击率', 'critical strike multiplier': '暴击伤害倍率',
    'critical strike': '暴击', 'crit chance': '暴击率',
    'attack speed': '攻击速度', 'cast speed': '施法速度', 'movement speed': '移动速度',
    'action speed': '行动速度', 'cooldown recovery rate': '冷却回复速度',
    'area of effect': '范围效果', 'area radius': '范围半径', 'radius': '半径',
    'projectile speed': '投射物速度', 'projectile damage': '投射物伤害',
    'energy shield': '能量护盾', 'maximum life': '最大生命', 'maximum mana': '最大魔力',
    'life regeneration': '生命回复', 'mana regeneration': '魔力回复',
    'all attributes': '全属性', 'strength': '力量', 'dexterity': '敏捷', 'intelligence': '智慧',
    'fire resistance': '火焰抗性', 'cold resistance': '冰霜抗性',
    'lightning resistance': '闪电抗性', 'chaos resistance': '混沌抗性',
    'elemental resistance': '元素抗性', 'all resistances': '所有抗性',
    'armour': '护甲', 'evasion rating': '闪避值', 'evasion': '闪避', 'ward': '结界',
    'spell block': '法术格挡', 'block chance': '格挡率', 'block': '格挡',
    # 机制
    'damage': '伤害', 'life': '生命', 'mana': '魔力', 'energy': '能量', 'soul': '灵魂',
    'power charge': '暴击球', 'frenzy charge': '狂怒球', 'endurance charge': '耐力球',
    'power, frenzy or endurance charge': '暴击球、狂怒球或耐力球',
    'charge': '球', 'rage': '怒火', 'trauma': '内伤', 'elusive': '迷踪',
    'onslaught': '猛攻', 'fortify': '护体', 'phasing': '相位', 'adrenaline': '肾上腺素',
    'corrupted blood': '腐化之血', 'bleeding': '流血', 'bleed': '流血',
    'poison': '中毒', 'ignite': '点燃', 'burning': '点燃', 'chill': '冰缓',
    'freeze': '冻结', 'shock': '感电', 'wither': '枯萎', 'scorch': '灼烧',
    'brittle': '易碎', 'sapped': '虚弱', 'ailment': '异常状态', 'ailments': '异常状态',
    'stun': '眩晕', 'knockback': '击退', 'impale': '穿刺', 'exposure': '暴露',
    'curse': '诅咒', 'hex': '诅咒', 'aura': '光环', 'buff': '增益', 'debuff': '减益',
    'summon': '召唤', 'totem': '图腾', 'trap': '陷阱', 'mine': '地雷',
    'brand': '烙印', 'ballista': '弩炮', 'minion': '召唤物', 'mirage': '幻影',
    'projecitle': '投射物', 'projectile': '投射物', 'volley': '齐射',
    'explosion': '爆炸', 'explode': '爆炸', 'burst': '爆发', 'nova': '新星',
    'slam': '猛击', 'strike': '打击', 'attack': '攻击', 'spell': '法术',
    'hit': '击中', 'hits': '击中', 'skill': '技能', 'support': '辅助',
    'gem': '宝石', 'socket': '插槽', 'link': '连接', 'quality': '品质',
    'cooldown': '冷却时间', 'duration': '持续时间', 'stage': '阶段', 'stack': '层',
    'corpse': '尸体', 'desecrate': '亵渎', 'flask': '药剂', 'jewel': '珠宝',
    'enemy': '敌人', 'enemies': '敌人', 'ally': '盟友', 'allies': '盟友',
    'monster': '怪物', 'boss': '首领', 'player': '玩家', 'you': '你', 'your': '你的',
    'nearby': '附近', 'maximum': '最大', 'minimum': '最小', 'base': '基础',
    'additional': '额外', 'total': '总', 'current': '当前', 'chance': '几率',
    # 动作（动词/名词）
    'deals': '造成', 'deal': '造成', 'dealing': '造成', 'inflicts': '施加',
    'inflict': '施加', 'applies': '施加', 'apply': '施加', 'grants': '授予',
    'grant': '授予', 'gains': '获得', 'gain': '获得', 'restores': '回复',
    'restore': '回复', 'recovers': '回复', 'recover': '回复', 'regenerates': '回复',
    'regenerate': '回复', 'converts': '转化', 'convert': '转化', 'consumes': '消耗',
    'consume': '消耗', 'spends': '消耗', 'spend': '消耗', 'triggers': '触发',
    'trigger': '触发', 'casts': '施放', 'cast': '施放', 'fires': '发射',
    'summons': '召唤', 'summoned': '召唤的', 'empowers': '强化', 'empower': '强化',
    'boosts': '增强', 'boost': '增强', 'enhances': '增强', 'enhance': '增强',
    'releases': '释放', 'release': '释放', 'stores': '储存', 'store': '储存',
    'absorbs': '吸收', 'absorb': '吸收', 'blocks': '格挡', 'blocked': '被格挡',
    'becomes': '变为', 'become': '变为', 'counts as': '视为', 'count as': '视为',
    'taken as': '视为', 'dealt to': '对', 'taken from': '从',
    # 元素/方向（单独词）
    'physical': '物理', 'fire': '火焰', 'cold': '冰霜', 'lightning': '闪电',
    'chaos': '混沌', 'elemental': '元素', 'cold damage over time': '冰霜持续伤害',
    # 其他常见词
    'one': '一个', 'two': '两个', 'three': '三个', 'four': '四个', 'five': '五个',
    'six': '六个', 'first': '第一个', 'second': '第二个', 'third': '第三个',
    'last': '最后一个', 'next': '下一个', 'each': '每个', 'every': '每',
    'all': '所有', 'any': '任何', 'none': '无', 'cannot': '无法', 'can': '可以',
    'will': '将', 'is': '为', 'are': '为', 'be': '被', 'been': '被', 'not': '不',
    'this': '此', 'that': '该', 'these': '这些', 'those': '那些', 'it': '它',
    'up to': '最多', 'at least': '至少', 'for': '持续', 'per second': '每秒',
    'per minute': '每分钟', 'per hit': '每次击中', 'per stack': '每层',
    'when': '当', 'while': '当', 'after': '之后', 'before': '之前', 'if': '如果',
    'with': '使用', 'without': '没有', 'from': '从', 'into': '进入', 'onto': '到',
    'of': '的', 'to': '至', 'and': '与', 'or': '或', 'the': '', 'a': '一个', 'an': '一个',
    # 单位 / 描述常用词（第一轮残留汇总）
    'metre': '米', 'metres': '米', 'meter': '米', 'meters': '米',
    'second': '秒', 'seconds': '秒', 'minute': '分钟', 'minutes': '分钟',
    'level': '等级', 'levels': '等级', 'length': '长度', 'width': '宽度',
    'radius': '半径', 'distance': '距离', 'time': '时间', 'response time': '反应时间',
    'area': '区域', 'sphere': '球体', 'rune': '符文', 'pulse': '脉冲',
    'blade': '刀刃', 'blades': '刀刃', 'wave': '波', 'waves': '波',
    'aftershock': '余震', 'shockwave': '冲击波', 'fragment': '碎片',
    'upfront cost': '前置消耗', 'upfront costs': '前置消耗', 'cost': '消耗', 'costs': '消耗',
    'recovery amount': '回复量', 'recovery': '回复', 'amount': '数量',
    'type': '类型', 'types': '类型', 'tag': '标签', 'tags': '标签',
    'matching': '匹配的', 'chosen': '选定的', 'selected': '选定的',
    'element': '元素', 'elements': '元素', 'affected': '受影响的', 'afflicted': '受影响的',
    'surrounding': '周围的', 'unreserved': '未保留的', 'reserved': '已保留的',
    'expired': '结束', 'expire': '结束', 'drained': '抽取', 'drain': '抽取',
    'moving': '移动时', 'stationary': '静止时', 'consumed': '消耗',
    'spent': '消耗', 'granted': '授予', 'created': '产生', 'create': '产生',
    'falls': '落下', 'fall': '落下', 'improved': '改善', 'improve': '改善',
    'breaks': '破坏', 'break': '破坏', 'increases': '提高', 'increase': '提高',
    'decreases': '降低', 'decrease': '降低', 'equal to': '等于', 'equal': '等于',
    'within': '在...内', 'against': '对', 'instead': '代替', 'also': '同时',
    'additional': '额外', 'extra': '额外', 'more': '额外提高', 'less': '降低',
    'increased': '提高', 'increasing': '提高', 'reduced': '降低', 'reducing': '降低',
    'fifth': '五分之一', 'fourth': '四分之一', 'third': '三分之一', 'half': '一半',
    'surround': '周围', 'target': '目标', 'targets': '目标', 'value': '数值',
    'effect': '效果', 'effects': '效果', 'duration': '持续时间', 'chance': '几率',
    'level per': '每等级', 'per level': '每等级', 'per second': '每秒',
    'that': '该', 'which': '该', 'where': '其中', 'there': '那里', 'here': '这里',
    'only': '仅', 'just': '仅', 'now': '现在', 'always': '始终', 'never': '从不',
    'active': '激活的', 'inactive': '未激活的', 'current': '当前', 'total': '总',
    'maximum': '最大', 'minimum': '最小', 'base': '基础', 'added': '附加的',
    'low': '低', 'high': '高', 'full': '满', 'empty': '空',
    # 第二轮残留
    'per': '每', 'used': '使用', 'use': '使用', 'uses': '使用', 'usable': '可用',
    'has': '拥有', 'have': '拥有', 'had': '拥有', 'as': '作为', 'plus': '加上',
    'valid': '有效', 'possible': '可能', 'if possible': '如可能', 'by': '通过',
    'by default': '默认', 'default': '默认', 'no more than': '不超过',
    'more than': '超过', 'no less than': '不少于', 'being': '', 'do': '执行',
    'does': '执行', 'perform': '执行', 'performs': '执行', 'exert': '施加',
    'exerted': '施加的', 'exerting': '施加', 'exerts': '施加',
    'repeat': '重复', 'repeats': '重复', 'remove': '移除', 'removed': '移除',
    'prevent': '阻止', 'prevents': '阻止', 'inherent': '固有', 'loss': '损失',
    'transform': '转化', 'transformed': '转化', 'into': '成为', 'random': '随机',
    'unique': '传奇', 'require': '需要', 'requiring': '需要', 'requirement': '需求',
    'requirements': '需求', 'between': '介于', 'count': '计算', 'counting': '计算',
    'strongest': '最强', 'ground': '地面', 'burning ground': '燃烧地面',
    'caustic ground': '腐蚀地面', 'channelling': '引导', 'channel': '引导',
    'reaches': '达到', 'reach': '达到', 'stops': '停止', 'stop': '停止',
    'circle': '圆环', 'beam': '光束', 'ground effect': '地面效果',
    'once': '一次', 'times': '次', 'savage': '野蛮', 'savage hit': '野蛮击中',
    'weapon': '武器', 'main hand': '主手', 'off hand': '副手',
    'level requirement': '等级需求', 'category': '类别', 'monster category': '怪物类别',
    'same': '相同', 'leaves': '离开', 'leave': '离开', 'zone': '区域',
    'last': '持续', 'until': '直到', 'extra': '额外', 'an': '一个',
    # 第三轮残留
    'no': '无', 'not': '不', 'frozen': '冻结', 'multiplier': '倍率',
    'virulence': '剧毒', 'agony crawler': '苦痛爬行者',
    'warcry': '战吼', 'warcries': '战吼', 'share': '共享', 'shares': '共享',
    'affects': '影响', 'affect': '影响', 'in front of': '在前方',
    'behind': '在后方', 'side': '侧', 'sides': '侧', 'point': '点', 'points': '点',
    'around': '周围', 'consecrated': '奉献', 'sap': '虚弱', 'sapped': '虚弱',
    'always': '始终', 'on': '在', 'in': '在', 'their': '其', 'its': '其',
    'were': '被', 'was': '被', 'will be': '将被', 'other': '其他',
    'struck': '击中', 'for every': '每', 'for each': '每',
    'spent on': '消耗于', 'casting': '施放', 'charge recovery': '充能回复',
    'stun threshold': '眩晕阈值', 'mana cost': '魔力消耗',
    'totems': '图腾', 'minions': '召唤物', 'skills': '技能', 'spells': '法术',
    'attacks': '攻击', 'on hit': '击中时', 'on kill': '击杀时',
    'on block': '格挡时', 'created from': '产生于', 'str': '力量',
    'dex': '敏捷', 'int': '智慧', 'maximum rage': '最大怒火',
    'physical damage over time': '物理持续伤害',
    # 第四轮残留（按词频补齐）
    'melee': '近战', 'take': '承受', 'takes': '承受', 'taken': '受到的',
    'at': '在', 'arrows': '箭矢', 'arrow': '箭矢', 'range': '射程',
    'power': '威力', 'intensity': '强度', 'they': '它们', 'them': '它们',
    'ring': '戒指', 'speed': '速度', 'final': '最终', 'rare': '稀有',
    'killing': '击杀', 'kill': '击杀', 'chain': '连锁', 'chains': '连锁',
    'causes': '导致', 'cause': '导致', 'caused': '导致', 'lose': '失去',
    'spiral': '螺旋', 'allocated': '分配的', 'tattoo': '纹身', 'rate': '速率',
    'shard': '碎片', 'shards': '碎片', 'golem': '魔像', 'golems': '魔像',
    'detonation': '引爆', 'detonated': '引爆', 'fired': '发射', 'near': '靠近',
    'dies': '死亡', 'impact': '冲击', 'blood': '鲜血', 'travel': '移动',
    'fissure': '裂隙', 'throwing': '投掷', 'frostbolt': '寒冰弹', 'steel': '钢铁',
    'sequence': '序列', 'wall': '墙壁', 'damaging': '造成伤害的', 'blow': '打击',
    'blows': '打击', 'pierce': '穿透', 'pierces': '穿透', 'sentinel': '哨兵',
    'sentinels': '哨兵', 'split': '分裂', 'previous': '前一个', 'ends': '结束',
    'momentum': '动量', 'storms': '风暴', 'fury': '狂怒', 'critical': '暴击',
    'stronger': '更强', 'angle': '角度', 'applied': '施加的', 'frenzy': '狂怒',
    'spikes': '尖刺', 'recently': '最近', 'ragestorm': '狂怒风暴',
    'faster': '更快', 'call': '呼唤', 'ruby': '红玉', 'sapphire': '蓝玉',
    'topaz': '黄玉', 'though': '尽管', 'penetrates': '穿透', 'double': '双倍',
    'reduction': '降低', 'direction': '方向', 'modifiers': '修正',
    'orb': '宝珠', 'flight': '飞行', 'frequency': '频率', 'hammer': '锤',
    'secondary': '次要', 'smaller': '更小', 'towards': '朝向', 'holy': '神圣',
    'cursed': '被诅咒的', 'spore': '孢子', 'spread': '扩散',
    'inspiration': '灵感', 'flame': '火焰', 'caught': '被捕获',
    'sacred': '神圣', 'ascended': '升华的', 'start': '开始', 'leeched': '偷取',
    'leeches': '偷取', 'down': '倒下', 'combat': '战斗', 'rush': '冲刺',
    'consuming': '消耗', 'phantasm': '幻影', 'light': '光芒',
    'ignited': '被点燃的', 'remaining': '剩余', 'bark': '树皮',
    'sacrificed': '牺牲', 'sacrifice': '牺牲', 'hunger': '饥饿',
    'ghorr': '格奥尔', 'ancestrally': '受先祖加持的', 'lingering': '持续的',
    'makes': '使', 'initial': '初始', 'farther': '更远',
    'fortification': '防御工事', 'pod': '荚', 'reflected': '反射',
    'over': '超过', 'hindered': '阻碍', 'add': '增加', 'adds': '增加',
    'add': '增加', 'damage': '伤害', 'reduced': '降低', 'increased': '提高',
    # 第五轮残留
    'arcane surge': '秘术增强', 'glorious madness': '荣耀疯狂',
    'bladestorm': '剑刃风暴', 'bladestorms': '剑刃风暴',
    'wakened': '觉醒', 'aegis': '神盾', 'branching': '分支',
    'animated': '活化', 'arcane': '秘术', 'critically': '暴击时',
    'back': '返回', 'prior': '先前的', 'using': '使用', 'plague': '瘟疫',
    'stuck': '卡住', 'location': '位置', 'dissipate': '消散',
    'improvement': '提升', 'wisps': '幽魂', 'madness': '疯狂',
    'snap': '猛击', 'blind': '致盲', 'slower': '更慢', 'non': '非',
    'modified': '修改的', 'regenerated': '回复的', 'placed': '放置',
    'items': '物品', 'highest': '最高', 'bone': '骸骨', 'stunning': '眩晕',
    'past': '过去', 'linger': '残留', 'shell': '外壳', 'based': '基于',
    'lost': '失去', 'during': '期间', 'normal': '普通', 'magic': '魔法',
    'snare': '束缚', 'prevention': '预防', 'then': '然后',
    'innervation': '灌注', 'seal': '封印', 'equipped': '已装备',
    'warriors': '战士', 'raised': '提高', 'change': '改变',
    'disgorge': '喷吐', 'primary': '主要', 'presence': '存在',
    'shattering': '碎裂', 'throws': '投掷', 're': '重新',
    'surge': '涌动', 'barnacle': '藤壶', 'rupture': '破裂',
    'cleave': '顺劈', 'shaper': '塑形者', 'storm': '风暴',
    'cruelty': '残暴', 'dark': '黑暗', 'thorn': '荆棘',
    'maimed': '残废', 'knock': '击退', 'feeding': '喂养',
    'field': '领域', 'cascade': '连锁', 'gathering': '聚集',
    'gluttony': '暴食', 'hitting': '击中', 'accuracy': '命中',
    'rating': '值', 'infecting': '感染', 'maim': '残废',
    'sharpshooters': '神射手', 'purity': '纯净', 'fork': '分裂',
    'returning': '回归', 'form': '形态', 'dead': '死亡',
    'kinetic': '动能', 'snipe': '狙击', 'throw': '投掷',
    'recharge': '充能', 'incubating': '孵化', 'implosion': '内爆',
    'tertiary': '第三', 'refresh': '刷新', 'hand': '手',
    'occur': '发生', 'hammerfall': '锤击', 'remote': '远程',
    'resistance': '抗性', 'close': '近', 'non-triggered': '非触发',
    'void': '虚空', 'spawned': '生成',
    # 第六轮残留
    "you're": '你', "you've": '你已', "you'll": '你将',
    "don't": '不', "doesn't": '不', 'bounces': '弹跳', 'bounce': '弹跳',
    'culls': '终结', 'cull': '终结', 'reservation': '保留',
    'reservations': '保留', 'call down': '召唤', 'line': '光束',
    'otherwordly pressure': '异界压力', 'is over': '结束',
    'on enemies': '对敌人', 'near it': '附近',
}

# ---------------------------------------------------------------------------
# 2) 从现有 I18n 词典抽取可作短语替换的短词条
# ---------------------------------------------------------------------------
def unescape(s):
    return s.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"').replace('\\\\', '\\')


def build_phrases():
    existing = {}
    for k, v in re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', read_other_dict_text()):
        k, v = unescape(k), unescape(v)
        if not re.fullmatch(r"[A-Za-z][A-Za-z '\-/&]*", k):
            continue
        if not re.search(r'[\u4e00-\u9fff]', v):
            continue
        # 排除宝石名译文（带「（辅）」后缀会破坏 stat 描述）
        if '(辅)' in v or '（辅）' in v or 'Support' in v:
            continue
        # 只取多词短语；单词交给 TERMS 兜底，避免 4000 条正则拖慢生成
        if ' ' not in k:
            continue
        if len(k) > 60 or any(w in k.lower().split() for w in ('increased', 'reduced', 'more', 'less', 'chance')):
            continue
        existing[k.lower()] = v
    phrases = dict(existing)
    phrases.update(TERMS)
    return [(re.compile(r'(?<![A-Za-z])' + re.escape(en) + r'(?![A-Za-z])', re.I), zh)
            for en, zh in sorted(phrases.items(), key=lambda kv: -len(kv[0]))]


PHRASES = build_phrases()

# ---------------------------------------------------------------------------
# 3) 翻译主流程
# ---------------------------------------------------------------------------
PLACEHOLDER_RE = re.compile(r'\{[^{}]*\}')


def protect(text):
    slots = []

    def repl(m):
        slots.append(m.group(0))
        return '\x01%d\x01' % (len(slots) - 1)

    return PLACEHOLDER_RE.sub(repl, text), slots


def restore(text, slots):
    return re.sub(r'\x01(\d+)\x01', lambda m: slots[int(m.group(1))], text)


def apply_word_map(text):
    def repl(m):
        word = m.group(0)
        low = word.lower()
        if low in TERMS:
            return TERMS[low]
        # 简单词形还原：复数 / 过去式 / 进行时
        for suffix in ('ies', 'es', 's', 'ed', 'ing'):
            if low.endswith(suffix) and len(low) > len(suffix) + 2:
                stem = low[:-len(suffix)] + ('y' if suffix == 'ies' else '')
                if stem in TERMS:
                    return TERMS[stem]
        return word
    return re.sub(r"[A-Za-z][A-Za-z'\-]*", repl, text)


# 在翻译单词之前，先把英文常见句型改写成中文语序。
# 占位符已被替换成哨兵，这里的值形如 "\x010\x01%" 或 "100%"。
SENTENCE_RULES = [
    (r'^(.*?)\s+applies\s+(.+?%)\s+increased\s+(.+)$', r'\1使\3提高\2'),
    (r'^(.*?)\s+applies\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\1使\3降低\2'),
    (r'^(.*?)\s+grants?\s+(.+?%)\s+increased\s+(.+)$', r'\1授予\3提高\2'),
    (r'^(.*?)\s+grants?\s+(.+?%)\s+more\s+(.+)$', r'\1授予\3额外提高\2'),
    (r'^(.*?)\s+grants?\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\1授予\3降低\2'),
    (r'^(.*?)\s+deals\s+(.+?%)\s+increased\s+(.+)$', r'\1造成的\3提高\2'),
    (r'^(.*?)\s+deals\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\1造成的\3降低\2'),
    (r'^(.*?)\s+deals\s+(.+?%)\s+more\s+(.+)$', r'\1使\3额外提高\2'),
    (r'^(.*?)\s+(?:has|have)\s+(.+?%)\s+more\s+(.+)$', r'\1的\3额外提高\2'),
    (r'^(.*?)\s+(?:has|have)\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\1的\3降低\2'),
    (r'^(.*?)\s+(?:have|has)\s+(.+?%)\s+increased\s+(.+)$', r'\1的\3提高\2'),
    (r'^(.*?)\s+(?:have|has)\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\1的\3降低\2'),
    (r'^(.*?)\s+(?:have|has)\s+(.+?%)\s+more\s+(.+)$', r'\1的\3额外提高\2'),
    (r'^Deals\s+(.+?%)\s+more\s+(.+)$', r'\2额外提高\1'),
    (r'^Deals\s+(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\2降低\1'),
    (r'^(.+?%)\s+increased\s+(.+)$', r'\2提高\1'),
    (r'^(.+?%)\s+(?:reduced|less)\s+(.+)$', r'\2降低\1'),
    (r'^(.+?%)\s+more\s+(.+)$', r'\2额外提高\1'),
    (r'^(.+?%)\s+chance to\s+(.+)$', r'\2的几率为\1'),
    (r'^chance to\s+(.+)$', r'有几率\1'),
    (r'^(.*?)\s+while\s+(.+)$', r'当\2时，\1'),
    (r'^(.*?)\s+when\s+(.+)$', r'当\2时，\1'),
    (r'^(.*?)\s+if\s+(.+)$', r'如果\2，\1'),
    (r'^Adds\s+(.+?)\s+to\s+(.+?)\s+(.+)$', r'增加\1至\2点\3'),
    (r'^Deals\s+(.+?)\s+to\s+(.+?)\s+(.+)$', r'造成\1至\2点\3'),
]
SENTENCE_RULES = [(re.compile(p, re.I | re.S), r) for p, r in SENTENCE_RULES]


def restructure_line(line):
    # "within 6 metres" -> "6米内"
    line = re.sub(r'within\s+(\x01\d+\x01|\d+(?:\.\d+)?)\s+metres?', r'\1米内', line, flags=re.I)
    for pattern, repl in SENTENCE_RULES:
        m = pattern.match(line)
        if m:
            return m.expand(repl)
    return line


def cleanup(line):
    line = line.replace("'s ", '的').replace("'s", '的')
    line = re.sub(r'\s+', ' ', line).strip()
    line = re.sub(r'(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])', '', line)
    line = re.sub(r'\s+([，。；：、）】])', r'\1', line)
    line = re.sub(r'([（【])\s+', r'\1', line)
    line = re.sub(r'\s+([%}])', r'\1', line)
    return line


def translate_template(text):
    protected, slots = protect(text)
    # 先按英文句型调整语序，再做词语替换，避免把中文片段错误重排
    lines = [restructure_line(l) for l in protected.split('\n')]
    translated = []
    for line in lines:
        for pattern, zh in PHRASES:
            line = pattern.sub(zh, line)
        line = apply_word_map(line)
        translated.append(cleanup(line))
    return restore('\n'.join(translated), slots)


def lua_escape(s):
    return (s.replace('\\', '\\\\').replace('"', '\\"')
             .replace('\n', '\\n').replace('\t', '\\t').replace('\r', '\\r'))


def main():
    raw = open(SRC, encoding='utf-8').read()
    templates = sorted(set(unescape(v) for v in re.findall(r'\btext\s*=\s*"((?:[^"\\]|\\.)*)"', raw)))
    # 查重时排除本次要重写的模块，否则第二次运行会跳过所有词条
    skip = existing_keys(read_other_dict_text())
    rows = []
    residue = []
    for en in templates:
        if en in skip:
            continue
        zh = translate_template(en)
        rows.append((en, zh))
        plain = PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: skill_stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_stat_descriptions.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
        for en, zh in rows:
            fh.write('\t["%s"] = "%s",\n' % (lua_escape(en), lua_escape(zh)))
        fh.write('}\n')

    print('模板总数:', len(templates), '跳过已有:', len(templates) - len(rows), '写入:', len(rows))
    print('仍有英文残留:', len(residue))
    for en, zh in residue[:40]:
        print('  EN:', repr(en[:120]))
        print('  ZH:', repr(zh[:120]))


if __name__ == '__main__':
    main()
