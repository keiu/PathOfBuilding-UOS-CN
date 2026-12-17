#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量补齐「添加隐式词缀」弹窗里焚界者/裂界者的类型下拉译文。

根因：src/Modules/AddImplicitPopup.lua:119 用 gsub 把词缀数值压成 # 静态
占位符（如 "(15-17)% increased Global Physical Damage" -> "#% increased
Global Physical Damage"）作为下拉显示文本，而 I18n.T 整串匹配只命中词典里
的 {0}/{0:+d} 动态模板，故显示英文。

本脚本：
  1. 用 lupa 实际加载 src/Data/ModEldritch.lua，取所有 type=Exarch/Eater
     条目的静态 label（与游戏内 gsub 完全一致）；
  2. 拆掉条件前缀，把 # 归一化成 {0}/{1} 模板，在 cn/statDescriptions.csv
     与现有词典中查找官方译文（兼容 + / - 前缀、{0:+d}、双占位符编号反转）；
  3. 回填静态 # 并拼回中文条件前缀；
  4. 另生成 ## 变体（部分版本 gsub 结果呈 ##% 形式），确保两种都能命中。

输出 tools/data/eldritch_implicit_corrections.json，由 zh_apply_corrections.py
以 update 加载。

用法：
  python tools/fix_eldritch_implicit.py --check   # 只报告覆盖率
  python tools/fix_eldritch_implicit.py           # 生成 JSON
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
OUT = ROOT / "tools" / "data" / "eldritch_implicit_corrections.json"

# 条件前缀译名按 poedb 中文（用户 2026-12-09 指定参考）：
#   https://poedb.tw/cn/The_Searing_Exarch#TheSearingExarchImplicit
#   https://poedb.tw/cn/The_Eater_of_Worlds#TheEaterofWorldsImplicit
COND_PREFIXES = {
    "While a Pinnacle Atlas Boss is in your Presence, ": "有一个异界图鉴最终首领出现在你面前：",
    "While a Unique Enemy is in your Presence, ": "有一个传奇怪物出现在你面前：",
}

# 截图反馈中出现、但当前 ModEldritch.lua 未收录的静态标签。
# 官方译文仍在 cn/statDescriptions.csv，按同样逻辑生成。
EXTRA_LABELS = [
    "#% increased Global Damage",
]

LUA_COLLECT = r'''
MODS = loadfile("__MOD_FILE__")()
function collect_eldritch_labels()
  local out = {}
  for id, mod in pairs(MODS) do
    if type(mod) == "table" and (mod.type == "Exarch" or mod.type == "Eater") then
      local static = table.concat(mod, "/"):gsub("%([%d%.]+%-[%d%.]+%)", "#"):gsub("[%d%.]+", "#")
      out[#out+1] = static
    end
  end
  return table.concat(out, "\n")
end
'''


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
    script = LUA_COLLECT.replace("__MOD_FILE__", str(MOD_FILE).replace("\\", "/"))
    lua.execute(script)
    text = lua.eval("collect_eldritch_labels()")
    labels = set(text.split("\n")) if isinstance(text, str) else set()
    labels.update(EXTRA_LABELS)
    return sorted(labels)


def to_template(body: str) -> tuple[str, list[str]]:
    """把 +# / # / +#% / #% 归一化成 {0}/{1} 模板，返回 (模板, 静态占位符列表)。

    回填只需占位符本身（+# 或 #）：译文里的 % 已经存在，不能再写一次。
    """
    tokens: list[str] = []

    def rep(m: re.Match) -> str:
        raw = m.group(0)
        idx = len(tokens)
        tokens.append("+#" if raw.startswith("+") else "#")
        return "{%d}%%" % idx if raw.endswith("%") else "{%d}" % idx

    # 长模式优先：+#% > +# > #% > #
    tpl = re.sub(r"\+#%|\+#|#%|#", rep, body)
    return tpl, tokens


def candidates(tpl: str) -> list[tuple[str, bool]]:
    """返回 (候选模板, 双占位符编号是否反转)。"""
    base = [
        tpl,
        re.sub(r"\+\{(\d+)\}", r"{\1}", tpl),
        re.sub(r"\-\{(\d+)\}", r"{\1}", tpl),
    ]
    out: list[tuple[str, bool]] = []
    for b in base:
        out.append((b, False))
        out.append((b.replace("{0}", "{0:+d}", 1), False))
        if len(set(re.findall(r"\{(\d+)\}", b))) == 2:
            swapped = b.replace("{0}", "{Z}").replace("{1}", "{0}").replace("{Z}", "{1}")
            out.append((swapped, True))
    return out


def lookup(tpl: str, cn: dict[str, str], existing: dict[str, str]) -> tuple[str | None, bool]:
    for cand, swapped in candidates(tpl):
        for source in (cn, existing):
            if cand in source:
                return source[cand], swapped
    return None, False


def fill_zh(zh: str, tokens: list[str], swapped: bool) -> str:
    def repl(m: re.Match) -> str:
        j = int(m.group(1))
        if swapped and len(tokens) == 2:
            j = 1 - j
        return tokens[j] if j < len(tokens) else "#"

    return re.sub(r"\{(\d+)(?::\+d)?\}", repl, zh)


def translate_label(label: str, cn: dict[str, str], existing: dict[str, str]) -> str | None:
    prefix_en = ""
    body = label
    for en, zh in COND_PREFIXES.items():
        if label.startswith(en):
            prefix_en, body = en, label[len(en):]
            break
    tpl, tokens = to_template(body)
    zh, swapped = lookup(tpl, cn, existing)
    if zh is None:
        return None
    return COND_PREFIXES.get(prefix_en, "") + fill_zh(zh, tokens, swapped)


def double_hash(s: str) -> str:
    """生成 ## 变体：把静态 # 占位符与译文中的 # 一起变成 ##。"""
    return s.replace("#", "##")


def build() -> tuple[dict[str, dict[str, str]], list[str]]:
    cn, existing = load_cn(), load_existing_dict()
    labels = collect_labels()
    entries: dict[str, str] = {}
    missing: list[str] = []
    for label in labels:
        zh = translate_label(label, cn, existing)
        if zh is None:
            missing.append(label)
            continue
        entries[label] = zh
        # 部分版本 gsub 结果为 ##% 形式，兼容写入
        entries[double_hash(label)] = double_hash(zh)
    return {"Common.lua": dict(sorted(entries.items()))}, missing


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="只报告覆盖率")
    args = parser.parse_args()

    data, missing = build()
    entries = data["Common.lua"]
    print("静态标签: %d, 生成词条: %d, 缺失: %d" % (len(entries) // 2, len(entries), len(missing)))
    for label in missing[:30]:
        print("  MISS", label)
    if missing:
        raise SystemExit(1)
    if args.check:
        print("--check 完成，未写文件")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入", OUT)


if __name__ == "__main__":
    main()
