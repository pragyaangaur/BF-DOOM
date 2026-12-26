"""Run a Doom build that speaks the port protocol and hash its frames.
Usage: run_native.py FRAMES DT PNG_PREFIX [play SEED] -- COMMAND...
With play, it starts a new game and then holds random keys and moves the mouse."""
import random
import sys, subprocess, hashlib, zlib, struct, time
n, dt, prefix = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
cmd = sys.argv[sys.argv.index('--') + 1:]
def png(path, pal, px):
    raw = b''.join(b'\0' + px[y*320:y*320+320] for y in range(200))
    c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', 320, 200, 8, 3, 0, 0, 0)) + c(b'PLTE', pal) + c(b'IDAT', zlib.compress(raw)) + c(b'IEND', b''))
opts = sys.argv[4:sys.argv.index('--')]
rng = random.Random(int(opts[1])) if opts else None; held = set()
KEYS = [0xac, 0xae, 0xad, 0xad, 0xad, 0xaf, 0xa3, 0xa3, 0xa2, 0xb6, 0xa0, 0xa1]
def events(i):
    if not rng: return []
    if i < 60: return [(1 - i % 2, 27 if i // 10 == 1 else 13)] if i % 10 < 2 and 10 <= i < 50 else []
    if rng.random() < .3: return [(2, rng.randrange(256))]
    if rng.random() < .05: return [(3, rng.choice([0, 1]))]
    if rng.random() > .15: return []
    k = rng.choice(KEYS); down = k not in held; (held.add if down else held.discard)(k); return [(int(down), k)]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
text, pal, hashes, t0 = bytearray(), bytes(768), [], time.time()
while len(hashes) < n:
    c = p.stdout.read(1)
    if not c: break
    if c != b'\x01': text += c; continue
    if p.stdout.read(1) == b'\x01': pal = p.stdout.read(768)
    px = p.stdout.read(64000)
    if len(px) < 64000: break
    i = len(hashes); hashes.append(hashlib.sha256(pal + px).hexdigest())
    if i % 50 == 0 or i == n - 1: png(f'{prefix}{i:05d}.png', pal, px)
    e = events(i); p.stdin.write(bytes([dt & 255, dt >> 8, len(e)] + [x for q in e for x in q])); p.stdin.flush()
    print(f'frame {i} {time.time()-t0:.2f}s', file=sys.stderr) if i % 50 == 0 else None
p.kill()
open(prefix + 'hashes.txt', 'w').write('\n'.join(hashes) + '\n')
open(prefix + 'console.txt', 'wb').write(text)
print(len(hashes), 'frames', hashlib.sha256('\n'.join(hashes).encode()).hexdigest()[:16], f'{time.time()-t0:.2f}s'); print(text[-600:].decode('latin1'))
