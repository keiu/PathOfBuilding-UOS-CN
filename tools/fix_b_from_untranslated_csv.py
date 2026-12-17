#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 cn/untranslated.csv（用户 2026-12-08 提供）修正词典 B 类残留英文。

- 只处理 scan_untranslated.py 报告中的 B 类条目，不触碰 A / C 类。
- CSV 的 key/value 中 '\n' 是字面两字符，需转成真实换行后与词典 key 对齐。
- 校验占位符 token 集合一致，生成清单由 zh_apply_corrections.py 读入钉住。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "cn" / "untranslated.csv"
REPORT = ROOT / "tools" / "data" / "untranslated_report.json"
OUTPUT = ROOT / "tools" / "data" / "b_untranslated_csv_corrections.json"
TOKEN_RE = re.compile(r"\{[^{}]*\}")


def main() -> int:
    ap = argparse.ArgumentParser(description="从 cn/untranslated.csv 修正 B 类词典")
    ap.add_argument("--check", action="store_true", help="只报告，不写清单")
    args = ap.parse_args()

    csv_map: dict[str, str] = {}
    with CSV.open(encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.reader(f):
            if len(row) < 2 or not row[0] or not row[1]:
                continue
            csv_map.setdefault(row[0].replace("\\n", "\n"), row[1].replace("\\n", "\n"))

    report = json.loads(REPORT.read_text(encoding="utf-8"))
    fixes: dict[str, dict[str, str]] = collections.defaultdict(dict)
    stats = collections.Counter()
    for row in report["B"]:
        key = row["key"]
        if key not in csv_map:
            stats["csv_miss"] += 1
            continue
        value = csv_map[key]
        if sorted(TOKEN_RE.findall(key)) != sorted(TOKEN_RE.findall(value)):
            stats["placeholder_mismatch"] += 1
            print("  占位符不一致，跳过：", row["file"], repr(key[:60]))
            continue
        if value == row["value"]:
            stats["unchanged"] += 1
            continue
        fixes[row["file"]][key] = value
        stats["fixed"] += 1

    count = sum(len(v) for v in fixes.values())
    print(f"CSV {len(csv_map)} 条；B 类 {len(report['B'])} 条；可修 {count} 条"
          f"（未命中 {stats['csv_miss']}、占位符异常 {stats['placeholder_mismatch']}、已相同 {stats['unchanged']}）")
    for filename, entries in fixes.items():
        print(f"  {filename}: {len(entries)}")
    if args.check:
        return 0
    OUTPUT.write_text(json.dumps(dict(fixes), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"清单 -> {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
