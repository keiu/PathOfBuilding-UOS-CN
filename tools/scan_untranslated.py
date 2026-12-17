"""扫描 src/Modules/I18n/zh_CN 所有词典，列出未翻译与部分未翻译条目。

用法: python tools/scan_untranslated.py [--json out.json] [--md out.md]
分类:
  A 完全未译   - 译文与原文相同且不是术语/占位符，或译文无中文且不是术语
  B 部分未译   - 译文含中文但残留英文单词（已排除术语白名单）
  C 术语保留   - 仅残留白名单术语（DPS/ES/UI/buff 等），供复核，不算漏译
"""
import argparse
import collections
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT_DIR = os.path.join(ROOT, 'src', 'Modules', 'I18n', 'zh_CN')
PAT = re.compile(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*"((?:[^"\\]|\\.)*)"', re.M)

# 允许保留的术语/缩写/按键名（不视为漏译）
KEEP = set('''
DPS DNT ES PVP PvP pvp PoB BD Ctrl Shift JSON PvE FPS API URL ID UI BOSS Boss boss
buff BUFF DoT EE hitbox FullDPS PC ms NPC ASCII CWDT KF Tvalue ctrl-m Maxroll MCM
Duelist Marauder Ranger Scion Shadow Templar Witch
'''.split())

# 结构性 key：纯占位符/颜色码/单字母/符号，不算漏译
STRUCT = re.compile(r'^[\s\{\}\d\^xA-Fa-fXxPC]*$', re.I)

def clean_for_words(s):
    s = re.sub(r'\^x[0-9A-Fa-f]{6}', '', s)
    s = re.sub(r'\{[^}]*\}', '', s)
    s = re.sub(r'\[[^\]]*\]', '', s)
    return s

def unescape(s):
    return s.replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')

def split_rows(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    return [(unescape(k), unescape(v)) for k, v in PAT.findall(text)]

def words_of(value):
    return re.findall(r"[A-Za-z][A-Za-z'\-]{1,}", clean_for_words(value))

def classify(key, value):
    # 结构性 key 直接跳过（如 {0}、^1X、X、空串）
    if not key or STRUCT.match(key):
        return None, []
    has_cn = bool(re.search(r'[\u4e00-\u9fff]', value))
    if not has_cn:
        # 译文无中文：若 key 本身是术语（DPS/PC/Maxroll 等）则归 C，否则 A
        if key.strip() in KEEP or key.strip().upper() in KEEP:
            return 'C', [key]
        return 'A', []
    words = words_of(value)
    leftover = sorted(set(w for w in words if w not in KEEP))
    if not leftover:
        keep_left = sorted(set(w for w in words if w in KEEP))
        return ('C', keep_left) if keep_left else (None, [])
    return 'B', leftover

def main():
    groups = {'A': [], 'B': [], 'C': []}
    for path in sorted(glob.glob(os.path.join(DICT_DIR, '*.lua'))):
        name = os.path.basename(path)
        for key, value in split_rows(path):
            cat, words = classify(key, value)
            if cat is None:
                continue
            groups[cat].append(dict(file=name, key=key, value=value, words=words))
    print('A 完全未译: %d   B 部分未译: %d   C 术语保留: %d' % (
        len(groups['A']), len(groups['B']), len(groups['C'])))
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', default='')
    ap.add_argument('--md', default='')
    ap.add_argument('--max', type=int, default=20)
    args = ap.parse_args()
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(groups, f, ensure_ascii=False, indent=1)
        print('JSON ->', args.json)
    if args.md:
        with open(args.md, 'w', encoding='utf-8') as f:
            f.write('# I18n 词典未翻译排查报告\n\n')
            f.write('扫描范围：`src/Modules/I18n/zh_CN/*.lua`（42 个词典，约 3.9 万条）\n\n')
            f.write('- **A 完全未译**：%d 条（译文与原文相同，或译文无中文）\n' % len(groups['A']))
            f.write('- **B 部分未译**：%d 条（译文含中文但残留英文单词；已排除术语白名单）\n' % len(groups['B']))
            f.write('- **C 术语保留**：%d 条（仅残留 DPS/ES/buff/UI 等术语，属正常保留，供复核）\n\n' % len(groups['C']))
            f.write('> 说明：`Vaal`、`Kaom`、`Einhar`、`Orb of Transmutation` 等游戏专名/货币名若残留在译文中，'
                    '会列入 B 类，因为它们在国服有官方译名，仍属未翻译。\n\n')
            titles = {'A': 'A. 完全未译', 'B': 'B. 部分未译（含残留英文单词）', 'C': 'C. 术语保留（白名单）'}
            for cat in 'ABC':
                f.write('## %s（%d 条）\n\n' % (titles[cat], len(groups[cat])))
                f.write('| 文件 | 原文 key | 译文 value | 残留词 |\n|---|---|---|---|\n')
                for r in groups[cat]:
                    def esc(x):
                        return x.replace('|', '\\|').replace('\n', '\\n').replace('<', '&lt;')
                    f.write('| %s | `%s` | `%s` | %s |\n' % (
                        r['file'], esc(r['key']), esc(r['value']), ', '.join(r['words'])))
                f.write('\n')
            # 按残留词分组索引，便于批量修
            f.write('## B 类残留词索引（按出现次数降序）\n\n')
            f.write('| 残留词 | 次数 | 示例文件 |\n|---|---|---|\n')
            wc = collections.Counter()
            wf = {}
            for r in groups['B']:
                for w in r['words']:
                    wc[w] += 1
                    wf.setdefault(w, r['file'])
            for w, n in wc.most_common():
                f.write('| %s | %d | %s |\n' % (w, n, wf[w]))
        print('Markdown ->', args.md)
    for cat in 'ABC':
        print('\n=== %s (show %d/%d) ===' % (cat, min(args.max, len(groups[cat])), len(groups[cat])))
        for r in groups[cat][:args.max]:
            print('  [%s] %s | %s | %s' % (r['file'], r['key'][:60], r['value'][:60], ','.join(r['words'])))

if __name__ == '__main__':
    main()
