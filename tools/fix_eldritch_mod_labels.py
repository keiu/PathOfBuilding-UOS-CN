#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补齐「添加隐式词缀」弹窗里焚界者/裂界者的「修正」下拉具体数值词缀串。

背景：
- 类型下拉框（modGroups[i].label）已由 fix_eldritch_implicit.py 用 # 静态模板补齐；
- 修正下拉框（controls.modSelect 的列表项）显示的是 table.concat(mod, "/")
  的具体数值串，如 "(17-18)% increased Global Accuracy Rating"，共 3600+ 条，
  I18n.T 整串匹配未命中，仍显示英文。

做法：
  1. 用 lupa 加载 src/Data/ModEldritch.lua，枚举全部 Exarch/Eater 的
     table.concat(mod, "/") 具体串（去重）；
  2. 剥掉条件前缀（按 poedb 中文译法）；
  3. 按 "/" 拆段，每段把数值归一化成 {0}/{1} 模板（单数值用 {0}，
     Adds x to y 双数值用 {0}/{1}，兼容编号反转与 {0:+d}）；
  4. 在 cn/statDescriptions.csv 与现有词典查官方译文，回填具体数值；
  5. 拼回 "/" 与中文条件前缀，输出 tools/data/eldritch_mod_label_corrections.json，
     由 zh_apply_corrections.py 在 eldritch_implicit 之后加载。

用法：
  python tools/fix_eldritch_mod_labels.py --check
  python tools/fix_eldritch_mod_labels.py
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from lupa import LuaRuntime

ROOT = Path(__file__).resolve().parent.parent
CN_CSV = ROOT / "cn" / "statDescriptions.csv"
I18N_DIR = ROOT / "src" / "Modules" / "I18n" / "zh_CN"
MOD_FILE = ROOT / "src" / "Data" / "ModEldritch.lua"
OUT = ROOT / "tools" / "data" / "eldritch_mod_label_corrections.json"

COND_PREFIXES = {
    "While a Pinnacle Atlas Boss is in your Presence, ": "有一个异界图鉴最终首领出现在你面前：",
    "While a Unique Enemy is in your Presence, ": "有一个传奇怪物出现在你面前：",
}

# 数值（含范围与正负号）。括号保留，回填时原样写回。
NUM_RE = re.compile(r"[+-]?\(?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?\)?")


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


def collect_labels() -> list[str]:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('MODS = loadfile("%s")()' % str(MOD_FILE).replace("\\", "/"))
    lua.execute(r'''
function collect_eldritch_mod_labels()
  local out = {}
  for id, mod in pairs(MODS) do
    if type(mod) == "table" and (mod.type == "Exarch" or mod.type == "Eater") then
      out[#out+1] = table.concat(mod, "/")
    end
  end
  return out
end
''')
    vals = lua.eval("collect_eldritch_mod_labels()")
    return sorted(set(vals.values()) if hasattr(vals, "values") else set(vals))


def strip_prefix(s: str) -> tuple[str, str]:
    for en, zh in COND_PREFIXES.items():
        if s.startswith(en):
            return zh, s[len(en):]
    return "", s


def translate_segment(seg: str, cn: dict[str, str], existing: dict[str, str]) -> str | None:
    direct = existing.get(seg) or cn.get(seg)
    if direct:
        return direct
    nums = list(NUM_RE.finditer(seg))
    if not nums:
        return None
    # 单数值：依次尝试 {0} / {0:+d}
    if len(nums) == 1:
        m = nums[0]
        tpl = seg[:m.start()] + "{0}" + seg[m.end():]
        for cand in (tpl, tpl.replace("{0}", "{0:+d}")):
            zh = existing.get(cand) or cn.get(cand)
            if zh:
                return re.sub(r"\{0(?::\+d)?\}", lambda _: m.group(0), zh, count=1)
        return None
    # 双数值（Adds x to y ...）：{0}/{1} 与反转 {1}/{0} 都试
    if len(nums) == 2:
        a, b = nums[0], nums[1]
        if a.start() > b.start():
            a, b = b, a
        variants = []
        for order in ((0, 1), (1, 0)):
            pieces, last = [], 0
            for m, idx in zip((a, b), order):
                pieces.append(seg[last:m.start()])
                pieces.append("{%d}" % idx)
                last = m.end()
            pieces.append(seg[last:])
            tpl = "".join(pieces)
            variants.append((tpl, (a.group(0), b.group(0))))
        for tpl, values in variants:
            zh = existing.get(tpl) or cn.get(tpl)
            if not zh:
                continue
            # 译文里的 {0}/{1} 按模板编号回填；原文数值按出现顺序绑定到模板编号
            # variants 已保证 (tpl 中 {0} 对应 values[0], {1} 对应 values[1])
            return re.sub(r"\{([01])(?::\+d)?\}", lambda mm: values[int(mm.group(1))], zh)
    return None


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn, existing = load_cn(), load_existing_dict()
    entries: dict[str, str] = {}
    missing: list[str] = []
    for full in collect_labels():
        prefix, body = strip_prefix(full)
        zs = [translate_segment(seg, cn, existing) for seg in body.split("/")]
        if any(z is None for z in zs):
            missing.append(full)
            continue
        entries[full] = prefix + "/".join(z for z in zs if z is not None)
    return {"Common.lua": dict(sorted(entries.items()))}, missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    data, missing = build()
    print("具体词缀串: %d, 生成词条: %d, 缺失: %d" %
          (len(data["Common.lua"]) + len(missing), len(data["Common.lua"]), len(missing)))
    for s in missing[:30]:
        print("  MISS", s)
    if missing:
        raise SystemExit(1)
    if args.check:
        return
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入", OUT)


if __name__ == "__main__":
    main()
