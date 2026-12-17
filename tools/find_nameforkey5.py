import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CsError
from capstone.x86 import X86_REG_RIP

path = '../runtime/SimpleGraphic.dll'
pe = pefile.PE(path)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(path, 'rb').read()
def off_of(va): return pe.get_offset_from_rva(va - base)
def va_of(off): return base + pe.get_rva_from_offset(off)

strings = {}
for s in [b'OnChar\x00', b'OnKeyDown\x00', b'OnKeyUp\x00', b'LEFTBUTTON\x00', b'MIDDLEBUTTON\x00']:
    off = data.find(s)
    if off >= 0: strings[s[:-1].decode()] = va_of(off)
arr = 0x1802ac288
print('strings', {k: hex(v) for k, v in strings.items()}, 'map', hex(arr))

for sec in pe.sections:
    if b'.text' not in sec.Name: continue
    code = data[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData]
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    md.skipdata = True
    hits = []
    for ins in md.disasm(code, base + sec.VirtualAddress):
        try:
            ops = ins.operands
        except CsError:
            continue
        for op in ops:
            t = None
            if op.type == 3 and op.mem.base == X86_REG_RIP:
                t = ins.address + ins.size + op.mem.disp
            elif op.type == 2 and op.imm:
                t = op.imm
            if t is None: continue
            for name, va in strings.items():
                if t == va:
                    hits.append((ins.address, name, ins.mnemonic, ins.op_str, ins.bytes.hex()))
            if arr <= t < arr + 0x200:
                hits.append((ins.address, 'MAP', ins.mnemonic, ins.op_str, ins.bytes.hex()))
    print('hits', len(hits))
    for h in hits[:60]:
        print(' ', hex(h[0]), h[1], h[2], h[3], h[4])
    if hits:
        lo = min(h[0] for h in hits) - 0x100
        hi = max(h[0] for h in hits) + 0x300
        print('=== disasm around ===')
        for ins in md.disasm(data[off_of(lo):off_of(hi)], lo):
            try: txt = '%s %s' % (ins.mnemonic, ins.op_str)
            except CsError: txt = '.byte ' + ins.bytes.hex()
            mark = ' <<<' if any(x[0] == ins.address for x in hits) else ''
            print('  %016x  %-22s %s%s' % (ins.address, ins.bytes.hex(), txt, mark))
