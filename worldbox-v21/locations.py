#!/usr/bin/env python3
"""
WorldBox Owo v21 — swarm s4: lokasi + jalan (PIL only).

draw_location(im, kind, t=0.0, phase=0.0)
  im    : PIL.Image 960x540 (RGB/RGBA), digambar penuh (latar).
  kind  : salah satu LOCATIONS (>=12).
  t     : detik (animasi awan/air/bendera/hujan/asap).
  phase : 0..1 fase beat (mis. lampu makin terang / gelombang), opsional.

Internal digambar di 480x270 lalu di-upscale NEAREST 2x -> pixel kecil
tajam ala WorldBox, output tetap persis 960x540.

ATURAN JALAN (semua lokasi):
  * Aspal utama NYAMBUNG tepi-ke-tepi frame (kiri 0 -> kanan 480 internal),
    atau (jembatan) dek jembatan tepi-ke-tepi di atas sungai.
  * Marka tengah putus-putus + garis tepi kontinu, trotoar + kerb di sisi
    bangunan, bahu gravel di sisi bawah.
  * Cabang driveway (kalau ada) menyatu dari pintu gerbang/bangunan ke
    aspal utama — tidak ada aspal melayang / terpotong di tengah tanah.
  * Kanal/irigasi TERPISAH dari jalan: air biru di parit berdinding beton,
    ada strip rumput + trotoar di antara kanal dan aspal.
"""
import math, random
from PIL import Image, ImageDraw, ImageFont

W, H = 480, 270          # kanvas internal (pixel), output 960x540
OUT = (960, 540)

LOCATIONS = [
    "rumah_kayu", "balai", "pasar", "warung", "pos_bansos", "halte_jalan",
    "sawah_irigasi", "jembatan", "kelas", "koperasi", "pelabuhan_badai",
    "persimpangan", "ladang_truk", "balai_protes",
]

_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def _font(sz):
    try: return ImageFont.truetype(_FONT, sz)
    except Exception: return ImageFont.load_default()

# ---------- util warna ----------
def C(hexs):
    hexs = hexs.lstrip('#')
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))
def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)
def mix(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))

# palet
SKY_T, SKY_B = C("5db9e8"), C("cfeef7")
GRASS, GRASS_D, DIRT = C("69b84c"), C("4c9440"), C("b08954")
ASPH, ASPH_D = C("3c4148"), C("31363d")
CONC, CONC_D = C("c9c9c2"), C("a8a89e")
WATER, WATER_L = C("2f7fc4"), C("7cc4ec")
INK = C("26303a")

class Ctx:
    def __init__(self, kind, t, phase):
        self.kind, self.t, self.phase = kind, float(t), float(phase)
        self.im = Image.new("RGB", (W, H), SKY_B)
        self.d = ImageDraw.Draw(self.im, "RGBA")
        self.rng = random.Random(hash(kind) & 0xffff)
    # primitif
    def r(self, x0, y0, x1, y1, fill, outline=None, w=1):
        self.d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=w)
    def p(self, pts, fill, outline=None):
        self.d.polygon(pts, fill=fill, outline=outline)
    def l(self, pts, fill, w=1):
        self.d.line(pts, fill=fill, width=w)
    def e(self, x0, y0, x1, y1, fill, outline=None):
        self.d.ellipse([x0, y0, x1, y1], fill=fill, outline=outline)
    def txt(self, x, y, s, fill=(255,255,255), sz=9, anchor="mm"):
        self.d.text((x, y), s, font=_font(sz), fill=fill, anchor=anchor,
                    stroke_width=1, stroke_fill=INK)
    def speck(self, x0, y0, x1, y1, cols, n, sz=1):
        for _ in range(n):
            x = self.rng.randint(int(x0), int(x1)); y = self.rng.randint(int(y0), int(y1))
            self.r(x, y, x + sz, y, self.rng.choice(cols))

# ---------- latar umum: langit berkedalaman ----------
def sky(c, storm=False, dusk=False):
    top = C("3d4a63") if storm else (C("7a6bb0") if dusk else SKY_T)
    bot = C("8fa3b5") if storm else (C("f7c98b") if dusk else SKY_B)
    for y in range(0, 168, 4):                      # pita pixel, bukan blur
        c.r(0, y, W, y + 3, mix(top, bot, y / 168))
    if storm:
        for i in range(7):                          # awan gelap bertumpuk
            x = (i * 83 + int(c.t * 6)) % (W + 120) - 60
            cloud(c, x, 14 + (i % 3) * 13, 1.5, C("4a576e"), C("5d6c84"))
    else:
        sx, sy = (408, 34) if not dusk else (66, 92)
        c.e(sx - 15, sy - 15, sx + 15, sy + 15, C("ffd94d") + (70,))
        c.e(sx - 10, sy - 10, sx + 10, sy + 10, C("ffe97a"), C("f2b63c"))
        for i in range(6):
            x = (i * 97 + int(c.t * 4)) % (W + 110) - 55
            cloud(c, x, 16 + (i % 3) * 17, 1.0 + (i % 2) * .35)
        for i in range(4):                          # burung jauh
            bx = (i * 131 + int(c.t * 11)) % (W + 40) - 20
            by = 44 + (i % 3) * 12 + int(math.sin(c.t * 3 + i) * 2)
            c.l([(bx - 4, by), (bx, by - 3), (bx + 4, by)], INK, 1)

def cloud(c, x, y, s=1.0, base=None, hi=None):
    base = base or C("ffffff"); hi = hi or C("e8f6fc")
    for dx, dy, w, h in [(0, 6, 52, 13), (10, 0, 34, 15), (30, 3, 30, 12)]:
        c.r(x + dx * s, y + dy * s, x + (dx + w) * s, y + (dy + h) * s, base)
    c.r(x + 8 * s, y + 15 * s, x + 48 * s, y + 18 * s, hi)

def hills(c, horizon=150, tone=None, houses=True):
    tone = tone or C("7fc46a")
    pts = [(0, horizon)]
    for x in range(0, W + 1, 40):
        pts.append((x, horizon - 26 - int(14 * math.sin(x * .021 + 1.3)) - (x % 80 == 0) * 8))
    pts += [(W, horizon)]
    c.p(pts, shade(tone, .82))
    pts2 = [(0, horizon)] + [(x, horizon - 10 - int(7 * math.sin(x * .03))) for x in range(0, W + 1, 40)] + [(W, horizon)]
    c.p(pts2, tone)
    if houses:                                      # siluet desa jauh
        for i, x in enumerate(range(18, W, 58)):
            y = horizon - 16 - (i % 3) * 5
            c.r(x, y, x + 20, y + 13, C("e8dcc4"))
            c.p([(x - 2, y), (x + 10, y - 8), (x + 22, y)], C("b0563a"))
            c.r(x + 4, y + 5, x + 8, y + 9, C("ffe9a3"))

def ground(c, y0=148, base=GRASS, path=True):
    c.r(0, y0, W, H, base)
    c.r(0, y0, W, y0 + 5, shade(base, 1.12))        # garis horizon terang
    for i in range(9):                              # petak tanah perspektif
        c.p([(i * 62 - 20, H), (i * 62 + 26, y0), (i * 62 + 58, y0), (i * 62 + 44, H)],
            shade(base, .94) if i % 2 else shade(base, 1.05))
    c.speck(0, y0 + 6, W, 214, [shade(base, .8), shade(base, 1.18), C("8fd06e")], 260)
    if path:
        c.speck(0, y0 + 30, W, 214, [C("ffffff"), C("ffd94d"), C("ff9ec4")], 26)

# ---------- aset pixel ----------
def tree(c, x, y, s=1.0, tone=None):
    tone = tone or C("3f8f3a")
    c.e(x - 13 * s, y - 3, x + 15 * s, y + 3, (0, 0, 0, 55))
    c.r(x - 2 * s, y - 20 * s, x + 2 * s, y, C("7a5230"))
    c.r(x - 1 * s, y - 20 * s, x, y, C("96683e"))
    c.l([(x, y - 15 * s), (x - 8 * s, y - 24 * s)], C("7a5230"), max(1, int(2 * s)))
    c.l([(x, y - 17 * s), (x + 9 * s, y - 26 * s)], C("7a5230"), max(1, int(2 * s)))
    for dx, dy, w in [(-16, -38, 32), (-11, -48, 24), (2, -44, 20), (-6, -55, 15)]:
        c.r(x + dx * s, y + dy * s, x + (dx + w) * s, y + (dy + w * .72) * s, tone)
    c.speck(x - 15 * s, y - 54 * s, x + 15 * s, y - 18 * s,
            [shade(tone, 1.35), shade(tone, .72), C("a8e063")], int(26 * s))
    for i in range(4):
        fx = x + c.rng.randint(-13, 12) * s; fy = y - c.rng.randint(24, 46) * s
        c.r(fx, fy, fx + 2, fy + 2, C("e84c3d"))

def pine(c, x, y, s=1.0):
    c.r(x - 2, y - 12 * s, x + 2, y, C("6b4426"))
    for i, (w, yy) in enumerate([(30, -14), (24, -28), (17, -42), (10, -55)]):
        c.p([(x - w/2 * s, y + yy * s), (x + w/2 * s, y + yy * s), (x, y + (yy - 18) * s)],
            shade(C("2e7d46"), .85 + i * .12))

def bush(c, x, y, s=1.0, flower=True):
    for dx, w in [(-12, 24), (-7, 18), (3, 15)]:
        c.r(x + dx * s, y - 11 * s, x + (dx + w) * s, y, C("4c9a44"))
    c.speck(x - 11 * s, y - 11 * s, x + 13 * s, y - 1, [C("79c25e"), C("357a32")], 14)
    if flower:
        c.speck(x - 10 * s, y - 10 * s, x + 12 * s, y - 2,
                [C("ff6b9d"), C("ffd94d"), C("ffffff")], 6)

def lamp(c, x, y, on=True):
    c.r(x - 1, y - 42, x + 1, y, C("46525e"))
    c.l([(x, y - 42), (x + 9, y - 42)], C("46525e"), 2)
    if on:
        glow = int(70 + 40 * c.phase)
        c.e(x + 2, y - 50, x + 18, y - 34, (255, 220, 110, glow))
    c.r(x + 6, y - 45, x + 13, y - 39, C("ffe9a3"), INK)

def pole(c, x, y):
    c.r(x - 2, y - 66, x + 2, y, C("6b5236"))
    c.r(x - 13, y - 62, x + 13, y - 59, C("6b5236"))
    for dx in (-10, 0, 10):
        c.r(x + dx - 1, y - 66, x + dx + 1, y - 62, C("dfe9ee"))
    c.l([(0, y - 78), (x - 10, y - 64), (W, y - 80)], (38, 48, 58, 170), 1)
    c.l([(0, y - 70), (x, y - 64), (W, y - 72)], (38, 48, 58, 140), 1)

def crate(c, x, y, s=14, col=None):
    col = col or C("c08b4e")
    c.r(x, y - s, x + s, y, col, shade(col, .62))
    c.l([(x, y - s), (x + s, y)], shade(col, .7), 1)
    c.l([(x + s, y - s), (x, y)], shade(col, .7), 1)
    c.p([(x, y - s), (x + 4, y - s - 4), (x + s + 4, y - s - 4), (x + s, y - s)], shade(col, 1.18))
    c.p([(x + s, y - s), (x + s + 4, y - s - 4), (x + s + 4, y - 4), (x + s, y)], shade(col, .8))

def barrel(c, x, y, col=None):
    col = col or C("3f7fbf")
    c.r(x, y - 18, x + 12, y, col, shade(col, .6))
    c.e(x, y - 21, x + 12, y - 15, shade(col, 1.25), shade(col, .6))
    c.l([(x, y - 12), (x + 12, y - 12)], shade(col, .65), 2)
    c.l([(x, y - 5), (x + 12, y - 5)], shade(col, .65), 2)

def fence(c, x0, x1, y, col=None):
    col = col or C("a97c50")
    c.r(x0, y - 13, x1, y - 10, col); c.r(x0, y - 6, x1, y - 3, shade(col, .9))
    for x in range(int(x0), int(x1), 13):
        c.r(x, y - 17, x + 4, y, col, shade(col, .65))
        c.p([(x, y - 17), (x + 2, y - 20), (x + 4, y - 17)], col)

def flag(c, x, y, col, h=46, label=None):
    c.r(x - 1, y - h, x + 1, y, C("e8e8e8"))
    wv = int(math.sin(c.t * 5 + x) * 2)
    c.p([(x + 1, y - h), (x + 24, y - h + 4 + wv), (x + 1, y - h + 13)], col)
    if label: c.txt(x + 9, y - h + 6, label, sz=7)

def sign(c, x, y, text, col=None, w=64):
    col = col or C("1f6f4a")
    c.r(x - 2, y - 26, x, y, C("6b5236")); c.r(x + w - 2, y - 26, x + w, y, C("6b5236"))
    c.r(x - 3, y - 46, x + w + 3, y - 24, col, C("ffffff"))
    c.txt(x + w / 2, y - 35, text, sz=9 if len(text) < 11 else 7)

def building(c, x, y, w, h, wall, roof, door=True, windows=2, sign_text=None,
             sign_col=None, awning=None, stilts=False):
    """Bangunan bervolume: muka + sisi kanan gelap + atap dua bidang + bayangan."""
    dx, dy = 13, -8
    c.p([(x - 6, y + 2), (x + w + dx + 8, y + 2), (x + w + dx + 16, y + 8), (x + 2, y + 8)],
        (0, 0, 0, 60))
    if stilts:
        for sx in range(int(x + 4), int(x + w), 18):
            c.r(sx, y - 12, sx + 4, y + 2, C("6b4426"))
        y -= 12
    c.p([(x + w, y - h), (x + w + dx, y - h + dy), (x + w + dx, y + dy), (x + w, y)],
        shade(wall, .72))                                   # sisi kanan
    c.r(x, y - h, x + w, y, wall, shade(wall, .6))          # muka
    for yy in range(int(y - h + 6), int(y), 9):             # tekstur dinding
        c.l([(x + 2, yy), (x + w - 2, yy)], shade(wall, .92), 1)
    c.p([(x - 7, y - h), (x + w * .5, y - h - h * .42), (x + w + 7, y - h)],
        roof, shade(roof, .6))                              # atap muka
    c.p([(x + w + 7, y - h), (x + w * .5, y - h - h * .42),
         (x + w * .5 + dx, y - h - h * .42 + dy), (x + w + 7 + dx, y - h + dy)],
        shade(roof, .68))                                   # atap sisi
    for i in range(5):                                      # garis genteng
        yy = y - h - h * .42 + 6 + i * (h * .42 - 4) / 5
        half = (yy - (y - h - h * .42)) / (h * .42) * (w / 2 + 7)
        c.l([(x + w/2 - half, yy), (x + w/2 + half, yy)], shade(roof, .82), 1)
    if awning:
        c.p([(x + 4, y - h + 22), (x + w - 4, y - h + 22), (x + w + 2, y - h + 32), (x - 2, y - h + 32)], awning)
        for i in range(6):
            if i % 2: c.p([(x + 4 + i * (w - 8) / 6, y - h + 22),
                           (x + 4 + (i + 1) * (w - 8) / 6, y - h + 22),
                           (x + 2 + (i + 1) * w / 6, y - h + 32), (x + 2 + i * w / 6, y - h + 32)],
                          C("ffffff"))
    for i in range(windows):
        wx = x + 10 + i * max(22, (w - 34) / max(1, windows - 1)) if windows > 1 else x + w / 2 - 9
        if door and abs(wx + 9 - (x + w / 2)) < 17: continue
        c.r(wx, y - h + 16, wx + 17, y - h + 34, C("bfe8f7"), C("5a4632"))
        c.l([(wx + 8, y - h + 16), (wx + 8, y - h + 34)], C("5a4632"), 1)
        c.l([(wx + 2, y - h + 31), (wx + 9, y - h + 18)], (255, 255, 255, 190), 2)
        c.r(wx - 2, y - h + 34, wx + 19, y - h + 37, C("8a5a3b"))   # pot bunga
        c.speck(wx, y - h + 31, wx + 17, y - h + 35, [C("ff6b9d"), C("e84c3d")], 4)
    if door:
        dw = 20
        c.r(x + w/2 - dw/2, y - 36, x + w/2 + dw/2, y, C("7a4a2a"), C("4e2e18"))
        c.r(x + w/2 - dw/2 + 3, y - 33, x + w/2 + dw/2 - 3, y - 20, C("96683e"))
        c.e(x + w/2 + 5, y - 19, x + w/2 + 8, y - 16, C("ffd94d"))
        c.r(x + w/2 - dw/2 - 4, y, x + w/2 + dw/2 + 4, y + 4, CONC, CONC_D)  # undakan
    if sign_text:
        c.r(x + 8, y - h - 2, x + w - 8, y - h + 12, sign_col or C("1f6f4a"), C("ffffff"))
        c.txt(x + w / 2, y - h + 5, sign_text, sz=9 if len(sign_text) < 13 else 7)
    return x + w / 2   # x pintu

# ---------- JALAN: inti tugas ----------
def driveway(c, door_x, door_y, road_top, half_top=13, half_bot=24):
    """Cabang aspal pintu -> aspal utama, menyatu (digambar sebelum jalan utama)."""
    c.p([(door_x - half_top, door_y), (door_x + half_top, door_y),
         (door_x + half_bot, road_top + 3), (door_x - half_bot, road_top + 3)], shade(ASPH, 1.1))
    c.l([(door_x - half_top, door_y), (door_x - half_bot, road_top + 3)], C("f2f2e8"), 2)
    c.l([(door_x + half_top, door_y), (door_x + half_bot, road_top + 3)], C("f2f2e8"), 2)
    for i in range(3):
        yy = door_y + 8 + i * max(6, (road_top - door_y) / 3.2)
        c.r(door_x - 1, yy, door_x + 1, yy + 5, C("ffd94d"))
    c.speck(door_x - half_bot + 3, door_y + 3, door_x + half_bot - 3, road_top,
            [ASPH_D, C("565d66")], 40)

def road(c, top=218, crosswalk_x=None, zebra=True):
    """Aspal tepi-ke-tepi + trotoar/kerb + marka + bahu. Selalu 0..W penuh."""
    sw = top - 11                                   # trotoar
    c.r(0, sw, W, top, CONC)                        # trotoar
    c.r(0, sw, W, sw + 2, shade(CONC, 1.1))
    for x in range(0, W, 24):                       # nat paving
        c.l([(x, sw), (x - 3, top)], CONC_D, 1)
    c.speck(0, sw + 2, W, top - 2, [CONC_D, C("deded4")], 70)
    for x in range(0, W, 16):                       # kerb belang
        c.r(x, top - 3, x + 8, top, C("e8e8e0") if (x // 16) % 2 else C("3c4148"))
    c.r(0, top, W, H, ASPH)                         # ASPAL 0 -> W (nyambung!)
    c.r(0, top, W, top + 9, shade(ASPH, 1.07))      # gradasi perspektif
    c.r(0, H - 14, W, H, shade(ASPH, .9))
    c.speck(0, top + 3, W, H - 8, [ASPH_D, C("4c535c"), C("5d656f")], 420)
    c.l([(0, top + 5), (W, top + 5)], C("f2f2e8"), 2)          # garis tepi atas
    c.l([(0, H - 9), (W, H - 9)], C("f2f2e8"), 2)              # garis tepi bawah
    mid = (top + H) // 2 + 2
    for x in range(-6, W, 42):                      # marka tengah putus
        c.r(x, mid - 2, x + 24, mid + 1, C("ffd94d"))
    for x in (70, 300):                             # retak + tambalan
        c.p([(x, top + 16), (x + 34, top + 13), (x + 38, top + 25), (x + 4, top + 28)], ASPH_D)
    c.e(392, mid + 12, 424, mid + 22, ASPH_D, C("22262c"))      # manhole
    c.e(120, H - 24, 168, H - 15, (110, 170, 220, 90))          # genangan
    c.l([(128, H - 20), (156, H - 20)], (255, 255, 255, 150), 1)
    c.r(0, H - 6, W, H, C("9a8a72"))                # bahu gravel bawah
    c.speck(0, H - 6, W, H - 1, [C("b3a284"), C("7d6f58")], 90)
    if crosswalk_x is not None and zebra:           # zebra cross di atas aspal
        for i in range(6):
            yy = top + 6 + i * 7
            c.r(crosswalk_x - 26, yy, crosswalk_x + 26, yy + 4, (242, 242, 232, 235))
    return sw

def canal(c, y0=186, y1=204):
    """Kanal irigasi TERPISAH dari jalan: dinding beton + air biru mengalir."""
    c.r(0, y0 - 5, W, y0, CONC, CONC_D)             # bibir beton atas
    c.r(0, y0, W, y1, WATER)
    c.r(0, y0, W, y0 + 4, shade(WATER, 1.15))
    off = int(c.t * 26) % 34
    for x in range(-34, W, 34):                     # arus mengalir
        c.l([(x + off, y0 + 6), (x + off + 16, y0 + 6)], WATER_L, 2)
        c.l([(x + off + 8, y1 - 5), (x + off + 26, y1 - 5)], (255, 255, 255, 170), 1)
    for x in range(0, W, 48):                       # sambungan dinding
        c.l([(x, y0 - 5), (x, y1 + 5)], CONC_D, 1)
    c.r(0, y1, W, y1 + 5, CONC, CONC_D)             # bibir beton bawah
    c.r(0, y1 + 5, W, y1 + 9, GRASS_D)              # strip rumput pemisah ke jalan

# ---------- 14 lokasi ----------
def loc_rumah_kayu(c):
    sky(c); hills(c); ground(c)
    pine(c, 36, 196, 1.0); tree(c, 428, 200, 1.15); tree(c, 66, 206, .8)
    fence(c, 0, 150, 206); fence(c, 330, 480, 206)
    door = building(c, 168, 202, 132, 74, C("c99a63"), C("8a4b32"),
                    windows=3, stilts=True)
    # asap cerobong
    for i in range(4):
        yy = 96 - i * 11 - int((c.t * 9 + i * 7) % 10)
        c.e(282 + i * 4, yy, 294 + i * 5, yy + 9, (255, 255, 255, 130 - i * 25))
    c.r(276, 104, 286, 122, C("9a5a48"), C("6e3e30"))
    driveway(c, door, 204, 218)
    bush(c, 150, 210); bush(c, 322, 210); crate(c, 336, 208); barrel(c, 124, 210)
    lamp(c, 96, 214); pole(c, 452, 210)
    sign(c, 356, 212, "RUMAH OWO", C("8a4b32"), 72)
    road(c)

def loc_balai(c):
    sky(c); hills(c); ground(c)
    tree(c, 44, 202, 1.1); tree(c, 440, 202, 1.1); pine(c, 92, 192, .8); pine(c, 398, 192, .8)
    c.r(96, 196, 384, 218, CONC)                    # plaza balai
    c.speck(96, 198, 384, 216, [CONC_D, C("deded4")], 80)
    door = building(c, 150, 198, 168, 82, C("f2e3c2"), C("a63d2e"), windows=4,
                    sign_text="BALAI DESA", sign_col=C("a63d2e"))
    for i, x in enumerate(range(168, 320, 30)):     # pilar pendopo
        c.r(x, 158, x + 6, 198, C("ffffff"), CONC_D)
    flag(c, 240, 200, C("e84c3d"), 78)
    c.r(217, 122, 240, 130, C("ffffff"))            # bendera merah-putih
    driveway(c, door, 200, 218, 20, 34)
    lamp(c, 116, 214); lamp(c, 356, 214); bush(c, 128, 212); bush(c, 348, 212)
    road(c, crosswalk_x=240)

def loc_pasar(c):
    sky(c, dusk=True); hills(c, tone=C("6fae5e")); ground(c, base=C("c2a878"))
    tree(c, 24, 198, .9); tree(c, 456, 198, .9)
    building(c, 30, 200, 108, 60, C("f7d9a8"), C("c96a3a"), windows=2, awning=C("e84c3d"))
    building(c, 342, 200, 108, 60, C("bfe3d0"), C("3f7f5e"), windows=2, awning=C("2f9e8f"))
    door = building(c, 172, 202, 136, 70, C("ffe9b8"), C("b0563a"), windows=3,
                    sign_text="PASAR PAGI", sign_col=C("c96a3a"), awning=C("f2b63c"))
    for x, col in [(66, C("e84c3d")), (392, C("2f9e8f"))]:   # lapak + dagangan
        c.r(x, 196, x + 52, 210, C("8a5a3b"), C("5e3c24"))
        c.p([(x - 4, 182), (x + 26, 168), (x + 56, 182)], col)
        for i, fc in enumerate([C("ff8c42"), C("e84c3d"), C("7ac74f"), C("ffd94d")]):
            c.e(x + 4 + i * 12, 190, x + 14 + i * 12, 198, fc)
    for i in range(9):                              # umbul-umbul
        x = 40 + i * 50; wv = int(math.sin(c.t * 4 + i) * 2)
        c.l([(x, 116), (x + 50, 116 + wv)], INK, 1)
        c.p([(x + 22, 117), (x + 34, 117), (x + 28, 129 + wv)],
            [C("e84c3d"), C("ffd94d"), C("2f9e8f")][i % 3])
    driveway(c, door, 204, 218, 18, 30)
    crate(c, 140, 212); crate(c, 156, 212); crate(c, 148, 198); barrel(c, 322, 212, C("e84c3d"))
    lamp(c, 112, 214); lamp(c, 362, 214)
    road(c, crosswalk_x=240)

def loc_warung(c):
    sky(c, dusk=True); hills(c); ground(c, base=C("a8b86a"))
    tree(c, 52, 204, 1.2); pine(c, 436, 198, 1.0)
    door = building(c, 158, 202, 150, 68, C("ffd9a0"), C("7a4a8c"), windows=3,
                    sign_text="WARUNG KOPI", sign_col=C("7a4a8c"), awning=C("e84c3d"))
    for x in (186, 240, 282):                       # meja + bangku + gelas
        c.r(x, 206, x + 26, 210, C("8a5a3b")); c.r(x + 11, 210, x + 15, 216, C("5e3c24"))
        c.r(x + 4, 200, x + 9, 206, C("ffffff")); c.r(x + 16, 200, x + 21, 206, C("6b4426"))
    for i in range(10):                             # lampu gantung kelap-kelip
        x = 150 + i * 20; yy = 150 + int(math.sin(i) * 3)
        c.l([(x, 146), (x + 20, 146)], INK, 1)
        on = (i + int(c.t * 2)) % 2 == 0
        c.e(x + 6, yy, x + 14, yy + 8, C("ffd94d") if on else C("c9a24d"))
    driveway(c, door, 204, 218, 16, 28)
    crate(c, 118, 212); barrel(c, 330, 212, C("2f9e8f")); bush(c, 96, 212); bush(c, 368, 212)
    sign(c, 366, 214, "BUKA 24 JAM", C("e84c3d"), 76)
    pole(c, 30, 212)
    road(c)

def loc_pos_bansos(c):
    sky(c); hills(c); ground(c)
    tree(c, 40, 202, 1.0); tree(c, 444, 202, 1.0)
    door = building(c, 156, 200, 156, 72, C("d6ecf7"), C("2f6fb0"), windows=3,
                    sign_text="POS BANSOS", sign_col=C("2f6fb0"), awning=C("2f6fb0"))
    # tenda antre + karung beras bertumpuk
    c.p([(52, 178), (104, 162), (156, 178)], C("2f6fb0"))
    for x in (58, 146): c.r(x, 178, x + 4, 208, C("46525e"))
    for i in range(6):
        x = 66 + (i % 3) * 26; y = 208 - (i // 3) * 15
        c.r(x, y - 14, x + 23, y, C("f2ead8"), C("b8a888"))
        c.txt(x + 11, y - 7, "BERAS", C("2f6fb0"), 6)
    for i, x in enumerate(range(330, 420, 22)):     # antrean tiang pembatas
        c.r(x, 190, x + 3, 212, C("46525e")); c.e(x - 2, 186, x + 5, 193, C("ffd94d"))
        if i < 3: c.l([(x + 3, 192), (x + 22, 196)], C("e84c3d"), 3)
    driveway(c, door, 202, 218, 18, 30)
    crate(c, 322, 212); crate(c, 338, 212); lamp(c, 120, 214)
    sign(c, 356, 214, "AMBIL DI SINI", C("2f6fb0"), 84)
    road(c, crosswalk_x=234)

def loc_halte_jalan(c):
    sky(c); hills(c); ground(c)
    tree(c, 60, 204, 1.15); tree(c, 420, 204, 1.15); pine(c, 130, 194, .8); pine(c, 356, 194, .8)
    building(c, 24, 196, 84, 52, C("f2e3c2"), C("b0563a"), windows=2)
    building(c, 372, 196, 84, 52, C("d6ecf7"), C("2f6fb0"), windows=2)
    # halte: atap melengkung, tiang, bangku, papan rute, kaca
    c.r(176, 196, 304, 218, CONC); c.speck(176, 198, 304, 216, [CONC_D], 40)
    for x in (186, 288): c.r(x, 158, x + 5, 212, C("2f6f8f"))
    c.p([(172, 160), (240, 146), (308, 160), (308, 168), (172, 168)], C("e8843c"), C("a85a24"))
    c.r(196, 168, 284, 196, (160, 215, 240, 110), C("2f6f8f"))
    c.r(198, 198, 282, 203, C("8a5a3b")); c.r(198, 188, 282, 192, C("a97c50"))
    for x in (206, 266): c.r(x, 203, x + 5, 212, C("5e3c24"))
    c.r(212, 132, 268, 148, C("1f6f4a"), C("ffffff")); c.txt(240, 140, "HALTE", sz=10)
    c.r(292, 172, 306, 196, C("ffffff"), INK)       # papan jadwal
    for i in range(4): c.l([(295, 178 + i * 5), (303, 178 + i * 5)], INK, 1)
    driveway(c, 240, 212, 218, 30, 36)              # apron halte menyatu ke aspal
    lamp(c, 150, 214); lamp(c, 330, 214); bush(c, 140, 212); bush(c, 344, 212)
    sign(c, 84, 214, "BUS →", C("1f6f4a"), 52)
    road(c, crosswalk_x=120)

def loc_sawah_irigasi(c):
    sky(c); hills(c, houses=False)
    # sawah berundak: petak hijau/kuning + garis pematang + rumpun padi
    for row, (y0, y1) in enumerate([(146, 162), (162, 180), (180, 188)]):
        for i in range(6):
            x0 = i * 82 - row * 14
            col = [C("8fd06e"), C("cfe06a"), C("69b84c"), C("a8d86a")][(i + row) % 4]
            c.p([(x0, y1), (x0 + 16, y0), (x0 + 92, y0), (x0 + 78, y1)], col, shade(col, .75))
            for k in range(7):
                px = x0 + 12 + k * 10; sway = int(math.sin(c.t * 2 + px) * 1.5)
                c.l([(px, y1 - 2), (px + sway, y1 - 9)], shade(col, .7), 1)
    tree(c, 34, 176, .85); tree(c, 448, 176, .85)
    building(c, 398, 182, 62, 40, C("c99a63"), C("8a4b32"), windows=1, stilts=True)  # gubuk
    # jembatan slab kecil di atas kanal menuju pematang (bukan jalan raya)
    canal(c, 190, 206)                              # air biru, dinding beton
    c.r(216, 184, 264, 214, CONC, CONC_D)           # slab menyeberangi kanal
    c.l([(216, 184), (216, 214)], CONC_D, 2); c.l([(264, 184), (264, 214)], CONC_D, 2)
    c.speck(220, 188, 260, 210, [CONC_D], 22)
    driveway(c, 240, 214, 222, 24, 30)              # slab menyambung ke aspal utama
    sign(c, 84, 220, "IRIGASI", C("2f7fc4"), 58)
    lamp(c, 330, 218); bush(c, 120, 218); bush(c, 360, 218)
    road(c, top=222)                                # trotoar+rumput memisahkan kanal-aspal

def loc_jembatan(c):
    sky(c); hills(c, horizon=158)
    c.r(0, 158, W, H, WATER)                        # sungai penuh di bawah
    c.r(0, 158, W, 172, shade(WATER, 1.12))
    off = int(c.t * 30) % 40
    for row in range(5):
        y = 226 + row * 10
        for x in range(-40, W, 40):
            c.l([(x + off, y), (x + off + 20, y)], WATER_L, 2)
    c.speck(0, 220, W, H - 4, [shade(WATER, .8), WATER_L], 120)
    for bx in (60, 400):                            # tebing/bantaran kedua ujung
        c.p([(bx - 60, 158), (bx + 60, 158), (bx + 44, 196), (bx - 44, 196)], GRASS)
    tree(c, 34, 168, .9); tree(c, 446, 168, .9); pine(c, 96, 164, .7); pine(c, 390, 164, .7)
    # pilar jembatan masuk air
    for x in (118, 240, 362):
        c.r(x - 11, 196, x + 11, 252, CONC_D, shade(CONC_D, .7))
        c.p([(x - 16, 252), (x + 16, 252), (x + 8, 264), (x - 8, 264)], shade(CONC_D, .85))
        c.e(x - 22, 250, x + 22, 258, (255, 255, 255, 120))   # buih di pilar
    c.r(0, 196, W, 210, C("8a939c"))                # gelagar sisi dek
    c.speck(0, 198, W, 208, [C("6e777f")], 60)
    # DEK = aspal tepi-ke-tepi menyambung jalan kedua bantaran
    c.r(0, 172, W, 196, ASPH)
    c.r(0, 172, W, 179, shade(ASPH, 1.08)); c.r(0, 188, W, 196, shade(ASPH, .9))
    c.speck(0, 175, W, 193, [ASPH_D, C("4c535c")], 200)
    c.l([(0, 176), (W, 176)], C("f2f2e8"), 2)
    c.l([(0, 192), (W, 192)], C("f2f2e8"), 2)
    for x in range(-6, W, 42):
        c.r(x, 182, x + 24, 185, C("ffd94d"))       # marka tengah dek
    # trotoar pejalan + railing di sisi jauh dek
    c.r(0, 166, W, 172, CONC)
    for x in range(4, W, 22): c.r(x, 148, x + 3, 168, C("dfe9ee"))
    c.l([(0, 150), (W, 150)], C("dfe9ee"), 3); c.l([(0, 158), (W, 158)], C("b9c9d4"), 2)
    lamp(c, 84, 172); lamp(c, 384, 172)
    sign(c, 196, 168, "JEMBATAN", C("2f6fb0"), 76)
    # perahu kecil di sungai
    bx = 30 + int((c.t * 14) % 380)
    c.p([(bx, 238), (bx + 44, 238), (bx + 36, 248), (bx + 8, 248)], C("b0563a"))
    c.r(bx + 16, 226, bx + 30, 238, C("f2e3c2"), C("8a5a3b"))

def loc_kelas(c):
    sky(c); hills(c); ground(c)
    tree(c, 42, 204, 1.15); tree(c, 440, 204, 1.15)
    door = building(c, 140, 202, 184, 78, C("f7ecd2"), C("c0392b"), windows=5,
                    sign_text="SEKOLAH DASAR", sign_col=C("c0392b"))
    flag(c, 104, 210, C("e84c3d"), 66); c.r(81, 144, 104, 152, C("ffffff"))
    # lapangan + ring basket + ayunan
    c.r(330, 196, 452, 216, C("d8b878")); c.l([(391, 196), (391, 216)], C("ffffff"), 2)
    c.r(438, 158, 442, 200, C("46525e")); c.r(424, 156, 444, 172, C("ffffff"), C("e84c3d"))
    c.e(428, 172, 442, 178, None, C("e8843c"))
    for x in (56, 96): c.l([(x, 216), (x + 10, 184)], C("2f6f8f"), 2)
    c.l([(62, 184), (102, 184)], C("2f6f8f"), 3)
    sw = int(math.sin(c.t * 2.2) * 5)
    c.l([(82, 184), (82 + sw, 204)], INK, 1); c.r(74 + sw, 204, 90 + sw, 208, C("e84c3d"))
    driveway(c, door, 204, 218, 20, 34)
    bush(c, 118, 212); bush(c, 352, 212); lamp(c, 330, 214)
    road(c, crosswalk_x=232)

def loc_koperasi(c):
    sky(c); hills(c); ground(c)
    tree(c, 44, 202, 1.0); pine(c, 442, 200, 1.0)
    door = building(c, 150, 202, 164, 74, C("e3f2e6"), C("1f6f4a"), windows=3,
                    sign_text="KOPERASI DESA", sign_col=C("1f6f4a"), awning=C("1f6f4a"))
    # gudang simpan pinjam di samping + tumpukan karung/peti
    building(c, 330, 202, 96, 54, C("d8c9a8"), C("7a5a3b"), windows=1)
    for i in range(5):
        x = 66 + (i % 3) * 24; y = 212 - (i // 3) * 15
        c.r(x, y - 14, x + 21, y, C("f2ead8"), C("b8a888")); c.txt(x + 10, y - 7, "PUPUK", C("1f6f4a"), 5)
    crate(c, 336, 214); crate(c, 354, 214); barrel(c, 112, 212, C("1f6f4a"))
    # papan harga / grafik naik
    c.r(96, 158, 140, 190, C("ffffff"), INK); c.txt(118, 166, "HARGA", INK, 7)
    c.l([(102, 184), (112, 176), (120, 179), (134, 168)], C("1f9e4a"), 2)
    driveway(c, door, 204, 218, 18, 30)
    lamp(c, 124, 214); bush(c, 322, 212)
    road(c, crosswalk_x=232)

def loc_pelabuhan_badai(c):
    sky(c, storm=True)
    c.r(0, 128, W, 196, C("2c5f7c"))                # laut badai
    for row in range(4):
        y = 140 + row * 15; off = int(c.t * (18 + row * 6)) % 44
        for x in range(-44, W, 44):
            c.p([(x + off, y), (x + off + 14, y - 6), (x + off + 28, y)], (255, 255, 255, 190))
    # kapal miring diterjang ombak
    bob = int(math.sin(c.t * 2.4) * 3)
    c.p([(300, 168 + bob), (404, 168 + bob), (388, 186 + bob), (316, 186 + bob)], C("37424e"))
    c.r(330, 146 + bob, 372, 168 + bob, C("e8eef2"), INK)
    c.r(380, 132 + bob, 388, 168 + bob, C("c0392b"))
    for i in range(3): c.r(336 + i * 12, 152 + bob, 344 + i * 12, 160 + bob, C("2f7fc4"))
    # dermaga beton + kontainer + crane
    c.r(0, 192, W, 218, C("9aa0a6")); c.speck(0, 195, W, 215, [C("7d838a"), C("b9bec4")], 90)
    for x in range(0, W, 60): c.l([(x, 192), (x - 6, 218)], C("7d838a"), 1)
    for i, (x, col) in enumerate([(28, C("c0392b")), (28, C("2f6fb0")), (112, C("e8843c"))]):
        y = 192 - (i == 1) * 24
        c.r(x, y - 24, x + 76, y, col, shade(col, .6))
        for k in range(6): c.l([(x + 8 + k * 12, y - 22), (x + 8 + k * 12, y - 2)], shade(col, .78), 2)
    c.r(212, 96, 220, 196, C("f2b63c")); c.l([(216, 100), (330, 84)], C("f2b63c"), 5)
    c.l([(216, 100), (150, 92)], C("f2b63c"), 4)
    sway = int(math.sin(c.t * 1.6) * 6)
    c.l([(316, 86), (316 + sway, 132)], INK, 1)
    c.r(292 + sway, 132, 340 + sway, 152, C("2f9e8f"), INK)   # kontainer tergantung
    for x in range(16, W, 64):                      # bollard + tali
        c.r(x, 206, x + 8, 216, C("37424e")); c.e(x - 1, 202, x + 9, 208, C("46525e"))
    driveway(c, 240, 214, 222, 26, 34)              # gerbang dermaga -> aspal
    lamp(c, 140, 218); lamp(c, 348, 218)
    sign(c, 396, 220, "PELABUHAN", C("37424e"), 72)
    road(c, top=222)
    for i in range(90):                             # hujan miring di atas semua
        x = (i * 53 + int(c.t * 260)) % (W + 60) - 30
        y = (i * 37 + int(c.t * 340)) % H
        c.l([(x, y), (x - 4, y + 11)], (200, 225, 245, 165), 1)
    if int(c.t * 2) % 7 == 0:                       # kilat sesekali
        c.p([(120, 8), (104, 52), (118, 52), (96, 96), (132, 44), (118, 44)], (255, 244, 160, 220))

def loc_persimpangan(c):
    sky(c); hills(c); ground(c)
    building(c, 18, 202, 118, 66, C("f7d9a8"), C("b0563a"), windows=2, awning=C("e84c3d"))
    building(c, 344, 202, 118, 66, C("d6ecf7"), C("2f6fb0"), windows=2, awning=C("2f9e8f"))
    building(c, 60, 172, 76, 46, C("e3f2e6"), C("1f6f4a"), windows=2)
    building(c, 348, 172, 76, 46, C("ffe9b8"), C("c96a3a"), windows=2)
    tree(c, 158, 196, .85); tree(c, 326, 196, .85)
    # jalan cabang perspektif ke latar, MENYATU ke aspal utama (digambar dulu)
    c.p([(222, 150), (258, 150), (292, 222), (188, 222)], ASPH)
    c.p([(222, 150), (258, 150), (264, 168), (216, 168)], shade(ASPH, 1.12))
    c.l([(222, 150), (188, 222)], C("f2f2e8"), 2)
    c.l([(258, 150), (292, 222)], C("f2f2e8"), 2)
    for i in range(5):                              # marka tengah cabang mengecil
        y = 156 + i * 14; wdt = 1 + i * .7
        c.r(240 - wdt, y, 240 + wdt, y + 6 + i, C("ffd94d"))
    c.p([(214, 150), (222, 150), (188, 222), (176, 222)], CONC)   # trotoar cabang kiri
    c.p([(258, 150), (266, 150), (304, 222), (292, 222)], CONC)   # trotoar cabang kanan
    # rambu + lampu lalu lintas
    c.r(306, 150, 310, 212, C("46525e")); c.r(300, 126, 316, 152, C("26303a"))
    for i, col in enumerate([C("e84c3d"), C("ffd94d"), C("2ecc71")]):
        on = int(c.t) % 3 == i
        c.e(304, 129 + i * 8, 312, 137 + i * 8, col if on else shade(col, .35))
    sign(c, 96, 214, "← PASAR", C("1f6f4a"), 62)
    sign(c, 330, 214, "BALAI →", C("1f6f4a"), 62)
    lamp(c, 168, 214); lamp(c, 322, 214)
    road(c, crosswalk_x=240)                        # zebra di mulut simpang

def loc_ladang_truk(c):
    sky(c); hills(c, houses=False)
    # ladang jagung/sayur berbaris perspektif
    c.r(0, 146, W, 218, C("7a5a3b"))
    for i in range(13):
        x_top = 30 + i * 36
        c.p([(x_top - 8, 218), (x_top, 150), (x_top + 10, 150), (x_top + 22, 218)],
            C("69b84c") if i % 2 else C("8a6a44"))
        for k in range(6):
            y = 158 + k * 10; px = x_top + 2 + k * 1.6
            sway = int(math.sin(c.t * 2 + px) * 1.5)
            c.l([(px, y), (px + sway - 4, y - 7)], C("4c9440"), 2)
            c.l([(px, y), (px + sway + 4, y - 7)], C("79c25e"), 2)
    tree(c, 30, 196, 1.0); tree(c, 452, 196, 1.0)
    # gudang muat + area loading beton menyatu ke jalan
    door = building(c, 322, 204, 118, 58, C("d8c9a8"), C("7a5a3b"), windows=1,
                    sign_text="GUDANG PANEN", sign_col=C("7a5a3b"))
    c.r(300, 204, 462, 218, CONC); c.speck(302, 206, 460, 216, [CONC_D], 50)
    driveway(c, 381, 210, 218, 44, 54)              # apron truk lebar -> aspal
    # truk parkir di apron (roda di atas beton, menghadap jalan)
    tx, ty = 70, 216
    c.r(tx, ty - 44, tx + 96, ty - 10, C("f2f2e8"), INK)          # bak
    for k in range(6): c.l([(tx + 8 + k * 15, ty - 42), (tx + 8 + k * 15, ty - 12)], CONC_D, 1)
    c.txt(tx + 48, ty - 27, "PANEN", C("1f6f4a"), 9)
    c.p([(tx + 96, ty - 38), (tx + 128, ty - 38), (tx + 142, ty - 16), (tx + 142, ty - 10), (tx + 96, ty - 10)],
        C("2f9e8f"), INK)                                          # kabin
    c.p([(tx + 103, ty - 34), (tx + 124, ty - 34), (tx + 134, ty - 19), (tx + 103, ty - 19)], C("bfe8f7"))
    for wx in (tx + 18, tx + 72, tx + 122):
        c.e(wx - 8, ty - 14, wx + 8, ty + 2, C("22262c")); c.e(wx - 3, ty - 9, wx + 3, ty - 3, C("c9c9c2"))
    crate(c, 252, 214); crate(c, 270, 214); crate(c, 261, 200)
    for i in range(3):
        c.r(226 + i * 4, 200 - i * 2, 248 + i * 4, 214, C("f2ead8"), C("b8a888"))
    lamp(c, 292, 214)
    road(c)

def loc_balai_protes(c):
    sky(c, dusk=True); hills(c); ground(c)
    tree(c, 40, 202, 1.05); tree(c, 442, 202, 1.05)
    c.r(84, 194, 396, 218, CONC); c.speck(86, 196, 394, 216, [CONC_D], 80)
    door = building(c, 152, 196, 164, 80, C("f2e3c2"), C("a63d2e"), windows=4,
                    sign_text="BALAI DESA", sign_col=C("a63d2e"))
    # spanduk protes melintang di depan balai, berkibar
    wv = int(math.sin(c.t * 4) * 2)
    c.p([(118, 150), (362, 150 + wv), (362, 172 + wv), (118, 172)], C("ffffff"), C("c0392b"))
    c.txt(240, 161 + wv // 2, "JALAN KAMI KAPAN DIBANGUN?!", C("c0392b"), 11)
    for x in (118, 358): c.r(x, 148, x + 4, 212, C("6b5236"))
    # kerumunan: kepala + badan + papan tuntutan (baris belakang lebih kecil)
    cols = [C("e84c3d"), C("2f6fb0"), C("f2b63c"), C("2f9e8f"), C("7a4a8c"), C("e8843c")]
    signs = ["ASPAL!", "JANJI?", "BANSOS", "IRIGASI", "SEKOLAH", "KERJA"]
    for row, (y, s) in enumerate([(206, .8), (216, 1.0)]):
        for i in range(9):
            x = 104 + i * 34 + row * 16
            bob = int(math.sin(c.t * 5 + i * 1.3 + row) * 2)
            col = cols[(i + row) % len(cols)]
            c.r(x - 7 * s, y - 16 * s + bob, x + 7 * s, y + bob, col)          # badan
            c.e(x - 5 * s, y - 27 * s + bob, x + 5 * s, y - 16 * s + bob, C("f2c49b"))  # kepala
            c.p([(x - 5 * s, y - 25 * s + bob), (x + 5 * s, y - 25 * s + bob),
                 (x + 4 * s, y - 30 * s + bob), (x - 4 * s, y - 30 * s + bob)], C("26303a"))  # rambut/topi
            if (i + row) % 2 == 0:                                              # papan
                c.l([(x + 6 * s, y - 14 * s + bob), (x + 12 * s, y - 34 * s + bob)], C("6b5236"), 2)
                c.r(x - 2, y - 50 * s + bob, x + 26 * s, y - 35 * s + bob, C("ffffff"), INK)
                c.txt(x + 12 * s, y - 42 * s + bob, signs[(i + row) % len(signs)], INK, 7)
    driveway(c, door, 198, 218, 18, 30)
    lamp(c, 100, 214); lamp(c, 372, 214)
    road(c, crosswalk_x=240)

_FUNCS = {k: globals()["loc_" + k] for k in LOCATIONS}

def draw_location(im, kind, t=0.0, phase=0.0):
    """Gambar latar lokasi `kind` penuh ke im (960x540). Return im."""
    if kind not in _FUNCS:
        raise ValueError(f"lokasi tak dikenal: {kind!r} (pilih dari {LOCATIONS})")
    c = Ctx(kind, t, phase)
    _FUNCS[kind](c)
    big = c.im.resize(OUT, Image.NEAREST)
    if im.size != OUT:
        im = im.resize(OUT)
    im.paste(big, (0, 0))
    return im

def render(kind, t=0.0, phase=0.0):
    return draw_location(Image.new("RGB", OUT), kind, t, phase)

if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    thumbs = []
    for kind in LOCATIONS:
        img = render(kind, t=1.2, phase=0.5)
        img.save(os.path.join(here, f"loc-{kind}.png"))
        thumbs.append((kind, img.resize((480, 270), Image.NEAREST)))
    cols, rows, lab = 2, (len(thumbs) + 1) // 2, 22
    sheet = Image.new("RGB", (cols * 480, rows * (270 + lab)), (24, 28, 34))
    d = ImageDraw.Draw(sheet)
    for i, (kind, th) in enumerate(thumbs):
        x, y = (i % cols) * 480, (i // cols) * (270 + lab)
        sheet.paste(th, (x, y + lab))
        d.text((x + 10, y + 5), f"{i+1}. {kind}", font=_font(13), fill=(255, 255, 255))
    sheet.save(os.path.join(here, "contact-sheet.png"))
    print("OK", len(thumbs), "lokasi ->", os.path.join(here, "contact-sheet.png"), sheet.size)
