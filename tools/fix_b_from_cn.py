#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 cn/ 目录的官方 CSV 译文修复 I18n 词典 B 类（部分未译）条目。

用法：
    python tools/fix_b_from_cn.py            # 生成修正清单 JSON
    python tools/fix_b_from_cn.py --check    # 只报告，不写 JSON

说明：
- cn/statDescriptions.csv 把多行词缀拆成单行条目，因此按 '\n' 拆行逐行匹配。
- 同时索引 cn/ 下所有 CSV/CSV.bak；带字面 '\\n' 的 key 也拆成单行。
- 全部行命中：整串采用 cn 译文；部分行命中：只替换命中行，保留其余现有译文。
- 生成的清单由 zh_apply_corrections.py 读取并钉住，保证幂等。
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "tools" / "data" / "untranslated_report.json"
OUTPUT = ROOT / "tools" / "data" / "b_cn_corrections.json"
TOKEN_RE = re.compile(r"\{[^{}]*\}")


def load_cn_index() -> dict[str, str]:
    index: dict[str, str] = {}
    paths = sorted(glob.glob(str(ROOT / "cn" / "*.csv")) + glob.glob(str(ROOT / "cn" / "*.csv.bak")))
    for path in paths:
        with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
            for row in csv.reader(f):
                if len(row) < 2 or not row[0] or not row[1]:
                    continue
                key, value = row[0].replace("\r", ""), row[1].replace("\r", "")
                index.setdefault(key, value)
                # tree_sd.csv 等文件用字面 \n 连接多行，拆开后同样可以逐行匹配
                if "\\n" in key:
                    keys, values = key.split("\\n"), value.split("\\n")
                    if len(keys) == len(values):
                        for k, v in zip(keys, values):
                            index.setdefault(k, v)
    return index


def main() -> int:
    ap = argparse.ArgumentParser(description="从 cn/ 生成 B 类词典修正清单")
    ap.add_argument("--check", action="store_true", help="只报告命中情况，不写清单")
    args = ap.parse_args()

    cn = load_cn_index()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    fixes: dict[str, dict[str, str]] = collections.defaultdict(dict)
    stats = collections.Counter()
    skipped: list[str] = []

    for row in report["B"]:
        key, value, filename = row["key"], row["value"], row["file"]
        lines, old_lines = key.split("\n"), value.split("\n")
        hit = [line in cn for line in lines]
        if not any(hit):
            stats["no_cn_match"] += 1
            continue
        if len(lines) != len(old_lines):
            stats["line_count_mismatch"] += 1
            skipped.append(f"行数不一致：{filename} {key[:60]!r}")
            continue
        new_lines = [cn[line] if h else old for line, old, h in zip(lines, old_lines, hit)]
        new_value = "\n".join(new_lines)
        if sorted(TOKEN_RE.findall(key)) != sorted(TOKEN_RE.findall(new_value)):
            stats["placeholder_mismatch"] += 1
            skipped.append(f"占位符不一致：{filename} {key[:60]!r}")
            continue
        if new_value == value:
            stats["unchanged"] += 1
            continue
        if all(hit):
            stats["full_line_fix"] += 1
        else:
            stats["partial_line_fix"] += 1
        fixes[filename][key] = new_value

    count = sum(len(v) for v in fixes.values())
    print(f"cn 索引 {len(cn)} 条；B 类 {len(report['B'])} 条；可修复 {count} 条")
    for name in ("full_line_fix", "partial_line_fix", "no_cn_match",
                 "line_count_mismatch", "placeholder_mismatch", "unchanged"):
        print(f"  {name}: {stats[name]}")
    for line in skipped[:20]:
        print("  跳过：" + line)

    if args.check:
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(dict(fixes), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"清单 -> {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
