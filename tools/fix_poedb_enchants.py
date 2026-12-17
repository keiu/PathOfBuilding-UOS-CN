#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 poedb 中文页校对夺宝(Heist)/庄园(Harvest)附魔下拉词缀。

来源：
  https://poedb.tw/cn/Tempering_Orb#HeistWeaponEnchant
  https://poedb.tw/cn/Tailoring_Orb#HeistArmourEnchant
  https://poedb.tw/cn/Harvest_league#花园工艺站

缓存的原始 HTML 在 tools/data/poedb/*_cn.html。

- 夺宝：poedb 行序与 PoB EnchantmentWeapon/Body 的 HEIST 列表一一对应
  （181 / 75 条），逐行核对现有译文；含 '/' 的多段条目应由
  fix_enchant_slashes.py 生成且必须与 poedb 一致。
- 庄园：poedb 工艺站的 14 条「品质不会增加其 …」按语义映射到 PoB
  HARVEST 列表，生成 tools/data/poedb_enchant_corrections.json；
  由 zh_apply_corrections.py 在 enchant_slash_corrections.json 之后加载，
  以 poedb 官方译法覆盖机翻（如「使命中值提高提高 1%」）。

用法：
  python tools/fix_poedb_enchants.py --check
  python tools/fix_poedb_enchants.py
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POEDB = ROOT / "tools" / "data" / "poedb"
OUT = ROOT / "tools" / "data" / "poedb_enchant_corrections.json"
SLASH_JSON = ROOT / "tools" / "data" / "enchant_slash_corrections.json"

# 庄园工艺站 14 条：poedb 描述里的关键片段 -> PoB HARVEST 英文 key
HARVEST_MAP: dict[str, tuple[str, str]] = {
    # 武器（6）
    "暴击率增加1%": ("EnchantmentWeapon", "Quality does not increase Physical Damage/1% increased Critical Strike Chance per 4% Quality"),
    "精度增加1%": ("EnchantmentWeapon", "Quality does not increase Physical Damage/Grants 1% increased Accuracy per 2% Quality"),
    "攻击速度增加1%": ("EnchantmentWeapon", "Quality does not increase Physical Damage/1% increased Attack Speed per 8% Quality"),
    "武器范围增加": ("EnchantmentWeapon", "Quality does not increase Physical Damage/+0.1 metres to Weapon Range per 10% Quality"),
    "元素伤害增加1%": ("EnchantmentWeapon", "Quality does not increase Physical Damage/Grants 1% increased Elemental Damage per 2% Quality"),
    "效果区域增加1%": ("EnchantmentWeapon", "Quality does not increase Physical Damage/Grants 1% increased Area of Effect per 4% Quality"),
    # 护甲（8）
    "最多增加1点生命": ("EnchantmentBody", "Quality does not increase Defences/Grants +1 to Maximum Life per 2% Quality"),
    "最多增加1点魔力": ("EnchantmentBody", "Quality does not increase Defences/Grants +1 to Maximum Mana per 2% Quality"),
    "增加1点力量": ("EnchantmentBody", "Quality does not increase Defences/Grants +1 to Strength per 2% Quality"),
    "增加1点敏捷": ("EnchantmentBody", "Quality does not increase Defences/Grants +1 to Dexterity per 2% Quality"),
    "增加1点智慧": ("EnchantmentBody", "Quality does not increase Defences/Grants +1 to Intelligence per 2% Quality"),
    "增加1%火焰抗性": ("EnchantmentBody", "Quality does not increase Defences/Grants +1% to Fire Resistance per 2% Quality"),
    "增加1%冰霜抗性": ("EnchantmentBody", "Quality does not increase Defences/Grants +1% to Cold Resistance per 2% Quality"),
    "增加1%闪电抗性": ("EnchantmentBody", "Quality does not increase Defences/Grants +1% to Lightning Resistance per 2% Quality"),
}


def clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "/", text, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return text.replace("\xa0", " ").replace("\n", "").strip()


def heist_rows(page: str) -> list[str]:
    src = (POEDB / f"{page}_cn.html").read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"<tr><td>(.*?)</td><td>(\d+)</td><td>(.*?)</td></tr>", src, re.S)
    return [clean(desc) for _, _, desc in rows]


def harvest_rows() -> list[str]:
    src = (POEDB / "Harvest_league_cn.html").read_text(encoding="utf-8", errors="replace")
    rows = re.findall(r"<tr>(.*?)</tr>", src, re.S)
    out: list[str] = []
    for row in rows:
        tds = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if not tds:
            continue
        desc = clean(tds[0])
        if desc.startswith("附魔") and "品质不会增加其" in desc:
            out.append(desc)
    return out


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    problems: list[str] = []
    slash = json.loads(SLASH_JSON.read_text(encoding="utf-8"))["Common.lua"]

    # 夺宝：逐行核对现有整串译文（仅含 '/' 的条目由 slash 清单提供）
    for page, data_file, expected_count in [
        ("Tempering_Orb", "EnchantmentWeapon", 181),
        ("Tailoring_Orb", "EnchantmentBody", 75),
    ]:
        rows = heist_rows(page)
        if len(rows) != expected_count:
            problems.append(f"{page}: poedb 行数 {len(rows)} != {expected_count}")
            continue
        # 从 PoB 数据文件按出现顺序取 HEIST 段（纯文本解析，避免 Lua 依赖）
        src = (ROOT / "src" / "Data" / f"{data_file}.lua").read_text(encoding="utf-8")
        section = src.split('["HEIST"] = {', 1)[1].split("\n\t},", 1)[0]
        en = [m.group(1) for m in re.finditer(r'^\t*"((?:[^"\\]|\\.)*)"', section, re.M)]
        if len(en) != expected_count:
            problems.append(f"{data_file}: PoB HEIST 行数 {len(en)} != {expected_count}")
            continue
        checked = 0
        for e, z in zip(en, rows):
            if "/" not in e:
                continue
            checked += 1
            cur = slash.get(e)
            if cur is None:
                problems.append(f"{page}: 缺少整串词条 {e!r}")
            elif cur.replace(" ", "") != z.replace(" ", ""):
                problems.append(f"{page}: {e!r}\n    poedb={z!r}\n    当前={cur!r}")
        print(f"{page}: 核对含 '/' 词条 {checked} 条")

    # 庄园：按语义片段映射，拆成「品质不增加 X/品质每增加 …」两段
    entries: dict[str, str] = {}
    seen_fragments: set[str] = set()
    for desc in harvest_rows():
        m = re.match(r"附魔一件[^。]+。品质不会增加其([^，]+)，(.+?)。?$", desc)
        if not m:
            problems.append(f"Harvest: 无法解析 {desc!r}")
            continue
        head, tail = m.group(1), m.group(2)
        hit = [(frag, info) for frag, info in HARVEST_MAP.items() if frag in tail]
        if len(hit) != 1:
            problems.append(f"Harvest: 片段匹配 {len(hit)} 个: {desc!r} / {[h[0] for h in hit]}")
            continue
        frag, (_, key) = hit[0]
        if frag in seen_fragments:
            problems.append(f"Harvest: 片段重复 {frag!r}")
            continue
        seen_fragments.add(frag)
        entries[key] = f"品质不会增加其{head}/{tail}"
    missing = set(HARVEST_MAP) - seen_fragments
    if missing:
        problems.append(f"Harvest: poedb 页面缺少片段 {sorted(missing)}")
    print(f"Harvest: 生成词条 {len(entries)} 条")

    return {"Common.lua": dict(sorted(entries.items()))}, problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    data, problems = build()
    for p in problems:
        print("  ISSUE", p)
    print(f"问题数: {len(problems)}")
    if problems:
        raise SystemExit(1)
    if args.check:
        return
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入", OUT)


if __name__ == "__main__":
    main()
