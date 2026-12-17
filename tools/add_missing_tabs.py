# -*- coding: utf-8 -*-
"""把运行时 miss 日志里的 Tab 页 UI 词条补进 I18n/zh_CN/Tabs.lua。
只翻译真实的界面文案；纯数字、版本号、动态拼接碎片一律跳过。
运行：python tools/add_missing_tabs.py
"""
import os, re
from i18n_dict import target_path, read_all_text, existing_keys, append_entries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = target_path('tabs')
MISS = os.path.join(ROOT, 'src', 'i18n_miss.log')

TRANS = {}

# ---- ImportTab / 通用按钮 ----
TRANS.update({
    "Delete jewels:": "删除珠宝：",
    "Delete skills:": "删除技能：",
    "Delete equipment:": "删除装备：",
    "Ignore weapon swap:": "忽略武器切换：",
    "Export Support": "导出辅助",
    "Append": "追加",
    "^7Show Advanced Info": "^7显示高级信息",
    "Compare:": "对比：",
    "Show only differences": "仅显示差异",
    "Overlay comparison": "叠加对比",
    "Expanded mode": "展开模式",
    "Tree:": "天赋：",
    "Items:": "物品：",
    "Skill gems:": "技能宝石：",
    "Support gems:": "辅助宝石：",
    "Config:": "配置：",
    "^7Version:": "^7版本：",
    "Manage trees... (ctrl-m)": "管理天赋树...（ctrl-m）",
    "Offence/Defence": "进攻/防御",
    "All": "全部",
    "Find Timeless Jewel": "寻找永恒珠宝",
    "Reset Tree/Tattoos": "重置天赋/纹身",
    "^7Search:": "^7搜索：",
    "Search": "搜索",
    "^7Level:": "^7等级：",
    "<No skills added yet>": "＜尚未添加技能＞",
    "<< Back": "＜＜返回",
    "Save As": "另存为",
    "Scion": "贵族",
    "Show Node Power:": "显示节点威力：",
    "Show Masteries:": "显示专精：",
    "Sort gems by DPS:": "按DPS排序宝石：",
    "^7Show legacy gems:": "^7显示旧版宝石：",
    "Enabled:": "已启用：",
    "Include in Full DPS:": "计入总DPS：",
    "Unnamed build": "未命名BD",
    "Current build:  Unnamed build": "当前BD：未命名BD",
    "^xDD0022Dev Mode": "^xDD0022开发者模式",
    "About": "关于",
    "Options": "选项",
    "^7Add Mod": "^7添加修正",
    "^1X": "^1X",
    "X": "X",
    "PC": "PC",
    "^7Config set:": "^7配置集：",
    "Show All Configurations": "显示所有配置",
    "^7Add Mod Group": "^7添加修正组",
    "Manage...": "管理...",
    "^7Generate a code to share this build with other Path of Building users:": "^7生成一段代码，用于与其他PoB用户分享此BD：",
    "^7Note: this code can be very long; you can use 'Share' to shrink it.": "^7注意：此代码可能很长，你可以使用「Share」来缩短它。",
    "^7Character import status: Idle": "^7角色导入状态：空闲",
    "Import By Account Name": "按账号名导入",
    "^7To start importing a character, enter the character's account name:": "^7要开始导入角色，请输入该角色的账号名：",
    "^7Note: if the account name contains non-ASCII characters it must be pasted into the textbox, not typed manually.": "^7注意：如果账号名包含非ASCII字符，必须粘贴到文本框，而不能手动输入。",
    "Start": "开始",
    "^7To import a build, enter URL or code here:": "^7要导入BD，请在此输入URL或代码：",
    "Import to this build": "导入到当前BD",
    "Build Sharing": "BD分享",
    "Generate": "生成",
    "^9Code": "^9代码",
    "Code": "代码",
    "^7Authorize with Path of Exile": "^7使用《流放之路》授权",
    "^7Character import status: ^xFF9922Not authenticated": "^7角色导入状态：^xFF9922未授权",
    "Import From Your Account": "从你的账号导入",
    "Maxroll": "Maxroll",
    "Import": "导入",
    "Export": "导出",
})

# 长的颜色代码说明（含结尾 tab）
TRANS["^7You can use Ctrl +/- (or Ctrl+Scroll) to zoom in and out and Ctrl+0 to reset. This field also supports different colors.  Using the caret symbol (^) followed by a Hex code or a number (0-9) will set the color. Below are some common color codes PoB uses:\t"] = (
    "^7你可以使用 Ctrl +/-（或 Ctrl+滚轮）缩放，Ctrl+0 重置。此字段也支持不同颜色。"
    "使用插入符号 (^) 后跟十六进制代码或数字 (0-9) 即可设置颜色。以下是 PoB 使用的一些常见颜色代码：\t"
)

# ---- 升华职业名（3.27 新增血契）----
TRANS.update({
    "Ascendant": "贵族升华",
    "Reliquarian": "圣物师",
    "Luminary": "发光者",
})

# Bloodline 系：保留英文专名不翻译（译名未定），跳过

# ---- DPS 计算统计项（Sort by X 与单独的 X）----
STATS = {
    "Name": "名称",
    "Full DPS": "总DPS",
    "Combined DPS": "综合DPS",
    "Hit DPS": "击中DPS",
    "Impale + Hit DPS": "穿刺+击中DPS",
    "Average Hit": "平均击中",
    "Attack/Cast Speed": "攻击/施法速度",
    "DoT DPS": "持续伤害DPS",
    "Bleed DPS": "流血DPS",
    "Ignite DPS": "点燃DPS",
    "Poison DPS": "中毒DPS",
    "Life": "生命",
    "Life regen": "生命回复",
    "Life leech": "生命偷取",
    "Armour": "护甲",
    "Evasion": "闪避",
    "Energy Shield": "能量护盾",
    "Recoverable ES": "可恢复能量护盾",
    "Energy Shield regen": "能量护盾回复",
    "Energy Shield leech": "能量护盾偷取",
    "Mana": "魔力",
    "Mana regen": "魔力回复",
    "Mana leech": "魔力偷取",
    "Ward": "结界",
    "Strength": "力量",
    "Dexterity": "敏捷",
    "Intelligence": "智力",
    "Total Attributes": "总属性",
    "Melee avoid chance": "近战躲避几率",
    "Spell avoid chance": "法术躲避几率",
    "Projectile avoid chance": "投射物躲避几率",
    "Effective Hit Pool": "有效生命池",
    "Eff. Maximum Hit Taken": "有效最大承受伤害",
    "Taken Phys dmg": "承受物理伤害",
    "Taken Lightning dmg": "承受闪电伤害",
    "Taken Cold dmg": "承受冰霜伤害",
    "Taken Fire dmg": "承受火焰伤害",
    "Taken Chaos dmg": "承受混沌伤害",
    "Crit Chance": "暴击几率",
    "Crit Multiplier": "暴击倍数",
    "Bleed Chance": "流血几率",
    "Freeze Chance": "冻结几率",
    "Ignite Chance": "点燃几率",
    "Shock Chance": "感电几率",
    "Move speed": "移动速度",
    "Light Radius": "光照半径",
    "Block Chance": "格挡几率",
    "Spell Block Chance": "法术格挡几率",
    "Spell Suppression Chance": "法术抑制几率",
}
for en, zh in STATS.items():
    TRANS["Sort by " + en] = "按" + zh + "排序"
    TRANS[en] = zh
    # Minion 系列
    TRANS["Minion " + en] = "召唤物" + zh
    TRANS["Sort by Minion " + en] = "按召唤物" + zh + "排序"

# 单独的 Minion 前缀补充（部分 STATS 已覆盖）
for en, zh in {
    "Minion Attack/Cast Speed": "召唤物攻击/施法速度",
    "Minion Life": "召唤物生命",
    "Minion Life regen": "召唤物生命回复",
    "Minion Life leech": "召唤物生命偷取",
    "Minion Armour": "召唤物护甲",
    "Minion Evasion": "召唤物闪避",
    "Minion Energy Shield": "召唤物能量护盾",
    "Minion Recoverable ES": "召唤物可恢复能量护盾",
    "Minion Energy Shield regen": "召唤物能量护盾回复",
    "Minion Energy Shield leech": "召唤物能量护盾偷取",
    "Minion Mana": "召唤物魔力",
    "Minion Mana regen": "召唤物魔力回复",
    "Minion Mana leech": "召唤物魔力偷取",
    "Minion Ward": "召唤物结界",
    "Minion Total Attributes": "召唤物总属性",
    "Minion Melee avoid chance": "召唤物近战躲避几率",
    "Minion Spell avoid chance": "召唤物法术躲避几率",
    "Minion Projectile avoid chance": "召唤物投射物躲避几率",
    "Minion Effective Hit Pool": "召唤物有效生命池",
    "Minion Eff. Maximum Hit Taken": "召唤物有效最大承受伤害",
    "Minion Taken Phys dmg": "召唤物承受物理伤害",
    "Minion Taken Lightning dmg": "召唤物承受闪电伤害",
    "Minion Taken Cold dmg": "召唤物承受冰霜伤害",
    "Minion Taken Fire dmg": "召唤物承受火焰伤害",
    "Minion Taken Chaos dmg": "召唤物承受混沌伤害",
    "Minion Crit Chance": "召唤物暴击几率",
    "Minion Crit Multiplier": "召唤物暴击倍数",
    "Minion Bleed Chance": "召唤物流血几率",
    "Minion Freeze Chance": "召唤物冻结几率",
    "Minion Ignite Chance": "召唤物点燃几率",
    "Minion Shock Chance": "召唤物感电几率",
    "Minion Move speed": "召唤物移动速度",
    "Minion Block Chance": "召唤物格挡几率",
    "Minion Spell Block Chance": "召唤物法术格挡几率",
    "Minion Spell Suppression Chance": "召唤物法术抑制几率",
}.items():
    TRANS.setdefault(en, zh)
    TRANS.setdefault("Sort by " + en, "按" + zh + "排序")

# ---- 角色面板属性（带颜色码）----
TRANS.update({
    "^7Average Damage:": "^7平均伤害：",
    "^7Attack Rate:": "^7攻击频率：",
    "^7Hit Chance:": "^7命中率：",
    "^7Hit DPS:": "^7击中DPS：",
    "^xE05030Strength:": "^xE05030力量：",
    "^x70FF70Dexterity:": "^x70FF70敏捷：",
    "^x7070FFIntelligence:": "^x7070FF智力：",
    "^7Effective Hit Pool:": "^7有效生命池：",
    "^xC8C8C8Phys Max Hit:": "^xC8C8C8物理最大承受伤害：",
    "^xADAA47Elemental Max Hit:": "^xADAA47元素最大承受伤害：",
    "^xD02090Chaos Max Hit:": "^xD02090混沌最大承受伤害：",
    "^xE05030Total Life:": "^xE05030总生命：",
    "^x7070FFTotal Mana:": "^x7070FF总魔力：",
    "^x7070FFMana Regen:": "^x7070FF魔力回复：",
    "^x33FF77Evasion rating:": "^x33FF77闪避值：",
    "^7Phys. Damage Reduction:": "^7物理伤害减免：",
    "^xB97123Fire Resistance:": "^xB97123火焰抗性：",
    "^x3F6DB3Cold Resistance:": "^x3F6DB3冰霜抗性：",
    "^xADAA47Lightning Resistance:": "^xADAA47闪电抗性：",
    "^xD02090Chaos Resistance:": "^xD02090混沌抗性：",
    "^7Movement Speed Modifier:": "^7移动速度修正：",
})

# ---- 技能伤害计次（配置选项）----
for skill in ["Absolution", "Dom. Blow", "Holy Strike"]:
    TRANS[skill + ": Count skill damage once"] = skill + "：技能伤害只计算一次"

# ---- 顶栏状态 ----
TRANS.update({
    "^8Version: 2.68.1": "^8版本：2.68.1",
    "Enemy level: 84 ^8(can be overridden in the Configuration tab)": "敌人等级：84 ^8（可在配置页中覆盖）",
    "Enemy evasion: 10143": "敌人闪避：10143",
    "Enemy evasion: 10,143": "敌人闪避：10,143",
    "Approximate hit chance: 5%": "近似命中率：5%",
})


def lua_str(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\t', '\\t').replace('\r', '\\r')


def main():
    # 已有 key 集合（精确字符串，查所有词典模块）
    existing = existing_keys(read_all_text())
    # 解码已有 key 里的转义，便于比对包含 \t 的键
    def unesc(s):
        return s.replace('\\t', '\t').replace('\\n', '\n').replace('\\r', '\r').replace('\\"', '"').replace('\\\\', '\\')
    existing_dec = set(unesc(k) for k in existing)

    lines = []
    lines.append('\n\t-- Tab 页缺失词条补齐（运行时 miss 日志分析，2026-11-20）')
    added = 0
    for en, zh in TRANS.items():
        if en in existing_dec:
            continue
        lines.append('\t["%s"] = "%s",' % (lua_str(en), lua_str(zh)))
        added += 1

    if added:
        append_entries('tabs', lines)
    print('新增词条:', added)
    print('总 key 数:', len(existing_keys(read_all_text())))


if __name__ == '__main__':
    main()
