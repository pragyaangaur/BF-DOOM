"""An optimising compiler from Brainfuck to C.

Usage: bfc.py [--plain] PROGRAM.bf OUT.c

The compiler runs the program symbolically. It splits the tape into S lanes by
cell index modulo S, where S divides every stride the head uses inside loops. A
lane is "quiet" if every cell in it is known at compile time to be zero
except for the ones being tracked. When a loop only counts down and moves
tracked cells sideways through quiet lanes, its result has a closed form: the
head moves by count * stride. Quiet cells then become C variables, and the
other lanes become ordinary arrays. Lanes start out quiet, and any lane that
breaks the rule is demoted and the analysis starts again. If the head's
position cannot be followed, the compiler uses a plain translation instead."""
import os, re, sys
from math import gcd
sys.setrecursionlimit(100000)

ADD, MOVE, IN, OUT, LOOP = range(5)
def prefix(src):
    """Run the commands before the first loop, input or output here and now.
    Returns the head position, the cells they set, and the rest of the program."""
    m = re.search(r'[\[.,]', src); end = m.start() if m else len(src); at, cells = 0, {}
    for t in re.findall(r'\++|-+|>+|<+', src[:end]):
        c = t[0]
        if c == '>': at += len(t)
        elif c == '<': at -= len(t)
        else: cells[at] = (cells.get(at, 0) + (len(t) if c == '+' else -len(t))) % 256
    return at, {k: v for k, v in cells.items() if v}, src[end:]
def parse(src):
    stack, cur = [], []
    for m in re.finditer(r'[-+]+|[<>]+|\[|\]|\.|,', src):
        t = m.group(); c = t[0]
        if c in '+-': cur.append((ADD, t.count('+') - t.count('-')))
        elif c in '<>': cur.append((MOVE, t.count('>') - t.count('<')))
        elif c == '[': stack.append(cur); cur = []
        elif c == ']': body = cur; cur = stack.pop(); cur.append((LOOP, body, info(body)))
        else: cur.append((OUT if c == '.' else IN,))
    if stack: raise SystemExit('unmatched bracket')
    return cur
def info(body):
    """For a loop with no inner loops or input and output: net move and cell changes."""
    off, d = 0, {}
    for op in body:
        if op[0] == ADD: d[off] = (d.get(off, 0) + op[1]) % 256
        elif op[0] == MOVE: off += op[1]
        else: return None
    return off, {k: v for k, v in d.items() if v}
def strides(body, acc):
    for op in body:
        if op[0] == LOOP:
            net = sum(o[1] for o in op[1] if o[0] == MOVE)
            if net: acc.append(abs(net))
            strides(op[1], acc)
    return acc

# Values are linear forms modulo 256: (constant, ((symbol, factor), ...)).
def const(n): return (n % 256, ())
ZERO = const(0)
UNK = 'unknown'      # the value sits in the cell's C variable
def vadd(a, b, k=1):
    if not b[1]: return ((a[0] + k * b[0]) % 256, a[1])
    t = dict(a[1])
    for s, c in b[1]:
        c = (t.get(s, 0) + k * c) % 256
        if c: t[s] = c
        else: t.pop(s, None)
    return ((a[0] + k * b[0]) % 256, tuple(sorted(t.items())))
def cexpr(v):
    p = [(f'v{s}' if c == 1 else f'-v{s}' if c == 255 else f'{c}*v{s}') for s, c in v[1]]
    if v[0] or not p: p.append(str(v[0]))
    return '+'.join(p) if len(p) == 1 and (not v[1] or v[1][0][1] == 1) else f'(u8)({"+".join(p)})'

class Demote(Exception): pass
class GiveUp(Exception): pass
class NotClosed(Exception): pass

class State:
    __slots__ = ('key', 'off', 'cells', 'dyn')
    def __init__(s): s.key, s.off, s.cells, s.dyn = (), 0, {}, {}
    def copy(s):
        n = State(); n.key, n.off, n.cells, n.dyn = s.key, s.off, dict(s.cells), {k: list(v) for k, v in s.dyn.items()}; return n

class Compiler:
    def __init__(self, ast, S, start, init):
        self.ast, self.S, self.loud, self.start, self.init = ast, S, set(), start, init
        # A lane that starts with many values is clearly memory, so skip the attempt to track it.
        n = {}
        for k in init: n[k % S] = n.get(k % S, 0) + 1
        self.loud = {k for k, c in n.items() if c > 4096}
    def fresh(self): self.n += 1; return self.n
    def run(self):
        while True:
            self.n = 0; self.vars = set(); self.out = []; self.st = State(); self.trial = False; self.last_if = None; self.lo = self.hi = 0
            self.st.off = self.start; self.st.cells = {((), k): const(v) for k, v in self.init.items() if k % self.S not in self.loud}
            try: self.block(self.ast); self.flush_dyn(); return
            except Demote as e:
                self.loud.add(e.args[0]); print('lane', e.args[0], 'is memory', file=sys.stderr)
    # Emission. Items are strings or ['if', cond, body, tail, else body, else tail] or ['while', cell, body].
    def emit(self, x):
        if self.trial: raise NotClosed
        self.out.append(x)
    def var(self, a):
        key, off = a; self.vars.add(a)
        return 'c' + ''.join(f'_{s}x{c}'.replace('-', 'm') for s, c in key) + f'_{off}'.replace('-', 'm')
    # Cell access.
    def addr(self): return (self.st.key, self.st.off)
    def index(self, a):
        key, off = a; lane = off % self.S
        c = (off - lane) // self.S
        self.lo = min(self.lo, c + sum(255 * k // self.S for _, k in key if k < 0)); self.hi = max(self.hi, c + sum(255 * k // self.S for _, k in key if k > 0))
        return f'm{lane}[{c}' + ''.join(f'+{k // self.S}*v{s}' if k > 0 else f'{k // self.S}*v{s}' for s, k in key) + ']'
    def flush_dyn(self, lane=None, but=None):
        for a, e in list(self.st.dyn.items()):
            if lane is not None and (a[1] % self.S != lane or a[0] == but): continue
            if e[0] != e[1]: self.emit(f'{self.index(a)}={cexpr(e[0])};'); e[1] = e[0]; self.stores += 1
    stores = 0
    def get(self, a):
        lane = a[1] % self.S
        if lane in self.loud:
            if self.trial: raise NotClosed
            e = self.st.dyn.get(a)
            if e is None:
                self.flush_dyn(lane, a[0]); s = self.fresh(); self.emit(f'u8 v{s}={self.index(a)};')
                v = (0, ((s, 1),)); self.st.dyn[a] = e = [v, v]
            return e[0]
        v = self.st.cells.get(a)
        if v is None:
            if a[0]:
                # A cell away from home is zero only if home has nothing in the lane that it could meet.
                for b, w in self.st.cells.items():
                    if b[0] != a[0] and b[1] % self.S == lane and w != ZERO: self.demote(lane)
            return ZERO
        if v is UNK:
            if self.trial: raise NotClosed
            s = self.fresh(); self.emit(f'u8 v{s}={self.var(a)};'); v = (0, ((s, 1),)); self.st.cells[a] = v
        return v
    def demote(self, lane):
        if self.trial: raise NotClosed
        raise Demote(lane)
    def put(self, a, v):
        lane = a[1] % self.S
        if lane in self.loud:
            if self.trial: raise NotClosed
            e = self.st.dyn.get(a)
            if e is None: e = self.st.dyn[a] = [None, None]
            if v != e[0]:
                # A write may alias a cached cell at a different symbolic place.
                self.flush_dyn(lane, a[0])
                for b in [b for b in self.st.dyn if b[1] % self.S == lane and b[0] != a[0]]: del self.st.dyn[b]
            e[0] = v
        else: self.st.cells[a] = v
    def name(self, v):
        """Turn a value into a single symbol or a constant."""
        if not v[1] or (v[0] == 0 and len(v[1]) == 1 and v[1][0][1] == 1): return v
        s = self.fresh(); self.emit(f'u8 v{s}={cexpr(v)};'); n = (0, ((s, 1),))
        # Rename every copy, so that a return trip cancels the trip out.
        for b, w in self.st.cells.items():
            if w == v: self.st.cells[b] = n
        return n
    # Execution.
    def block(self, ops):
        st = self.st
        for op in ops:
            k = op[0]
            if k == MOVE: self.st.off += op[1]
            elif k == ADD: a = self.addr(); self.put(a, vadd(self.get(a), const(op[1])))
            elif k == LOOP: self.loop(op)
            elif k == OUT: self.emit(f'out({cexpr(self.get(self.addr()))});')
            else:
                s = self.fresh(); self.emit(f'u8 v{s}=in();'); self.put(self.addr(), (0, ((s, 1),)))
    def loop(self, op):
        _, body, inf = op; a = self.addr(); v = self.get(a)
        if v == ZERO: return
        if inf and inf[0] == 0 and inf[1].get(0) in (1, 255):
            sign = 1 if inf[1][0] == 255 else -1
            for off, d in inf[1].items():
                if off: b = (a[0], a[1] + off); self.put(b, vadd(self.get(b), v, d * sign))
            self.put(a, ZERO); return
        if any(o[0] in (IN, OUT) for o in body): r = None
        else: r = self.closed(body, a, v)
        if r: return
        if self.trial: raise NotClosed
        self.control(body, a, v)
    def closed(self, body, a, v):
        """Try the travelling loop rule. Returns True if it applied."""
        st, outer = self.st, self.trial
        if a[1] % self.S in self.loud: return False
        t = State(); t.key, t.off = st.key, st.off; name = {}
        for b, w in st.cells.items():
            if w == ZERO: continue
            if b[0] != st.key: continue
            s = self.fresh(); t.cells[b] = (0, ((s, 1),)); name[b] = t.cells[b]
        self.st, self.trial, keep = t, True, len(self.out)
        try: self.block(body)
        except NotClosed: return False
        finally: self.st, self.trial, end = st, outer, self.st
        s = end.off - st.off
        if s == 0 or s % self.S or end.key != st.key: return False
        moved = []
        final = {b: w for b, w in end.cells.items() if w != ZERO}
        for b, w in name.items():
            if final.get(b) == w: del final[b]; continue
            want = vadd(w, const(255)) if b == a else w
            c = (b[0], b[1] + s)
            if final.pop(c, None) != want: return False
            moved.append(b)
        if final or a not in moved: return False
        lanes = {b[1] % self.S for b in moved}
        for b, w in st.cells.items():
            if w != ZERO and b[1] % self.S in lanes and b not in moved: return False
        if v[1] and outer and not (v[0] == 0 and len(v[1]) == 1 and v[1][0][1] == 1): raise NotClosed
        n = self.name(v); vals = [(b, st.cells[b]) for b in moved if b != a]
        for b in moved: st.cells[b] = ZERO
        if n[1]:
            k = dict(st.key); y = n[1][0][0]; k[y] = k.get(y, 0) + s
            if not k[y]: del k[y]
            st.key = tuple(sorted(k.items())); shift = 0
        else: shift = s * n[0]
        st.off += shift
        for b, w in vals:
            c = (st.key, b[1] + shift)
            if c[1] % self.S not in self.loud and w is not UNK: st.cells[c] = w
            elif w is UNK: raise GiveUp('travel with unknown cell')
        return True
    def settle(self, key):
        """Cells left away from the current place must be zero in a quiet lane."""
        for b, w in self.st.cells.items():
            if w != ZERO and b[0] and b[0] != key: print('left behind', b, w, file=sys.stderr) or self.demote(b[1] % self.S)
        for b in [b for b, w in self.st.cells.items() if w == ZERO]: del self.st.cells[b]
    def control(self, body, a, v):
        # The second half of an if and else pair: a flag cell that the last if cleared.
        L = self.last_if
        if L and self.out and self.out[-1] is L[0] and L[4] == self.st.cells and L[1].cells.get(a, ZERO)[1:] == ((),) and L[1].cells.get(a, ZERO) != ZERO and L[2].cells.get(a, ZERO) == ZERO and L[1].key == self.st.key:
            node, s0, s1, start = L[0], L[1], L[2], L[3]
            st = s0.copy(); st.off = a[1]; st.cells[start] = ZERO; st.dyn = {k: list(e) for k, e in s0.dyn.items()}
            save, self.out, self.st, n0 = self.out, [], st, self.stores
            self.last_if = None; self.block(body)
            if self.get(self.addr()) == ZERO and self.addr() == a:
                self.flush_dyn(); self.settle(a[0]); node[4] = self.out; s2 = self.st; self.out = save
                self.merge(node, s1, s2, s0, L[5] or self.stores != n0); self.last_if = None; return
            raise GiveUp('else body does not close')
        self.settle(a[0]); self.flush_dyn()
        s0 = self.st.copy(); save, n0 = self.out, self.stores
        # First treat it as an if: the body runs once and clears the cell.
        self.out = []; self.last_if = None; self.block(body)
        if self.addr() == a and self.st.cells.get(a, ZERO) == ZERO if a[1] % self.S not in self.loud else False:
            self.flush_dyn(); self.settle(a[0]); s1 = self.st
            if not v[1]: self.out = save + self.out; self.last_if = None; return
            node = ['if', cexpr(v), self.out, [], [], []]; self.out = save; self.out.append(node)
            s2 = s0.copy(); s2.cells.pop(a, None); wrote = self.stores != n0
            self.merge(node, s1, s2, s0, wrote); self.st.off = a[1]
            self.last_if = (node, s0, s1, a, dict(self.st.cells), wrote); return
        if self.st.key != a[0] or self.st.off != a[1]: raise GiveUp('unbalanced loop')
        # A real loop. Widen until the set of changed cells is stable.
        changed = {a}
        while True:
            st = s0.copy(); st.dyn = {}
            for c in changed: st.cells[c] = UNK
            head = st.copy(); self.st, self.out, self.last_if = st, [], None
            if a[1] % self.S in self.loud: raise GiveUp('loop on memory')
            self.block(body)
            if self.addr() != a: raise GiveUp('unbalanced loop')
            self.flush_dyn(); self.settle(a[0]); e = self.st
            new = {c for c in set(e.cells) | set(head.cells) if e.cells.get(c, ZERO) != head.cells.get(c, ZERO) and c not in changed}
            if not new: break
            changed |= new
        for c in changed:
            w = e.cells.get(c, ZERO)
            if w is not UNK: self.out.append(f'{self.var(c)}={cexpr(w)};')
        inner, self.out = self.out, save
        for c in changed:
            w = s0.cells.get(c, ZERO)
            if w is not UNK: self.out.append(f'{self.var(c)}={cexpr(w)};')
        self.out.append(['while', self.var(a), inner])
        head.cells[a] = ZERO; head.off = a[1]; self.st = head; self.last_if = None
    def merge(self, node, s1, s2, s0, wrote):
        st = State(); st.key, st.off = s0.key, s0.off; node[3], node[5] = [], []
        for c in set(s1.cells) | set(s2.cells):
            x, y = s1.cells.get(c, ZERO), s2.cells.get(c, ZERO)
            if x == y: st.cells[c] = x; continue
            st.cells[c] = UNK
            if x is not UNK: node[3].append(f'{self.var(c)}={cexpr(x)};')
            if y is not UNK: node[5].append(f'{self.var(c)}={cexpr(y)};')
        if not wrote: st.dyn = {k: list(e) for k, e in s0.dyn.items()}
        self.st = st
    # Output.
    def text(self, items, w):
        for x in items:
            if isinstance(x, str): w(x + '\n')
            elif x[0] == 'if':
                w(f'if({x[1]}){{\n'); self.text(x[2], w); self.text(x[3], w)
                if x[4] or x[5]: w('}else{\n'); self.text(x[4], w); self.text(x[5], w)
                w('}\n')
            else: w(f'while({x[1]}){{\n'); self.text(x[2], w); w('}\n')

HEAD = '''#include <string.h>
typedef unsigned char u8;
#ifdef BF_HOST   /* A host program supplies the input and output and calls bf_main. */
u8 in(void); void out(u8 c);
#define main bf_main
#define finish()
#else
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#define getchar_unlocked getchar
#define putchar_unlocked putchar
#endif
#define finish() fflush(stdout)
static void out(u8 c) { putchar_unlocked(c); }
static u8 in(void) { fflush(stdout); int c = getchar_unlocked(); if (c == EOF) exit(0); return c; }
#endif
#if defined(__wasm__)
static u8 *tape(long lo, long hi) { return (u8 *)(__builtin_wasm_memory_grow(0, (hi - lo + 65535) / 65536) * 65536) - lo; }
#elif defined(_WIN32)
#include <windows.h>
static u8 *tape(long lo, long hi) { return (u8 *)VirtualAlloc(0, hi - lo, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) - lo; }
#else
#include <sys/mman.h>
static u8 *tape(long lo, long hi) { u8 *p = mmap(0, hi - lo, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE | MAP_NORESERVE, -1, 0); if (p == MAP_FAILED) __builtin_trap(); return p - lo; }
#endif
'''
def blob(f, path, n, cells):
    """Store starting cell values in a side file that the C program includes."""
    lo, hi = min(cells), max(cells) + 1; b = bytearray(hi - lo)
    for k, v in cells.items(): b[k - lo] = v
    name = f'{path}.{n}'
    with open(name, 'wb') as g: g.write(b)
    f.write(f'static const u8 b{n}[] = {{\n#embed "{os.path.basename(name)}"\n}};\n')
    return f'memcpy(m{n} + ({lo}L), b{n}, {hi - lo});\n'
def plain(ast, f, path, start, init):
    """The simple translation, which is correct for every program."""
    w = f.write
    def go(ops):
        off = 0
        def sync():
            nonlocal off
            if off: w(f'p+={off};\n'); off = 0
        for op in ops:
            if op[0] == MOVE: off += op[1]
            elif op[0] == ADD: w(f'p[{off}]+={op[1]};\n')
            elif op[0] == OUT: w(f'out(p[{off}]);\n')
            elif op[0] == IN: w(f'p[{off}]=in();\n')
            else:
                inf = op[2]
                if inf and inf[0] == 0 and inf[1].get(0) == 255:
                    for o, d in inf[1].items():
                        if o: w(f'p[{off + o}]+={d}*p[{off}];\n')
                    w(f'p[{off}]=0;\n')
                else: sync(); w('while(*p){\n'); go(op[1]); w('}\n')
        sync()
    w(HEAD); load = blob(f, path, 0, init) if init else ''
    w('int main(void) {\nu8 *m0 = tape(-(1L<<20), 1L<<30);\n' + load + f'u8 *p = m0 + {start};\n'); go(ast); w('finish(); return 0; }\n')
def translate(src, f, path, only_plain):
    start, init, rest = prefix(src.replace('\n', '')); ast = parse(rest)
    if not only_plain:
        S = 0
        for s in strides(ast, []): S = gcd(S, s)
        S = S or 1; c = Compiler(ast, S, start, init)
        try:
            c.run(); f.write(HEAD); loads = []
            for n in sorted(c.loud):
                part = {(k - n) // S: v for k, v in init.items() if k % S == n}
                if part: loads.append(blob(f, path, n, part)); c.lo, c.hi = min(c.lo, min(part)), max(c.hi, max(part))
            f.write('int main(void) {\n')
            for n in sorted(c.loud): f.write(f'u8 *restrict m{n} = tape({c.lo - 4096}L, {c.hi + 4096}L);\n')
            f.writelines(loads); names = sorted(c.var(a) for a in list(c.vars))
            if names: f.write('u8 ' + ','.join(n + '=0' for n in names) + ';\n')
            c.text(c.out, f.write); f.write('finish(); return 0; }\n')
            print(f'lanes {S}, memory lanes {sorted(c.loud)}, {c.n} symbols', file=sys.stderr); return
        except GiveUp as e: print('plain translation:', e, file=sys.stderr); f.seek(0); f.truncate()
    plain(ast, f, path, start, init)
if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--plain']
    with open(args[0]) as g: src = g.read()
    with open(args[1], 'w') as f: translate(src, f, args[1], '--plain' in sys.argv)
