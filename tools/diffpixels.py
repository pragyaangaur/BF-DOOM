"""Run two builds on the same input and describe the pixels that differ.
Usage: diffpixels.py FRAMES SEED|demo x -- A... -- B..."""
import sys, subprocess, random
a = sys.argv; n, seed = int(a[1]), a[2]; i = a.index('--'); j = a.index('--', i + 1)
KEYS = [0xac, 0xae, 0xad, 0xad, 0xad, 0xaf, 0xa3, 0xa3, 0xa2, 0xb6, 0xa0, 0xa1]
def frames(cmd):
    rng = random.Random(int(seed)) if seed != 'demo' else None; held = set()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE); k = 0
    while k < n:
        if p.stdout.read(1) != b'\x01': continue
        if p.stdout.read(1) == b'\x01': p.stdout.read(768)
        yield p.stdout.read(64000)
        e = []
        if rng and k < 60: e = [(1 - k % 2, 27 if k // 10 == 1 else 13)] if k % 10 < 2 and 10 <= k < 50 else []
        elif rng and rng.random() < .3: e = [(2, rng.randrange(256))]
        elif rng and rng.random() < .05: e = [(3, rng.choice([0, 1]))]
        elif rng and rng.random() <= .15:
            c = rng.choice(KEYS); d = c not in held; (held.add if d else held.discard)(c); e = [(int(d), c)]
        p.stdin.write(bytes([29, 0, len(e)] + [x for q in e for x in q])); p.stdin.flush(); k += 1
    p.kill()
for k, (x, y) in enumerate(zip(frames(a[i + 1:j]), frames(a[j + 1:]))):
    d = [q for q in range(64000) if x[q] != y[q]]
    if d: print(f'frame {k}: {len(d)} pixels,', ' '.join(f'({q % 320},{q // 320}):{x[q]}/{y[q]}' for q in d[:6]))
