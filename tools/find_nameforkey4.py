import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_REG_RIP

path = '../runtime/SimpleGraphic.dll'
pe = pefile.PE(path)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(path, 'rb').read()
def off_of(va): return pe.get_offset_from_rva(va - base)

# keyNameMap array
arr_va = 0x1802ac288
# find '?' strings in rdata
q_vas = []
sec = [s for s in pe.sections if b'.rdata' in s.Name][0]
start = sec.PointerToRawData; end = start + sec.SizeOfRawData
pos = start
while True:
    i = data.find(b'?\x00', pos, end)
    if i < 0: break
    q_vas.append(base + pe.get_rva_from_offset(i))
    pos = i + 1
print('? strings', len(q_vas), [hex(v) for v in q_vas[:12]])

interesting = set(q_vas) | set(range(arr_va, arr_va + 0x200, 8))
for sec in pe.sections:
    if b'.text' not in sec.Name: continue
    code = data[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
    md = Cs(CS_ARCH_X86, CS_MODE_64); md.detail = True
    hits = []
    for ins in md.disasm(code, base + sec.VirtualAddress):
        for op in ins.operands:
            t = None
            if op.type == 3 and op.mem.base == X86_REG_RIP:
                t = ins.address + ins.size + op.mem.disp
            elif op.type == 2 and op.imm:
                t = op.imm
            if t in interesting:
                hits.append((ins.address, ins.mnemonic, ins.op_str, ins.bytes.hex(), t))
    print('hits', len(hits))
    for h in hits[:40]:
        print(' ', hex(h[0]), h[1], h[2], h[3], '->', hex(h[4]))
    if hits:
        lo = min(h[0] for h in hits) - 0x80
        hi = max(h[0] for h in hits) + 0x200
        print('=== disasm ===')
        for ins in md.disasm(data[off_of(lo):off_of(hi)], lo):
            mark = ' <<<' if any(x[0] == ins.address for x in hits) else ''
            print('  %016x  %-22s %s %s%s' % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str, mark))
