# -*- coding: utf-8 -*-
"""补齐计算页悬停提示框（breakdown）里的英文说明行。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_dict import target_path, existing_keys, append_entries

ZH = {
"This is the average roll of an ignite affecting the enemy if you are constantly attacking": "这是在你持续攻击时，作用于敌人的点燃的平均判定值",
"This is the average roll of a Bleed affecting the enemy if you are constantly attacking": "这是在你持续攻击时，作用于敌人的流血的平均判定值",
", E is the exponent and P is the percentage of that type (ele or non ele)": "，E 为指数，P 为该类型的百分比（元素或非元素）",
"NOTE: Calculation uses new Weighted Avg formula for critical hits": "注意：计算对暴击使用新的加权平均公式",
"The trigger needs to be triggered for any skill to be triggered.": "触发器需先被触发，技能才能被触发。",
"POB only applies this modifier when ES > Total incoming damage.": "PoB 仅在能量护盾大于承受总伤害时应用此修正。",
"Reduction from Double/Triple Dipped attributes to Omniscience": "双重/三重加成属性到全知的降低",
"Chance to Defend from Spell Suppression: Average Calc": "来自法术抑制的防御几率：平均值计算",
"This part of the hit drains the following resources:": "此次命中的这一部分消耗以下资源：",
"Chance to Defend from Spell Suppression: Max Calc": "来自法术抑制的防御几率：最大值计算",
"Chance to Defend from Spell Suppression: Min Calc": "来自法术抑制的防御几率：最小值计算",
"Total damage taken from the enemy after taken as": "转换后承受来自敌人的总伤害",
"Ratio of bleed stacks to maximum active bleeds:": "流血层数与最大活跃流血数之比：",
"Such a hit would drain the following resources:": "这样的命中会消耗以下资源：",
"Trauma per second before increased Attack Speed": "提高攻击速度前的每秒创伤",
"net projectile speed multiplier (scales range)": "净投射物速度倍率（影响射程）",
"NOTE: Calculation uses a Weighted Avg formula": "注意：计算使用加权平均公式",
"Not enough Snipe stages to trigger this skill": "狙击阶段不足，无法触发此技能",
"Shattershard uses duration as pseudo cooldown": "碎裂碎片使用持续时间作为伪冷却",
"Attack Speed before increased Attack Speed": "提高攻击速度前的攻击速度",
"Cast While Channeling had no base cooldown": "引导时施法没有基础冷却",
"Cast on Melee Kill requires recent kills": "近战击杀时施法需要近期击杀",
"This skill is requires you to be phasing": "此技能要求你处于相位状态",
"Attack Speed exceeds cap; Recalculating": "攻击速度超过上限；重新计算",
"Assuming cast on every kill/attack/hit": "假设每次击杀/攻击/命中都施法",
"Call the Pyre requires Ignited enemies": "召唤火殡需要已点燃的敌人",
"Maximum leech rate against one target:": "对单一目标的最大偷取速率：",
"No active skill for Sacred Wisps found": "未找到圣洁鬼灵的主动技能",
"Effective life from Mind over Matter:": "来自心灵升华的有效生命：",
"No Tawhoa's Chosen active skill found": "未找到塔赫亚所选的主动技能",
"Triggered by a Crit from The Saviour": "由救世者的暴击触发",
"Triggered skill has no base cooldown": "触发的技能没有基础冷却",
"No Mirage Archer active skill found": "未找到幻影射手的主动技能",
"Total damage taken after mitigation": "减伤后承受的总伤害",
"Uptime Scaled Exerted Attack Damage": "按覆盖率缩放的施加攻击伤害",
"This skill requires reserving Mana": "此技能需要保留魔力",
"Total Vaal Rejuvenation Totem Life": "瓦尔复苏图腾总生命",
"Uptime Scaled Autoexertion Support": "按覆盖率缩放的自动施加（辅）",
"festering resentment cast on block": "格挡时施放溃烂怨恨",
"Maximum Sustainable Trauma Stacks": "最大可持续创伤层数",
"Minimum Warcry Power from CryWolf": "来自哭狼的最小战吼威力",
"rounded up to nearest server tick": "向上取整至最近的服务器帧",
"Average Intimidating Cry Damage:": "平均威吓战吼伤害：",
"Uptime Scaled Echoes of Creation": "按覆盖率缩放的创造回响",
"Use Offhand Weapon Attack Speed:": "使用副手武器攻击速度：",
"net AoE multiplier (scales area)": "净范围效果倍率（影响范围）",
"DPS reported assuming Self-Cast": "报告的 DPS 假设为自主施法",
"Total Sentinel of Radiance Life": "光辉哨兵总生命",
"Total damage taken from the enemy": "承受来自敌人的总伤害",
"Maximum hit damage breakdown": "最大击中伤害明细",
"Total leeched per instance:": "每次偷取总量：",
"Effective DoT Multiplier:": "有效持续伤害倍率：",
"Effective Recharge rate:": "有效充能速率：",
"Effective resistance:": "有效抗性：",
"Effective source rate": "有效来源速率",
"Approximate hit chance: ": "近似命中几率：",
"Combined chance:": "综合几率：",
"Combined total:": "综合总计：",
"Crit confirmation roll:": "暴击确认判定：",
"Crit Dmg Derivation:": "暴击伤害推导：",
"Dmg Derivation:": "伤害推导：",
"DoT Multiplier:": "持续伤害倍率：",
"Enemy Block Chance: ": "敌人格挡几率：",
"Enemy evasion: ": "敌人闪避：",
"Enemy level: ": "敌人等级：",
"Totem level: ": "图腾等级：",
"Rate per instance:": "每次速率：",
"Recharge rate:": "充能速率：",
"Totems Summoned: ": "召唤的图腾：",
"Trigger rate:": "触发速率：",
"Placement speed:": "放置速度：",
"Throwing rate:": "投掷速率：",
"Throwing time:": "投掷时间：",
"Total life protected:": "受保护的总生命：",
"Your Chaos Resistance": "你的混沌抗性",
"Your Fire Resistance": "你的火焰抗性",
"Party Member Chaos Resistance": "队友混沌抗性",
"Party Member Fire Resistance": "队友火焰抗性",
"Party Member ": "队友 ",
"Max Resistance Conversion": "最大抗性转换",
"Resistance Conversion": "抗性转换",
"Life Recoup Conversion": "生命回复转换",
"Life to Energy Shield": "生命转能量护盾",
"Mana to Energy Shield": "魔力转能量护盾",
"Life to Armour": "生命转护甲",
"Mana to Armour": "魔力转护甲",
"Evasion to Armour": "闪避转护甲",
"Life Regen to ES Regen": "生命回复转能量护盾回复",
"ES to Life Conversion": "能量护盾转生命",
"conversion Omniscience": "转换 全知",
"physical damage reduction": "物理伤害降低",
"Total Energy Shield Degen": "总能量护盾持续损失",
"Total Life Degen": "总生命持续损失",
"Total Mana Degen": "总魔力持续损失",
"Absolute total": "绝对总计",
"Base Type": "基底类型",
"Skill Name": "技能名称",
"Gem Index": "宝石序号",
"Slot Name": "槽位名称",
"Final Type": "最终类型",
"Main Hand": "主手",
"Off Hand": "副手",
"Both weapons:": "双持武器：",
"Custom source": "自定义来源",
"attacking": "攻击中",
}


def lua_str(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\t', '\\t').replace('\r', '\\r')


def main():
    path = target_path('calctips') if 'calctips' in __import__('i18n_dict').TARGETS else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'Modules', 'I18n', 'zh_CN', 'CalcTips.lua')
    existing = existing_keys()
    lines = ['\n\t-- 计算页 breakdown 悬停提示说明行（运行时代谢，2026-11-26）']
    added = 0
    for en, zh in ZH.items():
        if en in existing:
            continue
        lines.append('\t["%s"] = "%s",' % (lua_str(en), lua_str(zh)))
        added += 1
    if added:
        # 直接追加到 CalcTips.lua
        text = open(path, encoding='utf-8').read()
        idx = text.rfind('\n}\n')
        if idx < 0:
            raise RuntimeError('CalcTips.lua 找不到结尾')
        open(path, 'w', encoding='utf-8', newline='\n').write(text[:idx] + '\n' + '\n'.join(lines) + text[idx:])
    print('新增词条:', added)


if __name__ == '__main__':
    main()
