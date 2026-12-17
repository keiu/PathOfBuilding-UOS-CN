#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补齐药剂「修改基底」界面前缀/后缀下拉框的 # 静态模板词缀译文。

根因：ItemsTab.lua:UpdateAffixControl 用 gsub 把词缀数值压成 # 静态占位符
（如 "(12-14)% additional Elemental Resistances during Effect" ->
"#% additional Elemental Resistances during Effect"）作下拉显示文本，
而 I18n.T 整串匹配只命中 {0} 动态模板，故显示英文。

做法：与 fix_eldritch_implicit.py 相同——用 lupa 加载 ModFlask.lua，按游戏内
完全相同的 gsub 生成 # 静态 label，把 # 归一化成 {0}/{1} 在
cn/statDescriptions.csv 与现有词典查官方译文并回填 #。

输出 tools/data/flask_affix_label_corrections.json，由 zh_apply_corrections.py 加载。

用法：
  python tools/fix_flask_affix_labels.py --check
  python tools/fix_flask_affix_labels.py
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
MOD_FILE = ROOT / "src" / "Data" / "ModFlask.lua"
OUT = ROOT / "tools" / "data" / "flask_affix_label_corrections.json"

# cn/statDescriptions.csv 无对应模板的两条，按 cn 术语人工译（"缓速/移动速度降低"）。
MANUAL = {
    "Hinders Enemies within # metres with #% reduced Movement Speed if used while not on Full Life":
        "未满生命时使用，使 # 米内的敌人缓速，移动速度降低 #%",
    "Hinders Enemies within # metres with #% reduced Movement Speed if used while not on Full Mana":
        "未满魔力时使用，使 # 米内的敌人缓速，移动速度降低 #%",
    # 词典里 {0}% chance to gain a Flask Charge... 的译文误写为「获得 {0} 充能」，
    # 官方 cn CSV 为「获得 1 充能」；按官方译文钉住，否则占位符不一致。
    "#% chance to gain a Flask Charge when you deal a Critical Strike":
        "暴击时有 #% 的几率获得 1 充能",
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


def collect_labels() -> list[str]:
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('MODS = loadfile("%s")()' % str(MOD_FILE).replace("\\", "/"))
    lua.execute(r'''
function collect_flask_affix_labels()
  local out = {}
  for id, mod in pairs(MODS) do
    if type(mod) == "table" then
      local s = table.concat(mod, "/")
      -- 与 ItemsTab.lua:UpdateAffixControl 一致
      out[#out+1] = s:gsub("%(%-?[%d%.]+%-%-?[%d%.]+%)", "#"):gsub("%-?%d+%.?%d*", "#")
    end
  end
  return out
end
''')
    vals = lua.eval("collect_flask_affix_labels()")
    return sorted(set(vals.values()) if hasattr(vals, "values") else set(vals))


def translate_segment(seg: str, cn: dict[str, str], existing: dict[str, str]) -> str | None:
    direct = existing.get(seg) or cn.get(seg)
    if direct:
        return direct
    # 单 # ：优先 +{0}/{0:+d}（保留 + 号），再 {0}
    if seg.count("#") == 1:
        candidates = [
            (seg.replace("+#", "{0:+d}"), "+#"),
            (seg.replace("+#", "+{0}"), "+#"),
            (seg.replace("#", "{0}"), "#"),
        ]
        for tpl, token in candidates:
            zh = existing.get(tpl) or cn.get(tpl)
            if zh:
                return re.sub(r"\{0(?::\+d)?\}", lambda _: token, zh, count=1)
        return None
    # 双 # ：{0}/{1} 与编号反转都试
    if seg.count("#") == 2:
        parts = seg.split("#")
        for order in ((0, 1), (1, 0)):
            tpl = parts[0] + "{%d}" % order[0] + parts[1] + "{%d}" % order[1] + parts[2]
            zh = existing.get(tpl) or cn.get(tpl)
            if zh:
                return re.sub(r"\{([01])(?::\+d)?\}", lambda mm: "#", zh)
    return None


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn, existing = load_cn(), load_existing_dict()
    entries: dict[str, str] = {}
    missing: list[str] = []
    for full in collect_labels():
        if full in MANUAL:
            entries[full] = MANUAL[full]
            continue
        zs = [translate_segment(seg, cn, existing) for seg in full.split("/")]
        if any(z is None for z in zs):
            missing.append(full)
            continue
        entries[full] = "/".join(z for z in zs if z is not None)
    return {"Common.lua": dict(sorted(entries.items()))}, missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    data, missing = build()
    print("药剂 # 静态 label: %d, 生成词条: %d, 缺失: %d" %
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
