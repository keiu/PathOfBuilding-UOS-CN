# -*- coding: utf-8 -*-
"""生成 src/Modules/I18n/zh_CN/TimelessJewels.lua：军团/深渊珠宝节点名与描述译文。
参考 cn/ 目录 CSV 的官方译名；sd 用数值模板 {0} 归一化 key。
"""
import os, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(HERE)

work = json.load(open('_timeless_work.json', encoding='utf-8'))
sd_work = json.load(open('_sd_work.json', encoding='utf-8'))

def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

# ---------------------------------------------------------------------------
# dn 节点名译文（军团珠宝）。键为英文原文（strip 后），值为中文。
# 优先采用 cn/ CSV 官方译名；其余按国服 PoE 术语翻译。
# ---------------------------------------------------------------------------
DN = {
    # cn CSV 官方译名
    'Attributes': '属性',
    'Black Scythe Training': '黑镰训练',
    'Celestial Mathematics': '星体算术',
    'Chainbreaker': '破枷除锁',
    'Cold Ailment Effect': '冰霜异常状态效果',
    'Dance with Death': '与亡共舞',
    'Divine Flesh': '神圣血肉',
    'Elemental Resistance': '元素抗性',
    'Evasion Rating': '闪避值',
    'Immortal Ambition': '不朽野望',
    'Inner Conviction': '内在信念',
    'Mana Recoup': '魔力吸纳',
    'Power of Purpose': '决心之力',
    'Projectile Speed': '投射物速度',
    'Second Sight': '慧眼',
    'Strength of Blood': '鲜血之力',
    'Supreme Decadence': '无上衰败',
    'Supreme Grandstanding': '无上之秀',
    'Supreme Ostentation': '无上宣示',
    'Tempered by War': '战争锤炼',
    'The Traitor': '叛徒',
    'The Unbreaking Circle': '永不破灭之环',
    'Transcendence': '超然飞升',
    # Add 前缀（军团新增属性节点）
    'Add Accuracy': '增加命中',
    'Add Ailment Duration': '增加异常状态持续时间',
    'Add Ailment Effect': '增加异常状态效果',
    'Add Alchemists Genius': '增加炼金奇才',
    'Add Armour': '增加护甲',
    'Add Aura Effect': '增加光环效果',
    'Add Blind': '增加致盲',
    'Add Burning Damage': '增加燃烧伤害',
    'Add Cold Resistance': '增加冰霜抗性',
    'Add Damage From Crits': '增加暴击伤害',
    'Add Dexterity': '增加敏捷',
    'Add Double Damage': '增加双倍伤害',
    'Add Elemental Damage': '增加元素伤害',
    'Add Endurance Charge On Kill': '增加击杀获得耐力球',
    'Add Evasion': '增加闪避',
    'Add Faster Ignite': '增加点燃速度',
    'Add Faster Poison': '增加中毒速度',
    'Add Fire Resistance': '增加火焰抗性',
    'Add Flask Charges': '增加药剂充能',
    'Add Fortify Effect': '增加护体效果',
    'Add Frenzy Charge On Kill': '增加击杀获得狂怒球',
    'Add Global Crit Chance': '增加全局暴击几率',
    'Add Intimidate': '增加威吓',
    'Add Leech': '增加偷取',
    'Add Life': '增加生命',
    'Add Life Regen': '增加生命回复',
    'Add Melee Crit Chance': '增加近战暴击几率',
    'Add Melee Crit Multi': '增加近战暴击伤害',
    'Add Melee Damage': '增加近战伤害',
    'Add Minion Damage': '增加召唤生物伤害',
    'Add Minion Movement Speed': '增加召唤生物移动速度',
    'Add Movement Speed': '增加移动速度',
    'Add Onslaught': '增加猛攻',
    'Add Percent Dexterity': '增加敏捷百分比',
    'Add Percent Strength': '增加力量百分比',
    'Add Physical Added As Cold': '增加物理伤害附加为冰霜',
    'Add Physical Added As Fire': '增加物理伤害附加为火焰',
    'Add Physical Damage': '增加物理伤害',
    'Add Poison Damage': '增加中毒伤害',
    'Add Projectile Damage': '增加投射物伤害',
    'Add Rage On Melee Hit': '增加近战击中获得怒火',
    'Add Reduced Stun Threshold': '增加降低晕眩阈值',
    'Add Speed': '增加速度',
    'Add Strength': '增加力量',
    'Add Stun Avoid': '增加免疫晕眩',
    'Add Stun Duration': '增加晕眩持续时间',
    'Add Totem Damage': '增加图腾伤害',
    'Add Totem Placement Speed': '增加图腾放置速度',
    'Add Warcry Buff Effect': '增加战吼增益效果',
    # 军团专属节点名
    'Ancient Hex': '远古咒缚',
    'Area Of Effect': '范围效果',
    'Avoid Elemental Ailments': '免疫元素异常状态',
    'Attack Block': '攻击格挡',
    'Attack Dodge': '攻击躲避',
    'Automaton Studies': '自动机研究',
    'Axiom Warden': '公理守护者',
    'Baleful Augmentation': '凶险强化',
    'Blood-Quenched Bulwark': '血淬壁垒',
    "Bloody Flowers' Rebellion": '血花叛乱',
    'Bloody Savagery': '血腥蛮勇',
    'Brutal Execution': '残暴处决',
    'Calming Devotion': '平静奉献',
    'Chance To Freeze': '冻结几率',
    'Chance To Ignite': '点燃几率',
    'Chance To Shock': '感电几率',
    "Chitus' Heart": '奇图斯之心',
    'City Walls': '城墙',
    'Cleansing Runes': '净化符文',
    'Cloistered': '隐修',
    'Cold and Lightning Resistance': '冰霜与闪电抗性',
    'Commanding Presence': '统帅气场',
    'Construct Studies': '构造体研究',
    'Crematorium Worker': '火葬场工人',
    'Crown of Kalguur': '卡尔古尔之冠',
    'Cult of Chaos': '混沌教团',
    'Cult of Fire': '火焰教团',
    'Cult of Ice': '冰霜教团',
    'Cult of Lightning': '闪电教团',
    'Dex': '敏捷',
    "Dialla's Wit": '迪亚拉的智慧',
    'Discerning Taste': '洞察品味',
    'Elusive Ward': '飘渺结界',
    'Enduring Faith': '不朽信仰',
    'Enduring Sigil': '不朽印记',
    'Energy Flow Studies': '能量流研究',
    'Energy Shield Regeneration': '能量护盾再生',
    'Ephemeral Bolts': '须臾电光',
    'Etched Runes': '蚀刻符文',
    'Eternal Adaptiveness': '永恒适应',
    'Eternal Bloodlust': '永恒嗜血',
    'Eternal Dominance': '永恒支配',
    'Eternal Exploitation': '永恒榨取',
    'Eternal Fervour': '永恒狂热',
    'Eternal Fortitude': '永恒坚毅',
    'Eternal Resilience': '永恒韧劲',
    'Eternal Separation': '永恒隔离',
    'Eternal Subjugation': '永恒征服',
    'Exquisite Pain': '极致痛苦',
    'Fire and Cold Resistance': '火焰与冰霜抗性',
    'Fire and Lightning Resistance': '火焰与闪电抗性',
    'Flawless Execution': '完美处决',
    'Flesh Worship': '血肉崇拜',
    'Flesh to Flames': '血肉化烈焰',
    'Flesh to Frost': '血肉化寒霜',
    'Flesh to Lightning': '血肉化雷霆',
    'Fortified Ward': '坚固结界',
    'Freeze Avoidance': '免疫冻结',
    'Frenzied Faith': '狂乱信仰',
    'Frenzying Sigil': '狂乱印记',
    'Freshly Brewed': '新酿',
    'From Below': '来自地下',
    'Gemling Ambush': '宝石者伏击',
    'Gemling Inquisition': '宝石者审判',
    'Gemling Training': '宝石者训练',
    "Geofri's End": '吉奥菲的终结',
    'Gleaming Legion': '闪耀军团',
    'Grip of Kalguur': '卡尔古尔之握',
    'Guile Faith': '狡诈信仰',
    'Heated Devotion': '炽热奉献',
    'Hierarchy': '层级',
    'Hinder Chance': '迟缓几率',
    'Intolerance of Sin': '不宽容罪孽',
    'Jungle Paths': '丛林小径',
    'Laureate': '桂冠',
    'Legacy of the Vaal': '瓦尔遗产',
    "Lioneye's Focus": '狮眼专注',
    "Mage's Ward": '法师结界',
    'Magic Faith': '魔法信仰',
    'Mana': '魔力',
    "Martyr's Might": '殉道者之力',
    'Might of the Vaal': '瓦尔之力',
    'Minion Blind Chance': '召唤生物致盲几率',
    'Minion Hinder Chance': '召唤生物迟缓几率',
    'Minion Taunt Chance': '召唤生物嘲讽几率',
    'Night of a Thousand Ribbons': '千丝之夜',
    'Overwhelming Hate': '压倒性仇恨',
    'Persisting Drive': '持久驱力',
    'Pooled Resources': '资源汇聚',
    'Powerful Faith': '强大信仰',
    'Powering Sigil': '充能印记',
    'Price of Glory': '荣耀代价',
    'Pure Faith': '纯净信仰',
    'Purity Rebel': '纯净反叛',
    'Reconstructed Essence': '重构精华',
    'Regenerative Runes': '再生符文',
    'Resolute Faith': '坚定信仰',
    'Revitalising Darkness': '复苏黑暗',
    'Revitalising Flames': '复苏烈焰',
    'Revitalising Frost': '复苏寒霜',
    'Revitalising Lightning': '复苏雷霆',
    'Revitalising Winds': '复苏之风',
    "Rigwald's Might": '里格瓦尔德之力',
    'Rites of Lunaris': '露娜瑞斯仪式',
    'Rites of Solaris': '索拉瑞斯仪式',
    'Ritual of Flesh': '血肉仪式',
    'Ritual of Immolation': '献祭仪式',
    'Ritual of Memory': '记忆仪式',
    'Ritual of Might': '力量仪式',
    'Ritual of Shadows': '暗影仪式',
    'Ritual of Stillness': '静止仪式',
    'Ritual of Thunder': '雷霆仪式',
    'Robust Diet': '强健饮食',
    'Rural Life': '乡野生活',
    'Sanguine Bargain': '血色交易',
    'Sceptre Pinnacle': '权杖巅峰',
    'Secret Tunnels': '秘密隧道',
    'Shadowy Streets': '暗影街道',
    'Shattered Piercing': '碎裂穿刺',
    'Slum Lord': '贫民窟领主',
    'Smite the Heretical': '惩戒异端',
    'Smite the Ignorant': '惩戒愚者',
    'Smite the Wicked': '惩戒恶徒',
    'Soul Worship': '灵魂崇拜',
    'Spell Dodge': '法术躲避',
    'Spiteful Allies': '怨恨盟友',
    'Starborn Birth': '星生',
    'Starlight Swig': '星光痛饮',
    'Starsoaked Time': '星浸时光',
    'Street Urchin': '街头顽童',
    'Stride of Kalguur': '卡尔古尔步伐',
    'Superiority': '优越',
    'Taunt Chance': '嘲讽几率',
    'Temple Paths': '神殿小径',
    'Thaumaturgical Aptitude': '奇术才能',
    'Thaumaturgical Protection': '奇术防护',
    'The Loyal Few': '忠诚少数',
    'Thoughts and Prayers': '思绪与祈祷',
    'Thundrous Devotion': '雷霆奉献',
    'Vengeful Runes': '复仇符文',
    'Virtue Gem Surgery': '美德宝石手术',
    "Voll's Coup": '沃的政变',
    'War Games': '战争游戏',
    'Warding Flasks': '守护药剂',
    "Warrior's Ward": '战士结界',
    'Weighted Exchange': '权衡交换',
    'With Eyes Open': '睁目',
    'Zealot': '狂热者',
}

# ---------------------------------------------------------------------------
# Abyss 深渊珠宝节点显示名译文
# ---------------------------------------------------------------------------
ABYSS = {
    'Added Minion Chaos Damage': '附加召唤生物混沌伤害',
    'Added Minion Cold Damage': '附加召唤生物冰霜伤害',
    'Added Minion Fire Damage': '附加召唤生物火焰伤害',
    'Added Minion Lightning Damage': '附加召唤生物闪电伤害',
    'Added Minion Physical Damage': '附加召唤生物物理伤害',
    'All Attributes': '所有属性',
    'Attack Block if Hit Recently': '近期被击中时攻击格挡',
    'Attack Speed if Crit Recently': '近期暴击时攻击速度',
    'Bleed Avoid': '免疫流血',
    'Blind chance with Attacks': '攻击致盲几率',
    'Cast Speed if Crit Recently': '近期暴击时施法速度',
    'Cast Speed if a Minion was Killed Recently': '近期召唤生物死亡时施法速度',
    'Cold Ailment Effect': '冰霜异常状态效果',
    'Critical Strike Chance if Not Crit Recently': '近期未暴击时暴击几率',
    'Critical Strike Multiplier if Killed Recently': '近期击杀时暴击伤害',
    'Damage Recoup as Mana': '伤害吸纳为魔力',
    'Damage if Killed Recently': '近期击杀时伤害',
    'Damage over Time Taken by Maimed Enemies': '被残废敌人承受的持续伤害',
    'Damage over Time while Dual Wielding': '双持武器时持续伤害',
    'Damage over Time while Holding a Shield': '持盾时持续伤害',
    'Damage over Time with a Two Handed Weapon': '使用双手武器时持续伤害',
    'Elemental Penetration if Not Killed Recently': '近期未击杀时元素穿透',
    'Energy Shield Regeneration': '能量护盾再生',
    'Evasion Rating while Moving': '移动时闪避值',
    'Freeze Avoid': '免疫冻结',
    'Hinder chance with Spells': '法术迟缓几率',
    'Ignite Avoid': '免疫点燃',
    'Life Regeneration while Moving': '移动时生命再生',
    'Mana Regeneration while Moving': '移动时魔力再生',
    'Minion Attack and Cast Speed if Killed Recently': '近期击杀时召唤生物攻击与施法速度',
    'Minion Blind Chance': '召唤生物致盲几率',
    'Minion Chaos Resistance': '召唤生物混沌抗性',
    'Minion Damage if a Minion Skill was Used Recently': '近期使用召唤技能时召唤生物伤害',
    'Minion Elemental Resistances': '召唤生物元素抗性',
    'Minion Hinder Chance': '召唤生物迟缓几率',
    'Minion Life Leech': '召唤生物生命偷取',
    'Minion Movement Speed': '召唤生物移动速度',
    'Minion Poison Chance': '召唤生物中毒几率',
    'Minion Taunt Chance': '召唤生物嘲讽几率',
    'Movement Speed if Not Hit Recently': '近期未被击中时移动速度',
    'Phasing on Kill': '击杀时相位',
    'Physical Damage Reduction if not Hit Recently': '近期未被击中时物理伤害减免',
    'Poison Avoid': '免疫中毒',
    'Reduced Critical Strike Chance for Blinded Enemies': '被致盲敌人的暴击几率降低',
    'Reduced Curse Effect on Consecrated Ground': '神圣地面上诅咒效果降低',
    'Reduced Life Regeneration for Hindered Enemies': '被迟缓敌人的生命再生降低',
    'Reduced Resistances for Withered Enemies': '被凋零敌人的抗性降低',
    'Shock Avoid': '免疫感电',
    'Spell Block if Hit Recently': '近期被击中时法术格挡',
    'Stun Avoid': '免疫晕眩',
    'Stun Duration against Intimidated Enemies': '对威吓敌人的晕眩持续时间',
    'Taunt chance with Attacks': '攻击嘲讽几率',
}

# ---------------------------------------------------------------------------
# sd 描述译文（数值模板 key，占位符 {0}/{1} 必须与 key 一致）
# ---------------------------------------------------------------------------
SD = {
    '+{0}% Chance to Block Attack Damage if you were Damaged by a Hit Recently': '若你近期被击中并受到伤害，则有 {0}% 几率格挡攻击伤害',
    '+{0}% Chance to Block Spell Damage if you were Damaged by a Hit Recently': '若你近期被击中并受到伤害，则有 {0}% 几率格挡法术伤害',
    '+{0} to Devotion': '+{0} 献祭',
    '{0} Rage Regenerated for every {1} Mana Regeneration per Second': '每秒每 {1} 点魔力再生，便再生 {0} 点怒气',
    '{0}% chance for Ward to be Restored when you Use a Flask': '使用药剂时有 {0}% 几率恢复结界',
    '{0}% increased effect of Non-Curse Auras from your skills while your Ward is Broken': '当你的结界破碎时，你的非诅咒光环效果提高 {0}%',
    '{0}% faster Restoration of Ward': '结界恢复速度加快 {0}%',
    '{0}% additional Physical Damage Reduction for every {1}% Life Recovery per second from Leech': '每有 {1}% 来自偷取的每秒生命回复，便获得 {0}% 额外物理伤害减免',
    '{0}% additional Physical Damage Reduction if you weren\'t Damaged by a Hit Recently': '若你近期未被击中并受到伤害，则获得 {0}% 额外物理伤害减免',
    '{0}% chance to gain Alchemist\'s Genius when you use a Flask': '使用药剂时有 {0}% 几率获得炼金奇才',
    '{0}% more Melee Critical Strike Chance while Blinded': '被致盲时近战暴击几率总增 {0}%',
    '{0}% more Spell Damage per Power Charge': '每颗暴击球使法术伤害总增 {0}%',
    '{0}% increased Armour while you have Unbroken Ward': '拥有未破碎结界时护甲提高 {0}%',
    '{0}% increased Damage while you have Unbroken Ward': '拥有未破碎结界时伤害提高 {0}%',
    '{0}% increased Evasion Rating while you have Unbroken Ward': '拥有未破碎结界时闪避值提高 {0}%',
    '{0}% less Ward': '结界总降 {0}%',
    '{0}% less Cold Resistance': '冰霜抗性总降 {0}%',
    '{0}% less Lightning Resistance': '闪电抗性总降 {0}%',
    '{0}% less recovery from Recoup': '来自吸纳的回复总降 {0}%',
    '{0}% of Cold and Lightning Damage taken as Fire Damage': '受到的冰霜与闪电伤害有 {0}% 视作火焰伤害',
    '{0}% of Elemental Damage taken as Chaos Damage': '受到的元素伤害有 {0}% 视作混沌伤害',
    '{0}% of Maximum Mana is Converted to twice that much Armour': '魔力上限的 {0}% 转化为两倍的护甲',
    'All Damage taken bypasses Energy Shield': '所有承受的伤害穿透能量护盾',
    'Armour applies to Fire, Cold and Lightning Damage taken from Hits instead of Physical Damage': '护甲改为作用于击中造成的火焰、冰霜与闪电伤害，而非物理伤害',
    'Attack Skills cost Life instead of Mana': '攻击技能消耗生命而非魔力',
    'Attacks gain {0}% more damage for each {1}% of your Maximum Life they cost if Life Cost is not higher than the maximum you could spend': '若生命消耗不高于你可支付的上限，攻击技能每消耗 {1}% 最大生命便总增 {0}% 伤害',
    'Can\'t use Helmets': '无法使用头盔',
    'Cannot Recharge or Regenerate Energy Shield': '能量护盾无法充能或再生',
    'Cannot recover Mana': '无法回复魔力',
    'Chance to Evade Hits is based off of {0}% of your Ward instead of your Evasion Rating': '躲避击中的几率基于你结界的 {0}%，而非闪避值',
    'Damage Penetrates {0}% Elemental Resistances while your Ward is Broken': '结界破碎时伤害穿透 {0}% 元素抗性',
    'Does not delay Inherent Loss of Rage': '不会延迟怒气的固有流失',
    'Enemies Hitting you have {0}% chance to gain an Endurance,': '击中你的敌人有 {0}% 几率获得耐力球、',
    'Enemies\' Damage with Critical Strikes against you is Lucky': '敌人对你的暴击伤害特别幸运',
    'Energy Shield starts at zero': '能量护盾从零开始',
    'Flasks Gain {0} Charges per empty Flask Slot every {1} seconds': '每 {1} 秒每个空药剂栏位获得 {0} 次药剂充能',
    'Frenzy or Power Charge': '狂怒球或暴击球',
    'Gain Power Charges instead of Frenzy Charges': '获得暴击球而非狂怒球',
    'Gain no inherent bonuses from Attributes': '无法从属性获得固有加成',
    'Ignore Attribute Requirements': '无视属性需求',
    'Increases and reductions to Maximum Life also apply to Maximum Rage at {0}% Value': '最大生命的提高与降低也以 {0}% 的数值作用于最大怒气',
    'Insufficient Mana doesn\'t prevent your Spells': '魔力不足不会阻止你的法术',
    'Iron Flasks applied to you have {0}% increased Effect': '作用于你的铸铁药剂效果提高 {0}%',
    'Life Leech effects Recover Energy Shield instead while on Full Life': '满血时生命偷取效果改为回复能量护盾',
    'Life Recoup also recovers Mana': '生命吸纳同时回复魔力',
    'Life Recovery from Flasks also applies to Energy Shield': '来自药剂的生命回复同样作用于能量护盾',
    'Life Recovery from Non-Instant Leech is not applied': '非即时偷取的生命回复不生效',
    'Maximum number of raised Spectres, Skeletons and Zombies is {0}': '可召唤的幽魂、骷髅与僵尸数量上限为 {0}',
    'Minions Impale on Hit': '召唤生物击中时穿刺',
    'Minions deal {0}% more Damage while you have a Skeleton': '拥有骷髅时召唤生物伤害总增 {0}%',
    'Minions gain {0}% of Non-Chaos Damage as extra Chaos Damage while you have a Spectre': '拥有幽魂时召唤生物获得非混沌伤害的 {0}% 作为额外混沌伤害',
    'Minions take {0}% less Damage while you have a Zombie': '拥有僵尸时召唤生物承受的伤害总降 {0}%',
    'Nearby Allies and Enemies Share Charges with you': '附近友军与敌人与你共享能量球',
    'Physical Damage Reduction from Hits is based off of {0}% of your Ward instead of your Armour': '来自击中的物理伤害减免基于你结界的 {0}%，而非护甲',
    'Projectiles have {0} metres maximum Direct Flight': '投射物的最大直射距离为 {0} 米',
    'Remove a random Damaging Ailment when Ward is Restored': '结界恢复时移除一个随机伤害性异常状态',
    'Skills Cost +{0} Rage': '技能消耗 +{0} 怒气',
    'Take {0}% more damage from Non-Critical Strikes': '承受非暴击伤害时提高 {0}%',
    'Take {0}% less damage from Critical Strikes': '承受暴击伤害时降低 {0}%',
    'Ward has a {0}% chance to not Break': '结界有 {0}% 几率不破碎',
    'While you have Unbroken Ward, your next non-channelling Attack you Use yourself breaks your Ward to gain Added Cold Damage equal to {0}% of Ward': '拥有未破碎结界时，你下一次自行使用的非引导攻击会打破结界，获得等同于结界 {0}% 的附加冰霜伤害',
    'Your Damage with Critical Strikes is Lucky': '你的暴击伤害特别幸运',
}

# ---------------------------------------------------------------------------
# 生成词典
# ---------------------------------------------------------------------------
lines = []
lines.append('-- Path of Building - I18n dictionary: 军团/深渊珠宝节点名与描述译文')
lines.append('-- 由 tools/gen_timeless_dict.py 生成，参考 cn/ 目录 CSV 官方译名。')
lines.append('-- dn/abyss 为精确 key；sd 为数值归一化 key（{0}/{1} 占位符必须保留）。')
lines.append('')
lines.append('return {')

# dn：精确 key（用原始 src 保留尾随空格），Notable N 用规则生成
added_dn = 0
for o in work['dn']:
    src = o['src']
    key = src.strip()
    m = re.match(r'^Notable (\d+)$', key)
    if m:
        zh = '核心天赋 ' + m.group(1)
    elif key in DN:
        zh = DN[key]
    else:
        print('!! DN 未翻译:', repr(src))
        continue
    lines.append('\t["%s"] = "%s",' % (esc(src), esc(zh)))
    added_dn += 1

lines.append('')
lines.append('\t-- sd 描述（数值模板）')
added_sd = 0
for i, o in enumerate(sd_work):
    key = o['key']
    if key in SD:
        zh = SD[key]
    else:
        print('!! SD 未翻译:', repr(key))
        continue
    lines.append('\t["%s"] = "%s",' % (esc(key), esc(zh)))
    added_sd += 1
    # 原文带尾空格时（动态拼接行），归一化 key 丢了空格，补一条带尾空格的 key
    raw_src = work['sd'][i]['src'] if i < len(work['sd']) else ''
    if raw_src != raw_src.rstrip():
        k2 = key + ' '
        lines.append('\t["%s"] = "%s",' % (esc(k2), esc(zh)))
        added_sd += 1

lines.append('')
lines.append('\t-- abyss 深渊珠宝节点名')
added_abyss = 0
for o in work['abyss']:
    src = o['src']
    key = src.strip()
    if key in ABYSS:
        zh = ABYSS[key]
    else:
        print('!! ABYSS 未翻译:', repr(src))
        continue
    lines.append('\t["%s"] = "%s",' % (esc(src), esc(zh)))
    added_abyss += 1

lines.append('}')

out = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN', 'TimelessJewels.lua')
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('生成 %s' % out)
print('dn=%d sd=%d abyss=%d 共=%d' % (added_dn, added_sd, added_abyss, added_dn+added_sd+added_abyss))
