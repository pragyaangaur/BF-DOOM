"""Translate the RV32 ELF to the CPU's byte code and pack it with the WAD.
Usage: mkimage.py ELF WAD OUT [game arguments]
       mkimage.py --wad ELF WAD OUT   (only the WAD, for a program that holds the engine)
       mkimage.py --layout ELF        (addresses for the player, as a C header)"""
import sys, struct
from isa import NUM
def sx(v, b): return v - (1 << b) if v >> (b - 1) & 1 else v
DUMMY = 128
def rec(op, rd=None, a=0, b=0, imm=0):
    if isinstance(imm, int): imm = struct.pack('<I', imm & 0xffffffff)
    return bytes([NUM[op], DUMMY if not rd else rd * 4, a * 4, b * 4]) + bytes(imm)
def mem(off): return struct.pack('<HH', off, 0) if off >= 0 else struct.pack('<HH', 0, -off)
def left(op, rd, a, s): return rec(f'SLL{s >> 3}', rd, a, 0, 1 << (s & 7))
def right(kind, rd, a, s):
    if s == 0: return rec('ADD', rd, a)
    return rec(f'{kind}{(s + 7) >> 3}', rd, a, 0, 1 << (-s & 7))
def translate(w, pc):
    o, rd, f3, a, b, f7 = w & 127, w >> 7 & 31, w >> 12 & 7, w >> 15 & 31, w >> 20 & 31, w >> 25
    I = sx(w >> 20, 12)
    if o == 0x37: return rec('ADD', rd, 0, 0, w & 0xfffff000)
    if o == 0x17: return rec('ADD', rd, 0, 0, pc + (w & 0xfffff000))
    if o == 0x6f:
        t = sx((w >> 31) << 20 | (w >> 12 & 255) << 12 | (w >> 20 & 1) << 11 | (w >> 21 & 1023) << 1, 21)
        return rec('JAL', rd, 0, 0, pc + t)
    if o == 0x67: return rec('JR', rd, a) if I == 0 else rec('JALR', rd, a, 0, I)
    if o == 0x63:
        t = sx((w >> 31) << 12 | (w >> 7 & 1) << 11 | (w >> 25 & 63) << 5 | (w >> 8 & 15) << 1, 13)
        return rec({0: 'BEQ', 1: 'BNE', 4: 'BLT', 5: 'BGE', 6: 'BLTU', 7: 'BGEU'}[f3], None, a, b, pc + t)
    if o == 0x03: return rec({0: 'LB', 1: 'LH', 2: 'LW', 4: 'LBU', 5: 'LHU'}[f3], rd, a, 0, mem(I))
    if o == 0x23: return rec({0: 'SB', 1: 'SH', 2: 'SW'}[f3], None, a, b, mem(sx(f7 << 5 | rd, 12)))
    if o == 0x13:
        if f3 == 1: return left('SLL', rd, a, b)
        if f3 == 5: return right('SRA' if f7 else 'SRL', rd, a, b)
        return rec({0: 'ADD', 2: 'SLT', 3: 'SLTU', 4: 'XOR', 6: 'OR', 7: 'AND'}[f3], rd, a, 0, I)
    if o == 0x33:
        if f7 == 1: return rec({0: 'MUL', 1: 'MULH', 2: 'MULHSU', 3: 'MULHU'}[f3], rd, a, b)
        if f7 == 32: return rec({0: 'SUB', 5: 'SRA'}[f3], rd, a, b)
        return rec({0: 'ADD', 1: 'SLL', 2: 'SLT', 3: 'SLTU', 4: 'XOR', 5: 'SRL', 6: 'OR', 7: 'AND'}[f3], rd, a, b)
    if o == 0x0b: return rec(['OUT', 'IN', 'HALT', 'OUT4'][f3], rd, a)
    if o == 0x0f: return rec('ADD', None)
    if w == 0 or w == 0xc0001073: return rec('HALT')
    raise SystemExit(f'unknown instruction {w:08x} at {pc:x}')
def load(path):
    e = open(path, 'rb').read(); shoff, = struct.unpack_from('<I', e, 32); n, sn = struct.unpack_from('<HH', e, 48)
    sh = [struct.unpack_from('<10I', e, shoff + 40 * i) for i in range(n)]; name = lambda s: e[sh[sn][4] + s[0]:].split(b'\0', 1)[0].decode()
    return {name(s): (s[3], e[s[4]:s[4] + s[5]] if s[1] != 8 else bytes(s[5])) for s in sh if s[3]}
def segments(elf, wad, args):
    s = load(elf); base, text = s['.text']
    code = b''.join(translate(struct.unpack_from('<I', text, i)[0], base + i) for i in range(0, len(text), 4))
    out = [(2 * base, code)]
    for k in ('.patch', '.rodata', '.data'):
        a, d = s[k]
        if k == '.patch': d = struct.pack('<I', len(wad)) + args.encode().ljust(252, b'\0')
        assert a >= 2 * (base + len(text)); out.append((a, d))
    a, d = s['.bss']; at = (a + len(d) + 15) & ~15
    return out + [(at, wad)] if wad else out
def wad_place(elf):
    s = load(elf); a, d = s['.bss']; return s['.patch'][0], (a + len(d) + 15) & ~15
def pack(segs):
    out = bytearray()
    for a, d in segs:
        for i in range(0, len(d), 255):
            c = d[i:i + 255]
            if any(c): out += bytes([len(c)]) + struct.pack('<I', a + i)[:3] + c
    return bytes(out + b'\0')
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--layout': print('#define SIZE_AT 0x%x\n#define WAD_AT 0x%x' % wad_place(a[1])); sys.exit()
    if a[0] == '--wad':
        size_at, at = wad_place(a[1]); wad = open(a[2], 'rb').read(); img = pack([(size_at, struct.pack('<I', len(wad))), (at, wad)]); a = a[1:]
    else: img = pack(segments(a[0], open(a[1], 'rb').read(), ' '.join(a[3:])))
    with open(a[2], 'wb') as f: f.write(img)
    print(len(img), 'byte image')
