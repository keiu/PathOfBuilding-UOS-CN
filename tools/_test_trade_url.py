# -*- coding: utf-8 -*-
"""验证买同款窗口 trade URL：国服 realm 只换 host（赛季名沿用），国际服保持原样。
直接复现 CompareBuySimilar.buildURL 里的 host/realm/league 拼接逻辑。"""
import os
import re
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TOOLS_DIR, "../src/Classes/CompareBuySimilar.lua")
src = open(SRC, encoding="utf-8").read()

# 从源码里提取关键常量，确保测试与实现同步
cn_host = re.search(r'CN_TRADE_HOST\s*=\s*"([^"]+)"', src).group(1)
cn_display = re.search(r'CN_REALM_DISPLAY\s*=\s*"([^"]+)"', src).group(1)
assert cn_host == "https://poe.game.qq.com/", cn_host
assert cn_display == "PC国服", cn_display
assert "CN_TRADE_LEAGUE" not in src, "国服不应再写死赛季版本号"
# 确认 realm 列表含国服，且国际服三个 realm 保留
realm_list_line = re.search(r'local REALM_LIST\s*=\s*\{([^}]+)\}', src).group(1)
assert "CN_REALM_DISPLAY" in realm_list_line and '"PC"' in realm_list_line
assert '"PS4"' in src and '"Xbox"' in src

API_IDS = {"PC": "pc", "PS4": "sony", "Xbox": "xbox"}

def build(realm_display, league, hashpart):
    is_cn = realm_display == cn_display
    realm = "pc" if is_cn else API_IDS.get(realm_display, "pc")
    host = cn_host if is_cn else "https://www.pathofexile.com/"
    url = host + "trade/search"
    if not is_cn and realm and realm != "pc":
        url += "/" + realm
    url += "/" + league
    url += "/" + hashpart
    return url

h = "H4sIAAAAAAACClWMSwqAMAxE75J18QC9ihSJGj9QbUnSRSne3aqbOqsZmPcKLLtXYgFbQHOkodlNnVBpDZyfHqLu4QQLyEdI3G3kD1K4agyIolaib-jemVf9EOcMl_teSX4yoSkxjp6q6AbB0gGHlgAAAA=="
cases = [
    ("PC国服", "Covens", "https://poe.game.qq.com/trade/search/Covens/" + h),
    ("PC国服", "Standard", "https://poe.game.qq.com/trade/search/Standard/" + h),
    ("PC", "Covens", "https://www.pathofexile.com/trade/search/Covens/" + h),
    ("PS4", "Covens", "https://www.pathofexile.com/trade/search/sony/Covens/" + h),
    ("Xbox", "Standard", "https://www.pathofexile.com/trade/search/xbox/Standard/" + h),
]

failed = 0
for realm, league, expected in cases:
    got = build(realm, league, h)
    ok = got == expected
    failed += not ok
    print(("[OK] " if ok else "[FAIL] ") + realm + "/" + league + " -> " + got)

# 国服不得出现国际服域名；国际服不得出现国服域名
cn = build("PC国服", "Covens", h)
assert "pathofexile.com" not in cn and "Covens" in cn
intl = build("PC", "Covens", h)
assert "poe.game.qq.com" not in intl

if failed:
    print("失败 %d 例" % failed)
    sys.exit(1)
print("买同款窗口：全部通过")

# --- 永恒珠宝搜索弹窗（TreeTab）：服务器下拉新增 PC国服 ---
TREE_SRC = os.path.join(TOOLS_DIR, "../src/Classes/TreeTab.lua")
tree = open(TREE_SRC, encoding="utf-8").read()
tree_cn_host = re.search(r'CN_TRADE_HOST\s*=\s*"([^"]+)"', tree).group(1)
tree_cn_display = re.search(r'CN_REALM_DISPLAY\s*=\s*"([^"]+)"', tree).group(1)
assert tree_cn_host == "https://poe.game.qq.com/trade/search", tree_cn_host
assert tree_cn_display == "PC国服", tree_cn_display
realm_list = re.search(r'self\.realmList\s*=\s*\{([^}]+)\}', tree).group(1)
assert "CN_REALM_DISPLAY" in realm_list and '"PC"' in realm_list, realm_list
assert 'local currentRealmId = (realmValue == CN_REALM_DISPLAY) and "pc"' in tree
assert 'local realm = isCN and "pc" or realmValue:lower()' in tree
assert '{ 0, -rowSpacing, 76, buttonHeight }' in tree, "下拉框需加宽以显示 PC国服"


def build_tree(realm_display, league, query_id):
    is_cn = realm_display == tree_cn_display
    realm = "pc" if is_cn else realm_display.lower()
    root = tree_cn_host if is_cn else "https://www.pathofexile.com/trade/search"
    result = root
    if realm and realm != "pc":
        result += "/" + realm
    result += "/" + league
    if query_id:
        result += "/" + query_id
    return result


tree_cases = [
    ("PC国服", "Covens", "https://poe.game.qq.com/trade/search/Covens/" + h),
    ("PC国服", "Standard", "https://poe.game.qq.com/trade/search/Standard/" + h),
    ("PC", "Covens", "https://www.pathofexile.com/trade/search/Covens/" + h),
    ("Sony", "Covens", "https://www.pathofexile.com/trade/search/sony/Covens/" + h),
    ("Xbox", "Standard", "https://www.pathofexile.com/trade/search/xbox/Standard/" + h),
]
tree_failed = 0
for realm, league, expected in tree_cases:
    got = build_tree(realm, league, h)
    ok = got == expected
    tree_failed += not ok
    print(("[OK] " if ok else "[FAIL] ") + "TreeTab " + realm + "/" + league + " -> " + got)

tree_cn = build_tree("PC国服", "Covens", h)
assert "pathofexile.com" not in tree_cn and "/pc/" not in tree_cn
assert "poe.game.qq.com" not in build_tree("PC", "Covens", h)

if tree_failed:
    print("永恒珠宝弹窗失败 %d 例" % tree_failed)
    sys.exit(1)
print("永恒珠宝弹窗：全部通过")
