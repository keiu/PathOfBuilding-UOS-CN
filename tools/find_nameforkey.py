import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

path = '../runtime/SimpleGraphic.dll'
pe = pefile.PE(path)
base = pe.OPTIONAL_HEADER.ImageBase
print('ImageBase', hex(base), 'machine', hex(pe.FILE_HEADER.Machine))

def va_to_off(va):
    return pe.get_offset_from_rva(va - base)

def off_to_va(off):
    return base + pe.get_rva_from_offset(off)

data = open(path, 'rb').read()
for s in [b'LEFTBUTTON\x00', b'MIDDLEBUTTON\x00', b'BACK\x00', b'RETURN\x00', b'F1\x00', b'?\x00']:
    offs = []
    start = 0
    while True:
        i = data.find(s, start)
        if i < 0: break
        offs.append(i); start = i + 1
    print(s, [hex(off_to_va(o)) for o in offs[:8]])

# find LEA reg, [rip+disp] referencing those VAs
targets = {}
for s in [b'LEFTBUTTON\x00', b'MIDDLEBUTTON\x00', b'BACK\x00', b'RETURN\x00', b'F1\x00']:
    i = data.find(s)
    if i >= 0:
        targets[off_to_va(i)] = s[:-1].decode()

text = pe.sections[0]
for sec in pe.sections:
    if b'.text' not in sec.Name: continue
    text = sec
code = data[text.PointerToRawData:text.PointerToRawData+text.SizeOfRawData]
code_va = base + text.VirtualAddress
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
hits = []
for ins in md.disasm(code, code_va):
    if ins.mnemonic != 'lea': continue
    op = ins.operands[-1]
    if op.type != 3 or op.mem.base != 0: continue  # X86_REG_RIP
    addr = ins.address + ins.size + op.mem.disp
    if addr in targets:
        hits.append((ins.address, ins.bytes.hex(), targets[addr]))
print('LEA refs:', len(hits))
for h in hits[:30]: print(' ', hex(h[0]), h[1], h[2])

if hits:
    lo = min(h[0] for h in hits) - 0x180
    hi = max(h[0] for h in hits) + 0x180
    off = va_to_off(lo)
    seg = data[off:va_to_off(hi)]
    print('\n=== disasm around NameForKey ===')
    for ins in md.disasm(seg, lo):
        print('%016x  %-24s %s %s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
