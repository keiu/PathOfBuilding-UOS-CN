#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""集中、幂等地应用所有「零散手工修正」到 I18n 词典。

背景
----
翻译过程中有相当一部分修正是直接手工改词典的（倍率→加成、Crit Multiplier、
涂油/腐化/买同款标签、最大承受片段、Current build: 等）。这些修正原本散落在
工作日志和各一次性脚本里，上游数据一更新就容易漏掉。本脚本把它们收敛成一张
清单，可反复执行：

    python tools/zh_apply_corrections.py --check   # 只检查，不写文件
    python tools/zh_apply_corrections.py           # 应用修正（默认）

设计
----
1. 只改 src/Modules/I18n/zh_CN/*.lua 的「译文 value」，不改英文 key，不改 src 其它代码。
2. 词条用 upsert：存在则覆盖为清单里的最终译文，不存在则追加到 return 表末尾。
3. 术语规范化对所有词典生效：翻倍率→翻倍几率，倍率→加成。
4. 不重新生成词典；它只负责把人工校对结果「钉住」，可与官方源重跑脚本配合。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DICT_DIR = ROOT / "src" / "Modules" / "I18n" / "zh_CN"

# ---------------------------------------------------------------------------
# 术语规范化：对所有词典的译文 value 生效。
# 顺序很重要：先保护「翻倍率」，再替换「倍率」。
# ---------------------------------------------------------------------------
GLOBAL_VALUE_RULES = [
    ("翻倍率", "翻倍几率"),
    ("倍率", "加成"),
]

# ---------------------------------------------------------------------------
# 人工校对词条：文件 -> {英文 key: 最终简体中文译文}
# 这些是历次截图反馈 / 用户指定后手工写进词典的结果。
# ---------------------------------------------------------------------------
ENTRIES: dict[str, dict[str, str]] = {
    "Common.lua": {
        # 2026-12-08 选项窗口截图遗留英文（src/Modules/Main.lua）
        "Build-related options": "构筑相关选项",
        "Hex colour for positive values:": "正值十六进制颜色:",
        "Hex colour for negative values:": "负值十六进制颜色:",
        "Hex colour for highlight nodes:": "高亮节点十六进制颜色:",
        "Opt-in to weekly beta test builds:": "选择加入每周测试版构筑:",
        "Show thousands separators:": "显示千位分隔符:",
        "Compact large numbers (e.g. 12.3K):": "紧凑显示大数字（例如 12.3K）:",
        "Thousands separator:": "千位分隔符:",
        "Decimal separator:": "小数分隔符:",
        "Show build name in window title:": "在窗口标题显示构筑名称:",
        "Default character level:": "默认角色等级:",
        "Default item affix quality:": "默认物品词缀品质:",
        "Show build warnings:": "显示构筑警告:",
        "Show tooltips only for affected slots:": "仅对受影响的槽位显示提示:",
        "Copy Eldritch Implicits onto Display Item:": "将古灵隐式词缀复制到展示物品:",
        "Show tooltip for unsupported mods :": "显示不支持词缀的提示:",
        "Invert slider scroll direction:": "反转滑块滚动方向:",
        "Disable Dev AutoSave:": "禁用开发版自动保存:",
        # 2026-12-08 选项窗口截图红框内 6 项遗漏
        "Show search circles at viewport edge": "在视口边缘显示搜索圈",
        "Show Latest/Trending builds:": "显示最新/热门构筑:",
        "Styled Tooltips with Flavour Text:": "带风味文本的样式化提示:",
        "Show Animations:": "显示动画:",
        "Show all item affixes sliders:": "显示所有物品词缀滑块:",
        "Disable control scroll interaction:": "禁用控件滚轮交互:",
        # 语言选择下拉框
        "Interface Language (restart required):": "界面语言（重启后生效）:",
        "Changes the interface language. Restart Path of Building for the change to take effect.": "更改界面语言。重启 Path of Building 后生效。",
        "Any Item": "任意物品",
        "Corrupt...": "腐化...",
        "Corrupt": "腐化",
        "Buy similar": "买同款",
        "Anoint...": "涂油...",
        "Anoint 2...": "涂油 2...",
        "Anoint 3...": "涂油 3...",
        "Anoint 4...": "涂油 4...",
        "Anoint Item": "为物品涂油",
        "No Anoint": "无涂油",
        "Anoint {0}": "涂油：{0}",
        "Remove {0}": "移除：{0}",
        "Corrupt Item": "腐化物品",
        "Implicits": "基底词缀",
        "Roll Ranges": "数值范围",
        "Corrupted": "腐化",
        "Scourge": "异度天灾",
        "^7Realm:": "^7服务器：",
        "^7League:": "^7联盟：",
        "^7Listed:": "^7上架：",
        "^7Category:": "^7类别：",
        "^7Use specific base:": "^7使用指定基底：",
        "^7Item Level:": "^7物品等级：",
        "Category:": "类别：",
        "Use specific base:": "使用指定基底：",
        "Instant Buyout": "即时买断",
        "Instant Buyout & In Person": "即时买断及当面交易",
        "In Person (Online)": "当面交易（在线）",
        "Any": "任意",
        "Loading...": "加载中...",
        "Min:": "最小:",
        "Open URL": "打开链接",
        "The URL is also copied to the clipboard.": "链接也已复制到剪贴板。",
        "PC国服": "PC国服",
        "Item sockets:": "插槽连接颜色：",
        "Usage Tips:": "提示：",
    },
    "CalcTips.lua": {
        "casts per second": "每秒施法次数",
        "Current build:": "当前BD名称：",
        "Current build:^7": "当前BD名称：",
        # 最大承受（Maximum Hit Taken）tooltip 动态行片段
        "Shared Guard charge": "共享护卫充能",
        "Shared Aegis charge": "共享神盾充能",
        "Elemental Aegis charge": "元素神盾充能",
        "Aegis charge": "神盾充能",
        "Guard charge": "护卫充能",
        "Life ^7Loss Prevented": "生命 ^7损失已防止",
        "({0} remaining)": "（剩余 {0}）",
        "Energy Shield": "能量护盾",
        "Ward": "结界",
        "Life": "生命",
        "Mana": "魔力",
        "Overkill damage": "溢出伤害",
        "Breakdown:Minion Life": "召唤生物生命",
        # 反向推算公式行 / 明细表表头
        "Maximum hit is calculated in reverse -": "最大命中采用反向计算 -",
        "from health pools, via damage reductions, to the max hit:": "从生命池出发，经过伤害减免，推算至最大命中：",
        "used pool": "使用的资源池",
        "modifiers to damage taken": "承受伤害修正",
        "modifiers to enemy damage": "敌人伤害修正",
        "maximum survivable enemy damage": "可承受的敌方最大伤害",
        "(approximate)": "（近似值）",
        "Type": "类型",
        "Pool": "资源池",
        "Incoming": "承受前伤害",
        "Multi": "伤害加成",
        "Taken": "承受后伤害",
    },
    "Tabs.lua": {
        "^7Crit Multiplier:": "暴击伤害加成：",
        "^7Conqueror:": "^7征服者：",
        "^7Jewel Socket:": "^7珠宝插槽：",
        "Anoint": "涂油",
        "No Anoint": "无涂油",
    },
    "TabExtras.lua": {
        "Head": "头部",
        "Torso": "躯干",
        "Upper Limb": "上肢",
        "Lower Limb": "下肢",
        "Not supported in PoB yet": "PoB 尚不支持",
        "Find a Timeless Jewel": "寻找一个永恒珠宝",
        "Crit Multiplier": "暴击伤害加成",
        "Crit Multiplier:": "暴击伤害加成:",
        "Current build:  Unnamed build": "当前BD：未命名BD",
        # 物品库三个下拉框：任意部位 / 任意类型 / 任意联盟。
        # 部位 Body/Arm/Leg 是 Wickerman 内脏槽位，与 Head 配套。
        "Body": "躯干",
        "Arm": "上肢",
        "Leg": "下肢",
        # 类型（GUI.csv / cn 数据源译法）
        "Rune Dagger": "符文匕首",
        "Thrusting Sword": "细剑",
        "Jewellery": "首饰",
        "One Handed Melee": "单手近战",
        "Two Handed Melee": "双手近战",
        "Graft": "移植物",
        "No league": "无联盟",
        # 联盟名：按 poedb 中文 League 列表翻译；已有中文译名（夺宝/墓地/猛攻(辅)/暴走/伏击/菌潮/庄园）不覆盖。
        # poedb 未给出中文（Covens / Talisman 系列 / Race Events）的保留英文原样。
        "Abyss": "深渊",
        "Affliction": "迷虫之雾",
        "Allflame": "永火之咒",
        "Anarchy": "混乱",
        "Ancestor": "命运试炼",
        "Bestiary": "猎魔",
        "Betrayal": "背叛者",
        "Beyond": "超越",
        "Bloodlines": "血族",
        "Breach": "裂隙",
        "Crucible": "古神熔炉",
        "Delirium": "惊悸迷雾",
        "Delve": "地心探索",
        "Domination": "支配",
        "Expedition": "先祖秘藏",
        "Harbinger": "先驱",
        "Incursion": "穿越",
        "Invasion": "侵略",
        "Kalandra": "卡兰德",
        "Legion": "军团",
        "Mercenaries of Trarthus": "佣兵",
        "Mirage": "沙海幻境",
        "Nemesis": "复仇",
        "Perandus": "普兰德斯",
        "Ritual": "驱灵仪式",
        "Sanctum": "圣地",
        "Settlers": "君锋城下",
        "Settlers of Kalguur": "君锋城下",
        "Synthesis": "虚空忆境",
        "Tempest": "风暴",
        "Torment": "苦痛",
        "Ultimatum": "致命贪婪",
        "Warbands": "军团",
        # 各页面下拉框补齐（2026-12-02 全量排查）
        # 物品库「可获得 / 条件」筛选
        "Any source": "任意来源",
        "Unobtainable": "无法获得",
        "Vendor Recipe": "商店配方",
        "Upgraded": "升级获得",
        "Boss Item": "首领掉落",
        "Core Drop Pool": "核心掉落池",
        "Current level": "当前等级",
        "Current attributes": "当前属性",
        "Current useable": "当前可用",
        "Relic": "遗物",
        # 制作物品稀有度（带颜色码前缀，I18n 会剥离后查主体）
        "Catalyst": "催化剂",
        "Abrasive (Attack)": "研磨催化剂(攻击)",
        "Accelerating (Speed)": "加速催化剂(速度)",
        "Dextral (Suffix)": "右旋催化剂(后缀)",
        "Fertile (Life & Mana)": "丰沃催化剂(生命&魔力)",
        "Imbued (Caster)": "灌注催化剂(施法)",
        "Intrinsic (Attribute)": "内在催化剂(属性)",
        "Noxious (Physical & Chaos Damage)": "有害催化剂(物理伤害&混沌伤害)",
        "Prismatic (Resistance)": "棱光催化剂(抗性)",
        "Sinistral (Prefix)": "左旋催化剂(前缀)",
        "Tempering (Defense)": "回火催化剂(防御)",
        "Turbulent (Elemental)": "猛烈催化剂(元素伤害)",
        "Unstable (Critical)": "不稳定的催化剂(暴击)",
        # 导入页
        "Import to a new build": "导入到新构筑",
        "Import as comparison": "作为对比导入",
        "Sony": "索尼",
        # 交易查询 / 永恒珠宝搜索交易类型
        "Any (includes offline)": "任意（包括离线）",
        "In person (online in league)": "当面交易（联盟在线）",
        "Instant buyout and in person": "即时买断及当面交易",
        # 交易查询生成器：附魔/涂油与殿下词缀处理方式
        "Copy Current": "复制当前",
        "Keep": "保留",
        "Keep regular": "保留常规",
        "Keep regular+presence": "保留常规+存在",
        # 召唤物搜索与排序
        "Both": "两者",
        "Sort by Names": "按名称排序",
        "Sort by Life + ES": "按生命+能量护盾排序",
        "Sort by Attack Speed": "按攻击速度排序",
        "Sort by Base Damage": "按基础伤害排序",
        "Sort by Fire Resistance": "按火焰抗性排序",
        "Sort by Cold Resistance": "按冰霜抗性排序",
        "Sort by Lightning Resistance": "按闪电抗性排序",
        "Sort by Chaos Resistance": "按混沌抗性排序",
        "Sort by Total Resistance": "按总抗性排序",
        "Sort by Movement Speed": "按移动速度排序",
        # 节点强度面板筛选 / 另存为排序 / 队伍导出目标
        "Show Unallocated": "显示未分配",
        "Show Unallocated & Clusters": "显示未分配与集群",
        "Show Allocated": "显示已分配",
        "Sort By Last Edited": "按最后编辑排序",
        "EnemyConditions": "敌人条件",
        "EnemyMods": "敌人词缀",
        "Aura and Buff Skills": "光环与增益技能",
    },
    "tree_names.lua": {
        # 官方天赋树/国服 cn/tree_dn.csv 均为「腐化」；原「堕道」用于物品库会与获取来源混淆。
        "Corruption": "腐化",
    },
    "ConfigOptions.lua": {
        "# of Brine Charges (if not maximum):": "盐水充能数量（若非上限）：",
        "# of Fleshrend stacks on enemy:": "敌人身上的裂肉层数：",
        "Do you use Brine Charges?": "你是否使用盐水充能？",
        "Have you used a Retaliation Skill Recently?": "你近期是否使用过反击技能？",
    },
    "DisplayStats.lua": {
        "Crit Multiplier": "暴击伤害加成",
        "Reservation Eff.": "保留效能",
    },
    "StatDescriptionsMain.lua": {
        "Monsters gain {0:+d}% chance to deal Double Damage each time they are Revived":
            "每当怪物被复活时，它们就有 {0:+d}% 的几率获得双倍伤害",
        # 腐化甲壳（Viscera）High：原为逐词机翻，按 poedb 中文语序钉住。
        "Skills that Cost Life have {0}% chance to deal Double Damage":
            "消耗生命的技能有 {0}% 的几率造成双倍伤害",
        # 同模式机翻：Area Skills 在 cn/ 词典中统一为「范围技能」。
        "Area Skills have {0}% chance to deal Double Damage":
            "范围技能有 {0}% 的几率造成双倍伤害",
        # 用户人工提供的 4 条新机制词缀译名（原 add_manual_stat_translations.py）
        "Birthed an additional Foulborn Currency (level 75+)":
            "额外孕育一枚污秽通货（物品等级 75+）",
        "{0}% chance to Birth an additional Foulborn Currency (level 75+)":
            "有 {0}% 的几率额外孕育一枚秽生通货（物品等级 75+）",
        "{0:+d}% Surpassing Chance for Remnants to have an additional Suffix Modifier":
            "{0:+d}%  满溢机率至先祖秘藏残骸拥有额外后缀。",
        "Deified": "神性",
        # 内脏（Viscera）词缀：按 poedb 国服 Viscera 页中英同物品同档位精确配对修正。
        # 原先为逐词机翻，语序错乱/残留英文，这里钉住为官方译文。
        "Enemies you Blind while in Sand Stance take {0}% increased Damage":
            "被你在沙姿态下致盲的敌人承受的伤害提高 {0}%",
        "{0}% increased Damage while Blind": "被致盲时，伤害提高 {0}%",
        "{0}% increased Damage while Bleeding": "流血时，伤害提高 {0}%",
        "Hits have {0}% chance to treat Enemy Monster Lightning Resistance values as inverted":
            "击中有 {0}% 的几率将敌方怪物的闪电抗性视作反转",
        "Hits have {0}% chance to treat Enemy Monster Fire Resistance values as inverted":
            "击中有 {0}% 的几率将敌方怪物的火焰抗性视作反转",
        "Hits have {0}% chance to treat Enemy Monster Cold Resistance values as inverted":
            "击中有 {0}% 的几率将敌方怪物的冰霜抗性视作反转",
        "Minions are Aggressive if you've used a Minion Skill Recently":
            "若你近期使用了召唤生物技能，则召唤生物转为侵略",
        "{0}% more Damage against Undead Monsters": "对亡灵怪物造成的伤害总增 {0}%",
        "Kill Undead Enemies that have 15% or lower Life when Hit by your Skills":
            "使用技能击中时，击败生命不高于 15% 的亡灵敌人",
        "{0}% of Damage from Hits is taken from your Damagable Minions' Life before you":
            "受到击中伤害的 {0}% 优先由可受伤的召唤生物承受",
        "Debilitate Enemies you Hit that are on Full Life for 4 seconds":
            "击中满血的敌人时使其疲惫 4 秒",
        "Enemies near your Banner take {0}% increased Cold Damage":
            "旗帜周围的敌人承受的冰霜伤害提高 {0}%",
        "Enemies near your Banner take {0}% increased Fire Damage":
            "旗帜周围的敌人承受的火焰伤害提高 {0}%",
        "Your chance to cause monsters to Flee on Hit is also chance to Terrify Monsters on Hit":
            "击中怪物时，使怪物逃跑的几率等同于惊吓怪物的几率",
        "Petrification on you expires {0}% faster": "你身上的石化效果消减速度加快 {0}%",
        "Eat a Soul when you Consume the corpse of a Rare Monster":
            "消耗稀有怪物的灵柩时吞噬一个灵魂",
        "Iron Flasks applied to you have {0}% increased Effect":
            "你身上的坚铁药剂效果提高 {0}%",
        "Every second, inflict Withered on Enemies within 6 metres for 5 seconds":
            "每秒对 6 米范围内的敌人施加死亡凋零，持续 5 秒",
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover {0}% of Life":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 {0}% 的生命",
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover {0}% of Mana":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 {0}% 的魔力",
        # 内脏 implicit 实际显示固定范围值；numericTemplate 会把 3/5/(2-3) 全部占位，
        # 模板含两个固定数字时无法命中，因此补精确范围 key。
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover (2-3)% of Life":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 (2-3)% 的生命",
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover (2-3)% of Mana":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 (2-3)% 的魔力",
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover (4-5)% of Life":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 (4-5)% 的生命",
        "Every 3 seconds, Consume a Corpse within 5 metres to Recover (4-5)% of Mana":
            "每 3 秒消耗 5 米范围内的一个灵柩，并回复 (4-5)% 的魔力",
        # 破面半身像（Defaced Bust）
        "{0}% chance to gain an Endurance Charge when you Stun an Enemy with a Melee Hit":
            "你近战命中并晕眩敌人时，有 {0}% 的几率获得 1 个耐力球",
        # 古灵躯干（Gemling Torso）
        "{0}% increased Evasion Rating from Equipped Body Armour":
            "来自你身体护甲的闪避值提高 {0}%",
        # 龙蜥之眼（Chimeral Eye）
        "Grants Level 20 Petrification Statue":
            "赋予 20 级 召唤石化雕像",
        # 希鲁斯之首（Sirus' Head）
        "Enemies you Kill have a {0}% chance to Explode, dealing a tenth of their maximum Life as Damage of a Random Element":
            "你击败的敌人有 {0}% 的几率爆炸，造成等同于其生命上限十分之一的随机元素伤害",
        # 跨两行 implicit：PoB 把一条完整词缀拆成两行存储，第一行译成完整句，
        # 第二行由 I18n.IsMergeContinuation 在绘制层跳过，避免显示成两行。
        "You cannot be Stunned if you've been Stunned or Blocked":
            "若过去的 2 秒内你被晕眩或格挡了晕眩攻击，你将无法再被晕眩",
        "{0}% chance that if you would gain Power Charges, you instead gain up to":
            "当你可能获得暴击球时，有 {0}% 的几率直接获得等同于暴击球上限数量的暴击球",
        "Enemies within 6 metres of corpses you spawned Recently":
            "你近期生成的灵柩 6 米范围内的敌人，生命回复速度降低 100%",
        "Increases and Reductions to Mana Regeneration Rate also apply to Energy":
            "魔力回复速度的提高和降低也按 (10-15)% 的数值作用于能量护盾充能速度",
        "Bleeding Enemies you Kill Explode, dealing {0}% of":
            "击败流血的敌人时产生爆炸，造成等同其 {0}% 最大生命的物理伤害",
    },
}

# ---------------------------------------------------------------------------
# 创建物品弹窗「类型」下拉框：Data.lua 会把 base.type + base.subType 拼成
# "Body Armour: Armour/Energy Shield" 这类 key。I18n 的「固定标签 + 动态后缀」
# 规则只翻译冒号前的标签，冒号后的子类保持英文；这里按国服 cn/GUI.csv、
# cn/Test.csv 与 poedb 中文页补齐完整组合。
# ---------------------------------------------------------------------------
_CRAFT_TYPE_NAMES = {
    "Amulet": "项链",
    "Body Armour": "胸甲",
    "Boots": "鞋子",
    "Dagger": "匕首",
    "Flask": "药剂",
    "Gloves": "手套",
    "Helmet": "头盔",
    "Jewel": "珠宝",
    "One Handed Sword": "单手剑",
    "Shield": "盾牌",
    "Staff": "长杖",
}
_CRAFT_TYPE_SUBTYPES = {
    "Amulet": ["Talisman"],
    "Body Armour": ["Armour", "Armour/Energy Shield", "Armour/Evasion", "Armour/Evasion/Energy Shield", "Energy Shield", "Evasion", "Evasion/Energy Shield"],
    "Boots": ["Armour", "Armour/Energy Shield", "Armour/Evasion", "Energy Shield", "Evasion", "Evasion/Energy Shield", "Ward"],
    "Dagger": ["Rune Dagger"],
    "Flask": ["Hybrid", "Life", "Mana", "Utility"],
    "Gloves": ["Armour", "Armour/Energy Shield", "Armour/Evasion", "Energy Shield", "Evasion", "Evasion/Energy Shield", "Ward"],
    "Helmet": ["Armour", "Armour/Energy Shield", "Armour/Evasion", "Energy Shield", "Evasion", "Evasion/Energy Shield", "Ward"],
    "Jewel": ["Abyss", "Blightcore", "Charm", "Cluster", "Timeless"],
    "One Handed Sword": ["Thrusting"],
    "Shield": ["Armour", "Armour/Energy Shield", "Armour/Evasion", "Energy Shield", "Evasion", "Evasion/Energy Shield"],
    "Staff": ["Warstaff"],
}
_CRAFT_SUBTYPE_NAMES = {
    "Talisman": "魔符",
    "Armour": "护甲",
    "Armour/Energy Shield": "护甲/能量护盾",
    "Armour/Evasion": "护甲/闪避",
    "Armour/Evasion/Energy Shield": "护甲/闪避/能量护盾",
    "Energy Shield": "能量护盾",
    "Evasion": "闪避",
    "Evasion/Energy Shield": "闪避/能量护盾",
    "Ward": "结界",
    "Rune Dagger": "符文匕首",
    "Hybrid": "复合",
    "Life": "生命",
    "Mana": "魔力",
    "Utility": "功能",
    "Abyss": "深渊",
    "Blightcore": "菌丝核心",
    "Charm": "咒符",
    "Cluster": "星团",
    "Timeless": "永恒",
    "Thrusting": "细剑",
    "Warstaff": "战杖",
}
ENTRIES.setdefault("TabExtras.lua", {}).update({
    f"{mainType}: {subType}": f"{mainZh}: {_CRAFT_SUBTYPE_NAMES[subType]}"
    for mainType, mainZh in _CRAFT_TYPE_NAMES.items()
    for subType in _CRAFT_TYPE_SUBTYPES[mainType]
})

ENTRY_RE = re.compile(
    r'^(\t*)(\["((?:[^"\\]|\\.)*)"\]\s*=\s*")((?:[^"\\]|\\.)*)("\s*,\s*)$',
    re.M,
)
APPEND_MARKER = "-- 手工修正（zh_apply_corrections.py，勿手改；改上方 ENTRIES）"


def lua_escape(s: str) -> str:
    return (s.replace("\\", "\\\\")
             .replace('"', '\\"')
             .replace("\n", "\\n")
             .replace("\r", "")
             .replace("\t", "\\t"))


def lua_unescape(s: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}.get(nxt, nxt))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def normalize_value(v: str) -> str:
    for old, new in GLOBAL_VALUE_RULES:
        v = v.replace(old, new)
    return v


def normalize_entry_value(en: str, zh: str) -> str:
    """占位符 token 集合必须一致，避免手工译文写错 {0} 导致运行时报错。"""
    en_tokens = re.findall(r"\{[^{}]*\}", en)
    zh_tokens = re.findall(r"\{[^{}]*\}", zh)
    if sorted(en_tokens) != sorted(zh_tokens):
        raise ValueError(f"占位符不一致: {en!r} -> {zh!r}")
    return normalize_value(zh)


def process_file(path: Path, wanted: dict[str, str], write: bool) -> tuple[int, list[str]]:
    """返回 (变更数, 说明列表)。wanted 为空时仍执行全局术语规范化。"""
    text = path.read_text(encoding="utf-8")
    original = text
    seen: set[str] = set()
    changes: list[str] = []

    def repl(m: re.Match[str]) -> str:
        key = lua_unescape(m.group(3))
        old = m.group(4)
        target = wanted.get(key)
        if target is not None:
            # 与文件中的原始转义串比较，避免含 \n / \t 的译文被误判为待修正。
            new = lua_escape(normalize_entry_value(key, target))
        else:
            new = normalize_value(old)
        if new == old:
            if key in wanted:
                seen.add(key)
            return m.group(0)
        if key in wanted:
            seen.add(key)
            changes.append(f"{path.name}: 修正 [{key}]")
        else:
            changes.append(f"{path.name}: 术语规范化 [{key}] {old} -> {new}")
        return m.group(1) + m.group(2) + new + m.group(5)

    text = ENTRY_RE.sub(repl, text)

    missing = [k for k in wanted if k not in seen]
    if missing:
        idx = text.rfind("\n}\n")
        if idx < 0:
            raise RuntimeError(f"{path} 找不到词典结尾标记")
        lines: list[str] = []
        if APPEND_MARKER not in text:
            lines.append("\t" + APPEND_MARKER)
        for key in missing:
            value = normalize_entry_value(key, wanted[key])
            lines.append(f'\t["{lua_escape(key)}"] = "{lua_escape(value)}",')
            changes.append(f"{path.name}: 新增 [{key}]")
        text = text[:idx] + "\n" + "\n".join(lines) + text[idx:]

    if write and text != original:
        path.write_text(text, encoding="utf-8", newline="\n")
    return len(changes), changes


def check_syntax() -> tuple[bool, str]:
    try:
        from lupa import LuaRuntime  # type: ignore
    except ImportError:
        return True, "未安装 lupa，跳过 Lua 语法校验"
    lua = LuaRuntime()
    bad: list[str] = []
    for p in sorted(DICT_DIR.glob("*.lua")):
        text = p.read_text(encoding="utf-8")
        if text.startswith("#"):
            text = text.split("\n", 1)[1] if "\n" in text else ""
        try:
            lua.compile(text, name=p.name)
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{p.name}: {str(exc).splitlines()[0]}")
    if bad:
        return False, "Lua 语法错误: " + "; ".join(bad[:5])
    return True, f"Lua 语法通过: {len(list(DICT_DIR.glob('*.lua')))} 个词典"


def main() -> int:
    ap = argparse.ArgumentParser(description="幂等应用手工词典修正")
    ap.add_argument("--check", action="store_true", help="只检查，不写文件")
    args = ap.parse_args()

    dict_files = sorted(DICT_DIR.glob("*.lua"))
    if not dict_files:
        print(f"错误：找不到词典目录 {DICT_DIR}", file=sys.stderr)
        return 2

    total = 0
    details: list[str] = []
    for path in dict_files:
        n, changes = process_file(path, ENTRIES.get(path.name, {}), write=not args.check)
        total += n
        details.extend(changes)

    mode = "检查" if args.check else "应用"
    print(f"[手工修正] {mode}完成：{len(dict_files)} 个词典，变更 {total} 项")
    for line in details[:80]:
        print("  " + line)
    if len(details) > 80:
        print(f"  ... 另有 {len(details) - 80} 项")

    ok, msg = check_syntax()
    print("  " + msg)
    if not ok:
        return 1
    if args.check and total:
        print("  上述修正尚未写入；去掉 --check 执行应用。")
        return 1
    return 0


# ---------------------------------------------------------------------------
# 2026-12-02 漏译补译：按 cn 词典 / poedb 中文逐条钉住（含上下文人工译名）。
# ---------------------------------------------------------------------------
ENTRIES.setdefault('ConfigOptions.lua', {}).update({
    '\tEroding Touch: 6% inc Damage Taken per stack': '侵蚀之触：每层使受到的伤害提高 6%',
    '\tParalysing Touch: 6% reduced Action Speed per stack': '麻痹之触：每层使行动速度降低 6%',
    '\tDiluting Touch: 9% reduced Flask charges gained and 9% reduced Flask Effect per stack': '稀释之触：每层使药剂充能获取和药剂效果降低 9%',
    '\tWasting Touch: 9% reduced Life and Energy Shield recovery rate per stack': '^7消耗之触：每层使 ^xE05030生命^7 和 ^x88FFFF能量护盾^7 回复速度降低 9%',
    'Allocating Insatiable Appetite causes the beam to always shock for at least 30%': '点出贪得无厌会导致光线总是施加至少 30% 的感电',
    'Allocating Throw the Gauntlet increases Damage by a further 100% (Applied on Uber) and causes the fireball to have 30 Fire penetration (Applied on Uber)': '^7点出抛下手套会进一步提高 100% 的伤害(应用于终极巅峰头目)，并导致火球拥有 30% 火焰穿透(应用于终极巅峰头目)',
})
ENTRIES.setdefault('StatDescriptions.lua', {}).update({
    'Each Summoned Phantasm grants you Phantasmal Might\nEach Phantasmal Might Buff grants {0} to {1} Added Spell Physical Damage': '每个召唤的幻灵都给你幽影之力\n每个幽影之力增益效果都使你附加 {0} 到 {1} 点物理法术伤害',
    'First Mine Detonates Instantly\nMines get {0}% less Detonation Speed for each prior Mine in Detonation Sequence': '第一个地雷立刻引爆\n传爆序列中每个之前的地雷都使总引爆速度总降 {0}%',
    'First Mine Detonates Instantly\nMines get {0}% more Detonation Speed for each prior Mine in Detonation Sequence': '第一个地雷立刻引爆\n传爆序列中每个之前的地雷都使总引爆速度额外提高 {0}%',
    'Maximum {0} Ascended Sentinel of Absolution\nAscended Sentinel does not count towards the regular limit': '最多 {0} 个飞升的赦罪哨兵\n飞升哨卫不计入通常限制',
    'Maximum {0} Ascended Sentinel of Dominance\nAscended Sentinel does not count towards the regular limits': '最多 {0} 个飞升的统御哨兵\n飞升哨兵不计入通常限制',
    'Maximum {0} Ascended Sentinels of Absolution\nAscended Sentinel does not count towards the regular limit': '最多 {0} 个飞升的赦罪哨兵\n飞升哨卫不计入通常限制',
    'Maximum {0} Ascended Sentinels of Absolution\nAscended Sentinels do not count towards the regular limit': '最多 {0} 个飞升的赦罪哨兵\n飞升哨卫不计入通常限制',
    'Maximum {0} Ascended Sentinels of Dominance\nAscended Sentinels do not count towards the regular limits': '最多 {0} 个飞升的统御哨兵\n飞升哨兵不计入通常限制',
    'For each additional Projectile this skill would fire, create an additional Ghostly Cannon instead': '此技能每额外发射一个投射物，改为额外产生一座幽灵加农炮',
    'Gain one Ruin on use\nReaching seven Ruin will Sacrifice {0}% of your Life to deal\n{1}% of Sacrificed Life as Chaos Damage': '使用时获得一层摧灭\n摧灭达到 7 层时，将牺牲你 {0}% 的生命\n造成等同于牺牲生命 {1}% 的混沌伤害',
    'Take {0}% less Physical Damage per Lunar Protection': '每层月之庇护使受到的物理伤害降低 {0}%',
    'Take {0}% more Physical Damage per Lunar Protection': '每层月之庇护使受到的物理伤害提高 {0}%',
    'This Skill has a {0}% chance to Trigger Abyssal Maw when creating a Corpse': '此技能在创造灵柩时有 {0}% 的几率触发深渊巨口',
    'This Skill will Trigger Abyssal Maw when creating a Corpse': '此技能在创造灵柩时将触发深渊巨口',
    'Triggers Voidstorm when impacting the ground\nVoidstorms cannot be Triggered within 3 metres of you': '撞击地面时触发虚空风暴\n你 3 米内无法触发虚空风暴',
    'Triggers on Hit with Offhand vs Rare or Unique Enemies': '副手武器击中稀有或传奇敌人时触发',
    '{0}% chance to trigger on Hit with Offhand vs Rare or Unique Enemies': '副手武器击中稀有或传奇敌人时有 {0}% 的几率触发',
    'Manifests {0} Ghost Cannon': '显现 {0} 座幽灵加农炮',
    'Manifests {0} Ghost Cannons': '显现 {0} 座幽灵加农炮',
})
ENTRIES.setdefault('StatDescriptionsMain.lua', {}).update({
    'An Enemy Writhing Worms escape the Flask when used\nWrithing Worms are destroyed when Hit': '使用药剂时产生一只敌对的蠕虫\n蠕虫在被击中时摧毁',
    '{0} Enemy Writhing Worms escape the Flask when used\nWrithing Worms are destroyed when Hit': '使用药剂时产生 {0} 只敌对的蠕虫\n蠕虫在被击中时摧毁',
    'Areas contain The Sacred Grove\nCrops are larger in size\nCrops contain higher tier seeds': '这些区域包含古灵庄园\n农作物的体型更大\n农作物包含位阶更高的种子',
    'Contains the Immortalised Grandmasters\nPvP damage scaling in effect': '包含永生化的元帅\nPvP伤害调整',
    'Inflict a Grasping Vine on Hit against Enemies with fewer than\n{0} Grasping Vines during Effect of any Life Flask': '任意生命药剂生效期间，\n击中缓速藤蔓少于 {0} 层的敌人时施加一层缓速藤蔓',
    'Legion Encounters in your Maps have no Timer\nBreaking out Monsters and Chests that are in stasis progressively causes a Schism\nLegion Encounters in your Maps begin once the Schism has occurred': '你地图中的战乱之殇遭遇战没有计时\n击破静滞中的怪物或宝箱会逐渐引发分裂\n你地图中的战乱之殇遭遇战会在分裂出现时开始',
    'Players are assaulted by Ruinous Ghosts\nReaching seven Ruin prevents Reward from being claimed': '玩家会受到摧灭幽灵的袭击\n摧灭达到 7 层时无法领取奖励',
    'Players gain Instability on Kill\nUnstable Players eventually detonate': '玩家击败敌人时获得动荡\n不稳定的玩家最终会爆炸',
    'Your Maps with Ore Deposits have {0}% increased chance\nto contain at least two Ore Deposits': '你的包含矿脉的地图含有\n至少两个矿脉的几率提高 {0}%',
    '{0}% chance on Hit to remove all Impales from Enemy\nImpales removed this way multiply their Reflected Damage for this Hit by the number of Hits they have left': '击中时有 {0}% 的几率移除敌人的所有穿刺\n以该方式移除的穿刺会将本次击中的反射伤害与剩余的击中次数相乘',
    'Lose all Rage on reaching Maximum Rage and gain Wild Savagery\nfor 1 second per {0} Rage lost this way': '达到怒火上限时失去所有怒火并获得狂野暴虐\n每因此失去 {0} 点怒火持续 1 秒',
    'Only shift into Nightmare on reaching maximum Blood\nLose Blood from Blood Crucible 90% slower\nLose 0.4% of Blood on Killing a Scourge Monster\nLose all Blood when you shift out of Nightmare': '只有达到腐坏能量上限时才能穿越至梦魇界\n从鲜血熔炉失去鲜血的速度减慢 90%\n击败灾祸怪物时失去 0.4% 的腐坏能量\n离开梦魇界时失去所有腐坏能量',
    'Area contains a Demonic Evocator': '区域含有一个恶魔召唤者',
    'Area contains a buried Apex Sentinel': '区域含有一个埋藏的巅峰哨兵',
    'Area contains a buried Pandemonium Sentinel': '区域含有一个埋藏的混沌哨兵',
    'Area contains a buried Stalker Sentinel': '区域含有一个埋藏的潜行哨兵',
    'Area contains multiple Ore Deposits': '区域含有多处矿脉',
    'Area contains the Viridian Wildwood': '区域含有翠绿荒野',
    'Area has {0:+d}% chance to contain multiple Ore Deposits': '区域含有多处矿脉的几率提高 {0:+d}%',
    'Carved to glorify {1} new faithful converted by {2}\nPassives in radius are Conquered by the {0}': '被雕刻以颂扬由 {2} 转化的 {1} 名新信徒\n半径内的天赋点被 {0} 征服',
    'Commanded leadership over {1} warriors under {2}\nPassives in radius are Conquered by the {0}': '受 {2} 指挥统帅 {1} 名战士\n半径内的天赋点被 {0} 征服',
    'Commissioned {1} coins to commemorate {2}\nPassives in radius are Conquered by the {0}': '铸造 {1} 枚钱币以纪念 {2}\n半径内的天赋点被 {0} 征服',
    'Denoted service of {1} dekhara in the akhara of {2}\nPassives in radius are Conquered by the {0}': '在 {2} 的竞技场中服务 {1} 名德卡拉\n半径内的天赋点被 {0} 征服',
    'Remembrancing {1} songworthy deeds by the line of {2}\nPassives in radius are Conquered by the {0}': '铭记 {2} 血脉的 {1} 件可歌可泣的功绩\n半径内的天赋点被 {0} 征服',
    'DNT Monsters spawn Volatile Cores on death': 'DNT 怪物死亡时生成不稳定核心',
    "DNT Sirus' Meteors rain down in Area": 'DNT 希鲁斯的陨石在区域内降落',
    'DNT Triggers Level {0} Violent Path when Equipped': 'DNT 装备时触发等级 {0} 狂暴之路',
    'Players have Greater Freezing Shrine Buff while affected by no Flasks': '玩家在未受任何药剂影响时拥有强效冰封神殿增益',
    'Players have Greater Skeletal Shrine Buff while affected by no Flasks': '玩家在未受任何药剂影响时拥有强效骸骨神殿增益',
    'Rare monsters that are natural inhabitants are Calcified': '本地原生稀有怪物被钙化',
    'Stationary Enemies within 6 metres gain a Grasping Vine every second': '6 米内静止的敌人每秒获得一个缓速藤蔓',
    'Trigger Explosive Toad when you kill an Enemy': '击败敌人时触发爆破蟾蜍',
    'Trigger Level 1 Lesser Raise Spiders on Kill': '击败敌人时触发 1 级次级召唤毒蛛',
    'Trigger Level 20 Lesser Raise Spiders on Kill': '击败敌人时触发 20 级次级召唤毒蛛',
    'Trigger Level 20 Summon Volatile Anomaly on Kill': '击败敌人时触发 20 级召唤不稳定异象',
    'Trigger Level 20 Tentacle Whip on Kill': '击败敌人时触发 20 级触须鞭击',
    'Trigger level {0} Ghostly Artillery when you Attack with this Weapon': '使用此武器攻击时触发等级 {0} 幽灵炮击',
    '{0} Monster Packs in Area are substituted with Wildwood Fiends\nPack Leaders Empower Map Bosses with Wildwood Wisps when slain': '区域中 {0} 组怪物被替换为荒野魔物\n击败首领时，它们会以荒野幽光强化地图首领',
    '{0} Monster Packs in Area are substituted with harmless Toads': '区域中 {0} 组怪物被替换为无害的蟾蜍',
    '{0}% chance for a Coin Shower on Kill': '击败敌人时有 {0}% 的几率产生撒钱效果',
    '{0}% chance to Trigger Level 1 Lesser Raise Spiders on Kill': '击败敌人时有 {0}% 的几率触发 1 级次级召唤毒蛛',
    '{0}% increased Damage per Moon Rite completed': '每完成一次月之仪式，伤害提高 {0}%',
    '{0}% reduced Damage per Moon Rite completed': '每完成一次月之仪式，伤害降低 {0}%',
    '150% increased Magic Monsters\nmap magic monster num additional modifiers [1]': '魔法怪物数量提高 150%\n地图魔法怪物额外修正数量 [1]',
    'Cannot be Stunned\nCannot be Knocked Back\nnot affected by action speed modifiers [1]': '免疫晕眩\n无法被击退\n不受行动速度修正影响 [1]',
    'Melee and Melee Weapon Type modifiers in Radius are Transformed to Bow Modifiers\nlocal jewel effect base radius [1200]': '范围内的近战和近战武器加成转换成弓类武器加成\n珠宝基础作用半径 [1200]',
    'Prefix Modifiers have no effect\nmap suffix modifier effect +% [100]': '前缀无法生效\n地图后缀修正效果 +% [100]',
    'Suffix Modifiers have no effect\nmap prefix modifier effect +% [100]': '后缀无法生效\n地图前缀修正效果 +% [100]',
    'With 4 Notables Allocated in Radius, When you Kill a Rare monster, you gain 1 of its Modifiers for 20 seconds\nlocal jewel effect base radius [800]': '若范围内配置了 4 个关键天赋点，当你击败稀有怪物时，你会获得该怪物的 1 个词缀，持续 20 秒\n珠宝基础作用半径 [800]',
    'Bitter Frost': '苦寒',
    'Roiling Tempest': '翻涌雷暴',
})
ENTRIES.setdefault('TabExtras.lua', {}).update({
    'Holy Strike: Count skill damage once': '神圣打击：技能伤害只计算一次',
})

# 2026-12-07 涂油/物品库筛选结果为空时的提示（原为英文）
ENTRIES.setdefault('Common.lua', {}).update({
    'No notables found that match those filters.': '未找到符合这些筛选条件的关键天赋。',
    'No items found that match those filters.': '未找到符合这些筛选条件的物品。',
})

# 2026-12-07 珠宝弹窗：物品名、UI 标签、风味文本（poedb 国服 / cn 目录）
ENTRIES.setdefault('Common.lua', {}).update({
    'Modifier sorting:': '修饰词排序：',
    'Explicit:': '明示词缀：',
    'Explicit': '明示词缀',
    # 星团珠宝词缀下拉的静态文案统一由 cluster_enchant_corrections.json 提供。
    'Added Passives:': '添加的天赋：',
})
ENTRIES.setdefault('Uniques.lua', {}).update({
    'Forbidden Flame, Crimson Jewel': '禁断之火，赤红珠宝',
    'Forbidden Flame': '禁断之火',
    'Forbidden Flesh, Cobalt Jewel': '禁断之肉，钴蓝珠宝',
    'Forbidden Flesh': '禁断之肉',
    "That Which Was Taken, Crimson Jewel": '剥夺之念，赤红珠宝',
    'That Which Was Taken': '剥夺之念',
    "Watcher's Eye, Prismatic Jewel": '守望之眼，三相珠宝',
    "Watcher's Eye": '守望之眼',
    'Sublime Vision, Prismatic Jewel': '崇高愿景，三相珠宝',
    'Sublime Vision': '崇高愿景',
})
ENTRIES.setdefault('flavour.lua', {}).update({
    'The minds of those studied utterly by the Cleansing Fire': '被洁净之火彻底看透的人',
    'continue to think and dream and beg for silence...': '还在继续做梦，祈求平安……',
    'The bodies of those wholly subsumed by the Tangle': '被纠缠之主包裹的肉体们',
    'continue to merge and mutate and cry out for release...': '在永无止尽的融合中哭喊着救命……',
    'One by one, they stood their ground against a creature': '他们一个又一个地挺身而出，',
    'they had no hope of understanding, let alone defeating,': '与他们无从理解更无从对抗的怪物战斗，',
    'and one by one, they became a part of it.': '然后前赴后继地成为怪物的一份子。',
    # 无所遁形（Impossible Escape），poedb 中文页
    'She was the last of countless progeny bred to test the limits of limitless power.': '她是最后一批被培养来测试无限之力的人选。',
    'In the cosmic prison of her birth, her siblings fought each other to the death': '在她出生的洪荒监狱里，她的兄弟姐妹为争夺霸权',
    'for supremacy. She alone reached her limit... and broke through.': '战斗至死。但只有她达到了极限……并完成了突破。',
})

# 2026-12-08 截图反馈「相生相克（Allelopathy）」手套 Grants Level 25 Blight 未译。
# 系统排查 src/Data/Uniques 中所有 `Grants Level <n> <skill>` 词缀，共 32 条真实漏译
# （其余由 {0} 数值模板命中）。技能译名来源优先级：cn/statDescriptions.csv 官方 >
# src/Modules/I18n/zh_CN 现有词条 > cn 目录术语；Savage Barnacle 沿用「藤壶」、
# Witchhunter's Pyre 沿用 ConfigOptions.lua 的「猎巫者之火」。
ENTRIES.setdefault('StatDescriptionsMain.lua', {}).update({
    'Grants Level 1 Icestorm': '赋予 1 级冰风暴',
    'Grants Level 1 Petrification Statue': '赋予 1 级召唤石化雕像',
    'Grants Level 15 Blood Offering': '赋予 15 级血脉奉献',
    'Grants Level 15 Envy': '赋予 15 级嫉妒',
    'Grants Level 20 Approaching Flames': '赋予 20 级烈焰之触',
    'Grants Level 20 Aspect of the Avian': '赋予 20 级鸟之势',
    'Grants Level 20 Aspect of the Cat': '赋予 20 级猫之势',
    'Grants Level 20 Aspect of the Crab': '赋予 20 级蟹之势',
    'Grants Level 20 Aspect of the Spider': '赋予 20 级蛛之势',
    'Grants Level 20 Brandsurge': '赋予 20 级烙印喷涌',
    'Grants Level 20 Death Wish': '赋予 20 级死亡之愿',
    'Grants Level 20 Doryani\'s Touch': '赋予 20 级多里亚尼之触',
    'Grants Level 20 Gluttony of Elements': '赋予 20 级元素之愈',
    'Grants Level 20 Illusory Warp': '赋予 20 级幻象传送',
    'Grants Level 20 Savage Barnacle': '赋予 20 级凶猛藤壶',
    'Grants Level 20 Summon Bestial Rhoa': '赋予 20 级召唤兽化恐喙鸟',
    'Grants Level 20 Summon Bestial Snake': '赋予 20 级召唤兽化巨蛇',
    'Grants Level 20 Summon Bestial Ursa': '赋予 20 级召唤兽化之爪',
    'Grants Level 20 Summon Doedre\'s Effigy Skill': '赋予 20 级召唤德瑞的塑像',
    'Grants Level 20 Summon Shaper Memory': '赋予 20 级召唤塑界者的记忆',
    'Grants Level 20 Thirst for Blood': '赋予 20 级鲜血渴求',
    'Grants Level 20 Unhinge': '赋予 20 级精神失常',
    'Grants Level 20 Witchhunter\'s Pyre': '赋予 20 级猎巫者之火',
    'Grants Level 22 Blight': '赋予 22 级枯萎',
    'Grants Level 22 Wintertide Brand': '赋予 22 级冬潮烙印',
    'Grants Level 25 Blight': '赋予 25 级枯萎',
    'Grants Level 25 Wintertide Brand': '赋予 25 级冬潮烙印',
    'Grants Level 30 Herald of the Hive': '赋予 30 级虫群之捷',
    'Grants Level 30 Purity of Fire': '赋予 30 级火焰净化',
    'Grants Level 30 Purity of Ice': '赋予 30 级冰霜净化',
    'Grants Level 30 Purity of Lightning': '赋予 30 级闪电净化',
    'Grants Level 30 Will of the Lords': '赋予 30 级君主意志',
})


# ---------------------------------------------------------------------------
# 2026-12-08：B 类（部分未译）词典条目，按 cn/ 官方 CSV 逐行修正。
# 清单由 tools/fix_b_from_cn.py 生成；用 setdefault 以免覆盖后续人工校对。
# ---------------------------------------------------------------------------
_CN_FIX_FILE = Path(__file__).resolve().parent / "data" / "b_cn_corrections.json"
if _CN_FIX_FILE.exists():
    _cn_fixes = json.loads(_CN_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _cn_fixes.items():
        _target = ENTRIES.setdefault(_filename, {})
        for _key, _value in _entries.items():
            _target.setdefault(_key, _value)

# 2026-12-08：按国服异界天赋树（fullscreen-atlas-skill-tree）官方译文修正 B 类。
_ATLAS_FIX_FILE = Path(__file__).resolve().parent / "data" / "b_atlas_corrections.json"
if _ATLAS_FIX_FILE.exists():
    _atlas_fixes = json.loads(_ATLAS_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _atlas_fixes.items():
        _target = ENTRIES.setdefault(_filename, {})
        for _key, _value in _entries.items():
            _target.setdefault(_key, _value)

# 2026-12-08：用户提供的 cn/untranslated.csv 译文，修正 B 类残余（A/C 类不动）。
# 清单由 tools/fix_b_from_untranslated_csv.py 生成，优先级高于前述自动修正。
_UNTRANSLATED_FIX_FILE = Path(__file__).resolve().parent / "data" / "b_untranslated_csv_corrections.json"
if _UNTRANSLATED_FIX_FILE.exists():
    _untranslated_fixes = json.loads(_UNTRANSLATED_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _untranslated_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-08：Doryani's Invitation 变体名（截图反馈）。药剂名沿用 Bases.lua 官方译名。
# 仅写 Variant: 前缀 key，避免 Armour/Physical Damage 等通用词污染全局翻译。
ENTRIES.setdefault('unique_mods.lua', {}).update({
    'Variant: Physical Damage': '物理伤害',
    'Variant: Fire Damage': '火焰伤害',
    'Variant: Cold Damage': '冰霜伤害',
    'Variant: Lightning Damage': '闪电伤害',
    'Variant: Fire Resistance': '火焰抗性',
    'Variant: Cold Resistance': '冰霜抗性',
    'Variant: Lightning Resistance': '闪电抗性',
    'Variant: Armour': '护甲',
    'Variant: Physical Leech': '物理吸取',
    'Variant: Fire Leech': '火焰吸取',
    'Variant: Cold Leech': '冰霜吸取',
    'Variant: Lightning Leech': '闪电吸取',
    'Variant: Granite Flask Effect': '坚岩药剂效果',
    'Variant: Ruby Flask Effect': '红玉药剂效果',
    'Variant: Sapphire Flask Effect': '蓝玉药剂效果',
    'Variant: Topaz Flask Effect': '黄玉药剂效果',
})

# 2026-12-08：批量补齐其余未译 Unique 变体（567 条）。
# 清单由 tools/fix_variants.py 生成，术语取自 cn 目录 / 国服天赋树缓存 / 现有词典。
# 与人工变体译文（上方 16 条）无重叠；用 update 以便修订术语后重跑可覆盖旧值。
_VARIANT_FIX_FILE = Path(__file__).resolve().parent / "data" / "variant_corrections.json"
if _VARIANT_FIX_FILE.exists():
    _variant_fixes = json.loads(_VARIANT_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _variant_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-08：星团珠宝下拉框（# / +# / #% 静态模板）与 enchant 行
# （"Added Small Passive Skills grant: ..."）。清单由 tools/fix_cluster_enchant.py
# 按 cn/statDescriptions.csv 官方译文生成；用 update 覆盖旧的手工静态条目。
_CLUSTER_ENCHANT_FIX_FILE = Path(__file__).resolve().parent / "data" / "cluster_enchant_corrections.json"
if _CLUSTER_ENCHANT_FIX_FILE.exists():
    _cluster_fixes = json.loads(_CLUSTER_ENCHANT_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _cluster_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：添加隐式词缀弹窗（焚界者/裂界者）类型下拉的 # / ## 静态模板。
# 清单由 tools/fix_eldritch_implicit.py 按 cn 官方译文生成；用 update 覆盖旧值。
_ELDRITCH_FIX_FILE = Path(__file__).resolve().parent / "data" / "eldritch_implicit_corrections.json"
if _ELDRITCH_FIX_FILE.exists():
    _eldritch_fixes = json.loads(_ELDRITCH_FIX_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _eldritch_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：附魔弹窗中含 '/' 的整串（庄园/夺宝等多段附魔）。
# 清单由 tools/fix_enchant_slashes.py 按 cn 官方译文生成；用 update 覆盖旧值。
_ENCHANT_SLASH_FILE = Path(__file__).resolve().parent / "data" / "enchant_slash_corrections.json"
if _ENCHANT_SLASH_FILE.exists():
    _enchant_slash_fixes = json.loads(_ENCHANT_SLASH_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _enchant_slash_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：庄园/夺宝附魔按 poedb 中文页钉住。夺宝含 '/' 词条已在上一步核对一致；
# 庄园 14 条（品质不会增加其 …）用 poedb 官方译法覆盖 cn 机翻。
_POEDB_ENCHANT_FILE = Path(__file__).resolve().parent / "data" / "poedb_enchant_corrections.json"
if _POEDB_ENCHANT_FILE.exists():
    _poedb_enchant_fixes = json.loads(_POEDB_ENCHANT_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _poedb_enchant_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：焚界者/裂界者「修正」下拉框的具体数值词缀串（非 # 静态模板，
# 由 tools/fix_eldritch_mod_labels.py 按 cn 官方模板回填生成）。
_ELDRITCH_MOD_LABEL_FILE = Path(__file__).resolve().parent / "data" / "eldritch_mod_label_corrections.json"
if _ELDRITCH_MOD_LABEL_FILE.exists():
    _eldritch_mod_label_fixes = json.loads(_ELDRITCH_MOD_LABEL_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _eldritch_mod_label_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：药剂「修改基底」前缀/后缀下拉框的 # 静态模板词缀串。
_FLASK_AFFIX_LABEL_FILE = Path(__file__).resolve().parent / "data" / "flask_affix_label_corrections.json"
if _FLASK_AFFIX_LABEL_FILE.exists():
    _flask_affix_label_fixes = json.loads(_FLASK_AFFIX_LABEL_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _flask_affix_label_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

# 2026-12-09：占位符滥用修正。官方译文里固定值「1」被误写成 {0}，
# 导致 roll 值被重复填入（截图：「暴击时有 27% 的几率获得 27 充能」）。
# 清单由 tools/fix_placeholder_dup.py 按 cn 官方译文生成；官方本身也重复的条目跳过。
_PLACEHOLDER_DUP_FILE = Path(__file__).resolve().parent / "data" / "placeholder_dup_corrections.json"
if _PLACEHOLDER_DUP_FILE.exists():
    _placeholder_dup_fixes = json.loads(_PLACEHOLDER_DUP_FILE.read_text(encoding="utf-8"))
    for _filename, _entries in _placeholder_dup_fixes.items():
        ENTRIES.setdefault(_filename, {}).update(_entries)

if __name__ == "__main__":
    sys.exit(main())
