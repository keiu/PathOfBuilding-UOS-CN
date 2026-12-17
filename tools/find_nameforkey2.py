import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

path = '../runtime/SimpleGraphic.dll'
pe = pefile.PE(path)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(path, 'rb').read()
def off_to_va(off): return base + pe.get_rva_from_offset(off)
def va_to_off(va): return pe.get_offset_from_rva(va - base)

first = 0x180239230
pat = struct.pack('<Q', first)
offs = []
start = 0
while True:
    i = data.find(pat, start)
    if i < 0: break
    offs.append(i); start = i + 1
print('array candidates:', [hex(off_to_va(o)) for o in offs[:10]])

# dump array near first hit
for o in offs[:3]:
    print('--- array at', hex(off_to_va(o)))
    for j in range(0, 0x40, 8):
        v = struct.unpack('<Q', data[o+j:o+j+8])[0]
        if 0x180000000 <= v < 0x181000000:
            try:
                e = data.find(b'\x00', va_to_off(v))
                s = data[va_to_off(v):e].decode('ascii', 'replace')
            except Exception:
                s = '?'
            print('  +%02x %#x %r' % (j, v, s))

# search code referencing array via LEA rip or mov imm
target_vas = {off_to_va(o) for o in offs}
for sec in pe.sections:
    if b'.text' not in sec.Name: continue
    code = data[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
    cva = base + sec.VirtualAddress
    md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
    hits = []
    for ins in md.disasm(code, cva):
        if ins.mnemonic in ('lea','mov'):
            for op in ins.operands:
                addr = None
                if op.type == 3 and op.mem.base == 0:  # rip relative
                    addr = ins.address + ins.size + op.mem.disp
                elif op.type == 2 and op.imm:  # imm64
                    addr = op.imm
                if addr in target_vas:
                    hits.append((ins.address, ins.mnemonic, ins.op_str, ins.bytes.hex()))
    print('code refs', len(hits))
    for h in hits[:20]: print(' ', hex(h[0]), h[1], h[2], h[3])
    if hits:
        lo = min(h[0] for h in hits) - 0x100
        hi = max(h[0] for h in hits) + 0x300
        print('\n=== disasm ===')
        o1, o2 = va_to_off(lo), va_to_off(hi)
        for ins in md.disasm(data[o1:o2], lo):
            print('%016x  %-22s %s %s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))
