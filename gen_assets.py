#!/usr/bin/env python3
"""VBXE Fireplace - asset generator (milestone 1).

Builds the 336x240 room scene, the log/grate overlay, the 256-colour
palette, fire tables and the XDL/BCB blocks, and writes them as MADS
source (assets.asm).  Also writes preview.png with a simulated fire.
"""
import random
import numpy as np
from PIL import Image

W, H = 336, 240
FW, FH = 48, 40           # fire buffer (cells), zoomed x3 -> 144x120
FMIN = 196                # fire values below this die (palette 192..255)

# Screen layout -------------------------------------------------------
OPEN_X, OPEN_Y, OPEN_W, OPEN_H = 156, 92, 144, 120   # firebox opening
LOG_H = 42
LOG_Y = OPEN_Y + OPEN_H - LOG_H                      # 186

# VRAM map ------------------------------------------------------------
V_SCREEN = 0x00000
V_FIRE = 0x14000
V_XDL = 0x15000
V_BCB = 0x14900          # in the fire bank, so the CPU can move sparks/flakes
V_BCB_SAVE = 0x15180
V_LOGS = 0x1C000
V_STRIP = 0x14E00        # spark brightness strip (16) + flake colours (2)
V_WINSAVE = 0x1E000
V_WINMASK = 0x20000
WG_X, WG_Y, WG_W, WG_H = 24, 48, 80, 94   # window glass region
NSPARK, NFLAKE = 12, 30
V_FIREBOX = 0x17000      # firebox incl. decorations hanging over it
V_FBCLEAN = 0x40000      # firebox as drawn, no decorations
V_SANTA = 0x45000        # 2 frames, at $45000 and $45200

rng = random.Random(1225)
pal = [(0, 0, 0)] * 256
img = np.zeros((H, W), np.uint8)


def setpal(i, rgb):
    pal[i] = tuple(int(max(0, min(255, c))) for c in rgb)


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def rect(x0, y0, x1, y1, c):          # inclusive-exclusive
    img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] = c


# ---- palette: scene colours 1..95 ------------------------------------
# wallpaper: 4 vertical bands x 2 stripe shades (1..8)
for b in range(4):
    base = lerp((20, 44, 30), (34, 66, 44), b / 3)
    setpal(1 + b * 2, base)
    setpal(2 + b * 2, tuple(c * 1.15 for c in base))
# wainscot wood 9..12
for i, c in enumerate([(70, 38, 20), (86, 48, 26), (56, 30, 16), (110, 64, 34)]):
    setpal(9 + i, c)
# floor planks 13..16
for i, c in enumerate([(92, 54, 28), (104, 62, 32), (80, 46, 24), (40, 22, 12)]):
    setpal(13 + i, c)
# window frame 17..19
for i, c in enumerate([(232, 226, 210), (196, 188, 170), (150, 142, 128)]):
    setpal(17 + i, c)
# night sky 20..27
for i in range(8):
    setpal(20 + i, lerp((6, 10, 34), (40, 56, 104), i / 7))
setpal(28, (220, 230, 245))   # snow
setpal(29, (170, 186, 214))   # snow shade
setpal(30, (10, 22, 26))      # pine silhouettes
setpal(31, (252, 250, 220))   # star / moon
# mantel 32..34
setpal(32, (150, 92, 50))
setpal(33, (112, 64, 32))
setpal(34, (60, 32, 16))
# bricks 35..38, mortar 39
for i, c in enumerate([(150, 52, 36), (132, 44, 30), (166, 64, 42), (120, 40, 30)]):
    setpal(35 + i, c)
setpal(39, (150, 136, 120))
setpal(40, (36, 34, 34))      # iron border round opening
# firebox: soot bricks 41..43, mortar 44, sides 45..46, top 47
setpal(41, (46, 26, 20))
setpal(42, (38, 22, 18))
setpal(43, (54, 30, 22))
setpal(44, (24, 16, 14))
setpal(45, (30, 18, 14))
setpal(46, (22, 14, 12))
setpal(47, (8, 6, 6))
# hearth stone 48..51
for i, c in enumerate([(150, 146, 138), (126, 122, 116), (104, 100, 96), (176, 172, 164)]):
    setpal(48 + i, c)
# logs 52..57, end rings 58..59, char 60, embers 61..62, iron 63..64
for i, c in enumerate([(96, 58, 30), (80, 46, 24), (66, 38, 20), (112, 70, 36),
                       (54, 30, 16), (124, 82, 44)]):
    setpal(52 + i, c)
setpal(58, (196, 156, 104))
setpal(59, (160, 120, 76))
setpal(60, (28, 20, 18))
setpal(61, (230, 90, 10))
setpal(62, (255, 160, 40))
setpal(63, (52, 52, 56))
setpal(64, (84, 84, 90))

# ---- fire palette 1..63 (0 = transparent) ---------------------------
keys = [(0.0, (34, 6, 2)), (0.15, (96, 12, 0)), (0.35, (186, 36, 0)),
        (0.55, (240, 96, 4)), (0.75, (255, 168, 24)), (0.90, (255, 222, 90)),
        (1.0, (255, 250, 200))]
FIRE_PAL = [(0, 0, 0)]
for i in range(1, 64):
    t = (i - 1) / 62
    for k in range(len(keys) - 1):
        if keys[k][0] <= t <= keys[k + 1][0]:
            tt = (t - keys[k][0]) / (keys[k + 1][0] - keys[k][0])
            FIRE_PAL.append(lerp(keys[k][1], keys[k + 1][1], tt))
            break

# ---- scene -----------------------------------------------------------
# wallpaper
for y in range(H):
    band = min(3, y * 4 // 170)
    for x0 in range(0, W, 12):
        rect(x0, y, x0 + 12, y + 1, 1 + band * 2 + ((x0 // 12) & 1))
# chair rail + wainscot (left of fireplace)
rect(0, 158, W, 162, 12)
rect(0, 162, W, 216, 9)
for px in range(4, W, 40):
    rect(px, 168, px + 32, 210, 10)
    rect(px, 168, px + 32, 170, 12)
    rect(px, 208, px + 32, 210, 11)
# floor
for y in range(216, H):
    row = (y - 216) // 6
    rect(0, y, W, y + 1, 13 + (row % 3))
    if (y - 216) % 6 == 5:
        rect(0, y, W, y + 1, 16)
    else:
        off = (row * 53) % 64
        for sx in range(off, W, 64):
            rect(sx, y, sx + 1, y + 1, 16)

# window
WX0, WY0, WX1, WY1 = 16, 40, 112, 150
rect(WX0, WY0, WX1, WY1, 18)
rect(WX0 + 2, WY0 + 2, WX1 - 2, WY1 - 2, 17)
GX0, GY0, GX1, GY1 = WX0 + 8, WY0 + 8, WX1 - 8, WY1 - 8
for y in range(GY0, GY1):
    rect(GX0, y, GX1, y + 1, 20 + min(7, (y - GY0) * 8 // (GY1 - GY0)))
# pines and snow ground
for (cx, h) in [(34, 34), (52, 22), (78, 40), (96, 26)]:
    for dy in range(h):
        half = 1 + dy * 9 // h
        y = GY1 - 14 - h + dy
        rect(max(GX0, cx - half), y, min(GX1, cx + half + 1), y + 1, 30)
for y in range(GY1 - 16, GY1):
    rect(GX0, y, GX1, y + 1, 28 if y > GY1 - 12 else 29)
for (sx, sy) in [(30, 56), (60, 52), (88, 62), (44, 74), (100, 50), (72, 80)]:
    img[sy, sx] = 31
for yy in range(52, 69):          # crescent moon
    for xx in range(80, 97):
        if (xx - 88) ** 2 + (yy - 60) ** 2 <= 20 and (xx - 91) ** 2 + (yy - 58) ** 2 > 16:
            img[yy, xx] = 31
# muntins
mx = (GX0 + GX1) // 2
my = (GY0 + GY1) // 2
rect(mx - 2, GY0, mx + 2, GY1, 17)
rect(GX0, my - 2, GX1, my + 2, 17)
rect(GX0, GY0, GX1, GY0 + 1, 19)
rect(GX0, GY0, GX0 + 1, GY1, 19)
# sill
rect(WX0 - 6, WY1, WX1 + 6, WY1 + 6, 17)
rect(WX0 - 6, WY1 + 5, WX1 + 6, WY1 + 7, 19)

# fireplace surround (bricks)
SX0, SY0, SX1, SY1 = 136, 70, 320, 212
for y in range(SY0, SY1):
    r = (y - SY0) // 7
    if (y - SY0) % 7 == 6:
        rect(SX0, y, SX1, y + 1, 39)
        continue
    off = 0 if r % 2 == 0 else 12
    for bx in range(SX0 - 24 + off, SX1, 24):
        shade = 35 + ((bx * 7 + r * 13) // 24) % 4
        rect(max(SX0, bx), y, min(SX1, bx + 23), y + 1, shade)
        if SX0 <= bx + 23 < SX1:
            rect(bx + 23, y, bx + 24, y + 1, 39)
# mantel
rect(124, 56, 332, 70, 33)
rect(124, 56, 332, 58, 32)
rect(124, 68, 332, 70, 34)
rect(132, 70, 324, 72, 34)
# opening border
rect(OPEN_X - 3, OPEN_Y - 3, OPEN_X + OPEN_W + 3, OPEN_Y + OPEN_H, 40)
# firebox interior
OX0, OY0, OX1, OY1 = OPEN_X, OPEN_Y, OPEN_X + OPEN_W, OPEN_Y + OPEN_H
rect(OX0, OY0, OX1, OY1, 47)
BX0, BX1 = OX0 + 22, OX1 - 22
for y in range(OY0 + 10, OY1):
    r = (y - OY0) // 6
    if (y - OY0) % 6 == 5:
        rect(BX0, y, BX1, y + 1, 44)
        continue
    off = 0 if r % 2 == 0 else 10
    for bx in range(BX0 - 20 + off, BX1, 20):
        rect(max(BX0, bx), y, min(BX1, bx + 19), y + 1, 41 + (bx // 20 + r) % 3)
        if BX0 <= bx + 19 < BX1:
            img[y, bx + 19] = 44
for y in range(OY0, OY1):          # side walls (perspective)
    k = max(0, 22 - (y - OY0) * 22 // 14) if y < OY0 + 14 else 0
    rect(OX0, y, BX0, y + 1, 45)
    rect(BX1, y, OX1, y + 1, 45)
    d = (y - OY0) * 22 // OPEN_H
    rect(OX0, y, OX0 + 22 - d, y + 1, 46)
    rect(OX1 - 22 + d, y, OX1, y + 1, 46)
rect(OX0, OY0, OX1, OY0 + 10, 47)
# hearth
rect(128, 212, 328, 224, 49)
rect(128, 212, 328, 214, 51)
rect(128, 222, 328, 224, 50)
for sx in range(128 + 50, 328, 50):
    rect(sx, 214, sx + 1, 222, 50)

# ---- move scene colours up to 64.., fire owns 1..63 --------------------
SCENE_OFS = 64
img = np.where(img > 0, img + SCENE_OFS, 0).astype(np.uint8)
newpal = [(0, 0, 0)] * 256
for i in range(1, 128):
    newpal[i + SCENE_OFS] = pal[i]
for i in range(64):
    newpal[i] = FIRE_PAL[i]
pal = newpal
assert img.max() < 192

from logs_art import make_logs, FIRELIGHT_IDX
logs, logpal, EMB_TAB, FL_TAB = make_logs(OPEN_W, LOG_H, pal)
for i, c in logpal.items():
    pal[i] = c

# ---- RLE -------------------------------------------------------------
def rle(data):
    """c<$80: run of c+1 copies of next byte; $80<=c<$FF: (c&$7F)+1
    literal bytes follow; $FF: end."""
    out = bytearray()
    i, n = 0, len(data)
    lit = bytearray()

    def flush():
        while lit:
            chunk = lit[:127]
            out.append(0x80 | (len(chunk) - 1))
            out.extend(chunk)
            del lit[:127]

    while i < n:
        j = i
        while j < n and data[j] == data[i] and j - i < 128:
            j += 1
        if j - i >= 3:
            flush()
            out.append(j - i - 1)
            out.append(data[i])
            i = j
        else:
            lit.append(data[i])
            i += 1
    flush()
    out.append(0xFF)
    return bytes(out)


def unrle(b):
    out = bytearray()
    i = 0
    while b[i] != 0xFF:
        c = b[i]
        if c < 0x80:
            out.extend([b[i + 1]] * (c + 1))
            i += 2
        else:
            k = (c & 0x7F) + 1
            out.extend(b[i + 1:i + 1 + k])
            i += 1 + k
    return bytes(out)


scene_rle = rle(img.tobytes())
logs_rle = rle(logs.tobytes())
assert unrle(scene_rle) == img.tobytes()
assert unrle(logs_rle) == logs.tobytes()

# ---- fire tables -----------------------------------------------------
# decay per cell: random pick from a small set (mean sets flame height)
DECAY_SETS = [[0, 0, 6, 7], [0, 0, 4, 5], [0, 0, 0, 3, 4]]   # small/medium/roaring
DECAY = [[rng.choice(ds) for _ in range(256)] for ds in DECAY_SETS]
# 8 jitter tables, 48 entries each: dst column+1 (dst row base is -1)
JYT = []
for k in range(8):
    JYT += [x + rng.choice([0, 1, 1, 2]) for x in range(FW)]
HEAT_LO = [15, 9, 4]
HEAT_HI = [33, 39, 44]
FIRE_PAD = 64          # buffer starts at window+64 so dst-1 stays inside

# ---- XDL / BCB -------------------------------------------------------
def a24(v):
    return [v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0x07]


def w16(v):
    return [v & 0xFF, (v >> 8) & 0xFF]


XDLC_GMON, XDLC_RPTL, XDLC_OVADR, XDLC_ATT, XDLC_END = 0x02, 0x20, 0x40, 0x800, 0x8000
# ATT: wide 336, overlay palette 1; priority $9F = overlay above everything
# except playfields 1 and 2, so the ANTIC settings text shows on top.
xdl = (w16(XDLC_GMON | XDLC_RPTL | XDLC_OVADR | XDLC_ATT | XDLC_END)
       + [H - 1]
       + a24(V_SCREEN) + w16(W)
       + [0x12, 0x9F])


def bcb(src, sstep, dst, dstep, w, h, and_m=0xFF, xor_m=0, zoom=0, mode=0, nxt=False, sx=1):
    # VBXE modes: 0 copy, 1 copy non-zero (transparent), 2 add, 3 or, 4 and, 5 xor
    b = (a24(src) + w16(sstep & 0x1FFF) + [sx]
         + a24(dst) + w16(dstep & 0x1FFF) + [1]
         + w16(w - 1) + [h - 1]
         + [and_m, xor_m, 0, zoom, 0, mode | (8 if nxt else 0)])
    assert len(b) == 21
    return b


import decor_art as DA
V_MANTSAVE, V_COMP = 0x22000, 0x28000
V_DECO = [0x2E000, 0x34000, 0x3A000]          # stockings, garland, candles
MANT_ADR = DA.MY * W + DA.MX
OPEN_ADR = OPEN_Y * W + OPEN_X
LOG_ADR = LOG_Y * W + OPEN_X
WIN_ADR = WG_Y * W + WG_X
FRONT_ROWS = DA.MY + DA.DH - OPEN_Y
COMP_FRONT = V_COMP + (OPEN_Y - DA.MY) * DA.DW + (OPEN_X - DA.MX)
chain = (bcb(V_FIREBOX, OPEN_W, OPEN_ADR, W, OPEN_W, OPEN_H, mode=0, nxt=True)
         + bcb(V_FIRE + FIRE_PAD, FW, OPEN_ADR, W, FW, FH, zoom=0x22, mode=1, nxt=True)
         # stockings in front of the flames, straight after the fire
         + bcb(COMP_FRONT, DA.DW, OPEN_ADR, W, OPEN_W, FRONT_ROWS, mode=1, nxt=True)
         + bcb(V_LOGS, OPEN_W, LOG_ADR, W, OPEN_W, LOG_H, mode=1, nxt=True))
SPARK0 = 4
for i in range(NSPARK):                       # 1x1 source, src -> strip[0] = 0 (invisible)
    chain += bcb(V_STRIP, 0, OPEN_ADR, W, 1, 1, mode=1, nxt=True)
WINR = len(chain) // 21
chain += bcb(V_WINSAVE, WG_W, WIN_ADR, W, WG_W, WG_H, mode=0, nxt=True)
SANTA_IDX = len(chain) // 21                 # easter egg: invisible (and 0) until it flies
chain += bcb(V_SANTA, DA.SANTA_W, WIN_ADR, W, DA.SANTA_W, DA.SANTA_H, and_m=0, mode=1, nxt=True)
FLAKE0 = len(chain) // 21
for i in range(NFLAKE):
    chain += bcb(V_STRIP + 16, 0, WIN_ADR, W, 1, 1, mode=1, nxt=True)
chain += bcb(V_WINMASK, WG_W, WIN_ADR, W, WG_W, WG_H, mode=1)
NBCB = len(chain) // 21
assert V_BCB + len(chain) <= V_STRIP
assert V_FIRE + FIRE_PAD + (FH + 2) * FW <= V_BCB
save = (bcb(OPEN_ADR, W, V_FBCLEAN, OPEN_W, OPEN_W, OPEN_H, mode=0, nxt=True)
        + bcb(WIN_ADR, W, V_WINSAVE, WG_W, WG_W, WG_H, mode=0, nxt=True)
        + bcb(MANT_ADR, W, V_MANTSAVE, DA.DW, DA.DW, DA.DH, mode=0))
# decoration rebuild chain: clear composite, add enabled layers (and-mask
# $FF = on, $00 = off), restore clean mantel, draw composite on screen
deco = bcb(V_STRIP, 0, V_COMP, DA.DW, DA.DW, DA.DH, mode=0, nxt=True, sx=0)
for v in V_DECO:
    deco += bcb(v, DA.DW, V_COMP, DA.DW, DA.DW, DA.DH, mode=1, nxt=True)
# firebox restore copy = clean firebox + decorations that hang over it,
# so the per-frame restore never erases the stockings
deco += bcb(V_FBCLEAN, OPEN_W, V_FIREBOX, OPEN_W, OPEN_W, OPEN_H, mode=0, nxt=True)
deco += bcb(COMP_FRONT, DA.DW, V_FIREBOX, OPEN_W, OPEN_W, FRONT_ROWS, mode=1, nxt=True)
deco += bcb(V_MANTSAVE, DA.DW, MANT_ADR, W, DA.DW, DA.DH, mode=0, nxt=True)
deco += bcb(V_COMP, DA.DW, MANT_ADR, W, DA.DW, DA.DH, mode=1)
V_BCB_DECO = 0x15200
DECO_AND0 = (V_BCB_DECO & 0xFFF) + 21 + 15      # and-mask of first layer BCB


# ---- write assets.asm ------------------------------------------------
def dbytes(name, data, align=False):
    s = []
    if align:
        s.append("        .align $100")
    s.append(f"{name}")
    for i in range(0, len(data), 16):
        s.append("        .byte " + ",".join(f"${b:02X}" for b in data[i:i + 16]))
    return "\n".join(s) + "\n"


CHUNK_BUF = 0x8000
CHUNK_MAX = 0x2000 - 4
const = ["; VBXE Fireplace - generated by gen_assets.py - do not edit\n",
         f"FW      = {FW}\nFH      = {FH}\nFIRE_PAD = {FIRE_PAD}\n",
         f"V_FIRE  = ${V_FIRE:05X}\nV_XDL   = ${V_XDL:05X}\nV_BCB   = ${V_BCB:05X}\n",
         f"V_BCB_SAVE = ${V_BCB_SAVE:05X}\nV_BCB_DECO = ${V_BCB_DECO:05X}\nDECO_AND0 = ${DECO_AND0:03X}\n",
         f"FL_N    = {len(FIRELIGHT_IDX)}\nEMB0    = 166\nCHUNK_BUF = ${CHUNK_BUF:04X}\n",
         f"NSPARK  = {NSPARK}\nNFLAKE  = {NFLAKE}\nSPARK0  = {SPARK0}\nFLAKE0  = {FLAKE0}\n",
         f"STRIP_OFS = ${V_STRIP & 0xFFF:03X}\nBCB_OFS = ${V_BCB & 0xFFF:03X}\nBULB0   = {DA.BULB}\n",
         f"WG_W    = {WG_W}\nWG_H    = {WG_H}\nOPEN_W  = {OPEN_W}\nOPEN_H  = {OPEN_H}\n",
         f"SANTA_IDX = {SANTA_IDX}\nSANTA_W = {DA.SANTA_W}\nV_SANTA = ${V_SANTA:05X}\n"]
open("fire_const.asm", "w").write("".join(const))

out = ["; VBXE Fireplace - generated by gen_assets.py - do not edit\n"]
out.append(dbytes("dec_small", DECAY[0], True))
out.append(dbytes("dec_medium", DECAY[1], True))
out.append(dbytes("dec_roar", DECAY[2], True))
out.append(dbytes("jyt", JYT, True))
out.append(dbytes("heat_lo", HEAT_LO))
out.append(dbytes("heat_hi", HEAT_HI))
out.append(dbytes("emb_tab", [int(c) for rgb in EMB_TAB for c in rgb]))
out.append(dbytes("fl_tab", [int(c) for rgb in FL_TAB for c in rgb]))
out.append(dbytes("fl_idx", FIRELIGHT_IDX))
out.append(dbytes("tw_tab", [int(c) for rgb in DA.twinkle_table() for c in rgb]))
fb = [(OPEN_Y + y) * W + OPEN_X for y in range(OPEN_H)]
wn = [(WG_Y + y) * W + WG_X for y in range(WG_H)]
for nm, t in (("fbrow", fb), ("wnrow", wn)):
    out.append(dbytes(nm + "_l", [v & 0xFF for v in t]))
    out.append(dbytes(nm + "_m", [(v >> 8) & 0xFF for v in t]))
    out.append(dbytes(nm + "_h", [(v >> 16) & 0xFF for v in t]))
bp = [0x4000 + (V_BCB & 0xFFF) + 21 * i for i in range(NBCB)]
out.append(dbytes("bcb_lo", [v & 0xFF for v in bp]))
out.append(dbytes("bcb_hi", [v >> 8 for v in bp]))
open("assets.asm", "w").write("".join(out))

# ---- load-time blobs ---------------------------------------------------
# Each loads at CHUNK_BUF and is unpacked by INI chunk_unpack:
#   kind 0: RLE to VRAM, continuing where the previous blob stopped
#   kind 1: bank, offset lo, offset hi, then RLE to VRAM there
#   kind 2: 768-byte palette for overlay palette 1
for i, c in DA.palette().items():
    pal[i] = c
pal_bytes = [int(max(0, min(255, c))) for rgb in pal for c in rgb]
blobs = []


def blob_vram(addr, data):
    """RLE data to VRAM addr, split across chunks if needed."""
    first, pos = True, 0
    while pos < len(data):
        n = len(data) - pos
        while len(rle(data[pos:pos + n])) > CHUNK_MAX:
            n = n * 2 // 3
        c = rle(data[pos:pos + n])
        if first:
            blobs.append(bytes([1, addr >> 12, addr & 0xFF, (addr >> 8) & 0x0F]) + c)
        else:
            blobs.append(bytes([0]) + c)
        first = False
        pos += n


blob_vram(V_SCREEN, img.tobytes())
blob_vram(V_LOGS, logs.tobytes())
wr = img[WG_Y:WG_Y + WG_H, WG_X:WG_X + WG_W]
mask = np.where((wr == 17 + SCENE_OFS) | (wr == 19 + SCENE_OFS), wr, 0).astype(np.uint8)
blob_vram(V_WINMASK, mask.tobytes())
STRIP = [0, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 54, 57, 60, 62, 63, 28 + SCENE_OFS, 29 + SCENE_OFS]
fb14 = bytearray(0x1000 - (V_BCB & 0xFFF))
fb14[0:len(chain)] = bytes(chain)
fb14[(V_STRIP - V_BCB):(V_STRIP - V_BCB) + len(STRIP)] = bytes(STRIP)
blob_vram(V_BCB, bytes(fb14[:V_STRIP - V_BCB + len(STRIP)]))
b15 = bytearray(0x300)
b15[0:len(xdl)] = bytes(xdl)
b15[0x180:0x180 + len(save)] = bytes(save)
assert 0x200 + len(deco) <= 0x300
b15[0x200:0x200 + len(deco)] = bytes(deco)
blob_vram(V_XDL, bytes(b15))
blobs.append(bytes([2]) + bytes(pal_bytes))
for v, f in zip(V_DECO, (DA.stockings, DA.garland, DA.candles)):
    blob_vram(v, f().tobytes())
sf = DA.santa_frames()
sb = bytearray(0x200 + sf[1].size)
sb[0:sf[0].size] = sf[0].tobytes()
sb[0x200:] = sf[1].tobytes()
blob_vram(V_SANTA, bytes(sb))

# written as several include files, each under ~60 KB of text, so they
# fit a single GitHub push
NPART = 3
parts = [[f"; load-time blobs (part {k + 1}) - generated by gen_assets.py\n"] for k in range(NPART)]
total = sum(len(c) for c in blobs)
acc, k = 0, 0
for i, c in enumerate(blobs):
    assert len(c) <= 0x2000
    if acc > total * (k + 1) / NPART and k < NPART - 1:
        k += 1
    acc += len(c)
    parts[k].append("        org CHUNK_BUF\n")
    parts[k].append(dbytes(f"blob{i}", c))
    parts[k].append("        ini chunk_unpack\n")
for k in range(NPART):
    open(f"scene_chunks{k + 1}.asm", "w").write("".join(parts[k]))
print("blobs:", [len(c) for c in blobs], "total", sum(len(c) for c in blobs))


# ---- preview with simulated fire (mirrors the 6502 algorithm) ---------
def sim_fire(size, frames=200):
    """Mirror of the 6502 push fire. rows 0..FH-1 shown, row FH = heat."""
    b = np.zeros((FH + 1) * FW + 2 * FW, np.int32)
    base = FW            # leave a row of slack (like FIRE_PAD)
    dec = DECAY[size]
    for _ in range(frames):
        for x in range(FW):
            if HEAT_LO[size] <= x < HEAT_HI[size]:
                b[base + FH * FW + x] = 56 + (rng.randrange(256) & 7)
            else:
                b[base + FH * FW + x] = 0
        for y in range(1, FH + 1):
            doff = rng.randrange(128)
            k = rng.randrange(8)
            for x in range(FW):
                v = b[base + y * FW + x] - dec[doff + x]
                if v < 0:
                    v = 0
                b[base + (y - 1) * FW - 1 + JYT[k * FW + x]] = v
    return b[base:base + FW * FH].reshape(FH, FW)


palarr = np.array(pal, np.uint8)
shots = []
for size in range(3):
    frame = img.copy()
    f = np.kron(sim_fire(size), np.ones((3, 3), np.int32)).astype(np.uint8)
    box = frame[OPEN_Y:OPEN_Y + OPEN_H, OPEN_X:OPEN_X + OPEN_W]
    box[f != 0] = f[f != 0]
    lg = frame[LOG_Y:LOG_Y + LOG_H, OPEN_X:OPEN_X + OPEN_W]
    lg[logs != 0] = logs[logs != 0]
    shots.append(palarr[frame])
prev = np.concatenate(shots, axis=1)
Image.fromarray(prev).resize((prev.shape[1] * 2, prev.shape[0] * 2), Image.NEAREST).save("preview.png")
