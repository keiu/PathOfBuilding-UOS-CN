#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正词典中「同一个 {0} 被重复填进多个位置」的译文。

典型错误（用户 2026-12-09 截图反馈）：
  "{0}% chance to gain a Flask Charge when you deal a Critical Strike"
    错误：暴击时有 {0}% 的几率获得 {0} 充能
    官方：暴击时有 {0}% 的几率获得 1 充能
roll 值（27）只影响几率，不影响充能次数；译文把官方固定的「1」误写成 {0}，
导致显示「暴击时有 27% 的几率获得 27 充能」。

做法：扫描全部 zh_CN 词典，找出译文里占位符出现次数超过 key 定义次数的词条；
若 cn/statDescriptions.csv 的官方译文不包含该滥用（占位符次数不超过 key 定义次数），
则用官方译文覆盖。官方本身也重复的条目（如 Hypnotic/Murderous Eye Jewel）跳过，
遵守「官方译文不改」约定。

输出 tools/data/placeholder_dup_corrections.json，由 zh_apply_corrections.py 加载。

用法：
  python tools/fix_placeholder_dup.py --check
  python tools/fix_placeholder_dup.py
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
OUT = ROOT / "tools" / "data" / "placeholder_dup_corrections.json"

ENTRY_RE = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')
TOKEN_RE = re.compile(r"\{(\d+)(?::\+d)?\}")

# 官方 cn 译文本身有笔误的条目：只修滥用的占位符，保留词典原有正确表达。
# "近期内你每击败 1 个感电敌人，则附加 {0}{1} 基础闪电伤害" 官方漏了连字符，
# 直接套用会显示成「附加 12 伤害」，故沿用词典的 {0}-{1}。
MANUAL = {
    "Adds {0} to {1} Lightning Damage for each Shocked Enemy you've Killed Recently":
        "近期内你每击败 1 个感电敌人，则附加 {0}-{1} 基础闪电伤害",
}


def load_cn() -> dict[str, str]:
    cn: dict[str, str] = {}
    with CN_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                cn.setdefault(row[0].strip(), row[1].strip())
    return cn


def load_dicts() -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for path in sorted(I18N_DIR.glob("*.lua")):
        entries: dict[str, str] = {}
        for key, value in ENTRY_RE.findall(path.read_text(encoding="utf-8", errors="replace")):
            entries[key.replace('\\"', '"')] = value.replace('\\"', '"')
        result[path.name] = entries
    return result


def has_abuse(key: str, value: str) -> bool:
    """译文里某个占位符出现次数超过 key 中定义次数。"""
    for token in TOKEN_RE.findall(value):
        defined = len(re.findall(r"\{%s(?::\+d)?\}" % token, key))
        if value.count("{%s}" % token) + value.count("{%s:+d}" % token) > defined:
            return True
    return False


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn = load_cn()
    dicts = load_dicts()
    fixes: dict[str, dict[str, str]] = {}
    skipped: list[str] = []
    for filename, entries in dicts.items():
        for key, value in entries.items():
            if not has_abuse(key, value):
                continue
            if key in MANUAL:
                fixes.setdefault(filename, {})[key] = MANUAL[key]
                continue
            official = cn.get(key)
            if not official or has_abuse(key, official):
                # 官方本身也这么写或没有官方译文 —— 遵守「官方译文不改」，跳过
                skipped.append("%s: %s" % (filename, key))
                continue
            fixes.setdefault(filename, {})[key] = official
    return fixes, skipped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    fixes, skipped = build()
    total = sum(len(v) for v in fixes.values())
    print("占位符滥用修正: %d 条, 官方同样写法跳过 %d 条" % (total, len(skipped)))
    for filename, entries in fixes.items():
        for key, value in entries.items():
            print("  [%s] %s -> %s" % (filename, key, value))
    if args.check:
        return
    OUT.write_text(json.dumps(fixes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入", OUT)


if __name__ == "__main__":
    main()
