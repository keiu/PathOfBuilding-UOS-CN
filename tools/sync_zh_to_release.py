#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 src/ 下的简中汉化同步到发布目录，使非开发模式也能显示中文。

可重复执行：脚本是幂等的。
- 词典变化：重新执行即可覆盖 Modules/I18n.lua 与 Modules/I18n/zh_CN/*.lua。
- 发布版更新：新目录没有补丁标记，重新执行即可重新打补丁。
- 已经打过补丁的文件会被跳过；补丁文件本身不会被整文件覆盖。

用法：
    python tools/sync_zh_to_release.py
    python tools/sync_zh_to_release.py --release "I:/.../PathOfBuildingCommunityCN"
    python tools/sync_zh_to_release.py --check-only
    python tools/sync_zh_to_release.py --dry-run

说明：
- 默认自动发现仓库根目录下唯一的 PathOfBuildingCommunity* 目录；
  若存在多个，请用 --release 指定。
- 会先备份所有将被覆盖的文件到发布目录下的 _zh_sync_backup_<时间戳>/。
- 不改动 src/，也不改动 cn/*.csv（CSV 只是翻译中间表，运行时不读取）。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

MARK = "POB_ZH_SYNC"
DRY_RUN = False

SENTINELS = {
    "UpdateCheck.lua": "UPDATE_CHECK_ZH_GUARD",
    "Launch.lua": "LAUNCH_DONE",
    "Modules/StatDescriber.lua": "STAT_DESCRIBER_DONE",
    "Classes/Tooltip.lua": "TOOLTIP_DONE",
    "Classes/GemTooltip.lua": "GEM_TOOLTIP_DONE",
    "Classes/SkillsTab.lua": "SKILLS_TAB_DONE",
    "Classes/SkillListControl.lua": "SKILL_LIST_DONE",
}

LAUNCH_BLOCK = """-- 简中汉化：尽早安装绘制层翻译 hook（须在其它模块加载/任何绘制前）
do
\tlocal ok, err = pcall(function() LoadModule("Modules/I18n") end)
\tif not ok then ConPrintf("I18n load failed: %s\\n", tostring(err)) end
end
"""

TOOLTIP_MERGE_BLOCK = """\t\t-- 简中汉化：跨两行 implicit 的续句已并入第一行完整译文，这里跳过，避免拆成两行。
\t\tif type(text) == "string" and _G.I18n and I18n.IsMergeContinuation and I18n.IsMergeContinuation(text) then
\t\t\treturn
\t\tend
"""

TOOLTIP_OLD_ANCHOR = "\tif text then\n\t\t-- 含换行的文本会被拆成单行分别绘制，整句词典 key 无法命中；先翻译整串。"

# 旧补丁只对含 \n 的文本提前翻译；长行被 WrapString 拆成子串后 hook 只看到残缺文本，
# 词典 key 命不中。改为所有字符串都先翻译再拆行。
TOOLTIP_TR_OLD = """\t\t-- 含换行的文本会被拆成单行分别绘制，整句词典 key 无法命中；先翻译整串。
\t\tif type(text) == "string" and text:find("\\n", 1, true) and _G.I18n and I18n.T then
\t\t\ttext = I18n.T(text)
\t\tend
"""
TOOLTIP_TR_NEW = """\t\t-- WrapString 会把长行拆成子串再绘制，hook 只能看到残缺文本；
\t\t-- 因此这里先翻译整串（含换行），再拆行，保证词典 key 能命中。
\t\tif type(text) == "string" and _G.I18n and I18n.T then
\t\t\ttext = I18n.T(text)
\t\tend
"""

TOOLTIP_BLOCK = TOOLTIP_MERGE_BLOCK + TOOLTIP_TR_NEW

GEM_BLOCK = """\t\tlocal desc = grantedEffect.description
\t\tif _G.I18n and I18n.T then
\t\t\tdesc = I18n.T(desc)
\t\tend
"""

SKILLS_TR_HELPER = """-- 简中汉化：技能提示框里的静态片段单独翻译，避免动态拼接后整行查词失败。
local function tr(s)
\tif _G.I18n and I18n.T then
\t\treturn I18n.T(s)
\tend
\treturn s
end
"""

SKILL_LIST_HELPER = """-- 简中汉化：技能组标签由多个宝石名拼接，整行查词无法命中；逐段翻译并保留分隔符。
local function tr(s)
\tif _G.I18n and I18n.T then
\t\treturn I18n.T(s)
\tend
\treturn s
end

local function translateGroupLabel(label)
\tif type(label) ~= "string" then
\t\treturn label
\tend
\treturn (label:gsub("([^,]+)", function(part)
\t\tlocal lead = part:match("^%s*") or ""
\t\tlocal trail = part:match("%s*$") or ""
\t\tlocal core = part:sub(#lead + 1, #part - #trail)
\t\tlocal whole = tr(core)
\t\tif whole ~= core then
\t\t\treturn lead .. whole .. trail
\t\tend
\t\tlocal open = core:sub(1, 1) == "<" and "<" or ""
\t\tlocal close = core:sub(-1) == ">" and ">" or ""
\t\tlocal body = core:sub(#open + 1, #core - #close)
\t\treturn lead .. open .. tr(body) .. close .. trail
\tend))
end
"""


class PatchError(RuntimeError):
    pass


def log(msg: str) -> None:
    print(msg, flush=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def write_text(path: Path, text: str) -> None:
    if DRY_RUN:
        return
    path.write_text(text, encoding="utf-8", newline="\n")


def find_release_dir(repo: Path) -> Path:
    candidates = []
    for p in sorted(repo.iterdir()):
        if not p.is_dir():
            continue
        if not p.name.startswith("PathOfBuildingCommunity"):
            continue
        if (p / "manifest.xml").exists() and (p / "Launch.lua").exists():
            candidates.append(p)
    if not candidates:
        raise FileNotFoundError(
            "未找到发布目录（需同时包含 manifest.xml 与 Launch.lua）。请用 --release 指定。"
        )
    if len(candidates) > 1:
        names = ", ".join(p.name for p in candidates)
        raise RuntimeError(f"发现多个发布目录：{names}。请用 --release 指定其中一个。")
    return candidates[0]


class Backup:
    """按需备份：只在确实要覆盖文件时创建备份目录。"""

    def __init__(self, release: Path):
        self.release = release
        stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.dir = release / f"_zh_sync_backup_{stamp}"
        self.count = 0

    def add(self, rel: Path) -> None:
        if DRY_RUN:
            return
        src = self.release / rel
        if not src.exists():
            return
        dst = self.dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        self.count += 1

    def finish(self) -> None:
        if self.count and not DRY_RUN:
            log(f"[备份] {self.count} 个原文件已备份到: {self.dir}")


def copy_if_changed(src: Path, dst: Path, backup: Backup, label: str) -> bool:
    if not src.exists():
        raise FileNotFoundError(f"源文件不存在: {src}")
    if dst.exists() and sha256(src) == sha256(dst):
        return False
    rel = dst.relative_to(backup.release)
    if DRY_RUN:
        log(f"[dry-run] 将复制 {label}: {src.name} -> {rel}")
        return True
    backup.add(rel)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    log(f"[复制] {label}: {rel}")
    return True


def sync_tree(src_dir: Path, dst_dir: Path, backup: Backup, label: str) -> int:
    if not src_dir.is_dir():
        raise FileNotFoundError(f"源目录不存在: {src_dir}")
    changed = 0
    for src in sorted(src_dir.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(src_dir)
        if copy_if_changed(src, dst_dir / rel, backup, f"{label}/{rel.as_posix()}"):
            changed += 1
    return changed


# ---------------------------------------------------------------------------
# 文本补丁步骤
# ---------------------------------------------------------------------------

def exact(old: str, new: str, required: bool = True):
    def apply(text: str):
        count = text.count(old)
        if count > 1:
            raise PatchError(f"精确替换匹配到 {count} 处（预期 0 或 1）: {old[:70]!r}")
        if count == 0:
            return text, 0
        return text.replace(old, new, 1), 1
    apply.required = required  # type: ignore[attr-defined]
    apply.label = old[:70]  # type: ignore[attr-defined]
    return apply


def regex_sub(pattern: str, repl, required: bool = True, flags: int = 0):
    def apply(text: str):
        matches = re.findall(pattern, text, flags)
        if len(matches) > 1:
            raise PatchError(f"正则替换匹配到 {len(matches)} 处（预期 0 或 1）: {pattern[:70]!r}")
        if not matches:
            return text, 0
        return re.sub(pattern, repl, text, count=1, flags=flags), 1
    apply.required = required  # type: ignore[attr-defined]
    apply.label = pattern[:70]  # type: ignore[attr-defined]
    return apply


def apply_patch(path: Path, rel: str, steps: list, backup: Backup) -> bool:
    """返回是否实际打补丁。已有哨兵则跳过；任一必需锚点缺失则不写文件。"""
    sentinel = f"-- {MARK}: {SENTINELS[rel]}"
    text = read_text(path)
    if sentinel in text:
        log(f"[跳过] {rel} 已有补丁标记")
        return False

    original = text
    failed = []
    skipped = []
    for i, step in enumerate(steps):
        text, count = step(text)
        if count == 0:
            if getattr(step, "required", True):
                failed.append(f"{i}:{getattr(step, 'label', '?')}")
            else:
                skipped.append(i)
    if failed:
        raise PatchError(
            f"{rel} 必需补丁锚点未命中（{failed}），未修改文件。请检查发布版是否变化。"
        )
    if skipped:
        log(f"     [可选锚点未命中] {rel}: 步骤 {skipped}（该版本可能没有此分支）")

    text = text.rstrip() + "\n\n" + sentinel + "\n"
    if text == original:
        return False
    rel_path = Path(rel)
    if DRY_RUN:
        log(f"[dry-run] 将打补丁: {rel}")
        return True
    backup.add(rel_path)
    write_text(path, text)
    log(f"[补丁] {rel}")
    return True


# 简中汉化：禁用自动更新检查的锚点替换（用于已有哨兵的 Launch.lua 增量升级）。
LAUNCH_DISABLE_UPDATE_STEPS = [
    (
        '\tif not self.devMode and not firstRunFile then\n\t\t-- Run a background update check if developer mode is off\n\t\tself:CheckForUpdate(true)\n\tend',
        '\t-- 简中汉化：禁用自动更新检查（汉化版不跟随英文上游更新）',
    ),
    (
        '\tif not self.devMode and (GetTime() - self.lastUpdateCheck) > 1000*60*60*12 then\n\t\t-- Do an update check every 12 hours if the user keeps the program open\n\t\tself:CheckForUpdate(true)\n\tend',
        '\t-- 简中汉化：禁用每 12 小时的自动更新检查',
    ),
    (
        '\telseif key == "u" and IsKeyDown("CTRL") then\n\t\tif not self.devMode then\n\t\t\tself:CheckForUpdate()\n\t\tend',
        '\t-- 简中汉化：禁用 Ctrl+U 手动更新检查',
    ),
]


def launch_steps():
    return [
        regex_sub(
            r'(collectgarbage\("setpause",\s*400\)\r?\n)',
            lambda m: m.group(1) + "\n" + LAUNCH_BLOCK,
        ),
    ]


def stat_describer_steps():
    return [
        regex_sub(
            r'^([ \t]*)local statDesc = desc\.text:gsub\(',
            lambda m: (
                f"{m.group(1)}local translate = _G.I18n and _G.I18n.T\n"
                f"{m.group(1)}local statDesc = (translate and translate(desc.text) or desc.text):gsub("
            ),
            flags=re.M,
        )
    ]


def tooltip_steps():
    return [
        regex_sub(
            r'(function TooltipClass:AddLine\([^\n]*\)\r?\n[ \t]*if text then\r?\n)',
            lambda m: m.group(1) + TOOLTIP_BLOCK,
        )
    ]


def gem_tooltip_steps():
    return [
        exact(
            '\t\ttooltip:AddLine(fontSizeBig, colorCodes.GEM .. grantedEffect.description, "FONTIN SC")',
            GEM_BLOCK + '\t\ttooltip:AddLine(fontSizeBig, colorCodes.GEM .. desc, "FONTIN SC")',
        )
    ]


def skills_tab_steps():
    return [
        regex_sub(
            r'(local m_max = math\.max\r?\n)',
            lambda m: m.group(1) + "\n" + SKILLS_TR_HELPER + "\n",
        ),
        exact(
            '\t\t\ttooltip:AddLine(18, "^7Source: " .. colorCodes[source.rarity or "NORMAL"] .. (source.name or source.dn or "???"))',
            '\t\t\ttooltip:AddLine(18, tr("^7Source: ") .. colorCodes[source.rarity or "NORMAL"] .. (source.name or source.dn or "???"))',
        ),
        exact(
            '\t\ttooltip:AddLine(16, "^7Note: this group is disabled because it is socketed in the inactive weapon set.")',
            '\t\ttooltip:AddLine(16, tr("^7Note: this group is disabled because it is socketed in the inactive weapon set."))',
        ),
        exact(
            '\t\ttooltip:AddLine(18, "^7Source: " .. colorCodes[sourceSingle.rarity or "NORMAL"] .. sourceSingle.name)',
            '\t\ttooltip:AddLine(18, tr("^7Source: ") .. colorCodes[sourceSingle.rarity or "NORMAL"] .. sourceSingle.name)',
        ),
        # 2.69+ 才有 Config 来源分支；旧版本没有也正常。
        exact(
            '\t\ttooltip:AddLine(18, "^7Source: " .. colorCodes.NORMAL .. "Custom Modifiers")',
            '\t\ttooltip:AddLine(18, tr("^7Source: ") .. colorCodes.NORMAL .. tr("Custom Modifiers"))',
            required=False,
        ),
        exact(
            '\t\ttooltip:AddLine(16, "^7Active Skill #"..index..":")',
            '\t\ttooltip:AddLine(16, tr("^7Active Skill #")..index.."：")',
        ),
        # 2.67 有 Inactive Gems 分组；新版本可能没有。
        exact(
            '\t\t\t\ttooltip:AddLine(16, "^7Inactive Gems:")',
            '\t\t\t\ttooltip:AddLine(16, tr("^7Inactive Gems:"))',
            required=False,
        ),
        exact(
            '\t\t\t\tskillEffect.grantedEffect.name,',
            '\t\t\t\ttr(skillEffect.grantedEffect.name),',
        ),
        exact(
            '\t\t\ttooltip:AddLine(16, "^7Active Skill #" .. index .. "\'s Main Minion Skill:")',
            '\t\t\ttooltip:AddLine(16, tr("^7Active Skill #") .. index .. tr("\'s Main Minion Skill:"))',
        ),
        exact(
            '\t\t\t\tactiveEffect.grantedEffect.name,',
            '\t\t\t\ttr(activeEffect.grantedEffect.name),',
        ),
        exact(
            '\t\t\t\t(gemInstance.grantedEffect and gemInstance.grantedEffect.name) or (gemInstance.gemData and gemInstance.gemData.name) or gemInstance.nameSpec,',
            '\t\t\t\ttr((gemInstance.grantedEffect and gemInstance.grantedEffect.name) or (gemInstance.gemData and gemInstance.gemData.name) or gemInstance.nameSpec),',
        ),
        regex_sub(
            r'(displayEffect\.quality > gemInstance\.quality[^\n]*\r?\n)([ \t]*)reason(\r?\n[ \t]*\)\))',
            lambda m: f"{m.group(1)}{m.group(2)}tr(reason){m.group(3)}",
        ),
    ]


def skill_list_steps():
    return [
        regex_sub(
            r'(?m)^(function SkillListClass:GetRowValue\(column, index, socketGroup\)\r?\n)',
            lambda m: SKILL_LIST_HELPER + "\n" + m.group(1),
        ),
        exact(
            '\t\tlocal label = socketGroup.displayLabel or "?"',
            '\t\tlocal label = translateGroupLabel(socketGroup.displayLabel or "?")',
        ),
        exact(
            '\t\t\tlabel = colour .. label .. " (Disabled)"',
            '\t\t\tlabel = colour .. label .. " " .. tr("(Disabled)")',
        ),
        exact(
            '\t\t\tlocal activeLabel = disabled and " (Forced Active)" or " (Active)"',
            '\t\t\tlocal activeLabel = disabled and tr("(Forced Active)") or tr("(Active)")',
        ),
        exact(
            '\t\t\tlabel = label .. colorCodes.CUSTOM .. " (FullDPS)"',
            '\t\t\tlabel = label .. colorCodes.CUSTOM .. " " .. tr("(FullDPS)")',
        ),
    ]


# 自动更新会按 manifest 里的 SHA1 覆盖所有被汉化改过的文件；更新检查阶段直接
# 剔除这些文件，其他文件照常升级。必须把 UpdateCheck.lua 自己列入保护名单，
# 否则第一次更新就会把守卫一起删掉。
UPDATE_CHECK_GUARD = """-- 简中汉化：自动更新时跳过汉化文件，其他文件照常升级。
local ZH_MANAGED_FILES = {
	["UpdateCheck.lua"] = true,
	["Launch.lua"] = true,
	["Modules/StatDescriber.lua"] = true,
	["Classes/Tooltip.lua"] = true,
	["Classes/GemTooltip.lua"] = true,
	["Classes/SkillsTab.lua"] = true,
	["Classes/SkillListControl.lua"] = true,
	["Classes/EditControl.lua"] = true,
	["Classes/GemSelectControl.lua"] = true,
	["Classes/PassiveTreeView.lua"] = true,
	["Classes/ItemDBControl.lua"] = true,
	["Classes/TimelessJewelListControl.lua"] = true,
	["Classes/CompareBuySimilar.lua"] = true,
	["Classes/TreeTab.lua"] = true,
	["Classes/ItemsTab.lua"] = true,
	["Classes/ConfigTab.lua"] = true,
	["Modules/ConfigModBrowser.lua"] = true,
	["Modules/CovenQueenMods.lua"] = true,
	["Modules/CovenQueenPopup.lua"] = true,
	["Data/Viscera.lua"] = true,
	["SimpleGraphic.dll"] = true,
}
local function zhManagedFile(name)
	if ZH_MANAGED_FILES[name] then return true end
	if name:match("^SimpleGraphic/Fonts/") then return true end
	if name:match("%.dll$") then return true end
	return false
end
"""

UPDATE_CHECK_FILTER = """-- 简中汉化：过滤掉汉化文件，避免自动更新把中文还原成英文。
for i = #updateFiles, 1, -1 do
	if zhManagedFile(updateFiles[i].name) then
		table.remove(updateFiles, i)
	end
end
for i = #deleteFiles, 1, -1 do
	if zhManagedFile(deleteFiles[i].name) then
		table.remove(deleteFiles, i)
	end
end
"""


def update_check_steps():
    return [
        exact(
            "local updateFiles = { }",
            UPDATE_CHECK_GUARD + "local updateFiles = { }",
        ),
        exact(
            "if #updateFiles == 0 and #deleteFiles == 0 then",
            UPDATE_CHECK_FILTER + "if #updateFiles == 0 and #deleteFiles == 0 then",
        ),
    ]


PATCHES = {
    "UpdateCheck.lua": update_check_steps,
    "Launch.lua": launch_steps,
    "Modules/StatDescriber.lua": stat_describer_steps,
    "Classes/Tooltip.lua": tooltip_steps,
    "Classes/GemTooltip.lua": gem_tooltip_steps,
    "Classes/SkillsTab.lua": skills_tab_steps,
    "Classes/SkillListControl.lua": skill_list_steps,
}

# 这些文件是完整改造（而非最小补丁锚点），直接按 src 覆盖到发布版。
DIRECT_COPY = [
    "Classes/EditControl.lua",        # 输入编码归一化
    "Classes/GemSelectControl.lua",   # 宝石中文搜索
    "Classes/PassiveTreeView.lua",    # 天赋中文搜索
    "Classes/ItemDBControl.lua",      # 物品中文搜索
    "Classes/NotableDBControl.lua",   # 涂油弹窗关键天赋中文搜索
    "Classes/TimelessJewelListControl.lua",  # 永恒珠宝搜索结果 tooltip 词条翻译
    "Classes/CompareBuySimilar.lua",  # 买同款窗口汉化 + PC国服交易站链接
    "Classes/TreeTab.lua",  # 永恒珠宝搜索弹窗 PC国服交易链接
    "Classes/ItemsTab.lua",  # 变体下拉框裸名翻译 + 中文物品文本反查
    "Classes/ConfigTab.lua",  # 自定义修正框：中文词缀反查回英文再解析
    "Classes/SharedItemListControl.lua",  # 共享物品列表删除全部按钮
    "Classes/ItemListControl.lua",  # 物品列表：英文基底名与状态标记汉化
    "Modules/Common.lua",  # sanitiseText 对 UTF-8 中文保持原样，不再逐字节替换成 '?'
    "Modules/ConfigModBrowser.lua",  # 添加修正弹窗：中文搜索命中英文词缀
    "Modules/CovenQueenMods.lua",  # 巫会女王之冠：内脏基底词缀池
    "Modules/CovenQueenPopup.lua",  # 巫会女王之冠：1-4 条基底词缀选择弹窗
    "Data/Viscera.lua",  # 新增头部内脏「巫会女王之冠」条目
    "Modules/Main.lua",  # 隐藏「更新已就绪/检查更新」按钮，避免误更新覆盖汉化
]


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------

def release_version(release: Path) -> str:
    manifest = release / "manifest.xml"
    if not manifest.exists():
        return "?"
    m = re.search(r'<Version\s+number="([^"]+)"', read_text(manifest))
    return m.group(1) if m else "?"


def verify(repo: Path, release: Path) -> bool:
    log("\n=== 校验 ===")
    ok = True

    core = release / "Modules/I18n.lua"
    dict_dir = release / "Modules/I18n/zh_CN"
    if not core.exists():
        log("FAIL Modules/I18n.lua 不存在")
        ok = False
    else:
        src_core = repo / "src/Modules/I18n.lua"
        same = sha256(core) == sha256(src_core) if src_core.exists() else False
        log(f"{'OK  ' if same else 'FAIL'} I18n 核心与 src 一致")
        ok &= same

    dict_src = sorted((repo / "src/Modules/I18n/zh_CN").glob("*.lua"))
    dict_rel = sorted(dict_dir.glob("*.lua")) if dict_dir.exists() else []
    same_count = len(dict_src) == len(dict_rel)
    log(f"{'OK  ' if same_count else 'FAIL'} 词典数量: src={len(dict_src)} release={len(dict_rel)}")
    ok &= same_count
    missing = [p.name for p in dict_src if not (dict_dir / p.name).exists()]
    if missing:
        log(f"FAIL 缺失词典: {missing[:8]}")
        ok = False
    mismatch = [p.name for p in dict_src if (dict_dir / p.name).exists() and sha256(p) != sha256(dict_dir / p.name)]
    if mismatch:
        log(f"FAIL 词典内容不一致: {mismatch[:8]}")
        ok = False

    if core.exists():
        mods = re.findall(r'DICT_PREFIX \.\. "([^"]+)"', read_text(core))
        missing_mods = [m for m in mods if not (dict_dir / (m + ".lua")).exists()]
        mod_ok = not missing_mods and len(mods) == len(dict_src)
        log(f"{'OK  ' if mod_ok else 'FAIL'} DICT_MODULES {len(mods)} 项全部存在")
        ok &= mod_ok

    for rel, name in SENTINELS.items():
        p = release / rel
        has = p.exists() and f"-- {MARK}: {name}" in read_text(p)
        log(f"{'OK  ' if has else 'FAIL'} 补丁标记: {rel}")
        ok &= has

    # 增量升级块：旧哨兵存在时 apply_patch 会跳过，需单独校验新逻辑是否已补上。
    tooltip_rel = release / "Classes/Tooltip.lua"
    tt_text = read_text(tooltip_rel) if tooltip_rel.exists() else ""
    merge_ok = "IsMergeContinuation" in tt_text
    log(f"{'OK  ' if merge_ok else 'FAIL'} 跨行合并块: Classes/Tooltip.lua")
    ok &= merge_ok
    # 长行必须在 WrapString 拆行前翻译，否则 hook 只看到残缺子串。
    wrap_ok = "WrapString 会把长行拆成子串" in tt_text and TOOLTIP_TR_OLD not in tt_text
    log(f"{'OK  ' if wrap_ok else 'FAIL'} 拆行前翻译: Classes/Tooltip.lua")
    ok &= wrap_ok

    for rel in DIRECT_COPY:
        p = release / rel
        src = repo / "src" / rel
        same = p.exists() and src.exists() and sha256(p) == sha256(src)
        log(f"{'OK  ' if same else 'FAIL'} 直接复制: {rel}")
        ok &= same

    uc_text = read_text(release / "UpdateCheck.lua") if (release / "UpdateCheck.lua").exists() else ""
    for rel_guard in ["Classes/TreeTab.lua", "Classes/ItemsTab.lua", "Classes/ConfigTab.lua",
                      "Modules/ConfigModBrowser.lua", "Modules/CovenQueenMods.lua",
                      "Modules/CovenQueenPopup.lua", "Data/Viscera.lua"]:
        guard_ok = ('\t["%s"] = true,' % rel_guard) in uc_text
        log(f"{'OK  ' if guard_ok else 'FAIL'} 更新保护: {rel_guard}")
        ok &= guard_ok

    release_dll = release / "SimpleGraphic.dll"
    runtime_dll = repo / "runtime/SimpleGraphic.dll"
    dll_ok = release_dll.exists() and runtime_dll.exists() and sha256(release_dll) == sha256(runtime_dll)
    log(f"{'OK  ' if dll_ok else 'FAIL'} 补丁版 SimpleGraphic.dll")
    ok &= dll_ok

    src_fonts = repo / "runtime/SimpleGraphic/Fonts"
    dst_fonts = release / "SimpleGraphic/Fonts"
    if src_fonts.is_dir() and dst_fonts.is_dir():
        src_files = {p.relative_to(src_dir := src_fonts).as_posix(): sha256(p) for p in src_fonts.rglob("*") if p.is_file()}
        dst_files = {p.relative_to(dst_fonts).as_posix(): sha256(p) for p in dst_fonts.rglob("*") if p.is_file()}
        font_ok = src_files == dst_files
        log(f"{'OK  ' if font_ok else 'FAIL'} 中文字体文件: {len(src_files)} / {len(dst_files)}")
        ok &= font_ok
    else:
        log("FAIL 字体目录不存在")
        ok = False

    # Lua 语法校验（lupa 可用时）
    try:
        from lupa import LuaRuntime  # type: ignore
        # Modules/Main.lua 含 for 循环变量重新赋值（LuaJIT 允许，但 luac 静态检查误报），排除。
        lua_files = [release / rel for rel in list(SENTINELS) + DIRECT_COPY if rel != "Modules/Main.lua"] + [core] + dict_rel
        lua = LuaRuntime()
        bad = []
        for p in lua_files:
            if not p.exists():
                continue
            text = read_text(p)
            if text.startswith("#"):
                text = text.split("\n", 1)[1] if "\n" in text else ""
            # 上游 CompareBuySimilar.lua 含 LuaJIT 扩展写法 "expr?.:lower()"；
            # lupa(Lua 5.4) 无法解析，仅校验时归一化，不改动发布文件本体。
            if p.name == "CompareBuySimilar.lua":
                text = text.replace(")?.:lower()", "):lower()")
                # LuaJIT 扩展复合赋值 "x ..= y" -> "x = x .. y"（仅校验用）
                import re as _re
                text = _re.sub(r'(\b[\w.]+)\s*\.\.=\s*([^\n]+)', r'\1 = \1 .. \2', text)
            try:
                lua.compile(text, name=str(p.relative_to(release)))
            except Exception as e:  # noqa: BLE001
                bad.append((p.name, str(e).splitlines()[0]))
        if bad:
            log(f"FAIL Lua 语法: {bad[:5]}")
            ok = False
        else:
            log(f"OK   Lua 语法: {len(lua_files)} 个文件通过")
    except ImportError:
        log("WARN 未安装 lupa，跳过 Lua 语法校验")

    final_check = repo / "tools/final_check.py"
    if final_check.exists() and not DRY_RUN:
        try:
            r = subprocess.run(
                [sys.executable, str(final_check)],
                cwd=repo,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            tail = (r.stdout or "").strip().splitlines()[-4:]
            for line in tail:
                log("     " + line)
            if r.returncode != 0:
                log("WARN final_check.py 返回非零，请检查缺字")
        except Exception as e:  # noqa: BLE001
            log(f"WARN final_check.py 执行失败: {e}")

    log("=== 校验结束 ===")
    return ok


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main() -> int:
    global DRY_RUN
    parser = argparse.ArgumentParser(description="同步简中汉化到 PoB 发布目录（可重复执行）")
    parser.add_argument("--repo", help="项目根目录，默认取脚本上一级目录")
    parser.add_argument("--release", help="发布目录，默认自动发现唯一 PathOfBuildingCommunity* 目录")
    parser.add_argument("--dry-run", action="store_true", help="只报告将做什么，不写文件")
    parser.add_argument("--check-only", action="store_true", help="只校验当前状态，不修改任何文件")
    args = parser.parse_args()

    DRY_RUN = args.dry_run
    repo = Path(args.repo).resolve() if args.repo else Path(__file__).resolve().parent.parent
    release = Path(args.release).resolve() if args.release else find_release_dir(repo)

    log(f"项目根目录: {repo}")
    log(f"发布目录  : {release}")
    log(f"发布版本  : {release_version(release)}")
    if DRY_RUN:
        log("模式      : dry-run（不写文件）")
    if args.check_only:
        return 0 if verify(repo, release) else 1

    backup = Backup(release)
    changed = 0

    # 1) 词典与核心
    changed += copy_if_changed(
        repo / "src/Modules/I18n.lua",
        release / "Modules/I18n.lua",
        backup,
        "I18n 核心",
    )
    changed += sync_tree(
        repo / "src/Modules/I18n/zh_CN",
        release / "Modules/I18n/zh_CN",
        backup,
        "I18n 词典",
    )

    # 1b) 完整改造的 Lua 文件（非锚点补丁）
    for rel in DIRECT_COPY:
        changed += copy_if_changed(repo / "src" / rel, release / rel, backup, f"Lua {rel}")

    # 2) Lua 最小补丁
    for rel, make_steps in PATCHES.items():
        p = release / rel
        if not p.exists():
            raise FileNotFoundError(f"发布目录缺少待补丁文件: {rel}")
        try:
            if apply_patch(p, rel, make_steps(), backup):
                changed += 1
        except PatchError as e:
            log(f"ERROR {e}")
            return 2

    # 2b) 增量升级：旧补丁已有哨兵、缺少新增逻辑的场景（如 Tooltip 跨行合并块）。
    #     哨兵存在时 apply_patch 会跳过，这里按锚点补上新增块，且幂等。
    tooltip_path = release / "Classes/Tooltip.lua"
    if tooltip_path.exists():
        tt = read_text(tooltip_path)
        if "IsMergeContinuation" not in tt and TOOLTIP_OLD_ANCHOR in tt:
            tt_upgraded = tt.replace(TOOLTIP_OLD_ANCHOR, "\tif text then\n" + TOOLTIP_MERGE_BLOCK + "\t\t-- 含换行的文本会被拆成单行分别绘制，整句词典 key 无法命中；先翻译整串。", 1)
            if tt_upgraded != tt:
                if DRY_RUN:
                    log("[dry-run] 将升级 Tooltip 跨行合并块")
                else:
                    backup.add(Path("Classes/Tooltip.lua"))
                    write_text(tooltip_path, tt_upgraded)
                    log("[升级] Classes/Tooltip.lua 跨行合并块")
                changed += 1
                tt = tt_upgraded
        # 旧翻译块只处理含 \n 的文本，长行拆行后翻译失效；升级为无条件先翻译。
        if TOOLTIP_TR_OLD in tt:
            tt_upgraded = tt.replace(TOOLTIP_TR_OLD, TOOLTIP_TR_NEW, 1)
            if tt_upgraded != tt:
                if DRY_RUN:
                    log("[dry-run] 将升级 Tooltip 整行翻译块")
                else:
                    backup.add(Path("Classes/Tooltip.lua"))
                    write_text(tooltip_path, tt_upgraded)
                    log("[升级] Classes/Tooltip.lua 整行翻译块（拆行前翻译）")
                changed += 1

    # 2c) 增量升级 UpdateCheck.lua 的汉化文件保护名单。
    #     旧补丁已有哨兵会让 apply_patch 跳过，因此这里按锚点补行，且幂等。
    update_check_path = release / "UpdateCheck.lua"
    if update_check_path.exists():
        uc = read_text(update_check_path)
        extra_guards = [
            "Classes/TreeTab.lua",
            "Classes/ItemsTab.lua",
            "Classes/ConfigTab.lua",
            "Classes/ItemListControl.lua",
            "Classes/SharedItemListControl.lua",
            "Modules/Common.lua",
            "Modules/ConfigModBrowser.lua",
            "Modules/CovenQueenMods.lua",
            "Modules/CovenQueenPopup.lua",
            "Data/Viscera.lua",
        ]
        anchor = '\t["Classes/CompareBuySimilar.lua"] = true,\n'
        additions = ""
        for rel_guard in extra_guards:
            guard_line = '\t["%s"] = true,\n' % rel_guard
            if guard_line not in uc and guard_line not in additions:
                additions += guard_line
        if additions and anchor in uc:
            uc_upgraded = uc.replace(anchor, anchor + additions, 1)
            if DRY_RUN:
                log("[dry-run] 将升级 UpdateCheck.lua 保护名单（%d 项）" % len(extra_guards))
            else:
                backup.add(Path("UpdateCheck.lua"))
                write_text(update_check_path, uc_upgraded)
                log("[升级] UpdateCheck.lua 保护名单补齐 %d 项" % len(additions.splitlines()))
            changed += 1
            uc = uc_upgraded

    # 2d) 增量升级 Launch.lua：禁用自动更新检查（旧补丁已有哨兵会跳过 apply_patch）。
    launch_path = release / "Launch.lua"
    if launch_path.exists():
        lt = read_text(launch_path)
        upgraded = lt
        for old, new in LAUNCH_DISABLE_UPDATE_STEPS:
            if old in upgraded and new not in upgraded:
                upgraded = upgraded.replace(old, new, 1)
        if upgraded != lt:
            if DRY_RUN:
                log("[dry-run] 将升级 Launch.lua 禁用自动更新检查")
            else:
                backup.add(Path("Launch.lua"))
                write_text(launch_path, upgraded)
                log("[升级] Launch.lua 禁用自动更新检查")
            changed += 1

    # 3) 补丁版引擎 + 依赖 DLL + 中文字体
    for dll in sorted((repo / "runtime").glob("*.dll")):
        if copy_if_changed(dll, release / dll.name, backup, f"运行时 {dll.name}"):
            changed += 1
    changed += sync_tree(
        repo / "runtime/SimpleGraphic/Fonts",
        release / "SimpleGraphic/Fonts",
        backup,
        "中文字体",
    )

    backup.finish()
    log(f"\n本次变更项: {changed}")
    if changed == 0:
        log("已是最新，无需修改。")
    if DRY_RUN:
        log("dry-run 结束，未修改任何文件；跳过校验。")
        return 0

    ok = verify(repo, release)
    if ok and not DRY_RUN:
        log("\n完成。请重启发布目录中的 Path of Building.exe（非开发模式无 F5 热重载）。")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
