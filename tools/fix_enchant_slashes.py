#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量补齐附魔弹窗中含 '/' 的整串词缀译文。

根因：ItemsTab.lua:EnchantDisplayItem 把带 '/' 的多段附魔整串作为下拉 label，
而词典只有分段词条，I18n.T 整串匹配失败（截图 "Quality does not increase
Defences/Grants +1 to Maximum Life per 2% Quality" 即此情况）。

本脚本从 src/Data/Enchantment*.lua 提取所有含 '/' 的唯一整串，按 '/' 拆段，
每段用 cn/statDescriptions.csv 与现有词典的 {0}/{0:+d} 模板回填数值后翻译，
再用 '/' 拼回整串，生成 Common.lua 词条。

输出 tools/data/enchant_slash_corrections.json，由 zh_apply_corrections.py 加载。

用法：
  python tools/fix_enchant_slashes.py --check
  python tools/fix_enchant_slashes.py
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CN_CSV = ROOT / "cn" / "statDescriptions.csv"
I18N_DIR = ROOT / "src" / "Modules" / "I18n" / "zh_CN"
DATA_DIR = ROOT / "src" / "Data"
OUT = ROOT / "tools" / "data" / "enchant_slash_corrections.json"

# 各段的兜底人工译文（cn / 词典都未命中时）
MANUAL = {
    "Gains no Charges during Effect": "生效期间不获得充能",
    # '/' 实为 "you've taken" 的换行替代，非词缀分隔符；按 poedb/cn 术语手工译。
    "+5% chance to Suppress Spell Damage if you've/taken Spell Damage Recently": "若近期承受过法术伤害，则有 +5% 几率压制法术伤害",
    "+6% chance to Suppress Spell Damage if you've/taken Spell Damage Recently": "若近期承受过法术伤害，则有 +6% 几率压制法术伤害",
    "+8% chance to Suppress Spell Damage if you've/taken Spell Damage Recently": "若近期承受过法术伤害，则有 +8% 几率压制法术伤害",
}


def load_cn() -> dict[str, str]:
    cn: dict[str, str] = {}
    with CN_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                cn.setdefault(row[0].strip(), row[1].strip())
    return cn


def load_existing_dict() -> dict[str, str]:
    d: dict[str, str] = {}
    pattern = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')
    for path in sorted(I18N_DIR.glob("*.lua")):
        for key, value in pattern.findall(path.read_text(encoding="utf-8", errors="replace")):
            d.setdefault(key.replace('\\"', '"'), value.replace('\\"', '"'))
    return d


def collect_slashes() -> list[str]:
    found: set[str] = set()
    for path in sorted(DATA_DIR.glob("Enchantment*.lua")):
        for s in re.findall(r'^\t*"((?:[^"\\]|\\.)*)"', path.read_text(encoding="utf-8", errors="replace"), re.M):
            if "/" in s:
                found.add(s)
    return sorted(found)


# 不含尾部 %：数值替换成 {0} 后，百分号要留在模板里（如 {0}% reduced Charges per use）
NUM_RE = re.compile(r"[+-]?\(?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?\)?")


def translate_segment(seg: str, cn: dict[str, str], existing: dict[str, str]) -> str | None:
    if seg in MANUAL:
        return MANUAL[seg]
    direct = existing.get(seg) or cn.get(seg)
    if direct:
        return direct
    # 逐个数值位置尝试归一化：只替换一个数值为 {0}，其余保持原文。
    # 这样既匹配 "{0}% reduced Charges per use"，也匹配
    # "Grants {0:+d} to Maximum Life per 2% Quality"（per 2% 是固定文本）。
    for m in NUM_RE.finditer(seg):
        val = m.group(0)
        tpl = seg[: m.start()] + "{0}" + seg[m.end():]
        for cand in (tpl, tpl.replace("{0}", "{0:+d}")):
            zh = existing.get(cand) or cn.get(cand)
            if zh:
                return re.sub(r"\{0(?::\+d)?\}", lambda mm, val=val: val, zh, count=1)
    return None


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn, existing = load_cn(), load_existing_dict()
    entries: dict[str, str] = {}
    missing: list[str] = []
    for full in collect_slashes():
        if full in MANUAL:
            entries[full] = MANUAL[full]
            continue
        # 少数条目的 '/' 是 PoB 对换行的占位（如 "you've/taken"），
        # 词典收的是整句 \n 版本；先把 '/' 还原成 '\n' 再查整句，避免误拆。
        whole = translate_segment(full.replace("/", "\n"), cn, existing)
        if whole is not None and "\n" in whole:
            entries[full] = whole
            continue
        parts = full.split("/")
        zs = [translate_segment(p, cn, existing) for p in parts]
        if any(z is None for z in zs):
            missing.append(full)
            continue
        entries[full] = "/".join(z for z in zs if z is not None)
    return {"Common.lua": dict(sorted(entries.items()))}, missing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data, missing = build()
    print("含斜杠整串: %d, 生成词条: %d, 缺失: %d" % (len(data["Common.lua"]) + len(missing), len(data["Common.lua"]), len(missing)))
    for s in missing[:30]:
        print("  MISS", s)
    if missing:
        raise SystemExit(1)
    if args.check:
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入", OUT)


if __name__ == "__main__":
    main()
