#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 cn 官方译文批量补齐星团珠宝「Added Small Passive Skills」静态文案。

两类漏译：
  1. 下拉框 / 交易筛选里的静态占位符形式：
     "Added Small Passive Skills also grant: +# to Armour"
     "Added Small Passive Skills also grant: #% increased Damage"
     "Added Small Passive Skills have #% increased Effect"
     cn/statDescriptions.csv 里是 {0} / {0:+d} 模板，这里把占位符换成原始
     # / +# 静态串，供绘制层 I18n.T 整串命中。
  2. ClusterJewels.lua 的 enchant 行：
     "Added Small Passive Skills grant: 2% Chance to Block Attack Damage"
     按数值归一化到 cn 模板后翻译，并以「增加的小天赋获得：」开头。

用法：
  python tools/fix_cluster_enchant.py            # 生成 tools/data/cluster_enchant_corrections.json
  python tools/fix_cluster_enchant.py --check    # 只报告覆盖率
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CN_CSV = ROOT / "cn" / "statDescriptions.csv"
I18N_DIR = ROOT / "src" / "Modules" / "I18n" / "zh_CN"
DATA_DIR = ROOT / "src" / "Data"
OUT = ROOT / "tools" / "data" / "cluster_enchant_corrections.json"

PREFIX = "Added Small Passive Skills"
GRANT_PREFIX = "增加的小天赋获得："

# (静态占位符, 归一化占位符, 回填到译文的静态串)
STATIC_PATTERNS = (
    (r"\+#%", "{0}%", "+#"),
    (r"\+#", "{0}", "+#"),
    (r"#%", "{0}%", "#"),
    (r"#", "{0}", "#"),
)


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
        text = path.read_text(encoding="utf-8", errors="replace")
        for key, value in pattern.findall(text):
            d.setdefault(key.replace('\\"', '"'), value.replace('\\"', '"'))
    return d


def collect_strings() -> list[str]:
    found: set[str] = set()
    for name in ("TradeSiteStats.lua", "ModScalability.lua", "ClusterJewels.lua"):
        text = (DATA_DIR / name).read_text(encoding="utf-8", errors="replace")
        found.update(re.findall(r'"(' + PREFIX + r'[^"\\]*)"', text))
    return sorted(found)


def normalize_static(s: str) -> tuple[str, str] | None:
    """把 #/+#/#%/+#% 归一化成 {0} 模板；返回 (模板, 回填串)。"""
    for pattern, placeholder, fill in STATIC_PATTERNS:
        if re.search(pattern, s):
            return re.sub(pattern, placeholder, s, count=1), fill
    return None


def normalize_grant(s: str) -> tuple[str, str] | None:
    """把 grant: 后的第一个数值归一化成 {0}；返回 (模板, 回填串)。"""
    body = s.split("grant: ", 1)[1]
    m = re.search(r"[+-]?\d+(?:\.\d+)?", body)
    if not m:
        return None
    fill = m.group(0)
    key = body[: m.start()] + "{0}" + body[m.end() :]
    # cn/statDescriptions.csv 只收 body 模板（如 "{0}% Chance to Block Attack Damage"），
    # 不带 "Added Small Passive Skills grant: " 前缀。
    return key, fill


def fill_zh(zh: str, fill: str) -> str:
    for token in ("{0:+d}", "{0}"):
        if token in zh:
            return zh.replace(token, fill, 1)
    return zh


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn = load_cn()
    existing = load_existing_dict()
    entries: dict[str, str] = {}
    missing: list[str] = []

    def lookup(key: str, fill: str) -> str | None:
        zh = cn.get(key)
        if zh is None:
            alt = key.replace("{0}", "{0:+d}")
            zh = cn.get(alt) or existing.get(key) or existing.get(alt)
        return None if zh is None else fill_zh(zh, fill)

    for s in collect_strings():
        # ClusterJewels.lua 有些行把两个 enchant 拼在同一字符串里，逐段翻译后拼回。
        if s.startswith(PREFIX + " grant: "):
            parts = [p for p in re.split(r"(?=" + re.escape(PREFIX + " grant: ") + r")", s) if p]
            zhs: list[str] = []
            for part in parts:
                part = part.strip()
                norm = normalize_grant(part)
                if norm is None:
                    break
                zh = lookup(*norm)
                if zh is None:
                    break
                zhs.append(GRANT_PREFIX + zh)
            if len(zhs) == len(parts):
                entries[s] = " ".join(zhs)
            else:
                missing.append(s)
            continue

        norm = normalize_static(s) if re.search(r"#", s) else None
        if norm is None:
            # 无数值的整句（如 "grant Nothing"）由现有词典处理，不在此重复。
            continue
        zh = lookup(*norm)
        if zh is None:
            missing.append(s)
            continue
        entries[s] = zh

    return {"Common.lua": dict(sorted(entries.items()))}, missing


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="只报告覆盖率，不写文件")
    args = ap.parse_args()

    data, missing = build()
    entries = data["Common.lua"]
    print(f"[星团珠宝静态文案] 共 {len(entries)} 条，未覆盖 {len(missing)} 条")
    for s in missing[:20]:
        print("  未覆盖: " + s)
    if missing:
        return 1
    if args.check:
        for key, value in list(entries.items())[:10]:
            print(f"  {key} -> {value}")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"  已写入 {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
