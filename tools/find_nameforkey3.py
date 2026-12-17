import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_REG_RIP

path = '../runtime/SimpleGraphic.dll'
pe = pefile.PE(path)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(path, 'rb').read()

def rva_of(off): return pe.get_rva_from_offset(off)
def va_of(off): return base + rva_of(off)
def off_of(va): return pe.get_offset_from_rva(va - base)

strings = {}
for s in [b'OnChar\x00', b'OnKeyDown\x00', b'OnKeyUp\x00', b'LEFTBUTTON\x00', b'MIDDLEBUTTON\x00']:
    off = data.find(s)
    if off < 0: continue
    strings[s[:-1].decode()] = (off, rva_of(off), va_of(off))
    print('%-14s off=%#x rva=%#x va=%#x' % (s[:-1].decode(), off, rva_of(off), va_of(off)))

for name, (off, rva, va) in strings.items():
    print('\n=== refs to', name, '===')
    for label, pat in [('rva32', struct.pack('<I', rva)), ('va64', struct.pack('<Q', va))]:
        st = 0
        while True:
            i = data.find(pat, st)
            if i < 0: break
            print(' ', label, 'raw at off', hex(i))
            st = i + 1

# rip-relative refs in .text
for name, (off, rva, va) in strings.items():
    print('\n=== rip refs to', name, '===')
    for sec in pe.sections:
        if b'.text' not in sec.Name: continue
        code = data[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
        md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
        found = []
        for ins in md.disasm(code, base + sec.VirtualAddress):
            for op in ins.operands:
                if op.type == 3 and op.mem.base == X86_REG_RIP:
                    if ins.address + ins.size + op.mem.disp == va:
                        found.append((ins.address, ins.mnemonic, ins.op_str, ins.bytes.hex()))
        for f in found[:10]: print(' ', hex(f[0]), f[1], f[2], f[3])
        if found and name == 'OnChar':
            hi = found[0][0] + 0x400
            lo = found[0][0] - 0x100
            print('  --- disasm around ---')
            for ins in md.disasm(data[off_of(lo):off_of(hi)], lo):
                print('  %016x  %-22s %s %s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
