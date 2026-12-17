# -*- coding: utf-8 -*-
"""验证星团珠宝词缀 tooltip 汉化规则（I18n.lua 动态行 + Common.lua 静态 key）。"""
import os
import re

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
I18N_LUA = os.path.join(ROOT, "src", "Modules", "I18n.lua")
COMMON = os.path.join(ROOT, "src", "Modules", "I18n", "zh_CN", "Common.lua")

i18n = open(I18N_LUA, encoding="utf-8").read()
common = open(COMMON, encoding="utf-8").read()

failed = 0


def check(cond, msg):
    global failed
    ok = bool(cond)
    failed += not ok
    print(("[OK] " if ok else "[FAIL] ") + msg)


# I18n.lua 规则存在性（防止同步/合并时丢失）
check("Affix: Tier %d+" in i18n and "词缀：" in i18n, "Affix 行规则")
check('s:match("^Tags: (.+)$")' in i18n and '"标签："' in i18n, "Tags 行规则")
check('s:match("^Level: (%d+) to (%d+)$")' in i18n, "Level 范围规则")
check('s:match("^(%^7)Allocating (.+) changes nothing%.$")' in i18n,
      "Allocating changes nothing 规则")
check('s:match("^(%^7)(.+) can appear on:$")' in i18n, "can appear on 规则")
check('s:match("^(%^7)(%s+)(.+)$")' in i18n, "缩进技能名规则")
check('s:match("^(%^8)%[Retained%] (.+)$")' in i18n, "[Retained] 前缀规则")

# Common.lua 静态 key（截图里 # / +# / #% 形式的下拉项与 enchant 行）
keys = set(re.findall(r'\["((?:[^"\\]|\\.)*)"\]\s*=', common))
for k in [
    "Added Passives:",
    "Added Small Passive Skills also grant: +# to Maximum Energy Shield",
    "Added Small Passive Skills also grant: +# to Maximum Life",
    "Added Small Passive Skills also grant: +# to Maximum Mana",
    "Added Small Passive Skills also grant: +# to Armour",
    "Added Small Passive Skills also grant: +# to Evasion",
    "Added Small Passive Skills also grant: #% increased Damage",
    "Added Small Passive Skills have #% increased Effect",
    "Added Small Passive Skills grant: +2% Chance to Block Attack Damage",
]:
    check(k in keys, "词典 key: " + k)

print("失败数:", failed)
raise SystemExit(1 if failed else 0)
