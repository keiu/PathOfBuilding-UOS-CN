#!/usr/bin/env python3
"""
对已被旧版 patch_frontend_qt5.py 打过补丁的 master 源码做增量修复。

解决三个问题（幂等，可重复运行）：
  1. 删除 setAttribute(Qt::WA_InputMethodEnabled, ...) —— QWindow 无此方法，编译报错
  2. 修复 l_PCall 的 nil traceback errfunc —— 否则真实错误被 LUA_ERRERR
     "error in error handling" 掩盖（看到的就是这个错）
  3. 补 package.path 的 ./?/init.lua —— 否则 require("sha1") 失败
  4. CJK 纹理高度按基础字体归一化 —— CJK 行高 24 而 Lua 按 19 布局，中文超框/错位

用法：
    cd ~/pob-uos-build/pobfrontend
    python3 /path/to/fix_patched_source.py
    ninja -C build
"""
import os
import re
import sys


def main():
    path = "main.cpp"
    if not os.path.isfile(path):
        print("FAIL: 当前目录没有 main.cpp，请在 pobfrontend 源码目录运行")
        sys.exit(1)

    with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        src = f.read()
    original = src
    changed = []

    # ---- 1. 删除 setAttribute 那行 ----
    lines = src.split("\n")
    kept = [ln for ln in lines if "WA_InputMethodEnabled" not in ln]
    removed = len(lines) - len(kept)
    if removed:
        src = "\n".join(kept)
        changed.append("FIX 1: 删除 %d 行 WA_InputMethodEnabled（QWindow 无 setAttribute）" % removed)
    else:
        print("SKIP 1: 无 WA_InputMethodEnabled 行")

    # ---- 2. 修复 l_PCall：去掉未注册的 traceback errfunc ----
    # 无论当前是原始 master（lua_error）还是上一版补丁（lua_remove），
    # 都整段替换为 errfunc=0 的正确实现，彻底消除 LUA_ERRERR 掩盖真实错误。
    pcall_new = '''    // [ZH] 不使用 registry.traceback：Qt 前端从未注册该函数，errfunc 指向 nil
    // 会在真实错误发生时触发 LUA_ERRERR "error in error handling" 掩盖真实错误。
    // errfunc=0，直接把真实错误对象返回给 Lua 层（PoB PCall 契约）。
    int err = lua_pcall(L, n - 1, LUA_MULTRET, 0);
    if (err) {
        return 1; // 栈顶即真实错误对象
    }
    lua_pushnil(L);
    lua_insert(L, 1); // 成功：前置 nil，返回 nil, ret...
    return lua_gettop(L);'''
    pcall_block_re = re.compile(
        r'(?:[ \t]*lua_getfield\(L, LUA_REGISTRYINDEX, "traceback"\);[ \t]*\n)?'
        r'(?:[ \t]*lua_insert\(L, 1\);[^\n]*\n)?'
        r'[ \t]*int err = lua_pcall\(L, n - 1, LUA_MULTRET, [01]\);[ \t]*\n'
        r'[ \t]*if \(err\) \{[\s\S]*?\n[ \t]*\}\n'
        r'[ \t]*lua_pushnil\(L\);[ \t]*\n'
        r'[ \t]*lua_(?:insert|replace)\(L, 1\);[^\n]*\n'
        r'[ \t]*return lua_gettop\(L\);'
    )
    pcall_orig = '''    lua_getfield(L, LUA_REGISTRYINDEX, "traceback");
    lua_insert(L, 1); // Insert traceback function at start of stack
    int err = lua_pcall(L, n - 1, LUA_MULTRET, 1);
    if (err) {
        lua_error(L);
        return 1;
    }
    lua_pushnil(L);
    lua_replace(L, 1); // Replace traceback function with nil
    return lua_gettop(L);'''
    if "[ZH] 不使用 registry.traceback" in src:
        print("SKIP 2: l_PCall 已按 errfunc=0 修复")
    else:
        replaced = False
        if pcall_block_re.search(src):
            src = pcall_block_re.sub(pcall_new, src, count=1)
            replaced = True
        elif pcall_orig in src:
            src = src.replace(pcall_orig, pcall_new, 1)
            replaced = True
        if replaced:
            changed.append("FIX 2: l_PCall 改为 errfunc=0（消除 error in error handling 掩盖真实错误）")
        else:
            print("WARN 2: 未找到 l_PCall 锚点，请手动检查")

    # ---- 3. 补 package.path ----
    if "zhOldPath" not in src:
        path_old = '''    L = luaL_newstate();
    luaL_openlibs(L);'''
        path_new = '''    L = luaL_newstate();
    luaL_openlibs(L);
    // [ZH] 修正 package.path：前置 ./?.lua;./?/init.lua; 以加载 sha1 目录模块
    {
        lua_getglobal(L, "package");
        lua_getfield(L, -1, "path");
        const char* zhOldPath = lua_tostring(L, -1);
        std::string zhPath = std::string("./?.lua;./?/init.lua;") + (zhOldPath ? zhOldPath : "");
        lua_pop(L, 1);
        lua_pushlstring(L, zhPath.c_str(), zhPath.size());
        lua_setfield(L, -2, "path");
        lua_pop(L, 1);
    }'''
        if path_old in src:
            src = src.replace(path_old, path_new, 1)
            changed.append("FIX 3: 补 package.path 的 ./?/init.lua（sha1 目录模块）")
        else:
            print("WARN 3: 未找到 luaL_openlibs 锚点，请手动检查")
    else:
        print("SKIP 3: package.path 已修正")

    # ---- 4. CJK 纹理高度按基础字体归一化 ----
    tex_old = '''        QFont font(zhFontFamilyFor(fontName, text));
        font.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics fm(font);
        QSize size = fm.size(0, text);

        QImage brush(size, QImage::Format_ARGB32);
        brush.fill(QColor(255, 255, 255, 0));
        tex = nullptr;
        if (brush.width() && brush.height()) {
            QPainter p(&brush);
            p.setPen(QColor(255, 255, 255, 255));
            p.setFont(font);
            p.setCompositionMode(QPainter::CompositionMode_Plus);
            p.drawText(0, 0, size.width(), size.height(), 0, text);
            p.end();
            tex.reset(new QOpenGLTexture(brush));
        }'''
    tex_new = '''        QFont font(zhFontFamilyFor(fontName, text));
        font.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics fm(font);
        QSize size = fm.size(0, text);

        // [ZH] 纹理高度按基础拉丁字体归一化：Lua 用 Size 作为行高布局，
        // CJK 字体行高更大（16px: 24 vs 19），直接用会导致中文超框/错位。
        // 按基线差把字形上移，避免压进固定高度纹理时被裁剪。
        QFont baseFont(fontName);
        baseFont.setPixelSize(Size + pobwindow->fontFudge);
        QFontMetrics baseFm(baseFont);
        int zhAscentDelta = fm.ascent() - baseFm.ascent();
        if (zhAscentDelta < 0) zhAscentDelta = 0;
        size.setHeight(baseFm.height());

        QImage brush(size, QImage::Format_ARGB32);
        brush.fill(QColor(255, 255, 255, 0));
        tex = nullptr;
        if (brush.width() && brush.height()) {
            QPainter p(&brush);
            p.setPen(QColor(255, 255, 255, 255));
            p.setFont(font);
            p.setCompositionMode(QPainter::CompositionMode_Plus);
            p.drawText(0, -zhAscentDelta, size.width(), size.height() + zhAscentDelta, 0, text);
            p.end();
            tex.reset(new QOpenGLTexture(brush));
        }'''
    if "纹理高度按基础拉丁字体归一化" in src:
        print("SKIP 4: CJK 纹理高度已归一化")
    elif tex_old in src:
        src = src.replace(tex_old, tex_new, 1)
        changed.append("FIX 4: CJK 纹理高度按基础字体归一化（修复中文超框/错位）")
    else:
        print("WARN 4: 未找到 DrawStringCmd 纹理块锚点，请手动检查")

    if src != original:
        with open(path, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(src)
        for line in changed:
            print(line)
        print("OK: main.cpp 已更新（备份在同目录 main.cpp.fixbak）")
        with open(path + ".fixbak", "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(original)
    else:
        print("OK: 无需修改，已是最新状态")


if __name__ == "__main__":
    main()
