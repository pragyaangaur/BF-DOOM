"""Write the CPU as plain Brainfuck.

The tape is three interleaved lanes. Cell 3x+0 past home is guest byte x, cell
3i+1 is payload that rides along when the head travels, and cell 3i+2 is
scratch that stays at home. A lookup table for byte arithmetic sits to the
left of home, with 8 fields for each pair of bytes (a, b)."""
import sys
from contextlib import contextmanager
from isa import OPS
D = lambda x: 3 * x
P = lambda i: 3 * i + 1
L = lambda i: 3 * i + 2
CARRY, LESS, AND, MLO, MHI, POW, BYTES = range(7)

out, pos, nl = [], 0, 0
def go(c):
    global pos
    if c != pos: out.append(('>' if c > pos else '<') * abs(c - pos)); pos = c
def raw(s): out.append(s)
def add(c, n):
    n = (n + 128) % 256 - 128
    if n: go(c); raw('+' * n if n > 0 else '-' * -n)
def zero(*cs):
    for c in cs: go(c); raw('[-]')
def mv(s, *ds):
    """Move s into every destination. A destination may be (cell, factor)."""
    go(s); raw('[-')
    for d in ds:
        d, k = d if isinstance(d, tuple) else (d, 1)
        go(d); raw('+' * k if k > 0 else '-' * -k)
    go(s); raw(']')
def new(n=None):
    global nl
    r = [L(nl + i) for i in range(n or 1)]; nl += n or 1
    return r if n else r[0]
TMP = new()
def cp(s, *ds): mv(s, TMP, *ds); mv(TMP, s)
@contextmanager
def when(c):
    """Run the body once if c is not zero, and leave c at zero."""
    go(c); raw('['); yield; zero(c); raw(']')
@contextmanager
def loop(c):
    go(c); raw('['); yield; go(c); raw(']')
def other(f): return when(f)

def shift(units, cells):
    """One step: carry the cells along with the head."""
    s = D(units); global pos
    for c in sorted(cells, reverse=units > 0): mv(c, c + s)
    go(0); raw(('>' if s > 0 else '<') * abs(s))   # the new place is now offset 0
def travel(units, count, load):
    """Move the head by units * count guest bytes, using up count."""
    cells = [count] + load
    go(count); raw('[-'); 
    if abs(units) >= 65536:
        k = P(30); add(k, 255); small = units // 256
        go(k); raw('[-'); shift(small, cells + [k]); go(k); raw(']')
        shift(small, cells)
    else: shift(units, cells)
    go(count); raw(']')

def lookup(a, b, *fields, keep=()):
    """fields are (table field, destination). a and b are used up unless kept."""
    ra, rb, t = P(2), P(3), P(4); res = [P(5 + i) for i in range(len(fields))]
    for x, p, r in ((a, P(0), ra), (b, P(1), rb)):
        if x is None: continue
        if x in keep: mv(x, p, r, TMP); mv(TMP, x)
        else: mv(x, p, r)
    if a is not None: travel(-2048, P(0), [P(1), ra, rb])
    travel(-8, P(1), [ra, rb])
    for (f, _), r in zip(fields, res): mv(D(-1 - f), r, t); mv(t, D(-1 - f))
    travel(8, rb, [ra] + res)
    if a is not None: travel(2048, ra, res)
    for (_, d), r in zip(fields, res): mv(r, d)

def readreg(idx, dst):
    mv(idx, P(0), P(1)); travel(1, P(0), [P(1)])
    for i in range(4): mv(D(i), P(3 + i), P(2)); mv(P(2), D(i))
    res = [P(3 + i) for i in range(4)]; travel(-1, P(1), res)
    for r, d in zip(res, dst): mv(r, d)
def writereg(idx, src):
    mv(idx, P(0), P(1)); pay = [P(2 + i) for i in range(4)]
    for s, p in zip(src, pay): mv(s, p)
    travel(1, P(0), [P(1)] + pay)
    for i, p in enumerate(pay): zero(D(i)); mv(p, D(i))
    travel(-1, P(1), [])
def access(legs, n, dst=None, src=None):
    """Follow (units, cell) legs to a guest address, read or write n bytes, and return."""
    k = len(legs); there = [P(i) for i in range(k)]; back = [P(k + i) for i in range(k)]
    data = [P(2 * k + 1 + i) for i in range(n)]; t = P(2 * k)
    for (_, c), x, y in zip(legs, there, back): mv(c, x, y)
    if src: 
        for s, p in zip(src, data): mv(s, p)
    for i, (u, _) in enumerate(legs): travel(u, there[i], there[i + 1:] + back + (data if src else []))
    for i, p in enumerate(data):
        if src: zero(D(i)); mv(p, D(i))
        else: mv(D(i), p, t); mv(t, D(i))
    for i, (u, _) in reversed(list(enumerate(legs))): travel(-u, back[i], back[:i] + ([] if src else data))
    if dst:
        for p, d in zip(data, dst): mv(p, d)

RUN = new(); PC = new(3); OP = new(); RD = new(); S1 = new(); S2 = new(); I = new(4); A = new(4); B = new(4); R = new(4)
C = new(); C2 = new(); F = new(); T = new(8); E = new(len(OPS))

def if_zero(c):
    """Run the body if c is zero. c is used up."""
    @contextmanager
    def g():
        add(F, 1)
        with when(c): zero(F)
        with when(F): yield
    return g()

# --- 32-bit arithmetic on byte cells -------------------------------------
def carry_in(x, c, co):
    """x += c, where c is a bit. co gets the carry out."""
    with when(c):
        add(x, 1); cp(x, T[7])
        with if_zero(T[7]): add(co, 1)
def add32(x, y, r, cin=False, n=4):
    """r = x + y + C, using up x and y."""
    for i in range(n):
        if i < n - 1: lookup(x[i], y[i], (CARRY, C2), keep=(x[i], y[i]))
        mv(x[i], r[i]); mv(y[i], r[i])
        if i or cin:
            if i < n - 1: carry_in(r[i], C, C2)
            else: mv(C, r[i])
        if i < n - 1: mv(C2, C)
def sub32(x, y, r):
    """r = x - y."""
    for i in range(4):
        if i < 3: lookup(x[i], y[i], (LESS, C2), keep=(x[i], y[i]))
        mv(x[i], r[i]); mv(y[i], (r[i], -1))
        if i == 3: mv(C, (r[i], -1))
        elif i:
            with when(C):
                cp(r[i], T[7]); add(r[i], -1)
                with if_zero(T[7]): add(C2, 1)
        if i < 3: mv(C2, C)
def less32(x, y, d, signed):
    """d = x < y. The highest byte that differs decides."""
    if signed: add(x[3], 128); add(y[3], 128)
    def level(i):
        if i == 0: lookup(x[0], y[0], (LESS, d)); return
        mv(x[i], T[i], T[7]); mv(y[i], T[i + 3], (T[7], -1)); add(E[i], 1)
        with when(T[7]):
            zero(E[i]); lookup(T[i], T[i + 3], (LESS, d))
        with when(E[i]): level(i - 1)
    level(3)
    zero(*x, *y, *T)
def differs(x, y, d):
    """d = 1 if x != y, using up both."""
    def level(i):
        if i == 4: return
        mv(y[i], (x[i], -1)); add(E[i], 1)
        with when(x[i]): zero(E[i]); add(d, 1)
        with when(E[i]): level(i + 1)
    level(0); zero(*y)
def bitwise(k, both):
    """r = k * (a & b), plus a + b if both. This gives and, or and xor."""
    for i in range(4):
        lookup(A[i], B[i], (AND, T[0]), keep=(A[i], B[i]) if both else ())
        mv(T[0], (R[i], k)) if k else zero(T[0])
        if both: mv(A[i], R[i]); mv(B[i], R[i])
def scale(x, p, q):
    """q = x * p for a power of two p. Pieces never overlap, so no carries."""
    for i, b in enumerate(x):
        if i + 1 < len(q): lookup(b, p, (MLO, q[i]), (MHI, q[i + 1]), keep=(p,))
        else: lookup(b, p, (MLO, q[i]), keep=(p,))
    zero(p)
def sign(x, d):
    """d = 255 if the top bit of x is set."""
    lookup(x, x, (CARRY, C2), keep=(x,)) if False else None
    cp(x, T[6], T[5]); lookup(T[6], T[5], (CARRY, C2)); mv(C2, (d, -1))
def rshift(m, arith):
    q = T[:5]
    if arith: sign(A[3], F)
    if arith: cp(F, C); scale(A + [C], I[0], q)
    else: scale(A, I[0], q)
    for j in range(4):
        if j + m < 5: mv(q[j + m], R[j])
        elif arith: cp(F, R[j])
    zero(*q, F)
def multiply(first, last):
    """R = bytes first..last of the product of A and B."""
    acc = T[0]
    # The carry count of a column is added at the start of the next one.
    for col in range(last + 1):
        parts = [(i, col - i) for i in range(4) if 0 <= col - i < 4]
        done = {(i, j): new_ml[(i, j)] for i, j in parts}
        for i, j in parts:
            lookup(A[i], B[j], (MLO, done[i, j]), *([(MHI, new_mh[(i, j)])] if col < last else []), keep=(A[i], B[j]))
        terms = [done[p] for p in parts] + [new_mh[(i, col - 1 - i)] for i in range(4) if 0 <= col - 1 - i < 4] + ([C] if col else [])
        for k, t in enumerate(terms):
            if k and col < last: lookup(acc, t, (CARRY, C2), keep=(acc, t))
            mv(t, acc)
        mv(C2, C)
        if col >= first: mv(acc, R[col - first])
        else: zero(acc)
    zero(*A, *B)
new_ml = {(i, j): new() for i in range(4) for j in range(4)}
new_mh = {(i, j): new() for i in range(4) for j in range(4)}

def with_imm():
    # The translator never gives both a register and an immediate.
    for i in range(4): mv(I[i], B[i])
def jump():
    zero(*PC)
    for i in range(3): mv(I[i], PC[i])
def link():
    for i in range(3): cp(PC[i], R[i])
def branch(cond, invert):
    d = T[3] if False else new_flag
    cond(d)
    if invert:
        with if_zero(d): jump()
    else:
        with when(d): jump()
new_flag = new()
def load(n, ext=False):
    access([(65536, A[2]), (256, A[1]), (256, I[1]), (1, A[0]), (1, I[0]), (-256, I[3]), (-1, I[2])], n, dst=R)
    if ext:
        sign(R[n - 1], F)
        for i in range(n, 4): cp(F, R[i])
        zero(F)
def store(n): access([(65536, A[2]), (256, A[1]), (256, I[1]), (1, A[0]), (1, I[0]), (-256, I[3]), (-1, I[2])], n, src=B)
def mulh(sa, sb):
    # Flip a negative operand's effect: high(a*b) - (a<0 ? b : 0) - (b<0 ? a : 0).
    if sa:
        cp(A[3], T[1], T[2]); lookup(T[1], T[2], (CARRY, NA))
    if sb:
        cp(B[3], T[1], T[2]); lookup(T[1], T[2], (CARRY, NB))
    for i in range(4): cp(A[i], SA_[i]); cp(B[i], SB_[i])
    multiply(4, 7)
    for neg, s in ((NA, SB_), (NB, SA_)):
        with when(neg):
            for i in range(4): mv(R[i], X[i])
            sub32(X, s, R)
        zero(*s)
NA, NB = new(), new(); SA_ = new(4); SB_ = new(4); X = new(4)
def varshift(kind):
    """Shift by a register: whole bytes first, then up to seven bits."""
    zero(*I); cp(B[0], T[0]); lookup(None, T[0], (POW, T[1]), (BYTES, T[2]))
    if kind == 'SLL':
        mv(T[1], I[0]); scale(A, I[0], X)
        with loop(T[2]):
            add(T[2], -1); zero(X[3]); [mv(X[i], X[i + 1]) for i in (2, 1, 0)]
        for i in range(4): mv(X[i], R[i])
    else:
        # Shifting right by k bits is shifting left by 8 - k and dropping a byte.
        if kind == 'SRA': sign(A[3], NA)
        # 256 / 2^k: find it as the power for -k, and take a byte when k is not 0.
        add(T[1], -1); add(F, 1); mv(T[2], NB)
        with when(T[1]):
            zero(F); mv(B[0], (T[3], -1)); lookup(None, T[3], (POW, I[0])); add(NB, 1)
        with when(F): add(I[0], 1); zero(B[0])
        cp(NA, C); scale(A + [C], I[0], X + [XH])
        with loop(NB):
            add(NB, -1); zero(X[0]); [mv(X[i + 1], X[i]) for i in range(3)]; mv(XH, X[3]); cp(NA, XH)
        for i in range(4): mv(X[i], R[i])
        zero(XH, NA)
XH = new()

CASES = {
    'ADD': lambda: (with_imm(), add32(A, B, R)), 'SUB': lambda: (with_imm(), sub32(A, B, R)),
    'AND': lambda: (with_imm(), bitwise(1, False)), 'OR': lambda: (with_imm(), bitwise(-1, True)), 'XOR': lambda: (with_imm(), bitwise(-2, True)),
    'SLT': lambda: (with_imm(), less32(A, B, R[0], True)), 'SLTU': lambda: (with_imm(), less32(A, B, R[0], False)),
    'BEQ': lambda: branch(lambda d: differs(A, B, d), True), 'BNE': lambda: branch(lambda d: differs(A, B, d), False),
    'BLT': lambda: branch(lambda d: less32(A, B, d, True), False), 'BGE': lambda: branch(lambda d: less32(A, B, d, True), True),
    'BLTU': lambda: branch(lambda d: less32(A, B, d, False), False), 'BGEU': lambda: branch(lambda d: less32(A, B, d, False), True),
    'JAL': lambda: (link(), jump()), 'JR': lambda: (link(), zero(*PC), [mv(A[i], PC[i]) for i in range(3)]),
    'JALR': lambda: (link(), zero(*PC), add32(A, I, PC, n=3)),
    'LW': lambda: load(4), 'LHU': lambda: load(2), 'LBU': lambda: load(1), 'LH': lambda: load(2, True), 'LB': lambda: load(1, True),
    'SW': lambda: store(4), 'SH': lambda: store(2), 'SB': lambda: store(1),
    'MUL': lambda: multiply(0, 3), 'MULHU': lambda: mulh(False, False), 'MULH': lambda: mulh(True, True), 'MULHSU': lambda: mulh(True, False),
    'SLL': lambda: varshift('SLL'), 'SRL': lambda: varshift('SRL'), 'SRA': lambda: varshift('SRA'),
    'OUT': lambda: (go(A[0]), raw('.')), 'OUT4': lambda: [(go(a), raw('.')) for a in A], 'IN': lambda: (go(R[0]), raw(',')),
    'HALT': lambda: zero(RUN),
}
for k in range(4):
    CASES[f'SLL{k}'] = lambda k=k: scale(A[:4 - k], I[0], R[k:])
    CASES[f'SRL{k + 1}'] = lambda k=k: rshift(k + 1, False)
    CASES[f'SRA{k + 1}'] = lambda k=k: rshift(k + 1, True)

def dispatch(k):
    if k == len(OPS) - 1: zero(OP); CASES[OPS[k]](); return
    add(E[k], 1) if False else add(DF[k], 1)
    with when(OP): zero(DF[k]); add(OP, -1); dispatch(k + 1)
    with when(DF[k]): CASES[OPS[k]]()
DF = new(len(OPS))

def tables():
    """Fill the lookup table by counting a and b through every pair of bytes."""
    a, b, go_a, go_b, s, cy, d, lt, lo, hi = new(10); ab = new(8); bb = new(8); v = new(7)
    def count(bits):
        # Add one to a number held as eight bits.
        add(C, 1)
        for x in bits:
            with when(C):
                add(x, 1); cp(x, T[0]); add(T[0], -2)
                with if_zero(T[0]): zero(x); add(C2, 1)
            mv(C2, C)
        zero(C)
    add(go_a, 1)
    with loop(go_a):
        zero(go_a); cp(a, s, d); add(go_b, 1)
        with loop(go_b):
            zero(go_b)
            cp(cy, v[CARRY]); cp(lt, v[LESS]); cp(lo, v[MLO]); cp(hi, v[MHI])
            for i in range(8):
                cp(bb[i], T[0])
                with when(T[0]): cp(ab[i], (v[AND], 1 << i))
            add(v[POW], 1)
            for i, k in enumerate((2, 4, 16)):
                cp(bb[i], T[0])
                with when(T[0]): mv(v[POW], (T[1], k)); mv(T[1], v[POW])
            cp(bb[3], v[BYTES]); cp(bb[4], (v[BYTES], 2))
            # Carry the seven values out to entry (a, b).
            cp(a, P(0), P(2)); cp(b, P(1), P(3)); pay = [P(4 + i) for i in range(7)]
            for x, p in zip(v, pay): mv(x, p)
            travel(-2048, P(0), [P(1), P(2), P(3)] + pay); travel(-8, P(1), [P(2), P(3)] + pay)
            for f, p in enumerate(pay): mv(p, D(-1 - f))
            travel(8, P(3), [P(2)]); travel(2048, P(2), [])
            # Step to the next b.
            add(s, 1); cp(s, T[0])
            with if_zero(T[0]): add(cy, 1)
            cp(d, T[0])
            with if_zero(T[0]): zero(lt); add(lt, 1)
            add(d, -1); cp(a, T[1])
            with loop(T[1]):
                add(T[1], -1); add(lo, 1); cp(lo, T[0])
                with if_zero(T[0]): add(hi, 1)
            count(bb); add(b, 1); cp(b, go_b)
        zero(s, cy, d, lt, lo, hi); count(ab); add(a, 1); cp(a, go_a)
    zero(*ab, *bb)

def loader():
    """Read chunks: a length byte, a 3-byte address, then the data."""
    n, x = new(2); at = new(3); f = new()
    go(n); raw(',')
    with loop(n):
        for c in at: go(c); raw(',')
        with loop(n):
            add(n, -1); go(x); raw(',')
            for i, c in enumerate(at): cp(c, T[i])
            access([(65536, T[2]), (256, T[1]), (1, T[0])], 1, src=[x])
            add(at[0], 1); cp(at[0], T[0])
            with if_zero(T[0]):
                add(at[1], 1); cp(at[1], T[1])
                add(f, 1)
                with when(T[1]): zero(f)
                with when(f): add(at[2], 1)
        zero(*at); go(n); raw(',')

def cpu():
    add(PC[1], 0x10); add(RUN, 1)
    with loop(RUN):
        for i in range(3): cp(PC[i], T[i])
        access([(131072, T[2]), (512, T[1]), (2, T[0])], 8, dst=[OP, RD, S1, S2] + I)
        add(PC[0], 4); cp(PC[0], T[0])
        with if_zero(T[0]):
            add(PC[1], 1); cp(PC[1], T[1]); add(E[0], 1)
            with when(T[1]): zero(E[0])
            with when(E[0]): add(PC[2], 1)
        readreg(S1, A); readreg(S2, B)
        dispatch(0)
        writereg(RD, R); zero(*I, *A, *B, C, C2, *T)

def embed(segs):
    """Write guest memory directly, as runs of plus and minus."""
    global pos
    byte = ['+' * b if b < 128 else '-' * (256 - b) for b in range(256)]
    for a, data in segs: go(D(a)); raw('>>>'.join([byte[b] for b in data])); pos = D(a + len(data) - 1)
    go(0)
def main(path, segs=None, load=True):
    global pos
    # Leave room on the left for the table.
    if segs: raw('>' * (3 * 256 * 2112)); embed(segs)
    else: add(P(0), 255); travel(2048, P(0), []); shift(2048 + 64, [])
    tables()
    if load: loader()
    cpu()
    s = ''.join(out); assert not s.strip('+-<>[].,') and s.count('[') == s.count(']')
    with open(path, 'w') as f:
        for i in range(0, len(s), 120): f.write(s[i:i + 120] + '\n')
    print(len(s), 'commands,', nl, 'scratch cells')
if __name__ == '__main__':
    # gencpu.py OUT                             the CPU alone, which reads an image
    # gencpu.py OUT ELF                         the CPU and the engine, which reads a WAD
    # gencpu.py OUT ELF WAD [game arguments]    everything in one program
    a = sys.argv[1:]
    if len(a) == 1: main(a[0])
    else:
        from mkimage import segments
        main(a[0], segments(a[1], open(a[2], 'rb').read() if len(a) > 2 else b'', ' '.join(a[3:])), len(a) == 2)
