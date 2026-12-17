#!/usr/bin/env python3
"""
把 PoB 2.69.x 源码中 Windows 版 LuaJIT 支持的扩展语法归一化为标准 Lua 5.1，
使系统 LuaJIT（pobfrontend 使用）可以解析。可重复运行，已归一化时自动 SKIP。

用法：
    python3 fix_lua_syntax.py <src目录>
通常无需手动运行：05_assemble_run.sh 会在复制 src/ 后自动调用。
"""
import os
import re
import sys


def patch_file(path, replacements):
    if not os.path.isfile(path):
        return False, 0
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        text = f.read()
    original = text
    n = 0
    for old, new in replacements:
        c = text.count(old)
        if c:
            text = text.replace(old, new)
            n += c
    # 通用复合赋值（Lua 5.3+ -> 5.1），只处理行首赋值，避免误伤字符串/URL
    text, c1 = re.subn(r'(?m)^(\s*)([\w.]+)\s*\.\.=\s*(.+)$', r'\1\2 = \2 .. \3', text)
    text, c2 = re.subn(r'(?m)^(\s*)([\w.]+)\s*\+=\s*(.+)$', r'\1\2 = \2 + \3', text)
    n += c1 + c2
    if text != original:
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
    return True, n


def main():
    if len(sys.argv) != 2:
        print("FAIL: 用法: fix_lua_syntax.py <src目录>")
        sys.exit(1)
    src_dir = sys.argv[1]

    jobs = {
        "Classes/CompareBuySimilar.lua": [
            (')?.:lower()', '):lower()'),
        ],
        "Export/statdesc.lua": [
            ('grantedEffect.ActiveSkill?.DisplayName',
             'grantedEffect.ActiveSkill and grantedEffect.ActiveSkill.DisplayName'),
            ('\t\t\t\ttable.insert(scalability, stats:GetRow("Id", stat)?.IsScalable or false)',
             '\t\t\t\tlocal row = stats:GetRow("Id", stat)\n\t\t\t\ttable.insert(scalability, row and row.IsScalable or false)'),
        ],
        "Export/Scripts/viscera.lua": [],
    }

    total = 0
    for rel, replacements in jobs.items():
        path = os.path.join(src_dir, rel)
        exists, n = patch_file(path, replacements)
        if not exists:
            print("SKIP %s（文件不存在）" % rel)
        elif n:
            print("FIX  %s：%d 处" % (rel, n))
            total += n
        else:
            print("SKIP %s（已是标准语法）" % rel)
    print("OK: Lua 语法归一化完成，共修改 %d 处" % total)


if __name__ == "__main__":
    main()
