#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 SimpleGraphic.dll 打补丁：让 KE_CHAR 的 Unicode codepoint 以 UTF-8 传给 Lua。

上游 ui_main.cpp 的 CallKeyHandler() 对 key >= 128 调用 NameForKey()，
而 NameForKey() 对未命名字符直接返回字符串 "?"。中文 IME 输入因此全部变成 "?"。

2.69.0 的 DLL 里编译器把 NameForKey 的循环**内联进 CallKeyHandler**，
独立函数 0x1800e6870 没有任何调用点，所以只补独立函数是无效的。
必须同时补两处 fallback：

  1) 独立 NameForKey+0x2c = 0x1800e689c
     48 8d 05 b9 ca 14 00  ->  call rel32 <cave> ; nop ; nop
  2) 内联 CallKeyHandler   = 0x1800e5a49
     48 8d 15 0c d9 14 00  ->  mov edx, ebx      ; call rel32 <cave>
     （此处 key 在 ebx，edx 已被循环清零，所以要先 mov edx,ebx）

code cave 把 edx 里的 codepoint 编码成 UTF-8，写入静态缓冲，并把缓冲区指针同时放在
rax / rdx 返回（内联点下一条指令就用 rdx 调 lua_pushstring）。

用法：
  python tools/patch_dll_utf8_input.py --check
  python tools/patch_dll_utf8_input.py            # 原地打补丁（两处都已处理则跳过）
"""
from __future__ import annotations

import argparse
import shutil
import struct
from pathlib import Path

import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_64

PATCH_FILE = Path(__file__).resolve().parent.parent / "runtime" / "SimpleGraphic.dll"
BACKUP = PATCH_FILE.with_suffix(".dll.utf8input.bak")
BACKUP2 = PATCH_FILE.with_suffix(".dll.utf8input2.bak")
NAMEFORKEY_FALLBACK_VA = 0x1800E689C
INLINE_FALLBACK_VA = 0x1800E5A49
OLD_BYTES = bytes.fromhex("488d05b9ca1400")
INLINE_OLD_BYTES = bytes.fromhex("488d150cd91400")
INLINE_MOV_EDX_EBX = bytes.fromhex("89da")  # mov edx, ebx; 内联处 key 在 ebx
SENTINEL = b"ZH_UTF8_INPUT_20261127"
SENTINEL2 = b"ZH_UTF8_INPUT_INLINE_20261127"

SECTION_NAME = b".zhutf8\0"
SECTION_SIZE = 0x1000
CODE_SIZE = 0x400
BUF_OFFSET = 0x200


def align_up(v: int, a: int) -> int:
    return (v + a - 1) // a * a


def cave_asm() -> bytes:
    # 缓存区必须相对 RIP 寻址：DLL 会被 ASLR 重定位，绝对 VA 会写进旧基址而崩溃。
    src = """
    push rbx
    push rcx
    lea rax, [rip + 0]
    cmp edx, 0x80
    jl ascii
    cmp edx, 0x800
    jl two
    cmp edx, 0x10000
    jl three
    mov ecx, edx
    shr ecx, 0x12
    or ecx, 0xf0
    mov byte ptr [rax], cl
    mov ecx, edx
    shr ecx, 0x0c
    and ecx, 0x3f
    or ecx, 0x80
    mov byte ptr [rax+1], cl
    mov ecx, edx
    shr ecx, 0x06
    and ecx, 0x3f
    or ecx, 0x80
    mov byte ptr [rax+2], cl
    and edx, 0x3f
    or edx, 0x80
    mov byte ptr [rax+3], dl
    mov byte ptr [rax+4], 0
    jmp done
  three:
    mov ecx, edx
    shr ecx, 0x0c
    or ecx, 0xe0
    mov byte ptr [rax], cl
    mov ecx, edx
    shr ecx, 0x06
    and ecx, 0x3f
    or ecx, 0x80
    mov byte ptr [rax+1], cl
    and edx, 0x3f
    or edx, 0x80
    mov byte ptr [rax+2], dl
    mov byte ptr [rax+3], 0
    jmp done
  two:
    mov ecx, edx
    shr ecx, 0x06
    or ecx, 0xc0
    mov byte ptr [rax], cl
    and edx, 0x3f
    or edx, 0x80
    mov byte ptr [rax+1], dl
    mov byte ptr [rax+2], 0
    jmp done
  ascii:
    mov byte ptr [rax], dl
    mov byte ptr [rax+1], 0
  done:
    mov rdx, rax
    pop rcx
    pop rbx
    ret
    """
    ks = Ks(KS_ARCH_X86, KS_MODE_64)
    enc, _ = ks.asm(src)
    code = bytearray(enc)
    # 把 lea rax,[rip+0] 的 disp32 改成「code cave 起点 + BUF_OFFSET」的相对偏移
    marker = bytes.fromhex("488d0500000000")
    pos = code.find(marker)
    if pos < 0:
        raise RuntimeError("未找到 lea rax,[rip+0] 占位指令")
    disp = BUF_OFFSET - (pos + len(marker))
    struct.pack_into("<i", code, pos + 3, disp)
    code = bytes(code)
    if len(code) > BUF_OFFSET:
        raise RuntimeError(f"code cave 溢出: {len(code)} > {BUF_OFFSET}")
    return code


def backup_path(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


def status(path: Path) -> tuple[bool, bool, bytes, bytes, int | None]:
    """返回 (独立函数已补, 内联调用点已补, 原始字节1, 原始字节2, cave VA)。"""
    data = path.read_bytes()
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    off1 = pe.get_offset_from_rva(NAMEFORKEY_FALLBACK_VA - base)
    off2 = pe.get_offset_from_rva(INLINE_FALLBACK_VA - base)
    cur1, cur2 = data[off1:off1+7], data[off2:off2+7]
    cave = next(
        (s for s in pe.sections if s.Name.rstrip(b"\0") == SECTION_NAME.rstrip(b"\0")),
        None,
    )
    cave_va = base + cave.VirtualAddress if cave else None
    patched1 = cur1 != OLD_BYTES
    patched2 = cur2[:2] == INLINE_MOV_EDX_EBX and cur2[2] == 0xE8 and SENTINEL2 in data
    return patched1, patched2, cur1, cur2, cave_va


def check(path: Path) -> bool:
    p1, p2, c1, c2, cave_va = status(path)
    print("  NameForKey fallback :", c1.hex(), "->", "PATCHED" if p1 else "original")
    print("  inline fallback     :", c2.hex(), "->", "PATCHED" if p2 else "original")
    print("  .zhutf8 cave VA     :", hex(cave_va) if cave_va else "missing")
    return p1 and p2


def apply(path: Path) -> None:
    p1, p2, c1, c2, cave_va = status(path)
    if not p1 and c1 != OLD_BYTES:
        raise RuntimeError("独立 NameForKey 补丁点字节不符合预期；中止")
    if not p2 and c2 != INLINE_OLD_BYTES:
        raise RuntimeError("内联 CallKeyHandler 补丁点字节不符合预期；中止")

    data = bytearray(path.read_bytes())
    # 从内存解析，避免 pefile 持有的文件句柄阻止 Windows 上重写文件
    pe = pefile.PE(data=bytes(data))
    base = pe.OPTIONAL_HEADER.ImageBase
    changed = False

    if not p1:
        # --- 阶段 1：添加可执行代码洞，并改独立 NameForKey 的 fallback ---
        bak = backup_path(path, ".utf8input.bak")
        if not bak.exists():
            shutil.copy2(path, bak)
            print("备份 ->", bak)
        fa = pe.OPTIONAL_HEADER.FileAlignment
        sa = pe.OPTIONAL_HEADER.SectionAlignment
        new_va = align_up(pe.OPTIONAL_HEADER.SizeOfImage, sa)
        new_raw = align_up(len(data), fa)
        cave_va = base + new_va

        code = cave_asm()
        rel = cave_va - (NAMEFORKEY_FALLBACK_VA + 5)
        call_bytes = b"\xe8" + struct.pack("<i", rel) + b"\x90\x90"
        assert len(call_bytes) == 7
        off = pe.get_offset_from_rva(NAMEFORKEY_FALLBACK_VA - base)
        data[off:off+7] = call_bytes

        blob = bytearray(SECTION_SIZE)
        blob[:len(code)] = code
        blob[0x100:0x100+len(SENTINEL)] = SENTINEL
        blob[0x100+len(SENTINEL):0x120] = b"\0" * (0x120 - 0x100 - len(SENTINEL))
        blob[0x120:0x120+len(SENTINEL2)] = SENTINEL2
        blob[BUF_OFFSET:BUF_OFFSET+8] = b"\0" * 8
        data.extend(blob)

        e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
        num_sections = struct.unpack_from("<H", data, e_lfanew + 6)[0]
        size_opt = struct.unpack_from("<H", data, e_lfanew + 20)[0]
        sec_tab = e_lfanew + 24 + size_opt
        hdr = sec_tab + num_sections * 40
        characteristics = 0xE0000060  # CODE|INITIALIZED_DATA|EXECUTE|READ|WRITE
        new_header = struct.pack(
            "<8sIIIIIIHHI",
            SECTION_NAME,
            SECTION_SIZE,      # VirtualSize
            new_va,            # VirtualAddress
            SECTION_SIZE,      # SizeOfRawData
            new_raw,           # PointerToRawData
            0, 0, 0, 0,
            characteristics,
        )
        data[hdr:hdr+40] = new_header
        struct.pack_into("<H", data, e_lfanew + 6, num_sections + 1)
        struct.pack_into("<I", data, e_lfanew + 24 + 56, align_up(new_va + SECTION_SIZE, sa))
        changed = True
        print("阶段1: 添加 .zhutf8，code cave VA:", hex(cave_va))

    # --- 兼容性修复：早期 code cave 用绝对 VA 写缓冲区，ASLR 重定位后会写到旧基址 ---
    if cave_va is not None:
        pe_cave = pefile.PE(data=bytes(data))
        cave_sec = next(s for s in pe_cave.sections if s.Name.rstrip(b"\0") == SECTION_NAME.rstrip(b"\0"))
        raw = cave_sec.PointerToRawData
        new_code = cave_asm()
        if bytes(data[raw:raw+len(new_code)]) != new_code:
            data[raw:raw+len(new_code)] = new_code
            changed = True
            print("阶段1.5: 重写 code cave 为 RIP-相对寻址")
        if bytes(data[raw+len(new_code):raw+0x100]) != b"\0" * (0x100 - len(new_code)):
            data[raw+len(new_code):raw+0x100] = b"\0" * (0x100 - len(new_code))
            changed = True
        # 哨兵字符串统一重写到固定偏移，修复早期版本互相覆盖的问题
        for off, marker in ((0x100, SENTINEL), (0x120, SENTINEL2)):
            if bytes(data[raw+off:raw+off+len(marker)]) != marker:
                data[raw+off:raw+off+len(marker)] = marker
                changed = True
        if bytes(data[raw+0x100+len(SENTINEL):raw+0x120]) != b"\0" * (0x120 - 0x100 - len(SENTINEL)):
            data[raw+0x100+len(SENTINEL):raw+0x120] = b"\0" * (0x120 - 0x100 - len(SENTINEL))
            changed = True

    if not p2:
        # --- 阶段 2：补编译器内联进 CallKeyHandler 的 fallback ---
        if cave_va is None:
            raise RuntimeError(".zhutf8 代码洞不存在，无法补内联调用点")
        bak2 = backup_path(path, ".utf8input2.bak")
        if not bak2.exists():
            shutil.copy2(path, bak2)
            print("备份 ->", bak2)
        # 关键差异：此处 key 保存在 ebx，而 edx 在查找循环里已被清零
        rel = cave_va - (INLINE_FALLBACK_VA + 2 + 5)
        call_bytes = INLINE_MOV_EDX_EBX + b"\xe8" + struct.pack("<i", rel)
        assert len(call_bytes) == 7
        off = pe.get_offset_from_rva(INLINE_FALLBACK_VA - base)
        data[off:off+7] = call_bytes
        # 老版本只写了 SENTINEL，补写第二个标记到代码洞
        pe2 = pefile.PE(data=bytes(data))
        cave_sec = next(s for s in pe2.sections if s.Name.rstrip(b"\0") == SECTION_NAME.rstrip(b"\0"))
        flag_off = cave_sec.PointerToRawData + 0x120
        data[flag_off:flag_off+len(SENTINEL2)] = SENTINEL2
        changed = True
        print("阶段2: 内联 fallback -> mov edx,ebx; call", hex(cave_va))

    if changed:
        path.write_bytes(bytes(data))
        print("patched:", path)

    ok = check(path)
    print("  result:", "ALL PATCHED" if ok else "INCOMPLETE")
    if not ok:
        raise RuntimeError("补丁验证失败")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dll", default=str(PATCH_FILE))
    ap.add_argument("--out", help="输出路径（默认原地修改）；目标被占用时可用此选项先生成副本")
    args = ap.parse_args()
    path = Path(args.dll)
    if args.check:
        return 0 if check(path) else 1
    if args.out:
        out = Path(args.out)
        shutil.copy2(path, out)
        apply(out)
    else:
        apply(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
