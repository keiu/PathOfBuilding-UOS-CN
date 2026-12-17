#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用国服异界天赋树的官方译文修复 I18n 词典 B 类残留英文。

来源（用户 2026-12-08 指定）：
    https://poe.game.qq.com/fullscreen-atlas-skill-tree/league
缓存：tools/_qq_atlas.html（国服，中文节点）与 tools/_atlas_en.html（国际服，英文节点）。
按 skill id 配对节点，确认术语译法来自国服页面；英文原文用于精确对齐条目。

两层修法：
1. SENTENCE_FIXES：语义完全一致的词缀，整句采用国服官方译文（数字还原为占位符）。
2. TERMS：页面官方术语，替换译文中残留的英文单词；不动占位符与中文。
生成清单由 zh_apply_corrections.py 读取，保证幂等、不覆盖已有人工校对。
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "tools" / "data" / "untranslated_report.json"
OUTPUT = ROOT / "tools" / "data" / "b_atlas_corrections.json"
TOKEN_RE = re.compile(r"\{[^{}]*\}")

# 语义对齐后确认可靠的整句修正：英文 key -> 国服官方译文（占位符与原文一致）。
SENTENCE_FIXES: dict[str, str] = {
    "Empowers the next damaging Vaal Spell you Cast":
        "强化你施放的下一个造成伤害的瓦尔法术",
    "Empowers the next {0} damaging Vaal Spells you Cast":
        "强化你施放的接下来 {0} 个造成伤害的瓦尔法术",
    "Abyss Chasms in Area spawn {0}% increased Monsters per fed Soul":
        "每喂养一个灵魂，地图中的深渊裂口生成的怪物数量提高 {0}%",
    "Abyss Chasms in Area spawn {0}% reduced Monsters per fed Soul":
        "每喂养一个灵魂，地图中的深渊裂口生成的怪物数量降低 {0}%",
    "Area contains a Mirror of Delirium":
        "区域中含有惊悸迷雾之镜",
    "Area contains a buried Sentinel":
        "区域中含有一个埋藏护卫",
    "Area contains an additional unstable Breach":
        "区域中含有一个额外的不稳定裂隙",
    "Area contains {0} additional unstable Breaches":
        "区域中含有 {0} 个额外的不稳定裂隙",
    "Area has {0:+d}% Surpassing Chance to contain Sacred Flora":
        "区域中有 {0:+d}% 的几率包含神圣植物",
    "At least {0} Equipment Item on Infamous Mercenaries found in your Maps is Unique":
        "你地图中找到的恶名佣兵身上至少有 {0} 件装备为传奇物品",
    "At least {0} Equipment Items on Infamous Mercenaries found in your Maps are Unique":
        "你地图中找到的恶名佣兵身上至少有 {0} 件装备为传奇物品",
    "DNT Areas contain additional Betrayal Targets\nBetrayal Targets ambush players":
        "DNT 区域含有额外的背叛目标\n背叛目标会伏击玩家",
    "DNT Players can be touched by Tormented Spirits":
        "DNT 玩家可以被罪魂触碰",
    "Lifeforce dropped by Sacred Fauna is Duplicated":
        "地图中的神圣动物掉落的命能会被复制",
    "Mercenaries found in Area are Infamous":
        "你地图中找到的佣兵为恶名",
    "Mercenaries found in Area are accompanied by two Wild Mercenaries":
        "你地图中找到的佣兵由两名荒野佣兵随行",
    "Monsters in Area have increased Toughness and Reward":
        "地图中的怪物韧性和奖励提高",
    "Rerolling Favours at Ritual Altars in your Maps has no Cost {0} additional time":
        "在地图中的驱灵祭坛处额外 {0} 次重置恩典无消耗",
    "Rerolling Favours at Ritual Altars in your Maps has no Cost {0} additional times":
        "在地图中的驱灵祭坛处额外 {0} 次重置恩典无消耗",
    "Sacred Fauna have {0}% less Life":
        "地图中的神圣动物生命总降 {0}%",
    "Sacred Fauna have {0}% more Life":
        "地图中的神圣动物生命总增 {0}%",
    "Sacred Flora in Area have {0}% chance to spawn an additional Monster":
        "地图中的神圣植物有 {0}% 的几率生成一个额外的怪物",
    "Threads dropped in Area have {0}% increased chance to be Bestiary Threads":
        "区域掉落的丝线有 {0}% 的几率成为猎魔丝线",
    "Threads dropped in Area have {0}% increased chance to be Betrayal Threads":
        "区域掉落的丝线有 {0}% 的几率成为背叛丝线",
    "Tormented Spirits can Possess Players for 20 seconds\nTormented Spirits cannot Possess Monsters":
        "罪魂可以附身玩家，持续 20 秒\n罪魂无法附身怪物",
    "Tormented Spirits in your Maps can Possess Players for 20 seconds\nTormented Spirits in your Maps cannot Possess Monsters":
        "你地图中的罪魂可以附身玩家，持续 20 秒\n你地图中的罪魂无法附身怪物",
    "Wild Mercenaries have increased Difficulty for each Wild Mercenary in Area":
        "区域中每有一个荒野佣兵，荒野佣兵的难度就会提高",
    "Wild Rogue Exiles in Area are accompanied by a Wild Mercenary":
        "你地图中的荒野盗贼流放者由一名荒野佣兵随行",
    "Wild Rogue Exiles in Area have {0}% chance to be accompanied by a Wild Mercenary":
        "你地图中的荒野盗贼流放者有 {0}% 的几率由一名荒野佣兵随行",
    "{0} Monster Packs in Area are substituted with Difficult and Rewarding Packs\nwhich drop 300% increased Maps":
        "区域中的 {0} 个怪物群被替换为困难且有奖励的怪物群\n其掉落的地图数量提高 300%",
    "{0} Monster Packs in Area are substituted with Doedre's Devoted":
        "区域中的 {0} 个怪物群被替换为多崔的信徒",
    "{0} Monster Packs in Area are substituted with Packs led by a Pantheon-Touched Rare Monster":
        "区域中的 {0} 个怪物群被替换为由万神殿眷顾的稀有怪物带领的怪物群",
    "{0} Monster Packs in Area are substituted with Packs that\ncannot drop Equipment, Flasks or Tinctures":
        "区域中的 {0} 个怪物群被替换为无法掉落装备、药剂或酊剂的怪物群",
    "{0} Monster Packs in Area are substituted with Packs that\nconvert dropped Equipment to Gold":
        "区域中的 {0} 个怪物群被替换为将掉落的装备转化为金币的怪物群",
    "{0} Monster Packs in Area are substituted with Packs that do not drop items\nPack Monsters grant increased Item Rarity when slain, up to 400%, decaying over time":
        "区域中的 {0} 个怪物群被替换为不掉落物品的怪物群\n击杀怪物群中的怪物时物品稀有度提高，最多 400%，随时间衰减",
    "{0} Monster Packs in Area are substituted with Rats":
        "区域中的 {0} 个怪物群被替换为老鼠",
    "{0} Monster Packs in Area are substituted with Syndicate Members\nPack Monsters revive after Final Map Boss has been slain":
        "区域中的 {0} 个怪物群被替换为辛迪加成员\n最终地图首领被击杀后，怪物群中的怪物会复活",
    "{0} Monster Packs in Area are substituted with a single meaty Monster":
        "区域中的 {0} 个怪物群被替换为一只肥硕的怪物",
    "{0}% chance to drop an additional Betrayal Thread":
        "有 {0}% 的几率掉落一个额外的背叛丝线",
    "{0}% increased Toughness of Monsters in Area":
        "地图中怪物的韧性提高 {0}%",
    "{0}% reduced Toughness of Monsters in Area":
        "地图中怪物的韧性降低 {0}%",
    # 以下为术语替换条目的人工顺句（术语来自国服异界天赋树节点译文）
    "This Skill has {0}% chance to Trigger Falling Crystal on Hit":
        "此技能在击中时有 {0}% 的几率触发坠落水晶",
    "This Skill will Trigger Falling Crystal on Hit":
        "此技能在击中时将触发坠落水晶",
    "Wave can restart up to {1} time\nWave Areas gain {0:+d} metre to radius for each previous Area":
        "波次最多可重新开始 {1} 次\n每个先前的区域使波次区域半径增加 {0:+d} 米",
    "Wave can restart up to {1} time\nWave Areas gain {0:+d} metres to radius for each previous Area":
        "波次最多可重新开始 {1} 次\n每个先前的区域使波次区域半径增加 {0:+d} 米",
    "Wave can restart up to {1} times\nWave Areas gain {0:+d} metre to radius for each previous Area":
        "波次最多可重新开始 {1} 次\n每个先前的区域使波次区域半径增加 {0:+d} 米",
    "Wave can restart up to {1} times\nWave Areas gain {0:+d} metres to radius for each previous Area":
        "波次最多可重新开始 {1} 次\n每个先前的区域使波次区域半径增加 {0:+d} 米",
    "An Abyss Pit in Area will spawn an Abyssal Consort":
        "区域中的深渊巨坑将生成一只深渊配偶",
    "Beyond Portals in your Maps cannot spawn Unique Bosses\nBeyond Portals in your Maps have 50% less Merging Radius":
        "你地图中的超越传送门无法生成传奇首领\n你地图中的超越传送门融合半径降低 50%",
    "DNT Area contains {0} additional Common Chest Marker":
        "DNT 区域额外含有 {0} 个普通宝箱印记",
    "DNT Area contains {0} additional Common Chest Markers":
        "DNT 区域额外含有 {0} 个普通宝箱印记",
    "DNT Area contains {0} additional Epic Chest Marker":
        "DNT 区域额外含有 {0} 个史诗宝箱印记",
    "DNT Area contains {0} additional Epic Chest Markers":
        "DNT 区域额外含有 {0} 个史诗宝箱印记",
    "DNT Area contains {0} additional Uncommon Chest Marker":
        "DNT 区域额外含有 {0} 个非普通宝箱印记",
    "DNT Area contains {0} additional Uncommon Chest Markers":
        "DNT 区域额外含有 {0} 个非普通宝箱印记",
    "DNT Areas contain additional packs of Beasts instead of other Monsters":
        "DNT 区域额外含有野兽怪物群，而非其他怪物",
    "Map is occupied by {0}":
        "地图被 {0} 占据",
    "Monsters have {0}% increased Toughness for each time they have been Revived":
        "怪物每被复活一次，其韧性就提高 {0}%",
    "Wild Rogue Exiles are replaced with Rogue Giants":
        "荒野盗贼流放者被盗贼巨人取代",
    "Wild Rogue Exiles have a {0}% chance to be replaced by Rogue Giants":
        "荒野盗贼流放者有 {0}% 的几率被盗贼巨人取代",
    "{0}% chance to drop an additional Bestiary Thread":
        "有 {0}% 的几率额外掉落一条猎魔丝线",
    "{0}% increased Damage against Beasts":
        "对野兽的伤害提高 {0}%",
    "{0}% reduced Damage against Beasts":
        "对野兽的伤害降低 {0}%",
}

# 国服异界天赋树节点译文中的官方术语（按长词优先替换）。
TERMS: dict[str, str] = {
    "Surpassing Chance": "溢出几率",
    "Rogue Exiles": "盗贼流放者",
    "Tormented Spirits": "罪魂",
    "Sacred Flora": "神圣植物",
    "Sacred Fauna": "神圣动物",
    "Wild Mercenaries": "荒野佣兵",
    "Wild Mercenary": "荒野佣兵",
    "Abyss Chasms": "深渊裂口",
    "Ritual Altars": "驱灵祭坛",
    "Chest Markers": "宝箱之印",
    "Chest Marker": "宝箱之印",
    "Bestiary": "猎魔",
    "Betrayal": "背叛",
    "Syndicate": "辛迪加",
    "Mercenaries": "佣兵",
    "Mercenary": "佣兵",
    "Toughness": "韧性",
    "Infamous": "恶名",
    "Markers": "之印",
    "Marker": "之印",
    "Beasts": "野兽",
    "Fauna": "动物",
    "Flora": "植物",
    "Favours": "恩典",
    "Possess": "附身",
    "Touched": "触碰",
    "Lifeforce": "命能",
    "Chasms": "深渊裂口",
    "Portals": "传送门",
    "Difficult": "困难",
    "Difficulty": "难度",
    "Gold": "金币",
    "Pit": "巨坑",
    "Vaal": "瓦尔",
    "Wild": "荒野",
    "Mirror": "之镜",
    "Crystal": "水晶",
    "buried": "埋藏",
    "unstable": "不稳定",
    "occupied": "占据",
    "substituted": "替换",
    "accompanied": "随行",
    "restart": "重新开始",
    "meaty": "肥硕",
    "decaying": "衰减",
    "fed": "喂养",
    "Rats": "老鼠",
    "Devoted": "信徒",
}

TERM_PATTERNS = [
    (re.compile(r"(?<![A-Za-z])" + re.escape(en) + r"(?![A-Za-z])"), zh)
    for en, zh in sorted(TERMS.items(), key=lambda x: -len(x[0]))
]


def main() -> int:
    ap = argparse.ArgumentParser(description="从国服异界天赋树修复 B 类词典")
    ap.add_argument("--check", action="store_true", help="只报告，不写清单")
    args = ap.parse_args()

    report = json.loads(REPORT.read_text(encoding="utf-8"))
    fixes: dict[str, dict[str, str]] = collections.defaultdict(dict)
    stats = collections.Counter()

    for row in report["B"]:
        key, value, filename = row["key"], row["value"], row["file"]
        if key in SENTENCE_FIXES:
            new = SENTENCE_FIXES[key]
            stats["sentence"] += 1
        else:
            new = value
            for pattern, zh in TERM_PATTERNS:
                new = pattern.sub(zh, new)
            if new == value:
                continue
            stats["terms"] += 1
        if sorted(TOKEN_RE.findall(key)) != sorted(TOKEN_RE.findall(new)):
            stats["placeholder_mismatch"] += 1
            print("  占位符不一致，跳过：", filename, repr(key[:70]))
            continue
        fixes[filename][key] = new

    count = sum(len(v) for v in fixes.values())
    print(f"B 类 {len(report['B'])} 条；整句修正 {stats['sentence']}、术语替换 {stats['terms']}；"
          f"共 {count} 条，占位符异常 {stats['placeholder_mismatch']} 条跳过")
    for filename, entries in fixes.items():
        print(f"  {filename}: {len(entries)}")
    if args.check:
        return 0
    OUTPUT.write_text(json.dumps(dict(fixes), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"清单 -> {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
