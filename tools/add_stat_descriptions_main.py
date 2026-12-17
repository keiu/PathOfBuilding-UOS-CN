# -*- coding: utf-8 -*-
"""
翻译 src/Data/StatDescriptions/stat_descriptions.lua 的 text 模板。

生成的词典模块：src/Modules/I18n/zh_CN/StatDescriptionsMain.lua
（与 skill_stat_descriptions.lua 的 StatDescriptions.lua 分开，便于维护。）

翻译引擎复用 tools/add_stat_descriptions.py 的术语表、句型规则与工具函数；
只把源数据、输出模块和去重范围换成本文件对应的值。

StatDescriber.lua 已在 {0} 占位符替换前调用 I18n.T(desc.text)，
因此译文必须保留 {0} / {} / {0:+d} 占位符与 \n 换行。

运行：python tools/add_stat_descriptions_main.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_stat_descriptions as engine
from i18n_dict import ROOT, DICT_DIR, read_all_text, existing_keys

SRC = os.path.join(ROOT, 'src', 'Data', 'StatDescriptions', 'stat_descriptions.lua')
OUT = os.path.join(DICT_DIR, 'StatDescriptionsMain.lua')

# stat_descriptions.lua 是「物品词缀 / 天赋 / 联盟机制」描述，
# 与技能描述相比有大量物品系统专名。这里补充高频词，长词在前。
EXTRA_TERMS = {
    # 物品 / 装备系统
    'passive skill': '被动技能', 'passive skills': '被动技能', 'passive': '被动', 'passives': '被动',
    'notable passive': '核心被动', 'notable': '核心', 'keystone': '基石',
    'added passive skill': '添加的被动技能', 'allocated passive': '已分配的被动',
    'unallocated passive': '未分配的被动', 'unallocated passives': '未分配的被动',
    'item': '物品', 'items': '物品', 'item rarity': '物品稀有度', 'item quantity': '物品数量',
    'rarity': '稀有度', 'quantity': '数量', 'modifier': '修正', 'modifiers': '修正',
    'explicit modifier': '词缀', 'implicit modifier': '隐式词缀',
    'explicit': '词缀', 'implicit': '隐式', 'crafted': '工艺的', 'crafted modifier': '工艺词缀',
    'drop': '掉落', 'drops': '掉落', 'dropped': '掉落的', 'dropping': '掉落',
    'drop rate': '掉落率', 'contains': '含有', 'contain': '含有', 'containing': '含有',
    'contained': '含有的', 'found': '发现', 'find': '发现', 'equipment': '装备',
    'equipped': '已装备', 'equip': '装备', 'unequipped': '未装备',
    'wielding': '装备时', 'wield': '装备', 'wields': '装备', 'unarmed': '空手',
    'dual wielding': '双持', 'dual': '双持', 'holding': '持握', 'hold': '持握',
    'shield': '盾牌', 'shields': '盾牌', 'bow': '弓', 'bows': '弓', 'chest': '胸甲',
    'chestplate': '胸甲', 'body armour': '胸甲', 'helmet': '头盔', 'boots': '靴子',
    'gloves': '手套', 'ring': '戒指', 'rings': '戒指', 'amulet': '项链', 'belt': '腰带',
    'weapon': '武器', 'weapons': '武器', 'wand': '法杖', 'wands': '法杖',
    'dagger': '匕首', 'daggers': '匕首', 'claw': '利爪', 'claws': '利爪',
    'axe': '斧', 'axes': '斧', 'sword': '剑', 'swords': '剑', 'mace': '锤', 'maces': '锤',
    'sceptre': '权杖', 'sceptres': '权杖', 'staff': '长杖', 'staves': '长杖',
    'quiver': '箭袋', 'offhand': '副手', 'mainhand': '主手',
    'currency': '通货', 'divination card': '命运卡', 'divination cards': '命运卡',
    'card': '卡片', 'cards': '卡片', 'essence': '精华', 'essences': '精华',
    'fossil': '化石', 'fossils': '化石', 'resonator': '共振器', 'talisman': '护符',
    'talismans': '护符', 'jewellery': '珠宝首饰', 'relic': '遗物', 'relics': '遗物',
    'socket': '插槽', 'sockets': '插槽', 'linked': '连接', 'link': '连接',
    'corrupted': '腐化的', 'corruption': '腐化', 'uncorrupted': '未腐化的',
    'synthesised': '合成的', 'synthesized': '合成的', 'fractured': '破裂的',
    'influenced': '势力影响的', 'elder': '塑形者', 'shaper': '塑形者',
    'warlord': '战帅', 'redeemer': '救赎者', 'crusader': '十字军', 'hunter': '猎人',
    'crafted': '工艺的', 'enchanted': '附魔的', 'enchant': '附魔',
    'quality': '品质', 'tier': '阶', 'level': '等级', 'attribute': '属性', 'attributes': '属性',
    'defence': '防御', 'defences': '防御', 'armour': '护甲', 'evasion': '闪避',
    'energy shield': '能量护盾', 'ward': '结界',
    # 地图 / 联盟机制
    'map': '地图', 'maps': '地图', 'vaal': '瓦尔', 'atlas': '图鉴',
    'shrine': '神殿', 'shrines': '神殿', 'strongbox': '宝箱', 'strongboxes': '宝箱',
    'ultimatum': '最后通令', 'ultimatums': '最后通令', 'heist': '盗贼', 'heists': '盗贼',
    'rogue': '盗贼', 'rogues': '盗贼', 'breach': '裂隙', 'breaches': '裂隙',
    'blight': '枯萎', 'delirium': '癫狂', 'incursion': '入侵', 'temple': '神庙',
    'abyss': '深渊', 'abysses': '深渊', 'abyssal': '深渊的', 'bes': '贝斯',
    'expedition': '远征', 'harvest': '丰收', 'ritual': '仪式', 'metamorph': '异变',
    'legion': '军团', 'conqueror': '征服者', 'conquered': '征服的',
    'scourge': '灾祸', 'crucible': '熔炉', 'eldritch': '远古的', 'eldritch': '远古的',
    'altar': '祭坛', 'altars': '祭坛', 'ember': '余烬', 'blessing': '祝福',
    'catalyst': '催化剂', 'catalysts': '催化剂', 'oil': '机油', 'oils': '机油',
    'splinter': '碎片', 'splinters': '碎片', 'fragment': '碎片', 'fragments': '碎片',
    'totem': '图腾', 'totems': '图腾', 'tower': '塔', 'towers': '塔',
    'banner': '战旗', 'banners': '战旗', 'tormented': '受折磨的', 'possessed': '被附身的',
    'spirit': '灵魂', 'spirits': '灵魂', 'ghost': '幽魂', 'spectre': '幽魂',
    'spectres': '幽魂', 'corpse': '尸体', 'corpses': '尸体',
    'labyrinth': '迷宫', 'izaro': '伊扎罗', 'trials': '试炼',
    'wombgift': '先祖礼物', 'wombgifts': '先祖礼物', 'avatar': '化身',
    'harbringers': '先驱', 'harbingers': '先驱', 'harbinger': '先驱',
    'perandus': '佩兰德斯', ' demons': '恶魔', 'demons': '恶魔',
    'exile': '流亡者', 'exiles': '流亡者', 'torment': '折磨',
    'seismic': '地震的', 'meteor': '陨石', 'meteorite': '陨石',
    'conflux': '汇流', 'flame': '火焰', 'ashes': '灰烬',
    'divine': '神圣的', 'unholy': '邪恶的', 'pristine': '纯净的',
    'prismatic': '棱彩的', 'chromatic': '多彩的', 'empowered': '强化的',
    'imprisoned': '囚禁的', 'suppressed': '压制的', 'suppress': '压制',
    'immune': '免疫', 'immunity': '免疫', 'fortified': '加固',
    'birthed': '诞生', 'birth': '诞生', 'slain': '击杀', 'slay': '击杀',
    'dealt': '造成', 'deal': '造成', 'awakened': '觉醒的', 'wakened': '觉醒的',
    'anomalous': '异常的', 'divergent': '分歧的', 'phantom': '幻影的',
    'efficiency': '效率', 'magnitude': '幅度', 'magnitudes': '幅度',
    'summoned': '召唤的', 'summons': '召唤物', 'revived': '复活的', 'revive': '复活',
    'respawn': '重生', 'spawn': '生成', 'spawns': '生成', 'spawned': '生成',
    'immediate': '立即', 'instant': '瞬间', 'instantly': '瞬间',
    'left': '左侧', 'right': '右侧', 'opening': '开启', 'open': '开启',
    'duplicate': '复制', 'duplicated': '复制', 'copied': '复制',
    'lucky': '幸运', 'unlucky': '不幸', 'reroll': '重掷',
    'randomly': '随机', 'random': '随机', 'selected': '选定的', 'choose': '选择',
    'chosen': '选定的', 'matching': '匹配的',
    'beneficial': '有益的', 'adverse': '不利的', 'affliction': '折磨',
    'bloodline': '血脉', 'notable passive skill': '核心被动技能',
    'ascendancy': '升华', 'ascendant': '升华者', 'pantheon': '万神殿',
    'tattoo': '纹身', 'tattoos': '纹身',
    # 通用动词 / 形容词（补高频残留）
    'been': '被', 'were': '被', 'was': '被', 'having': '拥有',
    'receives': '获得', 'receive': '获得', 'received': '获得的',
    'reflects': '反射', 'reflect': '反射', 'reflected': '反射的',
    'pierces': '穿透', 'pierce': '穿透', 'piercing': '穿透的',
    'avoids': '避免', 'avoid': '避免', 'ignores': '忽略', 'ignore': '忽略',
    'taunted': '嘲讽', 'taunt': '嘲讽', 'stunned': '眩晕', 'stun': '眩晕',
    'intimidate': '威吓', 'intimidated': '威吓', 'hinder': '阻碍', 'hindered': '阻碍',
    'unnerve': '瓦解', 'expose': '暴露', 'exposed': '暴露的',
    'marked': '标记的', 'mark': '标记', 'blinded': '致盲', 'blind': '致盲',
    'weakened': '削弱', 'weaken': '削弱', 'vulnerability': '易伤',
    'maimed': '残废', 'maim': '残废', 'cursed': '被诅咒的',
    'taunting': '嘲讽', 'bypass': '无视', 'bypasses': '无视',
    'cover': '覆盖', 'covered': '覆盖的', 'deafened': '震聋',
    'flayed': '剥皮', 'siphoning': '汲取', 'siphon': '汲取',
    'shatter': '粉碎', 'shattered': '粉碎的', 'shattering': '粉碎',
    'sacrifice': '牺牲', 'sacrificed': '牺牲的', 'offerings': '供品',
    'offering': '供品', 'animate': '活化', 'animated': '活化的',
    'commandment': '诫命', 'decree': '法令', 'edict': '法令',
    'wishes': '愿望', 'wish': '愿望', 'memento': '纪念品',
    'pact': '契约', 'bargain': '契约', 'corrupting': '腐化',
    'recouped': '回复', 'recoup': '回复', 'leeching': '偷取',
    'suppression': '压制', 'retaliation': '反击',
    'duelling': '决斗', 'gladiator': '角斗士', 'gladiators': '角斗士',
    'men': '人', 'women': '人', 'followers': '追随者', 'members': '成员',
    'party': '队伍', 'players': '玩家', "players'": '玩家的', 'yourself': '你自己',
    'themselves': '他们自己', 'themself': '自身', 'itself': '自身',
    'herself': '自身', 'himself': '自身', 'myself': '自身',
    'they': '它们', 'them': '它们', 'their': '它们的', 'its': '其',
    'whose': '其', 'whom': '其', 'who': '谁', 'which': '该',
    'what': '什么', 'where': '其中', 'when': '当', 'why': '为何',
    'than': '比', 'then': '然后', 'thus': '因此', 'therefore': '因此',
    'because': '因为', 'although': '尽管', 'though': '尽管',
    'unless': '除非', 'until': '直到', 'already': '已经', 'still': '仍然',
    'never': '从不', 'always': '始终', 'often': '经常', 'sometimes': '有时',
    'might': '可能', 'may': '可能', 'could': '可以', 'would': '将',
    'should': '应', 'must': '必须', 'shall': '将',
    'many': '许多', 'much': '许多', 'fewer': '更少', 'fewer of': '更少的',
    'more of': '更多的', 'several': '数个', 'couple': '两个',
    'small': '小', 'large': '大', 'big': '大', 'tiny': '微小',
    'higher': '更高', 'lower': '更低', 'highest': '最高', 'lowest': '最低',
    'above': '以上', 'below': '以下', 'under': '以下', 'over': '以上',
    'near': '靠近', 'nearby': '附近', 'close': '近', 'far': '远',
    'farther': '更远', 'together': '一起', 'apart': '分开',
    'single': '单个', 'double': '双倍', 'triple': '三倍',
    'twice': '两次', 'another': '另一个', 'other': '其他', 'others': '其他',
    'same': '相同', 'different': '不同', 'each': '每个', 'every': '每',
    'both': '两者', 'either': '任一', 'neither': '两者都不',
    'takes': '承受', 'take': '承受', 'taken': '受到的',
    'loses': '失去', 'lose': '失去', 'lost': '失去', 'loss': '损失',
    'gains': '获得', 'gain': '获得', 'grants': '授予', 'grant': '授予',
    'granted': '授予的', 'giving': '给予', 'gives': '给予', 'give': '给予',
    'given': '给予的', 'holds': '持有', 'have': '拥有', 'has': '拥有',
    'had': '拥有', 'having': '拥有',
    'spends': '消耗', 'spend': '消耗', 'spent': '消耗',
    'uses': '使用', 'use': '使用', 'used': '使用', 'using': '使用',
    'makes': '使', 'make': '使', 'made': '使',
    'becomes': '变为', 'become': '变为', 'turned': '转为', 'turn': '转为',
    'counts': '计算', 'count': '计算', 'considered': '视为',
    'acts': '作为', 'act': '作为', 'serves': '作为',
    'deals': '造成', 'deal': '造成', 'dealing': '造成',
    'dealt': '造成', 'dealt to': '对', 'taken from': '从',
    'placed': '放置', 'place': '放置', 'placement': '放置',
    'removed': '移除', 'remove': '移除', 'destroys': '摧毁',
    'destroy': '摧毁', 'destroyed': '摧毁的', 'corpse': '尸体',
    'drops': '掉落', 'drop': '掉落', 'dropped': '掉落的',
    'gathered': '收集', 'gather': '收集', 'collected': '收集',
    'reward': '奖励', 'rewards': '奖励', 'bonus': '奖励',
    'chest': '箱子', 'chests': '箱子', 'hold': '持有',
    'size': '大小', 'area': '区域', 'radius': '半径',
    'range': '范围', 'distance': '距离', 'width': '宽度',
    'height': '高度', 'length': '长度', 'diameter': '直径',
    'metres': '米', 'metre': '米', 'meters': '米', 'meter': '米',
    'second': '秒', 'seconds': '秒', 'minute': '分钟', 'minutes': '分钟',
    'hour': '小时', 'hours': '小时',
    'attack': '攻击', 'attacks': '攻击', 'attacker': '攻击者', 'attackers': '攻击者',
    'spell': '法术', 'spells': '法术', 'hit': '击中', 'hits': '击中',
    'hitting': '击中', 'hit by': '被', 'struck': '击中',
    'kill': '击杀', 'kills': '击杀', 'killing': '击杀', 'slain': '击杀',
    'die': '死亡', 'dies': '死亡', 'death': '死亡', 'dying': '死亡',
    'damage': '伤害', 'damages': '伤害', 'damaging': '造成伤害的',
    'leech': '偷取', 'leeched': '偷取', 'leeching': '偷取',
    'regen': '回复', 'regeneration': '回复', 'recover': '回复',
    'recovered': '回复', 'restores': '回复', 'restore': '回复',
    'refill': '充满', 'refills': '充满',
    'charged': '充能', 'charge': '充能', 'charges': '充能',
    'cooldown': '冷却时间', 'duration': '持续时间',
    'debuff': '减益', 'buff': '增益', 'buffs': '增益',
    'curse': '诅咒', 'curses': '诅咒', 'hex': '诅咒',
    'aura': '光环', 'auras': '光环',
    'herald': '先驱', 'aspect': '形态', 'aspect of': '形态',
    'stance': '姿态', 'stances': '姿态',
    'move': '移动', 'moving': '移动时', 'movement': '移动',
    'speed': '速度', 'velocity': '速度',
    'projectile': '投射物', 'projectiles': '投射物',
    'area of effect': '范围效果', 'aoe': '范围效果',
    'critical strike': '暴击', 'critical': '暴击', 'crit': '暴击',
    'accuracy': '命中', 'rating': '值',
    'block': '格挡', 'blocks': '格挡', 'blocked': '被格挡',
    'evade': '闪避', 'evaded': '闪避的', 'evasion': '闪避',
    'dodge': '躲避', 'dodged': '躲避的',
    'suppress': '压制', 'suppressed': '压制的', 'suppression': '压制',
    'avoid': '避免', 'avoids': '避免',
    'stun': '眩晕', 'stuns': '眩晕', 'stunned': '眩晕',
    'freeze': '冻结', 'frozen': '冻结', 'freezes': '冻结',
    'chill': '冰缓', 'chilled': '冰缓的', 'chills': '冰缓',
    'shock': '感电', 'shocked': '感电的', 'shocks': '感电',
    'ignite': '点燃', 'ignited': '被点燃的', 'ignites': '点燃',
    'burn': '燃烧', 'burning': '燃烧的', 'burns': '燃烧',
    'poison': '中毒', 'poisoned': '中毒的', 'poisons': '中毒',
    'bleed': '流血', 'bleeding': '流血', 'bleeds': '流血',
    'wither': '枯萎', 'withered': '枯萎的', 'withers': '枯萎',
    'scorch': '灼烧', 'scorched': '灼烧的', 'scorches': '灼烧',
    'brittle': '易碎', 'sap': '虚弱', 'sapped': '虚弱的',
    'impale': '穿刺', 'impaled': '穿刺的', 'impales': '穿刺',
    'expose': '暴露', 'exposed': '暴露的',
    'knockback': '击退', 'knock': '击退', 'knocked': '击退的',
    'taunt': '嘲讽', 'taunted': '嘲讽的',
    'aim': '瞄准', 'blast': '爆破', 'pulse': '脉冲',
    'surge': '涌动', 'nova': '新星', 'beam': '光束', 'beams': '光束',
    'chain': '连锁', 'chains': '连锁', 'chained': '连锁的',
    'fork': '分裂', 'split': '分裂', 'bounce': '弹跳', 'bounces': '弹跳',
    'pierce': '穿透', 'pierces': '穿透', 'piercing': '穿透的',
    'explode': '爆炸', 'explodes': '爆炸', 'explosion': '爆炸',
    'explosions': '爆炸', 'burst': '爆发', 'bursts': '爆发',
    'summon': '召唤', 'summons': '召唤', 'summoned': '召唤的',
    'minion': '召唤物', 'minions': '召唤物',
    'totem': '图腾', 'totems': '图腾', 'trap': '陷阱', 'traps': '陷阱',
    'mine': '地雷', 'mines': '地雷', 'brand': '烙印', 'brands': '烙印',
    'ballista': '弩炮', 'ballistas': '弩炮',
    'golem': '魔像', 'golems': '魔像', 'zombie': '僵尸', 'zombies': '僵尸',
    'skeleton': '骷髅', 'skeletons': '骷髅', 'spectre': '幽魂', 'spectres': '幽魂',
    'wisp': '幽光', 'wisps': '幽光',
    'enemy': '敌人', 'enemies': '敌人', 'monster': '怪物', 'monsters': '怪物',
    'ally': '盟友', 'allies': '盟友', 'player': '玩家', 'players': '玩家',
    'you': '你', 'your': '你的', 'yours': '你的', "you've": '你已', "you're": '你是',
    "you'll": '你将', "you'd": '你将', "don't": '不', "doesn't": '不',
    "isn't": '不是', "aren't": '不是', "can't": '不能', "won't": '不会',
    "haven't": '没有', "hasn't": '没有',
    'element': '元素', 'elements': '元素', 'elemental': '元素',
    'physical': '物理', 'fire': '火焰', 'cold': '冰霜', 'lightning': '闪电',
    'chaos': '混沌', 'ice': '冰', 'thunder': '雷',
    'strength': '力量', 'dexterity': '敏捷', 'intelligence': '智慧',
    'str': '力量', 'dex': '敏捷', 'int': '智慧',
    'resistance': '抗性', 'resistances': '抗性', 'resist': '抗性',
    'penetrate': '穿透', 'penetrates': '穿透', 'penetration': '穿透',
    'critical strike chance': '暴击率',
    'critical strike multiplier': '暴击伤害倍率',
    'attack speed': '攻击速度', 'cast speed': '施法速度',
    'movement speed': '移动速度', 'action speed': '行动速度',
    'cooldown recovery': '冷却回复',
    'life': '生命', 'mana': '魔力', 'energy shield': '能量护盾',
    'maximum life': '最大生命', 'maximum mana': '最大魔力',
    'maximum energy shield': '最大能量护盾',
    'life regeneration': '生命回复', 'mana regeneration': '魔力回复',
    'power charge': '暴击球', 'frenzy charge': '狂怒球', 'endurance charge': '耐力球',
    'rage': '怒火', 'trauma': '内伤', 'elusive': '迷踪',
    'onslaught': '猛攻', 'fortify': '护体', 'phasing': '相位',
    'adrenaline': '肾上腺素', 'corrupted blood': '腐化之血',
    'wish': '愿望', 'wishes': '愿望',
    'weapon': '武器', 'weapons': '武器',
    'marked': '标记的', 'brand': '烙印',
    'per': '每', 'for': '持续', 'from': '从', 'to': '到', 'of': '的',
    'and': '与', 'or': '或', 'with': '使用', 'without': '没有',
    'while': '当', 'when': '当', 'if': '如果', 'after': '之后', 'before': '之前',
    'into': '进入', 'onto': '到', 'onto': '到', 'on': '在', 'in': '在',
    'at': '在', 'by': '通过', 'as': '作为',
    # 最后一轮：通用词 + 光环/机制专名
    'endurance': '耐力', 'number': '数量', 'global': '全局', 'slot': '槽',
    'pack': '一群', 'packs': '成群', 'unaffected': '不受影响',
    'beyond': '超越', 'ancestral': '先祖的', 'tree': '天赋树',
    'rampage': '狂暴', 'encounter': '遭遇', 'encounters': '遭遇',
    'fish': '鱼', 'inhabited': '栖息的', 'vessel': '容器',
    'nightmare': '噩梦', 'experience': '经验', 'word': '字词',
    'alert': '警戒', 'disabled': '禁用', 'thread': '线', 'threads': '线',
    'fireball': '火球', 'mercenary': '雇佣兵', 'eye': '之眼',
    'memory': '记忆', 'memories': '记忆', 'arbalists': '弩手',
    'spider': '蜘蛛', 'stone': '石头', 'regal': '华丽',
    'doubled': '翻倍', 'malevolence': '恶意', 'tincture': '药剂',
    'tinctures': '药剂', 'spark': '火花', 'ancient': '远古',
    'red': '红', 'blue': '蓝', 'green': '绿', 'white': '白', 'black': '黑',
    'grace': '优雅', 'hatred': '憎恨', 'wrath': '愤怒', 'anger': '愤怒',
    'discipline': '纪律', 'precision': '精准', 'determination': '决心',
    'haste': '急速', 'zealotry': '狂热', 'clarity': '清晰',
    'vitality': '活力', 'pride': '骄傲', 'flammability': '易燃',
    'frostbite': '冻伤', 'conductivity': '导电', 'despair': '绝望',
    'guard': '守卫', 'guarded': '守卫的', 'guardian': '守护者',
    'focus': '专注', 'focused': '专注的', 'temporal': '时空',
    'discharge': '释放', 'arc': '电弧', 'force': '力量',
    'cat': '猫', 'basic': '基础', 'devotion': '奉献',
    'the': '', 'a': '一个', 'an': '一个', 'this': '此', 'that': '该',
    'these': '这些', 'those': '那些', 'it': '它', 'its': '其',
    'not': '不', 'no': '无', 'none': '无', 'cannot': '无法', 'can': '可以',
    'will': '将', 'is': '为', 'are': '为', 'be': '被', 'been': '被',
    'up to': '最多', 'at least': '至少',
    'once': '一次', 'times': '次', 'time': '时间',
    'per second': '每秒', 'per minute': '每分钟',
    'per hit': '每次击中', 'per stack': '每层',
    'in front of': '在前方', 'behind': '在后方',
    'around': '周围', 'surrounding': '周围的', 'near': '附近',
    'within': '在...内', 'against': '对', 'instead': '代替',
    'also': '同时', 'only': '仅', 'just': '仅', 'now': '现在',
    'would': '将', 'should': '应', 'could': '可以',
    'same': '相同', 'than': '比', 'then': '然后',
    'been': '被', 'were': '被', 'was': '被',
}


def read_other_dict_text():
    """除本模块外的所有词典文本，用于查重和短语取词。"""
    return '\n'.join(
        open(os.path.join(DICT_DIR, f), encoding='utf-8').read()
        for f in sorted(os.listdir(DICT_DIR))
        if f.endswith('.lua') and os.path.join(DICT_DIR, f) != OUT)


def main():
    # 让引擎的短语表基于「排除本模块」的词典重建，并合并补充术语
    engine.TERMS.update(EXTRA_TERMS)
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
        zh = engine.translate_template(en)
        rows.append((en, zh))
        plain = engine.PLACEHOLDER_RE.sub('', zh)
        if re.search(r'[A-Za-z]', plain):
            residue.append((en, zh))

    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('-- Path of Building - I18n dictionary: stat_descriptions.lua 模板译文\n')
        fh.write('-- 由 tools/add_stat_descriptions_main.py 生成；占位符 {0}/{} 必须与原文一致。\n\nreturn {\n')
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
