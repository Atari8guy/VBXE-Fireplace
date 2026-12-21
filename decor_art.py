"""Mantel decorations for the VBXE fireplace (milestone 4).

All three layers share one region of the screen:
  MX, MY = 120, 18   (screen), size DW x DH = 216 x 102
Region coordinates: mantel shelf x 4..211, y 38..51; underside y 52..53;
firebox opening starts at region y 74 (screen 92).

Palette (overlay palette 1):
  182..183 white fur     184..187 bulbs (twinkled at run time)
  188 flame core         189..192 red knit     193..196 green knit
  197..201 evergreen     202..205 wax          206..208 brass
  209 wick / hook        210 dark outline
Candle flames also use the flickering ember colours (EMB 166..173).
"""
import numpy as np

MX, MY, DW, DH = 120, 18, 216, 102
FUR, BULB, CORE, RED, GRN, PINE, WAX, BRASS, WICK, LINE = 182, 184, 188, 189, 193, 197, 202, 206, 209, 210
EMB = 166

BULB_RGB = [(255, 40, 30), (40, 230, 60), (60, 110, 255), (255, 200, 40)]


def palette():
    p = {}
    p[FUR], p[FUR + 1] = (236, 232, 226), (178, 172, 168)
    for i, c in enumerate(BULB_RGB):
        p[BULB + i] = c
    p[CORE] = (255, 252, 230)
    for i in range(4):
        t = i / 3
        p[RED + i] = (int(90 + 130 * t), int(10 + 20 * t), int(14 + 16 * t))
        p[GRN + i] = (int(14 + 30 * t), int(60 + 80 * t), int(28 + 34 * t))
    for i in range(5):
        t = i / 4
        p[PINE + i] = (int(10 + 40 * t), int(34 + 76 * t), int(18 + 34 * t))
    for i in range(4):
        t = i / 3
        p[WAX + i] = (int(170 + 76 * t), int(150 + 84 * t), int(120 + 80 * t))
    for i in range(3):
        t = i / 2
        p[BRASS + i] = (int(120 + 110 * t), int(86 + 96 * t), int(30 + 50 * t))
    p[WICK] = (30, 24, 20)
    p[LINE] = (20, 12, 10)
    p[211] = (3, 3, 8)               # Santa silhouette
    p[212] = (255, 40, 30)           # Rudolph's nose
    return p


def twinkle_table():
    """4 bulbs x (dim, bright) RGB."""
    out = []
    for c in BULB_RGB:
        out.append(tuple(int(v * 0.30) for v in c))
        out.append(c)
    return out


def noise(h, w, seed):
    return np.random.default_rng(seed).random((h, w))


def stockings():
    img = np.zeros((DH, DW), np.uint8)
    n = noise(DH, DW, 3)
    # (centre x, knit base colour, toe direction)
    for k, (cx, base, toe) in enumerate([(30, RED, 1), (74, GRN, -1), (142, RED, 1), (186, GRN, -1)]):
        top = 54
        # hanging loop + hook
        img[52:55, cx - 1:cx + 2] = WICK
        # leg: rows top+7 .. top+26, width 10, shaded left->right
        for y in range(top + 7, top + 27):
            for x in range(cx - 5, cx + 5):
                t = (x - (cx - 5)) / 9
                shade = 3 - int(abs(t - 0.35) * 4.5)
                knit = ((y + (x // 2)) % 4 == 0)          # rib texture
                img[y, x] = base + max(0, min(3, shade - (1 if knit else 0)))
            # stripe band
            if (y - top) in (14, 15, 20, 21):
                img[y, cx - 5:cx + 5] = FUR if (y - top) in (14, 20) else FUR + 1
        # foot: turns toward 'toe'
        for y in range(top + 27, top + 35):
            dy = y - (top + 27)
            x0 = cx - 5 + (0 if toe > 0 else -6 - dy // 2)
            x1 = cx + 5 + (6 + dy // 2 if toe > 0 else 0)
            if dy >= 6:
                x0, x1 = x0 + 2, x1 - 2
            for x in range(x0, x1):
                img[y, x] = base + (2 if dy < 4 else 1)
            # heel and toe patches
            hx = cx + 3 if toe < 0 else cx - 5
            img[y, hx:hx + 3] = FUR if dy < 5 else FUR + 1
            tx = x1 - 4 if toe > 0 else x0
            img[y, tx:tx + 4] = FUR if dy < 6 else FUR + 1
        # fur cuff, rows top..top+6, wider, fluffy
        for y in range(top, top + 7):
            for x in range(cx - 7, cx + 7):
                edge = (x in (cx - 7, cx + 6)) and n[y, x] < 0.5
                if edge:
                    continue
                img[y, x] = FUR if n[y, x] > 0.28 else FUR + 1
        # outline
    out = img.copy()
    m = img > 0
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        sh = np.roll(np.roll(m, dy, 0), dx, 1)
        out[(sh & ~m)] = LINE
    out[:52] = img[:52]
    return out


def garland():
    img = np.zeros((DH, DW), np.uint8)
    n = noise(DH, DW, 5)
    xs = np.arange(4, 212)
    # four swags hanging from the shelf front, low point ~ y 60
    centre = 43 + 9 * np.abs(np.sin(np.pi * (xs - 4) / 52.0))
    for x, cy in zip(xs, centre):
        r = 4.2 + 0.8 * np.sin(x * 0.9)
        for y in range(int(cy - 6), int(cy + 7)):
            d = (y - cy) / r
            if abs(d) <= 1 and n[y, x] > 0.12:
                lvl = int((1 - (d + 1) / 2) * 4.6 + (n[y, x] - 0.5) * 2)
                img[y, x] = PINE + max(0, min(4, lvl))
    # bulbs every 13 px along the rope, cycling colours
    for i, x in enumerate(range(10, 210, 13)):
        cy = int(43 + 9 * abs(np.sin(np.pi * (x - 4) / 52.0))) + 3
        img[cy - 1, x] = WICK
        img[cy:cy + 3, x - 1:x + 1] = BULB + i % 4
        img[cy + 3, x - 1] = BULB + i % 4
    # tie-ups at the swag peaks
    for x in (4, 56, 108, 160, 210):
        img[41:47, max(0, x - 2):x + 3] = RED + 3
        img[43:45, max(0, x - 3):x + 4] = RED + 2
    return img


def candles():
    img = np.zeros((DH, DW), np.uint8)

    def candle(cx, h, w):
        base_y = 37                                  # sits on shelf (y 38)
        top = base_y - h
        # brass dish
        img[base_y - 1:base_y + 1, cx - w // 2 - 2:cx + w // 2 + 3] = BRASS + 1
        img[base_y - 1, cx - w // 2 - 2:cx + w // 2 + 3] = BRASS + 2
        img[base_y, cx - w // 2 - 2] = BRASS
        img[base_y, cx + w // 2 + 2] = BRASS
        # wax pillar, lit from the left
        for x in range(cx - w // 2, cx - w // 2 + w):
            t = (x - (cx - w // 2)) / max(1, w - 1)
            lv = 3 - int(abs(t - 0.3) * 4.2)
            img[top + 1:base_y - 1, x] = WAX + max(0, min(3, lv))
        img[top, cx - w // 2 + 1:cx - w // 2 + w - 1] = WAX + 1      # rim
        img[top + 1, cx - w // 2 + 1:cx - w // 2 + w - 1] = WAX + 2
        # a drip
        img[top + 1:top + 4, cx - w // 2] = WAX + 3
        # wick and flame (flame colours flicker)
        img[top - 2:top, cx] = WICK
        fy = top - 9
        shape = [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1), (5, 1), (6, 0)]
        for dy, hw in shape:
            for dx in range(-hw, hw + 1):
                img[fy + dy, cx + dx] = EMB + 5 if abs(dx) == hw and hw else EMB + 7
        img[fy + 3:fy + 6, cx] = CORE
        img[fy + 6, cx] = EMB + 3

    for cx, h, w in [(14, 20, 8), (24, 14, 7), (34, 10, 6), (182, 10, 6), (192, 14, 7), (202, 20, 8)]:
        candle(cx, h, w)
    return img


if __name__ == "__main__":
    from PIL import Image
    pal = np.zeros((256, 3), np.uint8)
    for i, c in palette().items():
        pal[i] = c
    pal[166:174] = [(230, 120, 20)] * 8
    for nm, f in (("stock", stockings), ("garl", garland), ("cand", candles)):
        a = f()
        Image.fromarray(pal[a]).resize((DW * 4, DH * 4), 0).save(f"/tmp/deco_{nm}.png")


# ---- Santa easter egg: sleigh + 4 reindeer silhouette, 2 frames ----------
SIL, NOSE = 211, 212
SANTA_W, SANTA_H = 44, 11

SLEIGH = [
    "......#.......",
    ".....###......",
    ".##..###......",
    "####.####.....",
    "####.#####....",
    "#############.",
    ".############.",
    "..##########..",
    "..#.......#...",
    "############.#",
    "..........##..",
]
DEER_A = [            # legs stretched
    "....#.#",
    ".....#.",
    ".....##",
    "######.",
    "#####..",
    "#...#..",
    "#....#.",
    "#.....#",
    ".......",
    ".......",
    ".......",
]
DEER_B = [            # legs tucked
    "....#.#",
    ".....#.",
    ".....##",
    "######.",
    "#####..",
    ".#.#...",
    "..#.#..",
    ".......",
    ".......",
    ".......",
    ".......",
]


def santa_frames():
    frames = []
    for deer in (DEER_A, DEER_B):
        img = np.zeros((SANTA_H, SANTA_W), np.uint8)
        for y, row in enumerate(SLEIGH):
            for x, c in enumerate(row):
                if c == '#':
                    img[y, x] = SIL
        for k, dx in enumerate((16, 23, 30, 37)):
            yo = -1 if k % 2 else 0                    # slight bob
            for y, row in enumerate(deer):
                for x, c in enumerate(row):
                    yy = y + 2 + yo
                    if c == '#' and 0 <= yy < SANTA_H and dx + x < SANTA_W:
                        img[yy, dx + x] = SIL
        img[5, 13:17] = SIL                            # reins
        img[4, 21:24] = SIL
        img[5, 28:31] = SIL
        img[4, 35:38] = SIL
        img[4, 43] = NOSE                              # Rudolph
        frames.append(img)
    return frames
