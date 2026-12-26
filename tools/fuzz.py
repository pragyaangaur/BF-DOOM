"""Make an image that runs random cases of every instruction and prints each result.
Usage: fuzz.py OUT CASES_PER_OP SEED"""
import sys, random, struct
from isa import OPS
from mkimage import rec, mem, pack
out, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = random.Random(seed)
EDGE = [0, 1, 2, 127, 128, 255, 256, 0x7fff, 0x8000, 0xffff, 0x10000, 0x7fffffff, 0x80000000, 0xffffffff, 0xfffffffe, 0xff00ff00, 0x00ff00ff]
val = lambda: r.choice(EDGE) if r.random() < .4 else r.getrandbits(r.choice([8, 16, 32, 32]))
code = []; pc = lambda: 0x1000 + 4 * len(code)
def li(x, v): code.append(rec('ADD', x, 0, 0, v))
for op in OPS:
    if op in ('HALT', 'IN'): continue
    for _ in range(n):
        a, b, i = val(), val(), 0
        if op[0] == 'B': 
            if r.random() < .3: b = a
            li(5, a); li(6, b); li(7, 1); code.append(rec(op, None, 5, 6, pc() + 8)); li(7, 2); li(0, 0) if False else code.append(rec('ADD', None)); code.append(rec('OUT4', None, 7)); continue
        if op in ('JAL', 'JR', 'JALR'):
            li(7, 1); t = pc() + (8 if op == 'JAL' else 12); o = r.choice([0, 4, -4, 300, -2000])
            if op != 'JAL': li(5, t - (o if op == 'JALR' else 0))
            code.append(rec(op, 8, 5, 0, t if op == 'JAL' else o if op == 'JALR' else 0)); li(7, 2)
            code.append(rec('OUT4', None, 7)); code.append(rec('OUT4', None, 8)); continue
        if op in ('LW', 'LH', 'LHU', 'LB', 'LBU', 'SW', 'SH', 'SB'):
            at = r.randrange(0x100000, 0x10f000) if r.random() < .8 else r.randrange(0xf00000, 0xfe0000); o = r.choice([0, 0, 4, 255, 2047, -1, -256, -2048, r.randrange(-2048, 2048)])
            li(5, at - o); li(6, a); li(9, at); li(10, b); code.append(rec('SW', None, 9, 10, mem(0)))
            if op[0] == 'S': code.append(rec(op, None, 5, 6, mem(o))); code.append(rec('LW', 7, 9, 0, mem(0)))
            else: code.append(rec(op, 7, 5, 0, mem(o)))
            code.append(rec('OUT4', None, 7)); continue
        li(5, a); li(6, b)
        if op == 'OUT': code.append(rec(op, None, 5)); continue
        if op[:3] in ('SLL', 'SRL', 'SRA') and op[3:]:
            k = 0 if op == 'SRL4' and False else r.randrange(8); i = 1 << k; code.append(rec(op, 7, 5, 0, i))
        elif op in ('ADD', 'SUB', 'AND', 'OR', 'XOR', 'SLT', 'SLTU') and r.random() < .5: code.append(rec(op, 7, 5, 0, val()))
        else: code.append(rec(op, 7, 5, 6))
        code.append(rec('OUT4', None, 7))
code.append(rec('HALT')); assert 0x2000 + 8 * len(code) < 0x100000
open(out, 'wb').write(pack([(0x2000, b''.join(code))])); print(len(code), 'instructions')
