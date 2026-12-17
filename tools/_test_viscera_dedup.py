#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回归：Viscera 物品库同名条目去重，MED 名必须显示 MED 词缀。

用户 2026-12-09 截图反馈：PoB 里「甲蟹之爪」（Crustacean's Claw，MED 名）
显示成了 HIGH 词缀「物理攻击伤害上限总增 (10-12)%」，而 poedb 中文页
（poedb.tw/cn/Viscera）MED 档应为「攻击附加 (8-12) - (15-18) 基础物理伤害」。

根因：src/Data/Viscera.lua 上游数据有 4 同名重复条目（MED 名 + HIGH 词缀），
Main.lua 原用 visceraDB.list[name] = item 让后者覆盖前者。
修复：构建 DB 时保留首次出现的条目，跳过后来重复。

本测试检查两件事：
1. 去重后 MED 名对应的词缀正确（模拟 Main.lua 的保留首次逻辑）；
2. Main.lua 源码里确实有去重守卫（防止上游同步覆盖修复）。
"""

import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIS = ROOT / "src" / "Data" / "Viscera.lua"
MAIN = ROOT / "src" / "Modules" / "Main.lua"


def parse(raw: str) -> tuple[str, str, str]:
    lines = raw.split("\n")
    return lines[0], lines[1], lines[3]  # 名字, 基底, 词缀


def main() -> int:
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)

    # 1. 去重后各档位词缀正确
    blocks = re.findall(r"\[\[\n(.*?)\n\]\]", VIS.read_text(encoding="utf-8", errors="replace"), re.S)
    byname: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for b in blocks:
        name, base, mod = parse(b)
        byname[name].append((base, mod))

    deduped = {name: items[0][1] for name, items in byname.items()}  # 保留首次

    expect = {
        "Crustacean's Claw": "Adds (8-12) to (15-18) Physical Damage to Attacks",
        "Greater Crustacean's Claw": "(10-12)% more Maximum Physical Attack Damage",
        "Totemic Visage": "(20-30)% chance to Shock",
        "Greater Totemic Visage": "(10-12)% more Maximum Lightning Damage",
        "Warden's Arm": "+(60-80) to maximum Life",
        "Noble's Head": "(12-15)% more Damage against Undead Monsters",
    }
    for name, mod in expect.items():
        check(deduped.get(name) == mod, "去重后 %s 词缀错误: %r (期望 %r)" % (name, deduped.get(name), mod))

    # 2. Main.lua 有去重守卫
    src = MAIN.read_text(encoding="utf-8", errors="replace")
    check("not self.visceraDB.list[newItem.name] then" in src,
          "Main.lua 缺少 visceraDB 同名去重守卫")

    # 3. 确认同名重复确实存在（否则测试失去意义）
    check(len(byname["Crustacean's Claw"]) >= 2,
          "Viscera.lua 中 Crustacean's Claw 不再有多条目，测试前提失效")

    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print("PASS: Viscera 同名去重正确，MED 名显示 MED 词缀")
    return 0


if __name__ == "__main__":
    sys.exit(main())
