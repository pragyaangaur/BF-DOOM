"""Draw the README pictures from the Brainfuck source. Usage: pictures.py DOOM.bf OUTDIR"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
src = open(sys.argv[1], 'rb').read().replace(b'\n', b''); out = sys.argv[2]; a = np.frombuffer(src, np.uint8)
F = lambda n, i=0: ImageFont.truetype('/System/Library/Fonts/Menlo.ttc', n, index=i)
BG, INK, DIM, GREEN, AMBER, BLUE = (13, 18, 16), (225, 240, 230), (110, 140, 122), (93, 242, 160), (255, 180, 84), (96, 165, 250)
# The banner: letters made of source code, taken from the CPU's part of the file.
W, H, cw, ch = 1600, 560, 10, 18; m = Image.new('L', (W // cw, H // ch)); big = Image.new('L', (W, H)); d = ImageDraw.Draw(big)
f = F(330, 1); b = d.textbbox((0, 0), 'BF DOOM', font=f); f = F(int(330 * (W - 120) / (b[2] - b[0])), 1); b = d.textbbox((0, 0), 'BF DOOM', font=f)
d.text(((W - b[2] - b[0]) / 2, (H - b[3] - b[1]) / 2), 'BF DOOM', 255, font=f)
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); s = src[-600000:].decode(); t = []; run = 0
for c in s:   # shorten long pointer runs so that the texture is not all arrows
    run = run + 1 if t and t[-1] == c else 0
    if run < 3: t.append(c)
k = 0
for y in range(H // ch):
    for x in range(W // cw):
        on = big.getpixel((x * cw + 5, y * ch + 9)) > 100; d.text((x * cw, y * ch), t[k], GREEN if on else (34, 52, 43), font=F(16, 1 if on else 0)); k += 1
im.save(out + '/banner.png', optimize=True)
# The map: every pixel is a group of commands, coloured by the mix inside it.
w, h = 1600, 700; per = len(a) // (w * h) + 1; n = len(a) // per; g = a[:n * per].reshape(n, per)
share = lambda cs: np.isin(g, np.frombuffer(cs, np.uint8)).mean(1)
mv, pl, mi, lo = share(b'<>'), share(b'+'), share(b'-'), share(b'[].,')
px = np.array(BG)[None] + mv[:, None] * np.array([83, 147, 234]) + pl[:, None] * np.array([80, 224, 144]) + mi[:, None] * np.array([242, 162, 74]) + np.minimum(lo * 12, 1)[:, None] * np.array([200, 200, 200])
full = np.tile(np.array(BG, float), (w * h, 1)); full[:n] = px; pic = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8).reshape(h, w, 3))
im = Image.new('RGB', (w, h + 70), BG); im.paste(pic, (0, 0)); d = ImageDraw.Draw(im); x = 20
for col, name in ((GREEN, '+'), (AMBER, '-'), (BLUE, '< and >'), (INK, '[ ] . ,')): d.rectangle((x, h + 25, x + 20, h + 45), col); d.text((x + 30, h + 22), name, INK, font=F(20)); x += 60 + 13 * len(name) + 20
label = f'{len(a):,} commands, {per} in each pixel'; d.text((w - 20 - d.textlength(label, font=F(20)), h + 22), label, DIM, font=F(20)); im.save(out + '/map.png', optimize=True)
# The tape: three lanes, and a head that carries its load to an address and back.
W, H = 1600, 620; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); names = [('memory', GREEN), ('travelling load', AMBER), ('scratch', BLUE)]
d.text((40, 30), 'One tape, three lanes', INK, font=F(34, 1)); c = 48; x0 = 40; y = 150
fill = {0: '1F', 3: '80', 6: '04', 9: 'C2', 12: '00', 15: '37', 18: '9A', 21: '05', 24: '11', 27: 'E0', 30: '7B'}
for i in range(31):
    col = names[i % 3][1]; d.rectangle((x0 + i * c, y, x0 + i * c + c - 5, y + c), tuple(v // 5 for v in col), col, 2)
    v = fill.get(i) or {1: '08', 4: '08', 2: '3', 5: '1'}.get(i, '0'); q = d.textlength(v, font=F(18)); d.text((x0 + i * c + (c - 5 - q) / 2, y + 12), v, INK if v != '0' else tuple(k // 2 for k in col), font=F(18))
for j, (nm, col) in enumerate(names): d.rectangle((40 + j * 330, 96, 60 + j * 330, 116), col); d.text((72 + j * 330, 92), nm, INK, font=F(20))
def arrow(xa, xb, yy, col, s, ty):
    d.line((xa, yy, xb, yy), col, 4); k = 14 if xb > xa else -14; d.polygon([(xb, yy), (xb - k, yy - 9), (xb - k, yy + 9)], col); d.text((min(xa, xb) + 10, ty), s, INK, font=F(20))
arrow(x0 + 70, x0 + 24 * c + 20, 250, AMBER, '1. the address counts down while the load moves right, three cells per step', 262)
arrow(x0 + 24 * c + 20, x0 + 70, 330, AMBER, '2. a second copy of the address brings the load and the byte 11 home', 342)
d.text((40, 420), 'What the compiler proves', INK, font=F(28, 1))
for i, s in enumerate(('The travelling lane is always zero, except for the load itself.', 'So the walk out and the walk back can be written as one array read:')): d.text((40, 468 + 30 * i), s, DIM, font=F(20))
d.text((40, 548), 'v = memory[address];', GREEN, font=F(26, 1)); im.save(out + '/tape.png', optimize=True)
