"""Realistic log stack + ember bed + grate for the VBXE fireplace.

Palette (overlay palette 1):
  140..151 bark ramp       152..157 char ramp     158..165 end-grain ramp
  166..173 embers (flickered at run time)          174..177 ash
  178..181 iron grate
Also builds the ember flicker table (8 entries x 8 levels) and the
firelight table for room colours (FIRELIGHT_IDX x 8 levels).
"""
import numpy as np

BARK, CHAR, END, EMB, ASH, IRON = 140, 152, 158, 166, 174, 178
# scene colours lit by the fire (indices after the +64 shift)
FIRELIGHT_IDX = list(range(73, 81)) + list(range(96, 116))


def vnoise(w, h, sx, sy, seed):
    """Smooth value noise sampled on a w x h grid with scale sx, sy."""
    rng = np.random.default_rng(seed)
    gw, gh = int(w / sx) + 3, int(h / sy) + 3
    g = rng.random((gh, gw))
    ys, xs = np.mgrid[0:h, 0:w].astype(float)
    fx, fy = xs / sx, ys / sy
    x0, y0 = fx.astype(int), fy.astype(int)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = g[y0, x0] * (1 - tx) + g[y0, x0 + 1] * tx
    b = g[y0 + 1, x0] * (1 - tx) + g[y0 + 1, x0 + 1] * tx
    return a * (1 - ty) + b * ty


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def make_logs(W, H, pal):
    out = np.zeros((H, W), np.uint8)
    rng = np.random.default_rng(42)
    logpal = {}
    for i in range(12):
        t = i / 11
        logpal[BARK + i] = lerp((18, 11, 7), (150, 100, 62), t ** 0.9)
    for i in range(6):
        v = 8 + i * 11
        logpal[CHAR + i] = (v + 4, v, v - 2 if v > 2 else 0)
    for i in range(8):
        logpal[END + i] = lerp((70, 44, 22), (214, 172, 112), i / 7)
    ash = [(60, 56, 52), (88, 84, 78), (120, 114, 106), (150, 144, 134)]
    for i, c in enumerate(ash):
        logpal[ASH + i] = c
    iron = [(16, 16, 18), (34, 34, 38), (58, 56, 60), (96, 74, 60)]
    for i, c in enumerate(iron):
        logpal[IRON + i] = c

    # ember flicker table: entry i (hue) x level 0..7 (brightness)
    emb_tab = []
    for i in range(8):
        base = lerp((170, 30, 0), (255, 170, 40), i / 7)
        for lv in range(8):
            f = 0.30 + 0.70 * lv / 7
            emb_tab.append(tuple(int(min(255, c * f)) for c in base))
    for i in range(8):
        logpal[EMB + i] = emb_tab[i * 8 + 4]

    depth = np.full((H, W), 1e9)

    def put(mask, idx, z):
        m = mask & (z < depth)
        out[m] = idx[m] if isinstance(idx, np.ndarray) else idx
        depth[m] = z if np.isscalar(z) else z[m]

    ys, xs = np.mgrid[0:H, 0:W].astype(float)

    # ---- ember bed: low glowing mound behind / under the logs ---------
    cx = W / 2
    mound = H - 1 - 9 * np.clip(1 - ((xs - cx) / (W * 0.46)) ** 2, 0, 1)
    bed = ys >= mound
    n1 = vnoise(W, H, 3.0, 2.0, 7)
    n2 = vnoise(W, H, 1.5, 1.5, 8)
    idx = np.where(n1 > 0.55, EMB + ((n2 * 23).astype(int) % 8),
                   np.where(n1 > 0.38, CHAR + (n2 * 3).astype(int),
                            ASH + (n2 * 4).astype(int) % 4))
    put(bed & (ys < H - 8), idx.astype(np.uint8), 50.0)
    put(bed & (ys >= H - 8), idx.astype(np.uint8), 3.0)

    # ---- logs: cylinders seen from the front --------------------------
    def log(p0, p1, r, z, seed, charred=0.45):
        (x0, y0), (x1, y1) = p0, p1
        L = np.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = uy, -ux                      # normal, points "up"
        if ny > 0:
            nx, ny = -nx, -ny
        dx, dy = xs - x0, ys - y0
        t = (dx * ux + dy * uy) / L           # 0..1 along the log
        s = -(dx * nx + dy * ny) / r          # -1 top .. +1 bottom
        body = (t >= 0) & (t <= 1) & (np.abs(s) <= 1)
        # lighting: fire above/behind -> top bright, underside dark,
        # thin warm rim on the very top edge
        light = np.clip(1.0 - 0.95 * np.clip((s + 1) / 2, 0, 1) ** 1.3 - 0.15 * s * s, 0, 1)
        # bark: ridges running along the length, broken up a little
        ridge = vnoise(W, H, 9.0, 1.2, seed)
        rr = np.abs(np.sin((s * 5.0 + ridge * 3.0) * np.pi)) ** 0.6
        bark = np.clip(light * (0.45 + 0.55 * rr) + (ridge - 0.5) * 0.12, 0, 1)
        bark_idx = (BARK + np.clip(bark * 11.99, 0, 11)).astype(np.uint8)
        # charred patches, mostly underneath and toward the middle
        cn = vnoise(W, H, 7.0, 2.5, seed + 1)
        charm = (cn + 0.35 * np.clip(s, 0, 1) + 0.25 * (1 - np.abs(t - 0.5) * 2)) > (1.25 - charred)
        crack = (np.abs(vnoise(W, H, 18.0, 1.8, seed + 2) - 0.5) < 0.035) & (s > -0.4)
        char_idx = (CHAR + np.clip(light * 5.99, 0, 5)).astype(np.uint8)
        emb_idx = (EMB + ((xs * 3 + ys * 5).astype(int) % 8)).astype(np.uint8)
        idx = np.where(charm, np.where(crack, emb_idx, char_idx), bark_idx)
        # underside lit by the coal bed
        glow = (s > 0.78) & (vnoise(W, H, 3.0, 2.0, seed + 3) > 0.42)
        idx = np.where(glow, emb_idx, idx)
        put(body, idx, z + s * 0.01)
        # end caps: ellipse at each end showing growth rings
        for (ex, ey), sign in (((x0, y0), -1), ((x1, y1), 1)):
            ax = r * 0.55
            px = ((xs - ex) * ux + (ys - ey) * uy) / ax
            py = -((xs - ex) * nx + (ys - ey) * ny) / r
            rho = np.sqrt(px * px + py * py)
            cap = rho <= 1
            rings = 0.5 + 0.5 * np.cos(rho * 9.5 + vnoise(W, H, 3, 3, seed + 5) * 2)
            shade = np.clip(0.55 + 0.35 * rings - 0.25 * py, 0, 1)
            cidx = (END + np.clip(shade * 7.99, 0, 7)).astype(np.uint8)
            cidx = np.where(rho > 0.80, BARK + 2, cidx)              # bark rim
            burnt = (vnoise(W, H, 2.5, 2.5, seed + 6) + 0.4 * py) > 0.78
            cidx = np.where(burnt & (rho <= 0.80), CHAR + 1, cidx)
            put(cap, cidx.astype(np.uint8), z - 0.5)

    log((10, 26.0), (134, 24.5), 7.5, 10, 11, 0.55)     # back log
    log((14, 30.0), (78, 31.5), 8.5, 5, 21, 0.45)       # left front log
    log((70, 31.5), (132, 28.0), 8.0, 4, 31, 0.40)      # right front log
    log((34, 17.0), (110, 18.5), 7.0, 2, 41, 0.60)      # top log across

    # ---- grate: front rail and curved uprights --------------------------
    rail = (ys >= H - 5) & (ys <= H - 3) & (xs >= 6) & (xs <= W - 7)
    put(rail, np.where(ys == H - 5, IRON + 2, IRON + 1).astype(np.uint8), 0.0)
    for gx in (12, 40, 72, 104, 132):
        post = (np.abs(xs - gx) <= 1) & (ys >= H - 14) & (ys <= H - 1)
        put(post, np.where(xs == gx - 1, IRON + 2, IRON + 1).astype(np.uint8), -0.1)
        knob = (xs - gx) ** 2 + (ys - (H - 15)) ** 2 <= 3.2
        put(knob, np.where(ys < H - 15, IRON + 3, IRON + 2).astype(np.uint8), -0.2)

    # firelight table: each listed colour at 8 brightness levels
    fl_tab = []
    for lv in range(8):
        f = 0.86 + 0.20 * lv / 7
        warm = (lv - 3.5) * 2.0
        for i in FIRELIGHT_IDX:
            r, g, b = pal[i]
            fl_tab.append((int(min(255, max(0, r * f + warm))),
                           int(min(255, max(0, g * f + warm * 0.4))),
                           int(min(255, max(0, b * f - warm * 0.5)))))
    return out, logpal, emb_tab, fl_tab
