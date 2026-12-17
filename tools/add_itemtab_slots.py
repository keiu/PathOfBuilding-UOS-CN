# -*- coding: utf-8 -*-
"""补齐 ItemsTab 装备槽位标签：源码绘制的是 "^7"..label..":"（带冒号），
旧词条是不带冒号的 "Weapon 1"，导致 key 对不上、显示英文。
运行：python tools/add_itemtab_slots.py
"""
import os, re
from i18n_dict import target_path, read_all_text, existing_keys, append_entries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = target_path('tabextras')

TRANS = {}

# 基础槽位（baseSlots，第37行）
slots = {
    "Weapon 1": "武器1",
    "Weapon 2": "武器2",
    "Helmet": "头盔",
    "Body Armour": "胸甲",
    "Gloves": "手套",
    "Boots": "靴子",
    "Amulet": "项链",
    "Ring 1": "戒指1",
    "Ring 2": "戒指2",
    "Ring 3": "戒指3",
    "Belt": "腰带",
    "Graft 1": "移植1",
    "Graft 2": "移植2",
}
for i in range(1, 6):
    slots["Flask " + str(i)] = "药剂" + str(i)
# Wickerman 槽位（第210行）
for en, zh in {"Head": "头部", "Body": "身体", "Arm": "手臂", "Leg": "腿部"}.items():
    slots[en] = zh

for en, zh in slots.items():
    TRANS[en + ":"] = zh + "："          # 主槽位：^7<label>:
    TRANS[en + " Swap:"] = zh + "（切换）："  # 武器切换槽
    # 深渊插槽：label 显示为 "Abyssal #N"（另处理）

# 深渊插槽（ItemSlotControl 里 slotLabel = "Abyssal #"..i）
for i in range(1, 7):
    TRANS["Abyssal #" + str(i) + ":"] = "深渊#" + str(i) + "："

# 其它 ItemsTab 标签（源码第125/205/230/247/288行，都是 "^7xxx:" 形式）
TRANS.update({
    "Item set:": "物品组：",
    "Equipped items:": "已装备物品：",
    "Weapon Set:": "武器组：",
    "Wickerman:": "稻草人：",
    "Passive tree:": "天赋树：",
    "Trade for these items": "交易这些物品",
})


def lua_str(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\t', '\\t').replace('\r', '\\r')


def main():
    existing = existing_keys(read_all_text())

    lines = ['\n\t-- ItemsTab 装备槽位标签（源码 "^7<label>:" 带冒号，2026-11-20 补齐）']
    added = 0
    for en, zh in TRANS.items():
        if en in existing:
            continue
        lines.append('\t["%s"] = "%s",' % (lua_str(en), lua_str(zh)))
        added += 1

    if added:
        append_entries('tabextras', lines)
    print('新增词条:', added)


if __name__ == '__main__':
    main()
