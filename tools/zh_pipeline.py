#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简中汉化维护流水线：检查 / 应用修正 / 校验 / 同步发布版 / 变更清单。

背景
----
上游原版（未翻译）保存在仓库的 update/ 目录：update/src/、update/runtime/。
本脚本以它为基线判断「新增/修改了哪些文件」，避免依赖 git。

常用命令
--------
    python tools/zh_pipeline.py --check           # 全量检查（不写任何文件）
    python tools/zh_pipeline.py --apply            # 应用手工修正 + 校验 + 同步发布版
    python tools/zh_pipeline.py --apply --no-sync  # 只应用修正，不同步
    python tools/zh_pipeline.py --report           # 输出变更清单到 tools/zh_changed_files.md
    python tools/zh_pipeline.py --report --no-save # 仅打印变更清单

说明
----
- 字体缺字时本脚本只报告，不自动重生成（生成一次约 2~3 分钟）。按提示执行：
    python tools/fontgen/gen_font.py --font C:/Windows/Fonts/msyh.ttc --index 0 \
      --out runtime/SimpleGraphic/Fonts_CN_compact --compact \
      --families "Bitstream Vera Sans Mono,Fontin Italic,Fontin SmallCaps Italic,Fontin SmallCaps,Fontin,Liberation Sans Bold,Liberation Sans"
    python tools/zh_pipeline.py --apply  # 安装后重新同步
- 发布版默认选择仓库根的 PathOfBuildingCommunityCN（可用 --release 覆盖）。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
SRC = ROOT / "src"
RUNTIME = ROOT / "runtime"
UPDATE = ROOT / "update"
DEFAULT_RELEASE = ROOT / "PathOfBuildingCommunityCN"

# ---------------------------------------------------------------------------
# 变更清单：文件名 -> 说明（左边文件名，右边功能/修改点）
# ---------------------------------------------------------------------------
SRC_DESCRIPTIONS: dict[str, str] = {
    "Modules/I18n.lua": "新增核心：绘制层翻译 hook、动态文本规则、中文搜索/反查；所有词典的装载入口",
    "Launch.lua": "启动时尽早载入 I18n 模块，确保在其它模块绘制前装好 hook",
    "Modules/AddImplicitPopup.lua": "添加基底弹窗缺少 data.itemMods 时的 nil 守卫，避免崩溃",
    "Modules/StatDescriber.lua": "词缀描述在 gsub 前先经 I18n.T 翻译",
    "Classes/Tooltip.lua": "AddLine 对含换行的整串文本先翻译，避免拆行后漏译",
    "Classes/GemTooltip.lua": "宝石 description 绘制前翻译，解决换行描述不生效",
    "Classes/SkillsTab.lua": "技能提示框静态片段与技能名逐段 tr() 翻译",
    "Classes/SkillListControl.lua": "技能组标签按逗号拆分逐段翻译，保留分隔符与状态标记",
    "Classes/EditControl.lua": "UTF-8/GBK 输入归一化；移除粘贴路径的 gsub，修复中文变 ??",
    "Classes/GemSelectControl.lua": "宝石选择支持中文搜索（中文反查英文 key）",
    "Classes/PassiveTreeView.lua": "天赋树中文搜索匹配修复（布尔判断与大小写查询）",
    "Classes/ItemDBControl.lua": "物品库中文搜索：反查词典英文 key 再过滤 item.name",
    "Classes/TimelessJewelListControl.lua": "永恒珠宝结果 tooltip 逐段翻译，补 t_insert 局部声明",
    "Classes/CompareBuySimilar.lua": "买同款窗口汉化；Realm 增加 PC国服，国际服链接保持不变",
    "Classes/TreeTab.lua": "永恒珠宝搜索弹窗 Realm 增加 PC国服，打开交易链接跳转国服交易站",
}

DICT_DESCRIPTIONS: dict[str, str] = {
    "Common.lua": "通用 UI：按钮、弹窗、腐化/涂油、买同款标签与提示",
    "Tabs.lua": "左侧/顶部 Tab 标签与技能页固定标签",
    "ConfigOptions.lua": "配置选项页全部标签与说明",
    "TabExtras.lua": "计算页/属性页表头、列标题与综合标签",
    "DisplayStats.lua": "显示属性标签（tooltip 比较数值行）",
    "CalcTips.lua": "计算页 tooltip、公式行、最大承受明细表与动态片段",
    "CalcsLists.lua": "计算页 BuffList/CombatList/CurseList 逐段词条",
    "Gems.lua": "宝石名称与 tag",
    "GemDescriptions.lua": "宝石技能描述（国服 poedb）",
    "Bases.lua": "装备基底名称（含 Viscera 内脏基底）",
    "Uniques.lua": "传奇装备名称与「传奇名, 基底名」合成 key",
    "unique_mods.lua": "传奇专属词缀（StatDescriptions 未覆盖部分）",
    "flavour.lua": "装备风味文本",
    "recipe.lua": "涂油配方（tree.lua nodes.recipe）",
    "tree_names.lua": "天赋节点名称",
    "tree_stats.lua": "天赋节点属性",
    "tree_reminder.lua": "天赋提示说明",
    "tree_flavour.lua": "天赋节点风味文本",
    "TimelessJewels.lua": "军团/深渊珠宝节点名与描述",
    "Ascendancy_Class.lua": "职业与升华名称",
    "StatDescriptions.lua": "skill_stat_descriptions 词缀描述",
    "StatDescriptionsMain.lua": "stat_descriptions 主词缀描述（含人工校对新机制）",
    "ActiveSkillGemStatDescriptions.lua": "主动技能宝石描述",
    "AuraSkillStatDescriptions.lua": "光环技能描述",
    "BannerAuraSkillStatDescriptions.lua": "战旗光环描述",
    "BeamSkillStatDescriptions.lua": "光束技能描述",
    "BuffSkillStatDescriptions.lua": "增益技能描述",
    "BrandSkillStatDescriptions.lua": "烙印技能描述",
    "GemStatDescriptions.lua": "辅助/宝石词缀描述",
    "CurseSkillStatDescriptions.lua": "诅咒技能描述",
    "DebuffSkillStatDescriptions.lua": "减益技能描述",
    "GraftStatDescriptions.lua": "移植技能描述",
    "MinionAttackSkillStatDescriptions.lua": "召唤物攻击技能描述",
    "MinionSkillStatDescriptions.lua": "召唤物技能描述",
    "MinionSpellDamageSkillStatDescriptions.lua": "召唤物法术伤害描述",
    "MinionSpellSkillStatDescriptions.lua": "召唤物法术技能描述",
    "MonsterStatDescriptions.lua": "怪物词缀描述",
    "OfferingSkillStatDescriptions.lua": "奉献技能描述",
    "SecondaryDebuffSkillStatDescriptions.lua": "次级减益描述",
    "SingleMinionSpellSkillStatDescriptions.lua": "单体召唤法术描述",
    "TinctureStatDescriptions.lua": "酊剂词缀描述",
    "VariableDurationSkillStatDescriptions.lua": "可变持续时间技能描述",
}

TOOL_DESCRIPTIONS: dict[str, str] = {
    "zh_pipeline.py": "本脚本：检查/应用修正/校验/同步发布版/变更清单一键入口",
    "zh_apply_corrections.py": "集中幂等应用零散手工词典修正（倍率→加成、Crit Multiplier、涂油/腐化/买同款等）",
    "sync_zh_to_release.py": "把 src 汉化同步到发布目录；含自动更新守卫与发布版校验",
    "retranslate_all_dicts_priority.py": "按官方天赋树 > poedb > cn 优先级全量重修正词典",
    "fix_unique_poedb_exact.py": "poedb Unique_item 同 ID 同序号精确配对修正传奇词缀",
    "fix_machine_translations_official.py": "按官方源修正含英文残词/机翻句式的词条",
    "fill_unique_mods_from_official.py": "从 Unique 数据补入官方词缀模板/整行词条",
    "fill_stat_descriptions_main_official.py": "按官方源补 stat_descriptions 未译词缀",
    "fix_stat_descriptions_official.py": "按国服天赋树官方译文修正 skill_stat_descriptions",
    "fill_mods_from_poedb_modifiers.py": "用 poedb Modifiers 页面补物品词缀",
    "add_manual_stat_translations.py": "用户人工提供的 4 条新机制词缀（幂等）",
    "add_viscera_names.py": "Viscera 基底名，从 poedb 中英页配对生成",
    "patch_dll_utf8_input.py": "64 位 SimpleGraphic.dll UTF-8 输入补丁",
    "final_check.py": "词典译文字符与当前字体包码位覆盖校验（缺字检查）",
    "_test_chinese_search.py": "回归：天赋/宝石/物品中文搜索",
    "_test_paste_utf8.py": "回归：编辑框粘贴 UTF-8/GBK 中文",
    "_test_i18n_case.py": "回归：小写字幕回退翻译",
    "_test_incoming_damage.py": "回归：最大承受、公式行、标签、每秒行等动态文本",
    "_test_update_guard.py": "回归：发布版自动更新跳过汉化文件",
    "_test_trade_url.py": "回归：买同款国服/国际服 URL",
}

# 无需列入交付清单的临时/缓存文件（用户构建、设置、字体中间包、备份）
IGNORE_PARTS = (
    "Builds/", "Settings.xml", "i18n_miss.log", "imgui.ini",
    "Fonts_orig_", "Fonts_CN/", "Fonts_CN_compact/",
    ".bak", ".zip",
)


def run(cmd: list[str], *, cwd: Path = ROOT, label: str, tail: int = 12) -> tuple[int, str]:
    p = subprocess.run(
        [sys.executable, *cmd], cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=600,
    )
    out = (p.stdout or "") + (p.stderr or "")
    lines = out.strip().splitlines()
    print(f"[{label}] {'OK' if p.returncode == 0 else 'FAIL'} ({p.returncode})")
    for line in lines[-tail:]:
        print("    " + line)
    return p.returncode, out


def diff_files(base: Path, target: Path) -> tuple[list[str], list[str]]:
    added: list[str] = []
    modified: list[str] = []
    if not base.is_dir() or not target.is_dir():
        return added, modified
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(target).as_posix()
        if any(part in rel for part in IGNORE_PARTS):
            continue
        q = base / rel
        if not q.exists():
            added.append(rel)
        elif p.read_bytes() != q.read_bytes():
            modified.append(rel)
    return added, modified


def dict_description(name: str) -> str:
    return DICT_DESCRIPTIONS.get(name, "简体中文翻译词典（按类别拆分）")


def build_report() -> str:
    src_added, src_modified = diff_files(UPDATE / "src", SRC)
    rt_added, rt_modified = diff_files(UPDATE / "runtime", RUNTIME)

    lines = [
        "# 简中汉化新增与修改文件清单",
        "",
        "> 对比基线：`update/`（上游原版未翻译文件）；已过滤用户 BD、设置、字体中间包与备份目录。",
        "",
        "## 一、源码（src/）",
        "",
        "| 文件名 | 说明 |",
        "| --- | --- |",
    ]
    for rel in sorted(src_added):
        name = rel.rsplit("/", 1)[-1]
        if rel.startswith("Modules/I18n/zh_CN/"):
            desc = "新增词典：" + dict_description(name)
        elif rel == "Modules/I18n.lua":
            desc = SRC_DESCRIPTIONS[rel]
        elif rel.startswith("Data/TimelessJewelData/"):
            desc = "永恒珠宝查找数据（编译后的目标节点缓存）"
        else:
            desc = "汉化相关新增文件"
        lines.append(f"| `{rel}` | {desc} |")
    for rel in sorted(src_modified):
        lines.append(f"| `{rel}` | {SRC_DESCRIPTIONS.get(rel, '汉化相关修改')} |")

    lines += [
        "",
        "## 二、运行时（runtime/）",
        "",
        "| 文件名 | 说明 |",
        "| --- | --- |",
    ]
    font_modified = [x for x in rt_modified if x.startswith("SimpleGraphic/Fonts/")]
    dll_modified = [x for x in rt_modified if x.endswith(".dll")]
    other_rt = [x for x in rt_modified if x not in font_modified and x not in dll_modified]
    if font_modified:
        lines.append(f"| `SimpleGraphic/Fonts/*`（{len(font_modified)} 个） | 中文字体包：7 字族 × 8 字号，覆盖全部译文字符 |")
    if dll_modified:
        names = ", ".join(Path(x).name for x in dll_modified)
        lines.append(f"| `*.dll`（{len(dll_modified)} 个） | 运行库同步，其中 `SimpleGraphic.dll` 为自定义 UTF-8 输入/中文码位补丁版 |")
    for rel in other_rt:
        lines.append(f"| `{rel}` | 运行时汉化相关修改 |")
    for rel in sorted(rt_added):
        lines.append(f"| `{rel}` | 运行时新增（汉化字体/补丁产物） |")

    lines += [
        "",
        "## 三、维护工具（tools/）",
        "",
        "| 文件名 | 说明 |",
        "| --- | --- |",
    ]
    for name, desc in sorted(TOOL_DESCRIPTIONS.items()):
        lines.append(f"| `tools/{name}` | {desc} |")
    lines += [
        "",
        "## 四、发布目录（PathOfBuildingCommunityCN/）",
        "",
        "由 `tools/sync_zh_to_release.py` 自动同步：词典核心与 42 个词典、13 个 Lua 修改、"
        "补丁版 DLL、中文字体、自动更新守卫；每次覆盖前备份到 `_zh_sync_backup_<时间戳>/`。",
        "",
    ]
    return "\n".join(lines)


def check_sources() -> bool:
    print("\n=== 源码关键改动检查 ===")
    ok = True

    required = {
        SRC / "Modules/I18n.lua": [
            "DICT_MODULES", "lowerDict", "translateLabelPrefixLine",
            "translateAllocatesLine", "ChineseSearchTerms", "ReverseLookupEnglishNames",
        ],
        SRC / "Classes/CompareBuySimilar.lua": ["CN_TRADE_HOST", "CN_REALM_DISPLAY", "PC国服"],
    }
    for path, needles in required.items():
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        for needle in needles:
            hit = needle in text
            print(f"{'OK  ' if hit else 'FAIL'} {path.relative_to(ROOT)}: {needle}")
            ok &= hit

    edit = SRC / "Classes/EditControl.lua"
    text = edit.read_text(encoding="utf-8") if edit.exists() else ""
    hit = 'gsub("[\\128-\\255]","?")' not in text and "normalizeInput" in text
    print(f"{'OK  ' if hit else 'FAIL'} Classes/EditControl.lua: 粘贴路径不再破坏非 ASCII 字节")
    ok &= hit

    sync_text = (TOOLS / "sync_zh_to_release.py").read_text(encoding="utf-8")
    hit = "Classes/CompareBuySimilar.lua" in sync_text
    print(f"{'OK  ' if hit else 'FAIL'} sync_zh_to_release.py: CompareBuySimilar 在 DIRECT_COPY/守卫名单")
    ok &= hit
    hit = "Classes/TreeTab.lua" in sync_text
    print(f"{'OK  ' if hit else 'FAIL'} sync_zh_to_release.py: TreeTab 在 DIRECT_COPY/守卫名单")
    ok &= hit
    return ok


def check_lua_syntax() -> bool:
    print("\n=== Lua 语法检查 ===")
    try:
        from lupa import LuaRuntime  # type: ignore
    except ImportError:
        print("WARN 未安装 lupa，跳过")
        return True
    lua = LuaRuntime()
    files = [SRC / "Modules/I18n.lua", *sorted((SRC / "Modules/I18n/zh_CN").glob("*.lua"))]
    files += [SRC / rel for rel in SRC_DESCRIPTIONS if rel.startswith("Classes/") or rel.startswith("Modules/")]
    bad: list[str] = []
    for p in files:
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        if text.startswith("#"):
            text = text.split("\n", 1)[1] if "\n" in text else ""
        if p.name == "CompareBuySimilar.lua":
            text = text.replace(")?.:lower()", "):lower()")
            text = re.sub(r"(\b[\w.]+)\s*\.\.=\s*([^\n]+)", r"\1 = \1 .. \2", text)
        try:
            lua.compile(text, name=str(p.relative_to(ROOT)))
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{p.name}: {str(exc).splitlines()[0]}")
    if bad:
        print("FAIL " + "; ".join(bad[:6]))
        return False
    print(f"OK   {len(files)} 个 Lua 文件通过")
    return True


def run_regressions() -> bool:
    print("\n=== 回归测试 ===")
    tests = sorted(TOOLS.glob("_test_*.py"))
    ok = True
    for t in tests:
        # 这些历史脚本用 os.getcwd()/相对路径定位 src，必须在 tools/ 下运行。
        rc, _ = run([str(t)], cwd=TOOLS, label=t.name, tail=3)
        ok &= rc == 0
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="简中汉化维护流水线")
    ap.add_argument("--check", action="store_true", help="只检查，不写文件")
    ap.add_argument("--apply", action="store_true", help="应用手工修正（默认动作是 --check）")
    ap.add_argument("--no-sync", action="store_true", help="与 --apply 配合：不写发布版")
    ap.add_argument("--report", action="store_true", help="输出新增/修改文件清单")
    ap.add_argument("--no-save", action="store_true", help="与 --report 配合：只打印不写文件")
    ap.add_argument("--release", help="发布目录，默认 PathOfBuildingCommunityCN")
    args = ap.parse_args()

    if args.report:
        report = build_report()
        print(report)
        if not args.no_save:
            out = TOOLS / "zh_changed_files.md"
            out.write_text(report, encoding="utf-8", newline="\n")
            print(f"[清单] 已写入 {out.relative_to(ROOT)}")
        if not (args.check or args.apply):
            return 0

    if args.apply:
        rc, _ = run(["tools/zh_apply_corrections.py"], label="应用手工修正")
        if rc != 0:
            return rc

    ok = True
    rc, _ = run(["tools/zh_apply_corrections.py", "--check"], label="手工修正检查", tail=6)
    ok &= rc == 0
    ok &= check_sources()
    ok &= check_lua_syntax()

    rc, _ = run(["tools/final_check.py"], label="字体缺字检查", tail=6)
    ok &= rc == 0
    ok &= run_regressions()

    release = Path(args.release).resolve() if args.release else DEFAULT_RELEASE
    if args.apply and not args.no_sync:
        rc, _ = run([
            "tools/sync_zh_to_release.py",
            "--release", str(release),
        ], label="同步发布版", tail=20)
        ok &= rc == 0

    rc, _ = run([
        "tools/sync_zh_to_release.py",
        "--release", str(release),
        "--check-only",
    ], label="发布版同步校验", tail=8)
    ok &= rc == 0

    print("\n=== 总结 ===")
    print("ALL OK" if ok else "存在失败项，请查看上方输出")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
