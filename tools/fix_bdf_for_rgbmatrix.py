"""Rewrite a BDF so rpi-rgb-led-matrix renders every glyph fully.

The library (lib/bdf-font.cc) shifts each bitmap row by the BBX x-offset; a
negative offset wipes the row, and it never draws ink at or past DWIDTH.
So: move glyphs with a negative x-offset to x-offset 0, and widen DWIDTH to
cover the glyph's ink. Usage: python3 tools/fix_bdf_for_rgbmatrix.py in.bdf out.bdf [--report]
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
report = "--report" in sys.argv
lines = open(src, encoding="latin-1").read().split("\n")
out = []
i = 0
while i < len(lines):
    if not lines[i].startswith("STARTCHAR"):
        out.append(lines[i]); i += 1; continue
    j = i
    while not lines[j].startswith("ENDCHAR"):
        j += 1
    glyph = lines[i:j + 1]
    name = glyph[0].split()[1]
    di = next(k for k, l in enumerate(glyph) if l.startswith("DWIDTH"))
    bi = next(k for k, l in enumerate(glyph) if l.startswith("BBX"))
    mi = next(k for k, l in enumerate(glyph) if l.startswith("BITMAP"))
    dw, dh = map(int, glyph[di].split()[1:3])
    w, h, xo, yo = map(int, glyph[bi].split()[1:5])
    rows = [int(r, 16) for r in glyph[mi + 1:-1]]
    nbits = ((w + 7) // 8) * 8
    cols = [c for r in rows for c in range(w) if r >> (nbits - 1 - c) & 1]
    ink_right = xo + max(cols) + 1 if cols else 0
    changed = []
    if xo < 0:
        # Zeroing the offset moves the unchanged bitmap right by -xo pixels.
        pad = -xo
        xo = 0
        ink_right += pad
        changed.append(f"x-offset -{pad} -> 0 (shifted right {pad}px)")
    if ink_right > dw:
        changed.append(f"DWIDTH {dw} -> {ink_right}")
        dw = ink_right
    if changed and report:
        print(name, chr(int(glyph[1].split()[1])) if glyph[1].startswith("ENCODING") else "", "; ".join(changed))
    glyph[di] = f"DWIDTH {dw} {dh}"
    glyph[bi] = f"BBX {w} {h} {xo} {yo}"
    hexw = nbits // 4
    glyph[mi + 1:-1] = [f"{r:0{hexw}X}" for r in rows]
    out.extend(glyph)
    i = j + 1
open(dst, "w", encoding="latin-1").write("\n".join(out))
