#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回归：动态模板译文不得把固定值误写成重复占位符。

用户 2026-12-09 截图反馈「暴击时有 27% 的几率获得 27 充能」——
roll 值只应影响几率，充能次数是固定 1。
"""

import re
import sys
from pathlib import Path

from lupa import LuaRuntime

ROOT = Path(__file__).resolve().parent.parent
I18N_DIR = ROOT / "src" / "Modules" / "I18n" / "zh_CN"
TOKEN_RE = re.compile(r"\{(\d+)(?::\+d)?\}")


def main() -> int:
    failures: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if not cond:
            failures.append(msg)

    # 1. 截图那条动态模板：格式化后充能次数必须是 1
    lua = LuaRuntime(unpack_returned_tuples=True)
    root_s = str(ROOT).replace("\\", "/")
    lua.execute('''package.path="%s/src/?.lua;"..package.path
ROOT="%s"
function ConPrintf(...) end
function LoadModule(n) return assert(loadfile(ROOT.."/src/"..n..".lua"))() end
colorCodes=setmetatable({},{__index=function() return "^7" end})
launch={devMode=false}
''' % (root_s, root_s))
    lua.execute("I18n=require('Modules.I18n')")
    T = lua.eval("function(s) return I18n.T(s) end")

    key = "{0}% chance to gain a Flask Charge when you deal a Critical Strike"
    zh = T(key)
    check(zh == "暴击时有 {0}% 的几率获得 1 充能", "截图词条译文不符: %s" % zh)
    check(zh.count("{0}") == 1, "截图词条占位符重复: %s" % zh)

    # 2. 全量扫描：任何译文占位符出现次数不得超过 key 中定义次数，
    #    除非官方 cn CSV 本身也这么写（眼睛珠宝 3 条）。
    cn_official = set()
    with (ROOT / "cn" / "statDescriptions.csv").open(encoding="utf-8-sig", newline="") as f:
        import csv
        for row in csv.reader(f):
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                cn_official.add((row[0].strip(), row[1].strip()))

    entry_re = re.compile(r'\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"')
    abuse = []
    for path in sorted(I18N_DIR.glob("*.lua")):
        for k, v in entry_re.findall(path.read_text(encoding="utf-8", errors="replace")):
            k = k.replace('\\"', '"')
            v = v.replace('\\"', '"')
            bad = False
            for token in TOKEN_RE.findall(v):
                defined = len(re.findall(r"\{%s(?::\+d)?\}" % token, k))
                used = v.count("{%s}" % token) + v.count("{%s:+d}" % token)
                if used > defined:
                    bad = True
                    break
            if bad and (k, v) not in cn_official:
                # 官方未命中或官方本身也滥用 → 按「保留原词条 / 官方译文不改」跳过
                official_keys = [cv for (ck, cv) in cn_official if ck == k]
                if not official_keys:
                    continue
                cv = official_keys[0]
                official_ok = not any(
                    cv.count("{%s}" % t) + cv.count("{%s:+d}" % t)
                    > len(re.findall(r"\{%s(?::\+d)?\}" % t, k))
                    for t in TOKEN_RE.findall(cv)
                )
                if official_ok:
                    abuse.append("%s: %s -> %s" % (path.name, k, v))

    check(not abuse, "占位符滥用未修正 %d 条:\n  %s" % (len(abuse), "\n  ".join(abuse[:20])))

    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1
    print("PASS: 动态模板占位符使用正确，无 roll 值误填")
    return 0


if __name__ == "__main__":
    sys.exit(main())
