import math
import os
import random
import sys
import time

import numpy as np
import pygame

# ============================== SETTINGS ==============================
WINDOW_SIZE = (960, 600)         # starting window size in pixels
MIN_WINDOW = (480, 300)          # the window can't be made smaller than this
MAX_SCREEN_FRACTION = 0.85       # the window never starts bigger than this part of the screen
FPS = 40
MAX_RENDER_PIXELS = 700_000      # big windows / fullscreen are drawn at most this many pixels and
                                 # then scaled up, so a sharp laptop screen stays smooth

# Dot art. Everything is drawn as dots in braille cells (2 dots wide, 4 dots
# tall). Sizes are in pixels and grow a little in big windows.
DOT_SIZE = 2                     # size of one dot
DOT_GAP = 1                      # space between dots
CELL_GAP = 1                     # extra space between braille cells (0 = even grid)
DITHER = True                    # shade by leaving dots out, like braille art

# All sizes below are for a 1280 x 800 window. They are scaled to the real
# window, so the whole bouquet always fits, whatever size you choose.
LILY_SIZE = 158                  # petal length in pixels
# The bouquet. One line per stem:
#   (x, y, what, facing, tilt)
#   x, y   - where the flower sits (its center): x from the middle of the window
#            (- = left), y from the top of a 1280 x 800 window
#   what   - "open" = opens fully, "half" = opens halfway (a trumpet seen from the
#            side), "bud" = stays a closed bud
#   facing - the direction the flower points on screen, in degrees
#            (0 = right, 90 = up, 180 = left, 270 = down). For a bud: how far it
#            leans away from its stem (+ = to the left, - = to the right)
#   tilt   - how much an open flower turns toward you, in degrees
#            (90 = looks straight at you, 30 = seen from the side)
# The first line is the bud the butterfly lands on.
BOUQUET = [
    (-20, 505, "open", 268, 78),     # big flower in front, in the middle
    (-60, 165, "open", 98, 50),      # top of the mound, looking up
    (-125, 305, "open", 145, 68),    # upper left
    (105, 312, "open", 42, 70),      # upper right
    (-275, 360, "open", 196, 34),    # left, seen from the side
    (285, 392, "half", -18, 36),     # right, half open, seen from the side
    (-205, 478, "open", 212, 70),    # lower left
    (200, 490, "open", 322, 70),     # lower right
    (-285, 205, "bud", 16, 0),       # buds sticking out at the top of the mound
    (112, 175, "bud", 0, 0),
    (28, 222, "bud", -6, 0),
    (215, 262, "bud", -34, 0),
]
DEPTH_SHRINK = 0.12              # flowers further back are a bit smaller ...
DEPTH_TONE = 0.2                 # ... and darker in color, so the bouquet has depth
BUD_SIZE = 1.0                   # closed buds: size compared with an open lily
LEAVES_PER_STEM = (2, 3)         # random number of leaves on each stem (min, max)
TOP_LEAVES = 2                   # extra long leaves just below each flower, fanning outward
LEAF_LENGTH = 150                # leaf length in pixels
SPRIGS = 14                      # sprays of tiny star flowers that fill the gaps in the bouquet
LOW_SPRIGS = 5                   # ... and low ones that bloom between the leaves
SPRIG_SIZE = 16                  # radius of one tiny flower in pixels
# Lily colors: "white" = white petals with a blue throat,
#              "blue"  = blue petals fading to white at the tips.
LILY_COLORS = {"white": 0.5, "blue": 0.5}

# Intro: one bud waits, a butterfly lands on it, sparks fly out
INTRO = True                     # False = no butterfly, lilies grow one after another
BUTTERFLY_DELAY = 1.0            # seconds before the butterfly appears
BUTTERFLY_FLIGHT = 4.8           # seconds to fly to the bud
BUTTERFLY_REST = 2.6             # seconds it sits on the bud
BUTTERFLY_SIZE = 92              # forewing length in pixels
BUTTERFLY_FLAP = 3.4             # wing beats per second
BUTTERFLY_TILT = 0.55            # body tilt in flight, head up (radians)
BUTTERFLY_VIEW = 0.42            # 3/4 view: how far it is turned toward you (radians)
WING_FLEX = 0.06                 # how much the wing tips bend behind the wing beat
TOUCH_SPARKS = 60                # sparks that fly out when the butterfly lands (0 = none)
SPREAD_SPEED = 300               # pixels / second: how fast the bouquet spreads from the bud

# Swirls: curly dot-art tendrils that grow out and curl up into spirals
SWIRL_SPEED = 300                # pixels / second
SWIRL_COUNT = 7                  # curls in the big swirl when the butterfly lands (0 = none)
SWIRL_LENGTH = 320               # length of those curls in pixels
SWIRL_HOLD = 1.6                 # seconds a grown swirl stays before it dissolves
SWIRL_FADE = 1.8                 # seconds to dissolve
BLOOM_SWIRLS = True              # a small swirl next to each lily as it opens
AMBIENT_SWIRLS = 4.0             # a small swirl every N seconds while in full bloom (0 = off)

SPAWN_INTERVAL = 0.6             # seconds between new stems (only when INTRO = False)
GROW_TIME = 2.0                  # seconds for a stem to grow
BLOOM_TIME = 3.6                 # seconds for a bud to open
HOLD_TIME = 12.0                 # seconds to enjoy the full bouquet
FADE_TIME = 2.0                  # seconds to fade out before the next cycle

WIND_STRENGTH = 26               # how far the heads swing in the wind (pixels)
WIND_SPEED = 1.0                 # wind speed
STEM_SPRING = 0.55               # how fast a stem swings back (per second; lower = floppier)
STEM_DAMPING = 0.2               # 0 = swings forever, 1 = no overshoot
FLUTTER = 1.0                    # how much each petal moves (0 = still)

STEM_WIDTH = 12                  # stem thickness at the bottom in pixels (thinner at the top)
OUTLINE = True                   # thin dark line where petals / flowers overlap
GLOW = True
GLOW_PASSES = 1                  # stronger glow = more passes (the dots stay sharper with 1)
BACKGROUND = (0, 0, 0)

# Color palette (RGB): white, blue and orange, plus green for stems and leaves.
PALETTE = {
    "white": (246, 248, 255),
    "blue": (64, 132, 255),
    "sky": (150, 205, 255),      # light blue (butterfly spots, stamens, sparks)
    "navy": (40, 66, 150),       # dark blue (butterfly veins and border, freckles)
    "orange": (255, 140, 30),    # anthers
    "green": (78, 182, 92),      # stems, leaves and the base of the buds
}
GREEN_BRIGHTNESS = 0.7          # stems and leaves are a little darker than the flowers

SPARKLES = 90                    # floating specks of light in the background
MIX_STEPS = 6                    # steps between white and a color
TITLE = "ASCII lily bloom by @lumeirene"   # window title
SHOW_HINT = True                 # short hint about the keys at start-up
FONT_NAMES = "consolas,menlo,dejavusansmono,couriernew,monospace"   # only for the hint
# ======================================================================

COLORS = list(PALETTE)
CID = {name: i for i, name in enumerate(COLORS)}
WHITE, BLUE, SKY, NAVY = CID["white"], CID["blue"], CID["sky"], CID["navy"]
ORANGE, GREEN = CID["orange"], CID["green"]
NCODES = len(COLORS) * MIX_STEPS
LIGHT = np.array([-0.45, 0.55, 0.70])
LIGHT /= np.linalg.norm(LIGHT)
Z = np.array([0.0, 0.0, 1.0])
DESIGN_W, DESIGN_H = 1280, 800
BOUQUET_W = 940                  # width the bouquet needs (design pixels), for narrow windows
# ordered dither: which dots stay when a surface is darker (4 x 4, one braille cell tall)
BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

# Owner groups. Every dot remembers what it belongs to (owner = group * 10 + part),
# so overlapping things get a thin dark line between them.
G_STEM, G_LEAF, G_SPRIG, G_SWIRL, G_SPARK, G_FLY = 2000, 3000, 4000, 5000, 6000, 7000
# Depth layers (bigger = nearer)
D_SPARK, D_SWIRL, D_GREEN, D_TRAIL, D_FLY = -58.0, -55.0, -50.0, 45.0, 55.0


def color_code(color, mix):
    """Pack a color id and a white->color mix level into one integer."""
    return color * MIX_STEPS + mix


def _base_colors():
    white = np.array(PALETTE["white"], dtype=float)
    table = np.zeros((NCODES, 3))
    for c, name in enumerate(COLORS):
        tint = np.array(PALETTE[name], dtype=float)
        for m in range(MIX_STEPS):
            col = tint if c == WHITE else white + (tint - white) * m / (MIX_STEPS - 1)
            if c == GREEN:
                col = col * GREEN_BRIGHTNESS
            table[c * MIX_STEPS + m] = col
    return table


BASE_RGB = _base_colors()


def clamp01(x):
    return min(max(x, 0.0), 1.0)


def smoothstep(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def smooth_arr(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def ease_out_back(x):
    """Goes slightly past 1 and settles back: makes opening feel alive."""
    x = clamp01(x)
    c = 1.2
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def odd(x, lo, hi):
    """Nearest odd whole number between lo and hi (so a petal always has a middle row)."""
    return int(min(max(2 * round((x - 1) / 2) + 1, lo), hi))


def wind(t):
    """Smooth, irregular wind made of a few slow waves plus occasional gusts."""
    t *= WIND_SPEED
    base = (math.sin(t * 0.8) + 0.45 * math.sin(t * 1.9 + 1.3)
            + 0.2 * math.sin(t * 3.7 + 0.4)) / 1.65
    gust = max(0.0, math.sin(t * 0.31 + 1.0)) ** 6 * 1.2
    return base + gust


def look_rotation(d, spin):
    """Rotation that turns the model +z axis to direction d, then spins around it.
    (Plain arithmetic on three numbers: much faster than numpy for one vector.)"""
    dx, dy, dz = float(d[0]), float(d[1]), float(d[2])
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    dx, dy, dz = dx / n, dy / n, dz / n
    if abs(dy) < 0.9:                       # x = up x d, with up = (0, 1, 0)
        xx, xy, xz = dz, 0.0, -dx
    else:                                   # up = (1, 0, 0)
        xx, xy, xz = 0.0, -dz, dy
    n = math.sqrt(xx * xx + xy * xy + xz * xz)
    xx, xy, xz = xx / n, xy / n, xz / n
    yx, yy, yz = dy * xz - dz * xy, dz * xx - dx * xz, dx * xy - dy * xx     # y = d x x
    c, s = math.cos(spin), math.sin(spin)
    return np.array([[c * xx + s * yx, -s * xx + c * yx, dx],
                     [c * xy + s * yy, -s * xy + c * yy, dy],
                     [c * xz + s * yz, -s * xz + c * yz, dz]])


def cross3(a, b):
    """Cross product over the last axis (faster than np.cross for many small vectors)."""
    a0, a1, a2 = a[..., 0], a[..., 1], a[..., 2]
    b0, b1, b2 = b[..., 0], b[..., 1], b[..., 2]
    return np.stack([a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0], axis=-1)


def bezier(p0, p1, p2, s):
    s = np.asarray(s)[:, None]
    return (1 - s) ** 2 * p0 + 2 * (1 - s) * s * p1 + s ** 2 * p2


def bezier_tangent(p0, p1, p2, s):
    s = np.asarray(s)[:, None]
    return 2 * (1 - s) * (p1 - p0) + 2 * s * (p2 - p1)


class Spring:
    """A damped spring: follows a moving target with lag and a little overshoot."""

    def __init__(self, freq, damping):
        self.x = 0.0
        self.v = 0.0
        self.k = (2 * math.pi * freq) ** 2
        self.c = 2 * damping * math.sqrt(self.k)

    def step(self, target, dt):
        dt = min(dt, 0.05)
        self.v += (self.k * (target - self.x) - self.c * self.v) * dt
        self.x += self.v * dt
        return self.x


class Points:
    """Collects the dots of one frame: position, depth, color, brightness,
    kind (0 = shaded surface, 1 = solid line or speck) and owner."""

    def __init__(self):
        self.cols = [[] for _ in range(8)]

    def add(self, x, y, depth, code, bright, kind, owner, tone=1.0):
        """bright: lighting (also decides how many dots stay); tone: color only."""
        n = len(x)
        if n == 0:
            return
        for lst, v in zip(self.cols, (x, y, depth, code, bright, kind, owner, tone)):
            lst.append(v if isinstance(v, np.ndarray) and v.shape == (n,) else np.full(n, v))

    def arrays(self):
        if not self.cols[0]:
            return None
        return [np.concatenate(c) for c in self.cols]


# ---------------------------------------------------------------------------
# Lily geometry (3D points). The flower points along model +z: a long closed
# bud, or a wide-open lily whose six pointed petals flare out and curl back
# at the tips. The number of samples follows the size on screen, so every
# dot of a petal is covered (no holes).
# ---------------------------------------------------------------------------
class PetalGrid:
    """Sample grid of one petal at one resolution, with its fixed pattern."""

    def __init__(self, nu, nv):
        self.nu, self.nv = nu, nv
        U = np.linspace(0, 1, nu)
        V = np.linspace(-1, 1, nv)
        UU, VV = np.meshgrid(U, V, indexing="ij")
        self.U, self.V, self.UU, self.VV = U, V, UU, VV
        self.bud_bulge = 0.105 * np.sin(np.pi * U ** 1.7) ** 0.8           # slender bud
        # a real lily tepal: a narrow claw at the base, widest a little below the
        # middle, then a long, slowly narrowing point (lance shape)
        rise = 0.24 + 0.76 * np.sin(np.clip(U / 0.4, 0, 1) * np.pi / 2) ** 0.8
        x = np.clip((U - 0.4) / 0.6, 0, 1)
        fall = (1 - x ** 1.7) ** 0.85              # rounded sides, a point only at the very tip
        self.open_w = rise * fall + 0.012
        # very short cup, then the petal opens out almost flat into a star and
        # only the tip curls back a little (like an Asiatic lily in a bouquet)
        self.theta_open = (0.3 + 1.0 * smooth_arr((U - 0.02) / 0.4)
                           + 0.42 * np.clip((U - 0.58) / 0.42, 0, 1) ** 1.6)
        # color: how blue each point is (0 = white, 1 = full blue), closed and open
        midrib = np.exp(-(VV / 0.16) ** 2) * np.clip(1 - UU / 0.8, 0, 1) * 0.35
        self.mix = {
            "blue": (np.clip(0.95 - 0.5 * UU, 0.3, 1),
                     np.clip(1.15 - 0.95 * UU ** 1.1, 0.12, 1)),                # white tips
            "white": (np.clip(0.65 * (1 - UU) ** 1.4 + 0.05 + midrib, 0, 1),
                      np.clip(np.clip(1 - UU / 0.4, 0, 1) ** 1.3 * 0.85 + midrib, 0, 1)),  # blue throat
        }
        # surface detail: soft throat, fine parallel veins, a dotted midrib, darker rim
        shade = 0.66 + 0.34 * np.clip(UU / 0.28, 0, 1)
        shade = shade * (1 - 0.34 * (0.5 + 0.5 * np.cos(VV * math.pi * 5)) ** 3
                         * np.clip(UU / 0.15, 0, 1) * (1 - 0.7 * UU))          # parallel veins
        shade = shade * (1 - 0.55 * np.exp(-(VV / 0.08) ** 2) * np.clip((UU - 0.04) / 0.1, 0, 1)
                         * (1 - 0.6 * UU))                                    # midrib furrow
        shade = shade * (1 - 0.3 * np.clip((np.abs(VV) - 0.84) / 0.16, 0, 1))
        shade = shade * (1 + 0.1 * np.exp(-((UU - 0.55) / 0.2) ** 2))       # satin sheen
        self.shade = shade
        # freckles (papillae) on the inner face of the lower half, like a real lily
        rng = np.random.default_rng(11)
        spot = np.zeros_like(UU, dtype=bool)
        du, dv = 1.0 / max(nu - 1, 1), 2.0 / max(nv - 1, 1)
        for _ in range(22):
            cu = rng.uniform(0.12, 0.5)
            cv = rng.uniform(-0.7, 0.7)
            ru, rv = max(0.026, 0.9 * du), max(0.08, 0.9 * dv)
            spot |= ((UU - cu) / ru) ** 2 + ((VV - cv) / rv) ** 2 < 1
        self.midrib = (np.abs(VV) < 0.55 * dv + 1e-6) & (UU > 0.06) & (UU < 0.82)
        self.spot = spot & (np.abs(VV) > 0.18) & ~self.midrib
        self.stamen_s = np.linspace(0, 1, max(18, nu // 2 + 8))[:, None]
        # a closed bud is green at the base and pale toward the tip
        self.bud_green = np.where(UU < 0.3, color_code(GREEN, MIX_STEPS - 1),
                                  np.where(UU < 0.5, color_code(GREEN, 2), -1))


_PETAL_GRIDS = {}


def petal_grid(nu, nv):
    g = _PETAL_GRIDS.get((nu, nv))
    if g is None:
        g = _PETAL_GRIDS[(nu, nv)] = PetalGrid(nu, nv)
    return g


PISTIL_AC = tuple(g.reshape(-1, 1) for g in np.meshgrid(np.linspace(-1, 1, 4), np.linspace(-1, 1, 4)))
ANTHER_AC = tuple(g.reshape(-1, 1) for g in np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 3)))


def build_lily(progress, t, lily, g):
    """(t only changes the waving of the petal margins; the petals' own motion is
    added afterwards, in Lily.petal_motion.)"""
    """Points, normals, color codes, shade, kinds and parts for one lily.

    progress: 0 = closed bud, 1 = fully open. g: the PetalGrid to sample with.
    """
    U, V = g.U, g.V
    nu = g.nu
    k = np.arange(6)
    inner = (k % 2 == 1).astype(float)
    flutter = np.zeros(6)                                              # see petal_motion

    # outer petals open first, inner petals follow
    delay = 0.16 * inner + lily.petal_delay
    pb = np.array([ease_out_back((progress - d) / 0.76) for d in delay])
    pbc = np.clip(pb, 0, 1)

    phi = k * math.pi / 3 + lily.petal_jitter + 0.03 * flutter
    length = np.where(inner > 0, 1.0, 0.96) * lily.petal_len
    e_r = np.stack([np.cos(phi), np.sin(phi), np.zeros(6)], 1)
    e_p = np.stack([-np.sin(phi), np.cos(phi), np.zeros(6)], 1)

    theta = pb[:, None] * (g.theta_open[None, :] + 0.12 * flutter[:, None] * U[None, :] ** 2)
    st, ct = np.sin(theta)[..., None], np.cos(theta)[..., None]
    tangent = st * e_r[:, None, :] + ct * Z
    bulge = (1 - pbc)[:, None] * g.bud_bulge[None, :] * lily.bud_fat
    spine = (np.cumsum(tangent, axis=1) * (length / nu)[:, None, None]
             + (0.03 + bulge)[..., None] * e_r[:, None, :])
    n_in = -ct * e_r[:, None, :] + st * Z

    tw = (0.6 * lily.petal_twist + 0.08 * flutter)[:, None] * U[None, :] * pbc[:, None]
    ctw, stw = np.cos(tw)[..., None], np.sin(tw)[..., None]
    e_w = ctw * e_p[:, None, :] + stw * n_in
    n_w = -stw * e_p[:, None, :] + ctw * n_in

    w_open = np.where(inner > 0, 0.25, 0.2)[:, None] * g.open_w[None, :]     # inner tepals wider
    w_bud = 1.12 * g.bud_bulge[None, :] * lily.bud_fat + 0.015
    w = w_bud + (w_open - w_bud) * pbc[:, None]                           # (6,nu)
    cup = (0.5 - 0.25 * pbc)[:, None, None]
    # wavy margins (stronger on the wide inner tepals), a furrow along the midrib and
    # edges that roll back a little
    ruffle = ((0.03 + 0.025 * inner)[:, None, None]
              * np.sin(U * 19 + t * 2 + lily.phase)[None, :, None] * np.abs(V)[None, None, :] ** 3
              * np.clip(U / 0.3, 0, 1)[None, :, None] * pbc[:, None, None])
    furrow = 0.09 * np.exp(-(V / 0.18) ** 2)[None, None, :] * np.clip(1 - U / 0.7, 0, 1)[None, :, None]
    lift = ((cup * V ** 2 - (0.14 * np.abs(V) ** 3 + furrow) * pbc[:, None, None]) * w[..., None]
            + ruffle)

    P = (spine[:, :, None, :]
         + (V[None, None, :] * w[..., None])[..., None] * e_w[:, :, None, :]
         + lift[..., None] * n_w[:, :, None, :])                         # (6,nu,nv,3)

    du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=2)
    N = cross3(du, dv)
    N /= np.sqrt((N * N).sum(axis=3, keepdims=True)) + 1e-9
    N *= np.sign((N * n_w[:, :, None, :]).sum(axis=3, keepdims=True) + 1e-9)   # inner face = +N

    b_bud, b_open = g.mix[lily.style]
    bmix = b_bud[None] + (b_open - b_bud)[None] * pbc[:, None, None]       # (6,nu,nv)
    code = color_code(BLUE, np.round(bmix * (MIX_STEPS - 1)).astype(int))
    if lily.kind == "bud":
        code = np.where(g.bud_green[None] >= 0, g.bud_green[None], code)
    shade = g.shade[None] * (1 - 0.06 * inner)[:, None, None]

    pts = [P.reshape(-1, 3)]
    nrm = [N.reshape(-1, 3)]
    codes = [code.ravel()]
    shades = [np.broadcast_to(shade, code.shape).ravel()]
    # kind 2 = a freckle on the inner face (shown only when that face is toward you)
    # kind 3 = the midrib line along the middle of each petal
    spots = np.broadcast_to(g.spot[None], code.shape) & (pbc[:, None, None] > 0.55)
    rib = np.broadcast_to(g.midrib[None], code.shape) & (pbc[:, None, None] > 0.35)
    codes[0] = np.where(rib, color_code(BLUE, 3) if lily.style == "white" else color_code(WHITE, 0),
                        code).ravel()
    kinds = [np.where(spots, 2, np.where(rib, 3, 0)).ravel()]
    # which petal (0-5); a closed bud counts as one piece, so no lines are drawn
    # between its folded petals
    parts = [np.broadcast_to((k * (pbc.max() > 0.2))[:, None, None], code.shape).ravel()]

    # --- six long stamens with orange anthers lying crosswise, plus the pistil ---
    open_ = clamp01(progress * 1.25 - 0.25)
    if open_ > 0:
        s = g.stamen_s[:, 0]
        ns = len(s)
        i = np.arange(6)
        ang = i * math.pi / 3 + math.pi / 6 + 0.05 * np.sin(i * 2.3)
        er = np.stack([np.cos(ang), np.sin(ang), np.zeros(6)], 1)              # (6,3)
        ep = np.stack([-np.sin(ang), np.cos(ang), np.zeros(6)], 1)
        th = 0.3 * open_ + 0.55 * open_ * s ** 2                                # spread out
        ln = (0.3 + 0.5 * open_) * 0.84
        fil = (np.cumsum(np.sin(th)[None, :, None] * er[:, None, :] + np.cos(th)[None, :, None] * Z,
                         axis=1) * (ln / ns))                                   # (6,ns,3)
        swing = 0.3 * np.sin(i * 1.7)                                           # anthers lie crosswise
        ex = np.cos(swing)[:, None] * ep + np.sin(swing)[:, None] * Z
        a, c = ANTHER_AC
        anth = (fil[:, -1][:, None, :] + a[None] * 0.05 * ex[:, None, :]
                + c[None] * 0.017 * er[:, None, :])                             # (6,21,3)
        # pistil: straight up the middle, white tip
        pth = 0.03 + 0.06 * open_ * s
        pang = math.pi / 6
        per = np.array([math.cos(pang), math.sin(pang), 0.0])
        pep = np.array([-math.sin(pang), math.cos(pang), 0.0])
        pis = np.cumsum(np.sin(pth)[:, None] * per + np.cos(pth)[:, None] * Z, axis=0) * (
            (0.3 + 0.5 * open_) * 0.85 / ns)
        a, c = PISTIL_AC
        stig = pis[-1] + a * 0.032 * per + c * 0.032 * pep
        extra = np.vstack([fil.reshape(-1, 3), pis, anth.reshape(-1, 3), stig])
        n_line, n_anth = 7 * ns, anth.shape[0] * anth.shape[1]
        pts.append(extra)
        nrm.append(np.broadcast_to(Z, extra.shape))
        codes.append(np.concatenate([np.full(n_line, color_code(SKY, MIX_STEPS - 1)),
                                     np.full(n_anth, color_code(ORANGE, MIX_STEPS - 1)),
                                     np.full(len(stig), color_code(WHITE, 0))]))
        shades.append(np.concatenate([np.full(n_line, 0.55), np.full(n_anth + len(stig), 1.0)]))
        kinds.append(np.ones(len(extra), dtype=int))
        parts.append(np.full(len(extra), 6))

    return (np.vstack(pts), np.vstack(nrm), np.concatenate(codes), np.concatenate(shades),
            np.concatenate(kinds), np.concatenate(parts))


# ---------------------------------------------------------------------------
# Leaves: long, arching lance-shaped ribbons with a midrib and parallel veins.
# ---------------------------------------------------------------------------
class LeafGrid:
    def __init__(self, nlu, nlv):
        LU = np.linspace(0, 1, nlu)
        LV = np.linspace(-1, 1, nlv)
        self.LU, self.LV, self.nlu = LU, LV, nlu
        self.width = np.sin(np.pi * LU ** 0.7) ** 0.8 + 0.12 * (1 - LU) ** 3
        UU, VV = np.meshgrid(LU, LV, indexing="ij")
        shade = (1 - 0.25 * np.abs(VV) ** 4) * (0.8 + 0.2 * UU ** 0.3)
        shade = shade * (1 - 0.22 * (0.5 + 0.5 * np.cos(VV * math.pi * 4.5)) ** 3)  # parallel veins
        shade = shade * (1 - 0.45 * np.exp(-(VV / 0.09) ** 2) * (1 - 0.5 * UU))   # dark midrib
        self.shade = shade
        self.fold = 0.3 * np.abs(LV)                                            # V-shaped crease


_LEAF_GRIDS = {}


def leaf_grid(nlu, nlv):
    g = _LEAF_GRIDS.get((nlu, nlv))
    if g is None:
        g = _LEAF_GRIDS[(nlu, nlv)] = LeafGrid(nlu, nlv)
    return g


class Leaf:
    def __init__(self, sp, side):
        self.sp, self.side = sp, side
        self.length = LEAF_LENGTH * random.uniform(0.8, 1.2) * (1.1 - 0.35 * sp)
        self.width = random.uniform(0.12, 0.15)
        self.angle0 = random.uniform(0.35, 0.75)      # angle away from the stem
        self.droop = random.uniform(0.7, 1.5)         # how much it arches over
        self.twist0 = random.uniform(-0.6, 0.6)
        self.twist = random.uniform(-1.2, 1.2)
        self.lean = random.uniform(-0.25, 0.45)       # toward the viewer
        self.phase = random.uniform(0, 2 * math.pi)

    def points(self, base, tangent, t, scale, unfurl, lag, pitch):
        """base: screen point on the stem; tangent: stem direction on screen.

        The leaf's shape is built at rest (once it has unfurled, only once). Every
        frame it is then bent: it follows the stem, sways in the wind (the tip
        more than the base) and a slow ripple runs along it. Bending is cheap, so
        the leaves move smoothly every frame."""
        heading = math.atan2(-tangent[1], tangent[0])
        key = (scale, pitch)
        c = getattr(self, "cache", None)
        if unfurl >= 1 and c is not None and c[0] == key:
            _, heading0, px, py, z, bright, lu = c
        else:
            heading0 = heading
            px, py, z, bright, lu = self.shape(heading, scale, unfurl, pitch)
            self.cache = (key, heading, px, py, z, bright, lu) if unfurl >= 1 else None
        sway = (0.11 * wind(t - 0.3 + self.phase * 0.1) + 0.07 * math.sin(t * 1.3 + self.phase)
                + 0.03 * math.sin(t * 2.7 + 2 * self.phase) + lag)
        ang = ((heading - heading0) + sway * lu ** 1.5
               + 0.06 * np.sin(lu * 5 - t * 2.1 + self.phase) * lu)        # ripple along the leaf
        ca, sa = np.cos(ang), np.sin(ang)
        return base[0] + px * ca - py * sa, base[1] - (px * sa + py * ca), z, bright

    def shape(self, heading0, scale, unfurl, pitch):
        """The leaf at rest, relative to its base (x right, y up)."""
        length = self.length * scale * (0.25 + 0.75 * unfurl)
        nlu = int(min(max(length / pitch * 1.05, 8), 90))
        nlv = odd(self.width * length * 2 * unfurl / pitch * 1.2, 5, 21)
        g = leaf_grid(nlu, nlv)
        LU, LV = g.LU, g.LV
        h = heading0 - self.side * (self.angle0 + self.droop * unfurl * LU ** 1.4)
        d3 = np.stack([np.cos(h), np.sin(h), np.full(nlu, self.lean)], 1)
        spine = np.cumsum(d3, axis=0) * (length / nlu)
        n2 = np.stack([-np.sin(h), np.cos(h), np.zeros(nlu)], 1)
        tw = self.twist0 + self.twist * LU
        e_w = np.cos(tw)[:, None] * n2 + np.sin(tw)[:, None] * Z
        e_n = cross3(d3, e_w)
        e_n /= np.linalg.norm(e_n, axis=1, keepdims=True) + 1e-9
        w = self.width * length * g.width * unfurl
        P = (spine[:, None, :] + (LV[None, :] * w[:, None])[..., None] * e_w[:, None, :]
             + (g.fold[None, :] * w[:, None])[..., None] * e_n[:, None, :])
        N = cross3(np.gradient(P, axis=0), np.gradient(P, axis=1))
        N /= np.sqrt((N * N).sum(axis=2, keepdims=True)) + 1e-9
        light = 0.55 + 0.45 * np.abs(N @ LIGHT)
        bright = np.minimum(1.0, light * g.shade * 1.12)
        lu = np.broadcast_to(LU[:, None], P.shape[:2])
        return (P[..., 0].ravel(), P[..., 1].ravel(), (P[..., 2] / (length + 1e-9)).ravel(),
                bright.ravel(), lu.ravel())


# ---------------------------------------------------------------------------
# Sprigs: thin side stalks carrying tiny five-petal star flowers (like
# forget-me-nots), blue or white with a white / light-blue ring and an orange
# eye. They sit behind the lilies, so they fill the gaps between them without
# covering a lily.
# ---------------------------------------------------------------------------
def _floret_grid(nt=30, nr=6):
    th, r = np.meshgrid(np.linspace(0, 2 * math.pi, nt, endpoint=False),
                        np.linspace(0.0, 1.0, nr), indexing="ij")
    th, r = th.ravel(), r.ravel()
    lobe = 0.28 + 0.72 * np.abs(np.cos(2.5 * th)) ** 0.8       # five round petals, deep notches
    keep = r <= lobe
    th, r, lobe = th[keep], r[keep], lobe[keep]
    zone = np.where(r < 0.2, 2, np.where(r < 0.4, 1, 0))     # 2 = eye, 1 = ring, 0 = petal
    shade = np.where(zone == 0, 1 - 0.35 * (r / lobe) ** 4, 1.0)   # petal edges a bit darker
    return np.cos(th) * r, np.sin(th) * r, zone, shade


FLORET_X, FLORET_Y, FLORET_ZONE, FLORET_SHADE = _floret_grid(20, 5)   # about one sample per dot


class Sprig:
    def __init__(self, sp, side, style):
        self.sp, self.side = sp, side
        self.length = random.uniform(85, 135)
        self.angle = random.uniform(0.5, 1.0)           # away from the stem
        self.curl = random.uniform(0.2, 0.6)            # bends back up
        self.phase = random.uniform(0, 2 * math.pi)
        if style == "blue":
            petal, ring = color_code(BLUE, MIX_STEPS - 1), color_code(WHITE, 0)
        else:
            petal, ring = color_code(WHITE, 0), color_code(SKY, MIX_STEPS - 1)
        self.codes = np.array([petal, ring, color_code(ORANGE, MIX_STEPS - 1)])
        n = random.randint(4, 6)
        # (place on the stalk, side, little stalk length, size, spin, opening delay)
        self.florets = [(1.0, 0, 0.0, 1.05, random.uniform(0, 6.28), 0.9)]
        for j in range(n - 1):
            self.florets.append((random.uniform(0.4, 0.9), (-1) ** j, random.uniform(14, 26),
                                 random.uniform(0.7, 0.95), random.uniform(0, 6.28),
                                 random.uniform(0.2, 1.3)))
        self.fl = np.array(self.florets, dtype=float)
        self.done = 0.6 + max(f[5] for f in self.florets) + 1.0   # fully open after this age

    def points(self, base, tangent, t, s, age, lag, pitch):
        """Stalk points and flower points in screen space. Once the spray is fully
        open its shape is kept, and every frame it only swings from its base."""
        heading = math.atan2(-tangent[1], tangent[0])
        sway = (0.12 * math.sin(t * 1.3 + self.phase) + 0.04 * math.sin(t * 2.6 + 2 * self.phase)
                + lag)
        c = getattr(self, "cache", None)
        if c is not None and c[0] == (s, pitch):
            _, heading0, stalk, fl = c
        else:
            # the spray without sway, relative to its base
            rest = -0.12 * math.sin(self.phase) - 0.04 * math.sin(2 * self.phase)
            got = self.build(np.zeros(2), tangent, 0.0, s, min(age, self.done), rest, pitch)
            if got is None:
                return None
            heading0, (stalk, fl) = heading, got
            if age >= self.done:                          # fully open: keep this shape
                self.cache = ((s, pitch), heading0, stalk, fl)
        a = (heading - heading0) + 0.6 * sway
        ca, sa = math.cos(a), math.sin(a)                 # screen y points down: turn the other way
        sx = base[0] + stalk[:, 0] * ca + stalk[:, 1] * sa
        sy = base[1] - stalk[:, 0] * sa + stalk[:, 1] * ca
        if fl is None:
            return np.stack([sx, sy], 1), None
        fx, fy, fz, fc, fb = fl
        return (np.stack([sx, sy], 1),
                (base[0] + fx * ca + fy * sa, base[1] - fx * sa + fy * ca, fz, fc, fb))

    def build(self, base, tangent, t, s, age, lag, pitch):
        g = ease_out(age / 1.0)
        if g <= 0:
            return None
        ln = self.length * s * g
        n = max(3, int(ln / (0.75 * pitch)))
        u = np.linspace(0, 1, n)
        heading0 = math.atan2(-tangent[1], tangent[0])
        sway = 0.12 * math.sin(t * 1.3 + self.phase) + 0.04 * math.sin(t * 2.6 + 2 * self.phase) + lag
        h = heading0 - self.side * self.angle + self.side * self.curl * u + sway * u
        stalk = base + np.stack([np.concatenate(([0.0], np.cumsum(np.cos(h[:-1])))),
                                 -np.concatenate(([0.0], np.cumsum(np.sin(h[:-1]))))], 1) * (
            ln / max(1, n - 1))
        fl = self.fl
        on = fl[:, 0] <= g
        if not on.any():
            return stalk, None
        k = np.nonzero(on)[0]
        fu, fs, ped, size, spin, delay = fl[on].T
        i = np.minimum(n - 1, (fu * (n - 1)).astype(int))
        a = h[i] + fs * 0.9                                   # little stalks to the flowers
        q = np.linspace(0, 1, max(2, int(26 * s / (0.75 * pitch))))[None, :]
        px = stalk[i, 0][:, None] + np.cos(a)[:, None] * ped[:, None] * s * q
        py = stalk[i, 1][:, None] - np.sin(a)[:, None] * ped[:, None] * s * q
        ends_x, ends_y = px[:, -1], py[:, -1]
        stalk_pts = np.vstack([stalk, np.stack([px[ped > 0].ravel(), py[ped > 0].ravel()], 1)])
        op = np.clip((age - 0.6 - delay) / 0.9, 0, 1)
        op = 1 + 2.2 * (op - 1) ** 3 + 1.2 * (op - 1) ** 2   # ease_out_back
        r = SPRIG_SIZE * s * size * (0.3 + 0.7 * op)
        sp_ = spin + 0.3 * np.sin(t * 0.9 + k + self.phase)
        c, si = np.cos(sp_)[:, None], np.sin(sp_)[:, None]
        squash = (0.75 + 0.25 * np.sin(spin))[:, None]       # some face you, some are tilted
        xx = (FLORET_X[None] * c - FLORET_Y[None] * si) * r[:, None]
        yy = (FLORET_X[None] * si + FLORET_Y[None] * c) * r[:, None] * squash
        zone = np.where((op < 0.15)[:, None], 1, FLORET_ZONE[None])   # a closed bud is a light dot
        fz = np.broadcast_to(k[:, None].astype(float), xx.shape)
        return stalk_pts, ((ends_x[:, None] + xx).ravel(), (ends_y[:, None] + yy).ravel(),
                           fz.ravel(), self.codes[zone].ravel(),
                           np.broadcast_to(FLORET_SHADE[None], xx.shape).ravel())


# ---------------------------------------------------------------------------
class Lily:
    """One stem of the bouquet with its head: an opening lily or a closed bud."""

    def __init__(self, x, y, kind, facing, tilt, style, born, back):
        # the stem goes from the root (bottom middle) to the flower at (x, y)
        dx, dy = x, DESIGN_H + 5 - y
        self.angle = math.atan2(dx, dy) + random.uniform(-0.01, 0.01)
        self.length_frac = math.hypot(dx, dy) / DESIGN_H * random.uniform(0.985, 1.015)
        self.kind, self.style, self.born = kind, style, born
        self.layer = y / 100 + random.random() * 0.2  # lower flowers lie in front
        self.max_open = {"open": 1.0, "half": 0.55, "bud": 0.0}[kind]
        if kind == "bud":
            self.face_az, self.face_up = 0.0, 0.0
            self.lean = math.radians(facing)         # how far the bud leans from its stem
        else:
            self.face_az = math.radians(facing) + random.uniform(-0.05, 0.05)
            self.face_up = math.radians(tilt) + random.uniform(-0.04, 0.04)
            self.lean = 0.0
        self.size = (1 - DEPTH_SHRINK * back) * (BUD_SIZE if kind == "bud" else 1.0)
        self.dim = 1 - 0.08 * back                    # back flowers a little dimmer
        self.tone = 1 - DEPTH_TONE * back             # ... and darker in color
        self.bloom_at = None                          # None = right after the stem has grown
        self.spin = random.uniform(0, 2 * math.pi)    # how the star of petals is turned
        self.phase = random.uniform(0, 2 * math.pi)
        self.own_speed = random.uniform(0.8, 1.25)
        self.spring = Spring(STEM_SPRING * random.uniform(0.85, 1.2), STEM_DAMPING)
        # small per-petal differences so no two lilies look identical, but small
        # enough that the six petals still form an even star
        self.petal_phase = np.random.uniform(0, 2 * math.pi, 6)
        self.petal_delay = np.random.uniform(0, 0.08, 6)
        self.petal_jitter = np.random.uniform(-0.05, 0.05, 6)
        self.petal_twist = np.random.uniform(-0.25, 0.25, 6)
        self.petal_len = np.random.uniform(0.96, 1.04, 6)
        n_leaves = random.randint(*LEAVES_PER_STEM)
        first = random.choice((-1, 1))
        self.leaves = [Leaf(random.uniform(0.45, 0.8) if n_leaves == 1 else
                            lerp(0.36, 0.8, j / (n_leaves - 1)) + random.uniform(-0.04, 0.04),
                            first * (-1) ** j) for j in range(n_leaves)]
        out = (1 if x > 0 else -1) if abs(x) > 40 else random.choice((-1, 1))
        for j in range(TOP_LEAVES):              # long leaves fanning out under the flower
            first = j == 0                           # the first one points away from the middle
            leaf = Leaf(random.uniform(0.8, 0.92), out if first else -out)
            leaf.length = LEAF_LENGTH * random.uniform(1.05, 1.4) * (1.0 if first else 0.8)
            leaf.angle0 = random.uniform(0.5, 0.9)
            leaf.droop = random.uniform(0.3, 0.8)
            leaf.width = random.uniform(0.1, 0.13)
            self.leaves.append(leaf)
        self.sprigs = []
        self.sprig_after = -1e9                       # sprigs wait until this time
        self.top = None
        self.bud_cache = {}
        self.open_cache = None
        self.bud_fat = 1.45 if kind == "bud" else 1.0   # buds that stay closed are plumper

    def length(self, L):
        return self.length_frac * DESIGN_H * L.s

    def target(self, L):
        """Where the head will be (without wind)."""
        ln = self.length(L)
        return (L.root[0] + math.sin(self.angle) * ln, L.root[1] - math.cos(self.angle) * ln)

    def bloom_time(self):
        return self.born + GROW_TIME if self.bloom_at is None else self.bloom_at

    def update(self, t, dt, L):
        """Stem curve and head position. The head hangs on a spring and lags the wind."""
        age = t - self.born
        if age < 0:
            return None
        grow = ease_out(age / GROW_TIME)
        length = self.length(L)
        reach = self.length_frac / 0.6
        tw = t - 0.3 * self.angle                        # the wind reaches one side first
        own = math.sin(t * self.own_speed * 1.6 + self.phase)
        push = WIND_STRENGTH * reach * (0.75 * wind(tw) + 0.25 * own)  # design pixels
        sx = self.spring.step(push, dt)
        dx = sx * L.s
        dx += 8 * L.s * (1 - grow) * math.sin(age * 6 + self.phase)     # growing stems wiggle
        dx_mid = 0.35 * push * L.s

        head = np.array([L.root[0] + math.sin(self.angle) * length + dx,
                         L.root[1] - math.cos(self.angle) * length + abs(dx) * 0.2])
        p0 = np.array([L.root[0] + self.angle * 16 * L.s, L.root[1]])
        p1 = np.array([L.gather[0] + self.angle * 12 * L.s + dx_mid, L.gather[1]])
        n = max(2, int(length / (0.75 * L.pitch) * grow))
        s = np.linspace(0, grow, n)
        stem = bezier(p0, p1, head, s)
        tang = bezier_tangent(p0, p1, head, s)
        tip_dir = tang[-1] / (np.linalg.norm(tang[-1]) + 1e-9)
        return dict(age=age, dx=dx, vel=self.spring.v, grow=grow, s=s, stem=stem, tang=tang,
                    tip=stem[-1], tip_dir=tip_dir, curve=(p0, p1, head))

    def grow_time_of(self, sp):
        """Seconds after birth when the stem reaches fraction sp."""
        return GROW_TIME * (1 - (1 - min(sp, 0.999)) ** (1 / 3))

    def leaf_points(self, t, st, L):
        out = []
        lag = -st["vel"] * 0.004
        leaves = [leaf for leaf in self.leaves if st["grow"] >= leaf.sp]
        if not leaves:
            return out
        sp = [leaf.sp for leaf in leaves]
        bases = bezier(*st["curve"], sp)                  # all leaves of this stem at once
        tans = bezier_tangent(*st["curve"], sp)
        tans /= np.sqrt((tans * tans).sum(axis=1, keepdims=True)) + 1e-9
        for leaf, base, tan in zip(leaves, bases, tans):
            unfurl = ease_out((st["age"] - self.grow_time_of(leaf.sp)) / 1.3)
            out.append(leaf.points(base, tan, t, L.s, unfurl, lag, L.pitch))
        return out

    def sprig_points(self, t, st, L):
        out = []
        lag = -st["vel"] * 0.003
        for sprig in self.sprigs:
            if st["grow"] < sprig.sp:
                continue
            base = bezier(*st["curve"], [sprig.sp])[0]
            tan = bezier_tangent(*st["curve"], [sprig.sp])[0]
            tan = tan / (np.linalg.norm(tan) + 1e-9)
            age = min(st["age"] - self.grow_time_of(sprig.sp) - 0.2, t - self.sprig_after)
            got = sprig.points(base, tan, t, L.s, age, lag, L.pitch)
            if got is not None:
                out.append(got)
        return out

    def head_points(self, t, progress, tip, d, scale, alpha, pitch):
        # enough samples that neighbouring samples are less than a dot apart
        span = scale / pitch
        nu = int(min(max(2 * round(span * 0.95 / 2), 12), 70))
        nv = odd(span * 0.5 * (0.3 + 0.7 * min(1.0, progress * 1.5)), 7, 29)    # narrow petals
        if progress <= 0:                       # a closed bud never changes shape: build it once
            built = self.bud_cache.get((nu, nv))
            if built is None:
                built = self.bud_cache[(nu, nv)] = build_lily(0.0, 0.0, self, petal_grid(nu, nv))
        elif progress >= self.max_open:          # fully open: the shape is built once ...
            c = self.open_cache
            if c is None or c[0] != (nu, nv):
                c = self.open_cache = ((nu, nv), build_lily(progress, 0.0, self, petal_grid(nu, nv)))
            built = c[1]
        else:
            built = build_lily(progress, 0.0, self, petal_grid(nu, nv))
        P, N, code, S, kind, part = built
        if progress > 0:                         # ... and every frame its petals move
            P, N = self.petal_motion(P, N, t, nu * nv, smoothstep(progress * 2))
        R = look_rotation(d, self.spin + 0.22 * math.sin(t * 0.45 + self.phase)
                          + 0.06 * math.sin(t * 1.1 + 3 * self.phase))
        P = P @ R.T
        N = N @ R.T
        light = 0.42 + 0.58 * np.abs(N @ LIGHT)
        lit = (light * S) ** 0.85 * 1.07
        back = (kind != 1) & (N[:, 2] < 0)              # the outer (back) face of a petal
        lit = np.where(back, lit * 0.8, lit)            # ... is a little darker
        spot = (kind == 2) & ~back
        if spot.any():
            code = np.where(spot, color_code(NAVY, MIX_STEPS - 1), code)
            S = np.where(spot, 0.95, S)
        S = np.where(kind == 3, 0.8, S)
        detail = spot | (kind == 3)
        kind = np.where(detail, 1, np.where(kind == 2, 0, kind))
        bright = np.clip(np.where(kind == 1, S, lit) * alpha * self.dim, 0, 1)
        z = P[:, 2] + 0.03 * detail              # freckles and midribs sit on top of the petal
        sx = tip[0] + P[:, 0] * scale
        sy = tip[1] - P[:, 1] * scale
        return sx, sy, z, code, bright, kind, part

    def petal_motion(self, P, N, t, m, amount):
        """Every petal sways on its own: it bends open and closed a little and
        swings sideways, and the whole flower breathes slowly. Each petal is turned
        as one piece (cheap), so this can run every frame."""
        k = np.arange(6)
        f = FLUTTER * amount
        breathe = 0.035 * math.sin(t * 0.7 + self.phase)
        a = f * (0.065 * np.sin(t * 1.6 * self.own_speed + self.petal_phase) + breathe)   # open / close
        b = f * 0.04 * np.sin(t * 1.15 + 2 * self.petal_phase)                         # sideways
        phi = k * math.pi / 3 + self.petal_jitter
        ax = np.stack([-np.sin(phi), np.cos(phi), np.zeros(6)], 1)                   # hinge of each petal
        K = np.zeros((6, 3, 3))
        K[:, 0, 1], K[:, 0, 2] = -ax[:, 2], ax[:, 1]
        K[:, 1, 0], K[:, 1, 2] = ax[:, 2], -ax[:, 0]
        K[:, 2, 0], K[:, 2, 1] = -ax[:, 1], ax[:, 0]
        sa, ca = np.sin(a)[:, None, None], np.cos(a)[:, None, None]
        Rt = np.eye(3)[None] + sa * K + (1 - ca) * (K @ K)                          # tilt (Rodrigues)
        cb, sb = np.cos(b), np.sin(b)
        Rz = np.zeros((6, 3, 3))
        Rz[:, 0, 0], Rz[:, 0, 1], Rz[:, 1, 0], Rz[:, 1, 1], Rz[:, 2, 2] = cb, -sb, sb, cb, 1
        M = Rz @ Rt
        n = 6 * m
        Mt = M.transpose(0, 2, 1)
        Pp = np.matmul(P[:n].reshape(6, m, 3), Mt).reshape(n, 3)
        Np = np.matmul(N[:n].reshape(6, m, 3), Mt).reshape(n, 3)
        if len(P) > n:                           # stamens and pistil sway together
            g = f * 0.05 * math.sin(t * 1.9 + self.phase)
            h = f * 0.08 * math.sin(t * 1.3 + 2 * self.phase)
            Rs = rot_z(h) @ rot_x(g)
            Pp = np.vstack([Pp, P[n:] @ Rs.T])
            Np = np.vstack([Np, N[n:]])
        return Pp, Np

    def flower_points(self, t, st, L, fade):
        age = st["age"]
        bud_start = GROW_TIME * 0.45
        if age < bud_start:
            return None
        progress = min(clamp01((t - self.bloom_time()) / BLOOM_TIME), self.max_open)
        alpha = clamp01((age - bud_start) / 0.6) * fade
        if self.kind != "bud" and t < self.bloom_time() and age > GROW_TIME:
            alpha *= 0.85 + 0.15 * math.sin(t * 3.5)     # a waiting bud glows softly
        bud = ease_out((age - bud_start) / (GROW_TIME - bud_start + 0.5))
        opened = smoothstep(progress / max(self.max_open, 1e-6) * 1.3) if progress > 0 else 0.0

        # a bud points along its stem; as it opens the flower turns to its own
        # direction in the bouquet and toward you. The head also tips with the
        # stem's swing (inertia), then settles.
        sd = np.array([st["tip_dir"][0], -st["tip_dir"][1]])
        stem_ang = math.atan2(sd[1], sd[0]) + self.lean
        turn = (self.face_az - stem_ang + math.pi) % (2 * math.pi) - math.pi   # shortest way
        nod = (0.07 * math.sin(t * 0.83 * self.own_speed + self.phase)
               + 0.03 * math.sin(t * 1.9 + 2 * self.phase) - st["vel"] * 0.005)
        a = stem_ang + turn * opened + nod
        elev = (lerp(0.22, self.face_up, opened) + 0.07 * math.sin(t * 0.61 + 2 * self.phase)
                + st["vel"] * 0.002)
        d = np.array([math.cos(elev) * math.cos(a), math.cos(elev) * math.sin(a), math.sin(elev)])

        pop = 1 + 0.06 * math.sin(math.pi * clamp01(progress * 1.4)) # a small "breath" as it opens
        grown = 0.25 + 0.55 * bud + 0.2 * smoothstep(progress / max(self.max_open, 1e-6))
        if self.kind == "bud":
            grown = 0.3 + 0.7 * bud
        scale = LILY_SIZE * L.s * self.size * grown * pop
        scale *= 1 + 0.012 * math.sin(t * 2 + self.phase)
        tip = st["tip"]
        self.top = (tip[0] + d[0] * scale * 1.05, tip[1] - d[1] * scale * 1.05)
        return self.head_points(t, progress, tip, d, scale, alpha, L.pitch)


# ---------------------------------------------------------------------------
# Blue butterfly: two pairs of wings hinged on the body, seen in a tilted 3/4
# side view (like the reference photo). Blue wings, dark-blue veins and
# border with white dots, light-blue spots near the tip. The wings bend as
# they beat, the body bobs and pitches, the abdomen and antennae sway.
# ---------------------------------------------------------------------------
B_WING, B_INK, B_DOT, B_PALE, B_LINE = 0, 1, 2, 3, 4
CAT_CODE = np.array([color_code(BLUE, MIX_STEPS - 1), color_code(NAVY, MIX_STEPS - 1),
                     color_code(WHITE, 0), color_code(SKY, MIX_STEPS - 1),
                     color_code(SKY, MIX_STEPS - 1)])
CAT_KIND = np.array([0, 1, 1, 0, 1])
CAT_BRIGHT = np.array([1.0, 0.5, 1.0, 1.0, 0.75])     # veins and border: darker dots
FORE_KEYS = [(-0.24, 0.96), (-0.16, 1.02), (-0.05, 1.0), (0.15, 0.9), (0.35, 0.78),
             (0.55, 0.66), (0.75, 0.56), (0.9, 0.42), (1.0, 0.25), (1.05, 0.1)]
HIND_KEYS = [(0.45, 0.3), (0.62, 0.52), (0.85, 0.64), (1.15, 0.69), (1.45, 0.67),
             (1.75, 0.58), (1.98, 0.44), (2.15, 0.25), (2.22, 0.1)]
FORE_VEINS = [0.12, 0.48]
HIND_VEINS = [0.95, 1.45]


def make_wing(keys, veins, fore, nphi=54, nrho=28):
    """Points of one wing in its own plane: a (along the body, to the tail),
    b (out from the body), pattern category and shade."""
    ks = np.array(keys)
    p0, p1 = ks[0, 0], ks[-1, 0]
    phi = np.linspace(p0, p1, nphi)
    R = np.interp(phi, ks[:, 0], ks[:, 1])
    rho = np.linspace(0.03, 1.0, nrho)
    PH, RH = np.meshgrid(phi, rho, indexing="ij")
    Rm = np.broadcast_to(R[:, None], PH.shape)
    r = Rm * RH
    a, b = r * np.sin(PH), r * np.cos(PH)

    vw = 0.016 + 0.014 * RH                     # veins get thicker toward the edge
    dist = np.min([np.abs(PH - v) * r for v in veins], axis=0)
    vein = (dist < vw) & (RH > 0.15)
    if fore:
        vein |= (PH - p0) * r < 0.045                         # dark leading edge
        apex = (PH < 0.22) & (RH > 0.72)                      # dark wing tip
    else:
        apex = np.zeros_like(vein)
    vein |= (p1 - PH) * r < 0.035
    border = RH > 0.87
    cat = np.where(vein | border | apex | (RH < 0.1), B_INK, B_WING)
    dots = np.zeros_like(vein)
    for row, off in ((0.895, 0.0), (0.945, 0.5)):
        kk = PH * Rm / 0.1 + off
        dots |= (np.abs(np.mod(kk, 1) - 0.5) < 0.2) & (np.abs(RH - row) * Rm < 0.018)
    cat = np.where(dots, B_DOT, cat)
    cat = np.where((cat == B_WING) & (RH < 0.6), B_PALE, cat)    # light blue near the body
    if fore:                                                  # light spots near the wing tip
        for pc, rc in ((-0.1, 0.81), (0.02, 0.8), (0.13, 0.79)):
            spot = np.hypot((PH - pc) * r, (RH - rc) * Rm) < 0.038
            cat = np.where(spot, B_PALE, cat)
    shade = 0.75 + 0.25 * np.sin(np.pi * RH) - 0.15 * RH ** 3     # brighter near the body
    return a.ravel(), b.ravel(), cat.ravel(), shade.ravel()


FORE_WING = make_wing(FORE_KEYS, FORE_VEINS, True)
HIND_WING = make_wing(HIND_KEYS, HIND_VEINS, False)


def make_body():
    pts, cat, part = [], [], []      # part: 0 head/thorax, 1 abdomen, 2 antennae, 3 legs
    al = np.linspace(0, 2 * math.pi, 16, endpoint=False)

    def ring_part(x0, x1, rad_fn, n, y0, p):
        for x in np.linspace(x0, x1, n):
            r = rad_fn((x - x0) / (x1 - x0))
            for q in al:
                pts.append((x, y0 + r * math.cos(q), r * math.sin(q)))
                cat.append(B_INK)
                part.append(p)

    ring_part(0.07, 0.62, lambda f: 0.055 * (1 - f ** 2) ** 0.5 + 0.012, 30, -0.03, 1)
    ring_part(-0.12, 0.09, lambda f: 0.075 * math.sin(math.pi * (0.1 + 0.8 * f)), 12, 0.0, 0)
    ring_part(-0.21, -0.12, lambda f: 0.05 * math.sin(math.pi * (0.1 + 0.8 * f)), 6, 0.01, 0)
    rng = np.random.default_rng(7)
    for _ in range(10):                          # white spots on head and thorax
        x = rng.uniform(-0.2, 0.06)
        q = rng.uniform(0, 2 * math.pi)
        pts.append((x, 0.07 * math.cos(q), 0.07 * math.sin(q)))
        cat.append(B_DOT)
        part.append(0)

    def line(xs, ys, zs, p):
        for i in range(len(xs)):
            pts.append((xs[i], ys[i], zs[i]))
            cat.append(B_LINE)
            part.append(p)

    for side in (-1, 1):                         # antennae (with clubbed tips) and legs
        s = np.linspace(0, 1, 40)
        line(-0.22 - 0.48 * s, 0.03 + 0.3 * s - 0.08 * s ** 2, side * (0.02 + 0.05 * s), 2)
        for dx, dy in ((0.0, 0.0), (-0.012, 0.0), (0.0, 0.012), (-0.012, 0.012)):
            line(np.array([-0.7 + dx]), np.array([0.25 + dy]), np.array([side * 0.07]), 2)
        for lx in (-0.1, -0.03, 0.04):
            si = np.linspace(0, 1, 14)
            line(lx - 0.06 * si + 0.03 * si ** 2, -0.06 - 0.16 * si, np.full(14, side * 0.03), 3)
    return np.array(pts, dtype=float), np.array(cat), np.array(part)


BODY_PTS, BODY_CAT, BODY_PART = make_body()


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def catmull(p0, p1, p2, p3, f):
    return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)


def wobble(t, seed):
    """Small irregular drift so the flight never looks like it is on rails."""
    return np.array([math.sin(t * 1.7 + seed) + 0.5 * math.sin(t * 3.1 + 2 * seed),
                     math.sin(t * 2.3 + 3 * seed) + 0.6 * math.sin(t * 4.3 + seed)]) / 1.5


class Butterfly:
    """Flies in from the right, lands on the first bud, then wanders and leaves."""

    def __init__(self):
        self.trail = []
        self.flap = 0.0
        self.theta = 0.6                 # wing angle from straight up (radians)
        self.omega = 0.0                 # how fast the wings are moving
        self.heading = 0.0               # 0 = head to the left, pi = head to the right
        self.turn_rate = 0.0
        self.pitch = BUTTERFLY_TILT
        self.abdomen = 0.0
        self.antenna = 0.0
        self.seed = random.uniform(0, 10)
        self.waypoints = [(random.uniform(-1, 1), random.uniform(-1, 0.25)) for _ in range(24)]
        self.mode = "approach"

    # --- where it is at time t -------------------------------------------
    def path(self, t, app):
        L = app.L
        perch = np.array(app.perch_point())
        land = app.touch_time
        if t < land:
            s = clamp01((t - BUTTERFLY_DELAY) / (land - BUTTERFLY_DELAY))
            p0 = np.array([L.w + 80 * L.s, L.h * 0.2])
            c1 = np.array([L.w * 0.72, L.h * 0.02])
            c2 = perch + np.array([230.0, -170.0]) * L.s
            e = s * s * (3 - 2 * s)
            p = ((1 - e) ** 3 * p0 + 3 * (1 - e) ** 2 * e * c1
                 + 3 * (1 - e) * e ** 2 * c2 + e ** 3 * perch)
            amp = (1 - s) ** 1.3
            p = p + (np.array([0.5 * math.cos(s * math.pi * 3), math.sin(s * math.pi * 4)]) * 34
                     + wobble(t, self.seed) * 14) * amp * L.s
            return p, "approach", s
        rest_end = land + BUTTERFLY_REST
        if t < rest_end:
            return perch, "rest", (t - land) / BUTTERFLY_REST
        tt = t - rest_end
        w = tt / 2.8 + 0.12 * math.sin(tt * 0.9)          # speeds up and slows down
        i, f = int(w), w - int(w)
        cx, cy = app.center
        pts = [perch + np.array([0.0, 70.0]) * L.s, perch]
        for wx, wy in self.waypoints:
            q = np.array([cx + wx * 420 * L.s, cy - 40 * L.s + wy * 200 * L.s])
            q[0] = min(max(q[0], 0.08 * L.w), 0.92 * L.w)
            q[1] = min(max(q[1], 0.08 * L.h), 0.7 * L.h)
            pts.append(q)
        i = min(i, len(pts) - 4)
        p = catmull(pts[i], pts[i + 1], pts[i + 2], pts[i + 3], f)
        p = p + wobble(t, self.seed) * 12 * L.s * smoothstep(tt / 0.6)
        leave = app.cycle_len - FADE_TIME * 0.6
        if t > leave:
            k = smoothstep((t - leave) / 2.5)
            p = lerp(p, np.array([-120.0 * L.s, -100.0 * L.s]), k ** 1.4)
        return p, "wander", tt

    # --- per frame --------------------------------------------------------
    def update(self, t, dt, app):
        if t < BUTTERFLY_DELAY:
            return None
        dt = max(dt, 1e-3)
        L = app.L
        p, mode, s = self.path(t, app)
        self.mode = mode
        v = (p - self.path(t - 0.05, app)[0]) / 0.05
        theta_before = self.theta

        if mode == "rest":
            # sitting: wings close, then slowly open and close, like breathing
            ph = 2 * math.pi * 0.42 * s * BUTTERFLY_REST
            target = 0.1 + 0.55 * (0.5 - 0.5 * math.cos(ph)) ** 1.5
            self.theta = lerp(self.theta, target, 1 - math.exp(-dt * 7))
            self.pitch = lerp(self.pitch, 0.32 + 0.03 * math.sin(t * 1.3), 1 - math.exp(-dt * 4))
            self.flap += dt * 2.0
            bob = 0.0
        else:
            near = clamp01((s - 0.8) / 0.2) if mode == "approach" else 0.0
            take = clamp01(s / 0.5) if mode == "wander" else 1.0     # quick beats at take-off
            glide = smoothstep((math.sin(t * 0.9 + self.seed) - 0.6) / 0.3) * (1 - near) * take
            freq = BUTTERFLY_FLAP * (1 + 0.12 * math.sin(t * 0.7 + self.seed)) * (1.4 - 0.4 * take)
            freq *= 1 - 0.4 * near
            self.flap += 2 * math.pi * freq * dt * (1 - 0.8 * glide)
            wave = 0.5 + 0.5 * math.cos(self.flap + 0.4 * math.sin(self.flap))  # 1 = up, fast down
            target = lerp(lerp(1.4, 0.13, wave), 0.34 + 0.06 * math.sin(t * 2.0), glide)
            target = lerp(target, 0.13, near ** 2)
            self.theta = lerp(self.theta, target, 1 - math.exp(-dt * 30))
            climb = max(-0.4, min(0.4, -v[1] / (450 * L.s)))
            beat = 0.07 * math.sin(self.flap - 1.2) * (1 - glide)  # body rocks with each beat
            self.pitch = lerp(self.pitch, BUTTERFLY_TILT + 0.45 * climb + beat,
                              1 - math.exp(-dt * 6))
            bob = -math.sin(self.flap) * 7 * L.s * (1 - glide) * (1 - near)

        self.omega = lerp(self.omega, (self.theta - theta_before) / dt, 0.5)
        self.abdomen = lerp(self.abdomen, 0.12 * math.sin(self.flap + 2.0)
                            if mode != "rest" else 0.04 * math.sin(t * 1.6), 1 - math.exp(-dt * 10))
        self.antenna = lerp(self.antenna, 0.08 * math.sin(t * 2.1 + self.seed) - v[1] / (3000 * L.s),
                            1 - math.exp(-dt * 5))

        if mode != "rest":
            if v[0] < -25 * L.s:
                goal = 0.0
            elif v[0] > 25 * L.s:
                goal = math.pi
            else:
                goal = self.heading
            new_heading = lerp(self.heading, goal, 1 - math.exp(-dt * 3.0))
            self.turn_rate = lerp(self.turn_rate, (new_heading - self.heading) / dt, 0.2)
            self.heading = new_heading

        pos = p + np.array([0.0, bob])
        if mode != "rest" and random.random() < 0.6:                # sparkly dotted trail
            self.trail.append([pos[0] + random.uniform(-6, 6) * L.s,
                               pos[1] + random.uniform(-4, 10) * L.s, 1.0,
                               color_code(random.choice([SKY, BLUE, WHITE]), MIX_STEPS - 1)])
        for tr in self.trail:
            tr[1] += 12 * L.s * dt
            tr[2] -= dt * 0.9
        self.trail = [tr for tr in self.trail if tr[2] > 0]
        return pos, mode

    # --- drawing ----------------------------------------------------------
    def points(self, t):
        """3D points of the whole butterfly in its current pose (model units)."""
        body = BODY_PTS.copy()
        ab = BODY_PART == 1                            # abdomen swings around the thorax
        pivot = np.array([0.07, -0.03, 0.0])
        body[ab] = (body[ab] - pivot) @ rot_z(-self.abdomen).T + pivot
        an = BODY_PART == 2                            # antennae sway
        pivot = np.array([-0.21, 0.03, 0.0])
        body[an] = (body[an] - pivot) @ rot_z(self.antenna).T + pivot
        P, C, S, part = [body], [BODY_CAT], [np.full(len(BODY_CAT), 0.75)], [np.full(len(BODY_CAT), 6)]

        bank = max(-0.35, min(0.35, 0.12 * self.turn_rate)) + 0.06 * math.sin(t * 1.7 + self.seed)
        wing_id = 0
        for side in (1, -1):
            for (a, b, cat, shade), root, lift, extra in ((HIND_WING, 0.06, 0.0, 0.03),
                                                          (FORE_WING, -0.02, 0.02, 0.0)):
                # the outer wing trails behind the beat: the wing bends
                lag = WING_FLEX * np.abs(b) ** 1.4 + extra
                th = np.clip(self.theta + side * bank - self.omega * lag, -0.1, 1.9)
                up = np.stack([np.zeros_like(th), np.cos(th), side * np.sin(th)], 1)
                nrm = np.stack([np.zeros_like(th), -np.sin(th), np.cos(th)], 1) * side
                pts = (np.array([root, 0.03, 0.0]) + a[:, None] * np.array([1.0, 0, 0])
                       + (b[:, None] + 0.035) * up + lift * nrm)
                P.append(pts)
                C.append(cat)
                S.append(shade * (0.6 + 0.4 * np.abs(nrm @ LIGHT)))
                part.append(np.full(len(cat), wing_id))
                wing_id += 1
        return np.vstack(P), np.concatenate(C), np.concatenate(S), np.concatenate(part)

    def add_dots(self, pts, pos, fade, t, L):
        P, C, S, part = self.points(t)
        yaw = self.heading + BUTTERFLY_VIEW * math.cos(self.heading)
        M = rot_y(yaw) @ rot_x(-0.18) @ rot_z(-self.pitch)
        W = P @ M.T
        size = BUTTERFLY_SIZE * L.s
        kind = CAT_KIND[C]
        bright = np.where(kind == 0, np.minimum(1.0, S * 1.12), CAT_BRIGHT[C]) * fade
        pts.add(pos[0] + W[:, 0] * size, pos[1] - W[:, 1] * size, D_FLY + W[:, 2],
                CAT_CODE[C], bright, kind, G_FLY * 10 + part)


# ---------------------------------------------------------------------------
# Swirls: curly dot-art tendrils. Each one grows out from a point, bends, and
# ends in a tightening spiral (its curvature keeps increasing, like a fern
# tip). Some have a small side curl and a dotted line running beside them.
# When they are done they dissolve dot by dot.
# ---------------------------------------------------------------------------
class Tendril:
    def __init__(self, x, y, a0, length, side, turns, code, thick, delay, grow, fancy):
        self.x, self.y, self.a0 = x, y, a0
        self.length, self.side, self.turns = length, side, turns
        self.code, self.thick, self.delay, self.grow = code, thick, delay, grow
        self.fancy = fancy
        self.bend = random.uniform(0.15, 0.6)
        self.power = random.uniform(2.1, 2.6)
        self.seed = random.uniform(0, 2 * math.pi)
        self.rng_seed = random.randrange(1 << 30)
        self._rand = {}
        self.branch = None
        if fancy and length > 90:                       # a small curl going the other way
            self.branch_u = random.uniform(0.3, 0.5)
            self.branch = Tendril(0, 0, 0, length * random.uniform(0.25, 0.38), -side,
                                  random.uniform(0.85, 1.1), code, thick * 0.4, 0, 1, False)
        n_seeds = int(length / 32) if fancy else 0      # loose dots around it
        self.seeds = [(random.uniform(0.1, 0.95), random.uniform(2.5, 6.0) * random.choice((-1, 1)),
                       random.uniform(0, 6.28),
                       color_code(random.choice([WHITE, SKY, SKY, BLUE, ORANGE]),
                                  0 if random.random() < 0.3 else MIX_STEPS - 1))
                      for _ in range(n_seeds)]

    def rand(self, n):
        r = self._rand.get(n)
        if r is None:
            r = self._rand[n] = np.random.default_rng(self.rng_seed).random(n)
        return r

    def curve(self, t, pitch):
        n = max(8, int(self.length / (0.45 * pitch)))
        u = np.linspace(0, 1, n)
        h = (self.a0 + self.side * (self.bend * u + self.turns * 2 * math.pi * u ** self.power)
             + 0.07 * np.sin(u * 6 + t * 1.3 + self.seed) * (1 - u))      # it moves gently
        step = self.length / (n - 1)
        x = self.x + np.concatenate(([0.0], np.cumsum(np.cos(h[:-1])))) * step
        y = self.y - np.concatenate(([0.0], np.cumsum(np.sin(h[:-1])))) * step
        return u, x, y, h

    def emit(self, out, t, g, dis, pitch):
        if g <= 0:
            return
        u, x, y, h = self.curve(t, pitch)
        vis = u <= g
        if dis > 0:                                   # dissolve: dots drop out, the curl lasts longest
            vis &= self.rand(len(u)) * 0.75 + 0.25 * u > dis
        nx, ny = np.sin(h), np.cos(h)                 # screen normal (to the curl's outside if side=1)
        width = 1 + self.thick * (1 - u) ** 1.2       # in dots: thicker at the base
        bright = 0.6 + 0.4 * u
        if g < 1:                                     # bright growing tip
            bright = bright + 0.7 * np.exp(-((u - g) / 0.025) ** 2)
        step = 0.85 * pitch
        for o in (-1, 0, 1):
            m = vis if o == 0 else vis & (width > (1.5 if o < 0 else 1.9))
            out.append((x[m] + nx[m] * o * step, y[m] + ny[m] * o * step, bright[m], self.code))
        if g < 1:
            i = min(len(u) - 1, int(g * (len(u) - 1)))
            bx = x[i] + np.array([0, 1, -1, 0, 0]) * pitch
            by = y[i] + np.array([0, 0, 0, 1, -1]) * pitch
            out.append((bx, by, np.full(5, 1.0), color_code(WHITE, 0)))
        if self.fancy:
            # dotted line beside the tendril, on the outside of the curl
            idx = np.arange(2, len(u), 5)
            m = vis[idx] & (u[idx] > 0.1) & (u[idx] < 0.72)
            idx = idx[m]
            off = 2.8 * pitch * self.side
            out.append((x[idx] + nx[idx] * off, y[idx] + ny[idx] * off, 0.75 * bright[idx],
                        self.code))
            for su, so, sph, sc in self.seeds:
                if su < g - 0.05 and (dis <= 0 or su * 0.5 + 0.5 > dis):
                    i = int(su * (len(u) - 1))
                    tw = 0.55 + 0.45 * math.sin(t * 5 + sph)
                    out.append((np.array([x[i] + nx[i] * so * pitch]),
                                np.array([y[i] + ny[i] * so * pitch]), np.array([tw]), sc))
            if self.branch is not None:
                i = int(self.branch_u * (len(u) - 1))
                b = self.branch
                b.x, b.y, b.a0 = x[i], y[i], h[i] - self.side * 0.75
                gb = clamp01((g - self.branch_u) / (1 - self.branch_u) * 1.3)
                b.emit(out, t, gb, dis, pitch)


class Swirl:
    def __init__(self, t0, x, y, s, count, length, r0=0.0, thick=1.2, codes=None, fancy=True,
                 spread=2 * math.pi, aim=None):
        self.t0 = t0
        codes = codes or [color_code(WHITE, 0), color_code(SKY, MIX_STEPS - 1),
                          color_code(BLUE, MIX_STEPS - 1)]
        base = random.uniform(0, 2 * math.pi) if aim is None else aim - spread / 2
        self.tendrils = []
        for i in range(count):
            a = base + spread * (i + 0.5) / count + random.uniform(-0.2, 0.2)
            ln = length * s * random.uniform(0.75, 1.15)
            grow = ln / (SWIRL_SPEED * s) * random.uniform(0.9, 1.2)
            self.tendrils.append(Tendril(x + math.cos(a) * r0, y - math.sin(a) * r0, a, ln,
                                         random.choice((-1, 1)), random.uniform(0.9, 1.25),
                                         codes[i % len(codes)], thick, random.uniform(0, 0.2),
                                         grow, fancy))
        grown = max(td.delay + td.grow for td in self.tendrils)
        self.dissolve_at = grown + SWIRL_HOLD
        self.end = self.dissolve_at + SWIRL_FADE

    def emit(self, out, t, pitch):
        """Add this swirl's dots to out. Returns False when it has gone."""
        age = t - self.t0
        if age < 0:
            return True
        if age > self.end:
            return False
        dis = clamp01((age - self.dissolve_at) / SWIRL_FADE)
        for td in self.tendrils:
            td.emit(out, t, ease_out((age - td.delay) / td.grow), dis, pitch)
        return True


class Layout:
    """Everything that depends on the window size: the braille dot grid."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = min(w / BOUQUET_W, h / DESIGN_H)     # the bouquet always fits
        unit = max(1.0, self.s / 0.95)                   # dots grow a bit in big windows
        self.dot = max(1, round(DOT_SIZE * unit))
        self.gap = max(1, round(DOT_GAP * unit))
        cell_gap = max(0, round(CELL_GAP * unit))
        step = self.dot + self.gap
        self.cell_w = 2 * step + cell_gap                # one braille cell: 2 x 4 dots
        self.cell_h = 4 * step + cell_gap
        self.px, self.py = self.cell_w / 2, self.cell_h / 4
        self.pitch = 0.5 * (self.px + self.py)           # average distance between dots
        self.cols = 2 * (w // self.cell_w + 1)
        self.rows = 4 * (h // self.cell_h + 1)
        self.colmap = self._axis_map(w, self.cell_w, 2, step, self.cols)
        self.rowmap = self._axis_map(h, self.cell_h, 4, step, self.rows)
        # for every pixel (x, y): the dot it shows, as one index into the dot image
        self.pixmap = (self.rowmap[None, :] * (self.cols + 1) + self.colmap[:, None]).astype(np.int32)
        self.bayer = np.tile(BAYER4, (self.rows // 4, self.cols // 4 + 1))[:, :self.cols]
        # the stems end at the bottom edge; in a tall window the bouquet sits in the
        # middle instead and its cut stem ends show, like a hand-held bouquet
        bottom = (h + DESIGN_H * self.s) / 2
        self.root = (w / 2, bottom + 5 * self.s)
        self.gather = (w / 2, bottom - 110 * self.s)

    def _axis_map(self, n, cell, per, step, blank):
        """For every pixel: which dot it shows, or `blank` for the space between dots."""
        p = np.arange(n)
        c, r = p // cell, p % cell
        sub = r // step
        inside = (sub < per) & (r % step < self.dot)
        return np.where(inside, c * per + np.minimum(sub, per - 1), blank)


# hole filling: an empty dot between two dots of the same thing is filled
FILL_PAIRS = [((0, 1), (0, -1)), ((1, 0), (-1, 0)), ((0, 1), (0, -2)), ((1, 0), (-2, 0)),
              ((0, 1), (0, -1)), ((1, 0), (-1, 0)), ((1, 1), (-1, -1)), ((1, -1), (-1, 1))]
BRAILLE_BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


# ---------------------------------------------------------------------------
class App:
    def __init__(self, size=None):
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        pygame.display.set_caption(TITLE)
        info = pygame.display.Info()
        self.desktop = (info.current_w, info.current_h)
        w, h = size or WINDOW_SIZE
        if self.desktop[0] > 0 and self.desktop[1] > 0:
            k = min(1.0, MAX_SCREEN_FRACTION * self.desktop[0] / w,
                    MAX_SCREEN_FRACTION * self.desktop[1] / h)
            w, h = int(w * k), int(h * k)
        w, h = max(w, MIN_WINDOW[0]), max(h, MIN_WINDOW[1])
        self.window_size = (w, h)
        self.fullscreen = False
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.boot = time.perf_counter()
        self.hero = None
        self.swirls = []
        self.relayout(w, h)
        self.new_cycle()

    # --- window -----------------------------------------------------------
    def relayout(self, w, h):
        self.out_size = (w, h)
        k = min(1.0, math.sqrt(MAX_RENDER_PIXELS / (w * h)))     # draw big windows smaller ...
        w, h = max(1, int(w * k)), max(1, int(h * k))
        self.view = pygame.Surface((w, h)) if k < 1 else None     # ... and scale them up
        L = self.L = Layout(w, h)
        self.canvas = pygame.Surface((w, h), 0, 32)
        self.shifts = self.canvas.get_shifts()[:3]
        self.dot_rgb = np.zeros((L.rows + 1, L.cols + 1, 3), dtype=np.uint8)
        self.last_on = np.zeros((L.rows, L.cols), dtype=bool)
        n = SPARKLES
        self.sp_x = np.random.uniform(0, w, n)
        self.sp_y = np.random.uniform(0, h, n)
        self.sp_vy = np.random.uniform(15, 45, n)
        self.sp_ph = np.random.uniform(0, 2 * math.pi, n)
        self.sp_code = np.array([color_code(c, MIX_STEPS - 1) if c != WHITE else color_code(WHITE, 0)
                                 for c in np.random.choice([WHITE, BLUE, SKY, ORANGE], n)])
        self.sp_big = np.random.random(n) < 0.35
        self.swirls = []                          # they were made for the old size
        self.hint_font = pygame.font.SysFont(FONT_NAMES, max(11, round(13 * L.s ** 0.5)))
        if self.hero is not None:
            self.center = self.bunch_center()

    def set_window(self, w, h):
        if self.desktop[0] > 0:
            w, h = min(w, self.desktop[0]), min(h, self.desktop[1])
        w, h = max(int(w), MIN_WINDOW[0]), max(int(h), MIN_WINDOW[1])
        self.window_size = (w, h)
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        self.relayout(w, h)

    def toggle_fullscreen(self):
        try:
            if self.fullscreen:
                self.fullscreen = False
                self.set_window(*self.window_size)
            else:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                self.fullscreen = True
                self.relayout(*self.screen.get_size())
        except pygame.error as err:
            print("Fullscreen is not available here:", err)
            self.fullscreen = False
            self.set_window(*self.window_size)

    # --- layout -----------------------------------------------------------
    def bunch_center(self):
        return np.mean([np.array(l.target(self.L)) for l in self.lilies], axis=0)

    def new_cycle(self):
        self.start = time.perf_counter()
        total = sum(1 for b in BOUQUET if b[2] != "bud")
        styles = []
        for name, weight in LILY_COLORS.items():
            styles += [name] * round(weight * total)
        while len(styles) < total:
            styles.append("white")
        random.shuffle(styles)
        ys = [b[1] for b in BOUQUET]
        top, low = min(ys), max(ys)
        lilies = []
        for i, (x, y, kind, facing, tilt) in enumerate(BOUQUET):
            back = (low - y) / max(1.0, low - top)       # 0 = front (low), 1 = back (top)
            style = random.choice(("white", "blue")) if kind == "bud" else styles.pop()
            lilies.append(Lily(x, y, kind, facing, tilt, style, i * SPAWN_INTERVAL, back))
        self.lilies = lilies
        self.butterfly = Butterfly()
        self.bursts = []
        self.swirls = []
        self.hero = None
        self.touched = False
        self.center = self.bunch_center()

        if INTRO:
            # the first stem waits as a bud for the butterfly; the others start
            # when the wave from that bud reaches them
            targets = [np.array(l.target(self.L)) for l in lilies]
            self.hero = lilies[0]
            self.touch_time = BUTTERFLY_DELAY + BUTTERFLY_FLIGHT
            self.hero.born = 0.0
            self.hero.bloom_at = self.touch_time + BUTTERFLY_REST * 0.75
            for i, lily in enumerate(lilies[1:], 1):
                dist = np.linalg.norm(targets[i] - targets[0]) / self.L.s
                lily.born = self.touch_time + 0.3 + dist / SPREAD_SPEED

        # sprays of tiny flowers on the stems, to fill the gaps between the lilies
        # (on the butterfly's stem they wait until it has landed)
        hosts = [l for l in lilies if l is not self.hero]
        if self.hero is not None:
            self.hero.sprig_after = self.touch_time + 1.2
            hosts += [self.hero] * 2
        random.shuffle(hosts)
        for j in range(SPRIGS):
            lily = hosts[j % len(hosts)]
            out = 1 if lily.angle > 0.05 else -1 if lily.angle < -0.05 else (-1) ** j
            side = out if random.random() < 0.7 else -out
            lily.sprigs.append(Sprig(random.uniform(0.55, 0.9), side, random.choice(("blue", "white"))))
        low = sorted(hosts, key=lambda l: l.angle)
        for j in range(LOW_SPRIGS):                  # spread from left to right
            lily = low[min(len(low) - 1, int((j + 0.5) / LOW_SPRIGS * len(low)))]
            sprig = Sprig(random.uniform(0.42, 0.56), -1 if lily.angle < 0 else 1,
                          random.choice(("blue", "white")))
            sprig.angle = random.uniform(0.7, 1.15)  # lean out between the leaves
            lily.sprigs.append(sprig)

        last = max(l.bloom_time() for l in lilies)
        self.cycle_len = last + BLOOM_TIME + HOLD_TIME
        self.next_ambient = last + BLOOM_TIME * 0.7
        for lily in lilies:
            lily.swirled = lily.kind == "bud" or lily is self.hero   # the hero gets the big swirl

    def perch_point(self):
        """Where the butterfly sits: on top of the waiting bud."""
        L = self.L
        top = self.hero.top if self.hero.top is not None else self.hero.target(L)
        return (top[0] + 4 * L.s, top[1] - 0.2 * BUTTERFLY_SIZE * L.s)

    # --- what to draw -------------------------------------------------------
    def add_scene(self, pts, t, dt, fade):
        L = self.L
        green = color_code(GREEN, MIX_STEPS - 1)
        for li, lily in enumerate(self.lilies):
            st = lily.update(t, dt, L)
            if st is None:
                continue
            if BLOOM_SWIRLS and not lily.swirled and t >= lily.bloom_time():
                lily.swirled = True              # a small swirl curls out as the lily opens
                r0 = LILY_SIZE * L.s * lily.size * 0.75
                codes = ([color_code(WHITE, 0), color_code(SKY, MIX_STEPS - 1)]
                         if lily.style == "white" else
                         [color_code(BLUE, MIX_STEPS - 1), color_code(SKY, MIX_STEPS - 1)])
                side = 1 if lily.angle > 0 else -1
                aim = math.pi / 2 - lily.angle * 1.5 - side * 0.6
                self.swirls.append(Swirl(t + 0.6, st["tip"][0], st["tip"][1], L.s, 3, 95, r0=r0,
                                         thick=0.7, codes=codes, fancy=True, spread=2.4, aim=aim))
            g_layer = D_GREEN + lily.layer * 0.02           # stems: one smooth bundle
            l_layer = D_GREEN + 1.0 + lily.layer * 0.5      # leaves lie in front of the stems

            # thick round stem: thinner toward the flower, lit on one side, with a shine
            stem, tang = st["stem"], st["tang"]
            nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
            width = STEM_WIDTH * L.s * (1 - 0.5 * st["s"]) * (0.8 + 0.2 * lily.size)
            m = max(3, int(math.ceil(STEM_WIDTH * L.s / (0.7 * L.pitch))) + 1)
            o = np.linspace(-1, 1, m)[:, None]                   # -1 .. 1 across the stem
            round_ = np.sqrt(np.maximum(0.0, 1 - o * o))
            light = np.minimum(1.0, (0.55 + 0.45 * round_) * (1.0 - 0.2 * o)
                               + 0.25 * np.exp(-((o + 0.4) / 0.2) ** 2))     # shine on one side
            off = o * (width / 2)[None, :]                       # (m, n)
            px = (stem[None, :, 0] + nrm[None, :, 0] * off).ravel()
            py = (stem[None, :, 1] + nrm[None, :, 1] * off).ravel()
            n = stem.shape[0]
            pts.add(px, py, np.repeat(g_layer + 0.01 * round_[:, 0], n), green,
                    np.repeat(light[:, 0], n) * fade * lily.dim, 0, G_STEM * 10 + 9, lily.tone)

            for j, (lx, ly, lz, lb) in enumerate(lily.leaf_points(t, st, L)):
                pts.add(lx, ly, l_layer + 0.3 * lz, green, lb * fade * lily.dim, 0,
                        (G_LEAF + li * 4 + j) * 10 + 9, lily.tone)

            for j, (stalk, flowers) in enumerate(lily.sprig_points(t, st, L)):
                gid = G_SPRIG + (li * 8 + j) * 10        # every tiny flower is its own group
                sd = D_GREEN + 3.0 + lily.layer * 0.5    # in front of the leaves, behind the lilies
                pts.add(stalk[:, 0], stalk[:, 1], sd - 0.5, green, 0.8 * fade, 1,
                        gid * 10 + 9, lily.tone)
                if flowers is not None:
                    sx, sy, sz, sc, sb = flowers
                    pts.add(sx, sy, sd + 0.01 * sz, sc, sb * fade * 0.95, 0,
                            (gid + sz.astype(int)) * 10 + 9, lily.tone * 0.92)

            flower = lily.flower_points(t, st, L, fade)
            if flower is not None:
                fx, fy, fz, fc, fb, fk, fp = flower
                pts.add(fx, fy, lily.layer * 10 + fz, fc, fb, fk, li * 10 + fp, lily.tone)

    def add_butterfly(self, pts, t, dt, fade):
        if not INTRO or self.hero is None:
            return
        L = self.L
        state = self.butterfly.update(t, dt, self)
        trail = self.butterfly.trail
        if trail:
            tr = np.array([(x, y, life, code) for x, y, life, code in trail])
            pts.add(tr[:, 0], tr[:, 1], D_TRAIL, tr[:, 3].astype(int), tr[:, 2] * fade, 1,
                    G_SPARK * 10 + 9)
            big = tr[tr[:, 2] > 0.6]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pts.add(big[:, 0] + dx * L.pitch, big[:, 1] + dy * L.pitch, D_TRAIL,
                        big[:, 3].astype(int), big[:, 2] * fade * 0.6, 1, G_SPARK * 10 + 9)
        if state is None:
            return
        pos, mode = state
        self.butterfly.add_dots(pts, pos, max(fade, 0.0), t, L)

        if not self.touched and t >= self.touch_time:     # the touch: swirls and a burst of sparks
            self.touched = True
            bud = self.hero.top if self.hero.top is not None else self.hero.target(L)
            if SWIRL_COUNT > 0:
                self.swirls.append(Swirl(t, bud[0], bud[1], L.s, SWIRL_COUNT, SWIRL_LENGTH,
                                         r0=14 * L.s, thick=1.6, fancy=True))
                self.swirls.append(Swirl(t + 0.45, bud[0], bud[1], L.s, 5, SWIRL_LENGTH * 0.45,
                                         r0=40 * L.s, thick=0.8, fancy=False))
            if TOUCH_SPARKS > 0:
                bud = self.hero.top if self.hero.top is not None else self.hero.target(L)
                n = TOUCH_SPARKS
                a = np.random.uniform(0, 2 * math.pi, n)
                v = np.random.uniform(60, 260, n) * L.s
                codes = np.array([color_code(c, 0 if c == WHITE else MIX_STEPS - 1)
                                  for c in np.random.choice([WHITE, SKY, SKY, BLUE, ORANGE], n)])
                self.bursts.append(dict(x=np.full(n, bud[0]), y=np.full(n, bud[1]),
                                        vx=np.cos(a) * v, vy=-np.sin(a) * v,
                                        life=np.random.uniform(1.0, 1.8, n), code=codes,
                                        ph=np.random.uniform(0, 6.28, n)))
        self.add_bursts(pts, t, dt, fade)

    def add_bursts(self, pts, t, dt, fade):
        """Sparks that fly out from the bud, slow down, drift up and go out."""
        L = self.L
        keep = []
        for b in self.bursts:
            drag = math.exp(-dt * 2.4)
            b["vx"] *= drag
            b["vy"] = b["vy"] * drag - 14 * L.s * dt
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            b["life"] -= dt / 1.6
            live = b["life"] > 0
            if not live.any():
                continue
            keep.append(b)
            x, y, code = b["x"][live], b["y"][live], b["code"][live]
            tw = 0.6 + 0.4 * np.sin(t * 9 + b["ph"][live])
            br = np.clip(b["life"][live] * 1.4, 0, 1) * tw * fade
            pts.add(x, y, D_TRAIL, code, br, 1, G_SPARK * 10 + 9)
            m = br > 0.55                                  # bright ones as a little cross
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pts.add(x[m] + dx * L.pitch, y[m] + dy * L.pitch, D_TRAIL, code[m], br[m] * 0.55,
                        1, G_SPARK * 10 + 9)
        self.bursts = keep

    def add_swirls(self, pts, t, fade):
        L = self.L
        if (AMBIENT_SWIRLS > 0 and t > self.next_ambient and t < self.cycle_len - 3
                and self.lilies):
            self.next_ambient = t + AMBIENT_SWIRLS * random.uniform(0.7, 1.3)
            lily = random.choice(self.lilies)
            if lily.top is not None:
                a = random.uniform(0, 2 * math.pi)
                r = LILY_SIZE * L.s * random.uniform(0.9, 1.3)
                self.swirls.append(Swirl(t, lily.top[0] + math.cos(a) * r,
                                         lily.top[1] - math.sin(a) * r, L.s, 2, 110,
                                         thick=0.7, fancy=True))
        out = []
        self.swirls = [sw for sw in self.swirls if sw.emit(out, t, L.pitch)]
        for x, y, b, code in out:
            pts.add(x, y, D_SWIRL, code, np.minimum(1.0, b) * fade, 1, G_SWIRL * 10 + 9)

    def add_sparkles(self, pts, t, dt, fade):
        L = self.L
        self.sp_y -= self.sp_vy * L.s * dt
        gone = self.sp_y < -10
        if gone.any():
            self.sp_y[gone] = L.h + 5
            self.sp_x[gone] = np.random.uniform(0, L.w, gone.sum())
        tw = 0.5 + 0.5 * np.sin(t * 3 + self.sp_ph)
        x = self.sp_x + 10 * L.s * np.sin(t * 0.8 + self.sp_ph)
        b = tw * fade * 0.85
        owner = G_SPARK * 10 + 9
        pts.add(x, self.sp_y, D_SPARK, self.sp_code, b, 1, owner)
        m = self.sp_big & (tw > 0.6)                      # bright ones twinkle as a little cross
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pts.add(x[m] + dx * L.pitch, self.sp_y[m] + dy * L.pitch, D_SPARK, self.sp_code[m],
                    b[m] * 0.55, 1, owner)

    # --- dots to pixels -----------------------------------------------------
    def rasterize(self, pts):
        L = self.L
        R, C = L.rows, L.cols
        self.dot_rgb[:] = BACKGROUND
        on = np.zeros((R, C), dtype=bool)
        arrays = pts.arrays()
        if arrays is not None:
            x, y, d, c, b, k, o, tn = arrays
            col = (x * (1 / L.px) + 1).astype(np.int32) - 1        # floor, fast
            row = (y * (1 / L.py) + 1).astype(np.int32) - 1
            ok = np.flatnonzero((col >= 0) & (col < C) & (row >= 0) & (row < R) & (b > 0.02))

            # z-buffer: draw far to near, the nearest point wins each dot (only the
            # visible points are sorted; their other values are looked up afterwards)
            q = np.clip((d[ok] + 64.0) * 500.0, 0, 65535).astype(np.uint16)
            order = np.argsort(q, kind="stable")
            win = np.full(R * C, -1, dtype=np.int64)
            win[(row[ok] * C + col[ok])[order]] = ok[order]  # index of the winning point
            grp = np.where(win >= 0, o[win] // 10, -1).astype(np.int32).reshape(R, C)

            # fill tiny holes inside petals, leaves, stems and the butterfly:
            # an empty dot between two dots of the same thing takes its neighbour's point
            src = win.reshape(R, C).copy()
            fg = np.where((grp >= 0) & ((grp < G_SWIRL) | (grp == G_FLY)), grp, -1)
            inner = (slice(2, R - 2), slice(2, C - 2))
            fg_in, src_in = fg[inner], src[inner]
            for (ay, ax), (by, bx) in FILL_PAIRS:
                ga = fg[2 - ay:R - 2 - ay, 2 - ax:C - 2 - ax]
                gb = fg[2 - by:R - 2 - by, 2 - bx:C - 2 - bx]
                m = (fg_in < 0) & (src_in < 0) & (ga >= 0) & (ga == gb)
                if m.any():
                    src_in[m] = src[2 - ay:R - 2 - ay, 2 - ax:C - 2 - ax][m]
                    fg_in[m] = ga[m]
            src = src.ravel()
            has = src >= 0
            sel = src[has]
            code = np.full(R * C, -1, dtype=np.int32)
            bb = np.zeros(R * C, dtype=np.float32)
            kk = np.zeros(R * C, dtype=np.int8)
            dd = np.full(R * C, -1e9, dtype=np.float32)
            oo = np.full(R * C, -1, dtype=np.int32)
            code[has], bb[has], kk[has], dd[has], oo[has] = c[sel], b[sel], k[sel], d[sel], o[sel]
            tt = np.ones(R * C, dtype=np.float32)
            tt[has] = tn[sel]
            tt = tt.reshape(R, C)
            code, bb, kk, dd, oo = (a.reshape(R, C) for a in (code, bb, kk, dd, oo))
            grp = np.where(oo >= 0, oo // 10, -1)

            if OUTLINE:
                # thin dark line where something in front touches something behind it:
                # between flowers, leaves and stems, and between neighbouring petals
                part = np.where(oo >= 0, oo % 10, 9)
                gap = np.zeros((R, C), dtype=bool)
                for me, nb in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))),
                               ((slice(None), slice(1, None)), (slice(None), slice(0, -1))),
                               ((slice(0, -1), slice(None)), (slice(1, None), slice(None))),
                               ((slice(1, None), slice(None)), (slice(0, -1), slice(None)))):
                    g0, g1 = grp[me], grp[nb]
                    p0, p1 = part[me], part[nb]
                    d0, d1 = dd[me], dd[nb]
                    same = g1 == g0
                    behind = d1 > d0 + 0.03
                    petals = same & (p1 != p0) & (p0 < 6) & (p1 < 6)
                    gap[me] |= (g0 >= 0) & (
                        ((g1 >= 0) & ~same & (d1 > d0 + 0.3))
                        | (same & (d1 > d0 + 0.35))
                        # always a line between two petals: on the one behind, or on one
                        # of them when they lie side by side
                        | (petals & (behind | ((np.abs(d1 - d0) <= 0.03) & (p1 > p0)))))
                code[gap] = -1

            filled = code >= 0
            if DITHER:      # darker surface = fewer dots; lines and specks stay solid
                on = filled & ((kk == 1) | (0.15 + bb > L.bayer))
            else:
                on = filled
            bv = bb[on]
            rgb = BASE_RGB[code[on]] * ((0.3 + 0.7 * bv) * tt[on])[:, None]
            hl = np.clip((bv - 0.9) * 2.5, 0, 1)[:, None] * 0.45       # highlights go white
            rgb = rgb + (255 - rgb) * hl
            self.dot_rgb[:R, :C][on] = np.clip(rgb, 0, 255).astype(np.uint8)
        self.last_on = on
        rgb = self.dot_rgb.astype(np.uint32)            # one packed number per dot, then per pixel
        r, g, b = self.shifts
        packed = (rgb[..., 0] << r) | (rgb[..., 1] << g) | (rgb[..., 2] << b)
        pygame.surfarray.blit_array(self.canvas, packed.ravel().take(L.pixmap))

    # --- extras -----------------------------------------------------------
    def render_hint(self):
        age = time.perf_counter() - self.boot
        if not SHOW_HINT or age > 7:
            return
        a = 1 - smoothstep((age - 5.5) / 1.5)
        parts = ["drag the window edge or + / - to resize", "F fullscreen    SPACE restart    "
                 "S screenshot    T braille text"]
        lines = ["    ".join(parts)]
        w, h = self.out_size
        if self.hint_font.size(lines[0])[0] > w - 12:      # too wide: two lines
            lines = parts
        color = tuple(int(120 * a) for _ in range(3))
        y = h - 6
        for text in reversed(lines):
            g = self.hint_font.render(text, True, color)
            y -= g.get_height()
            self.screen.blit(g, ((w - g.get_width()) / 2, y))

    def save_screenshot(self):
        os.makedirs("screenshots", exist_ok=True)
        name = time.strftime("screenshots/lily_%Y%m%d_%H%M%S.png")
        pygame.image.save(self.screen, name)
        print("Saved", name)

    def braille_text(self):
        """The current frame as Unicode braille characters (one per 2 x 4 dots)."""
        on = self.last_on
        R, C = on.shape
        cells = on.reshape(R // 4, 4, C // 2, 2)
        val = np.zeros((R // 4, C // 2), dtype=np.int64)
        for r in range(4):
            for c in range(2):
                val += cells[:, r, :, c] * BRAILLE_BITS[r][c]
        lines = ["".join(chr(0x2800 + v) for v in row).rstrip("⠀") for row in val.tolist()]
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        used = [len(l) - len(l.lstrip("⠀")) for l in lines if l]
        cut = min(used) if used else 0
        return "\n".join(l[cut:] for l in lines) + "\n"

    def save_braille(self):
        os.makedirs("screenshots", exist_ok=True)
        name = time.strftime("screenshots/lily_%Y%m%d_%H%M%S.txt")
        with open(name, "w", encoding="utf-8") as f:
            f.write(self.braille_text())
        print("Saved", name)

    # --- main loop --------------------------------------------------------
    def frame(self, t, dt):
        if t > self.cycle_len + FADE_TIME:
            self.new_cycle()
            t = 0.0
        fade = 1.0 - smoothstep((t - self.cycle_len) / FADE_TIME)
        L = self.L

        pts = Points()
        self.add_sparkles(pts, t, dt, max(fade, 0.3))
        self.add_scene(pts, t, dt, fade)
        self.add_butterfly(pts, t, dt, fade)
        self.add_swirls(pts, t, fade)
        self.rasterize(pts)

        out = self.view if self.view is not None else self.screen
        out.blit(self.canvas, (0, 0))
        if GLOW:
            small = pygame.transform.smoothscale(self.canvas, (max(1, L.w // 6), max(1, L.h // 6)))
            blur = pygame.transform.smoothscale(small, (L.w, L.h))
            for _ in range(GLOW_PASSES):
                out.blit(blur, (0, 0), special_flags=pygame.BLEND_ADD)
        if self.view is not None:
            pygame.transform.scale(self.view, self.out_size, self.screen)
        self.render_hint()

    def run(self):
        running = True
        last = time.perf_counter()
        while running:
            self.clock.tick(FPS)
            now = time.perf_counter()               # precise clock: smooth motion on every system
            dt = min(now - last, 0.1)
            last = now
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    if (event.w, event.h) != self.out_size:
                        self.set_window(event.w, event.h)
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        if self.fullscreen and event.key == pygame.K_ESCAPE:
                            self.toggle_fullscreen()
                        else:
                            running = False
                    elif event.key == pygame.K_SPACE:
                        self.new_cycle()
                    elif event.key == pygame.K_s:
                        self.save_screenshot()
                    elif event.key == pygame.K_t:
                        self.save_braille()
                    elif event.key in (pygame.K_f, pygame.K_F11):
                        self.toggle_fullscreen()
                    elif not self.fullscreen and event.key in (pygame.K_PLUS, pygame.K_EQUALS,
                                                               pygame.K_KP_PLUS):
                        self.set_window(self.out_size[0] * 1.15, self.out_size[1] * 1.15)
                    elif not self.fullscreen and event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                        self.set_window(self.out_size[0] / 1.15, self.out_size[1] / 1.15)
            self.frame(time.perf_counter() - self.start, dt)
            pygame.display.flip()
        pygame.quit()


def parse_size(argv):
    """--size 800x500 (or -s 800x500) on the command line."""
    for i, arg in enumerate(argv):
        value = None
        if arg in ("--size", "-s") and i + 1 < len(argv):
            value = argv[i + 1]
        elif arg.startswith("--size="):
            value = arg.split("=", 1)[1]
        if value:
            try:
                w, h = value.lower().split("x")
                return int(w), int(h)
            except ValueError:
                print("Size must look like 800x500; using", WINDOW_SIZE)
    return None


if __name__ == "__main__":
    App(parse_size(sys.argv[1:])).run()
