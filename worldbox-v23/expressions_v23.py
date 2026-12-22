"""WorldBox Owo v23 (dari v21): mimik diperbesar untuk 480p.
Wajah di adegan h~190-215 (540p) -> r~30px di 480p; fitur lama terlalu
kecil/halus: happy~calm, proud/focus/tired nyaris sama. v23: mata/mulut/
alis +30-45%, tanda ekstra (vein/?/zzz/bintang/keringat) +50%, tint kulit
per mood, happy=mulut terbuka bergigi vs calm=senyum kecil mata setengah,
proud=satu alis naik+smirk besar, focus=alis V landai+mulut datar.
Target >=8/12 mood terbaca beda di r=30 (480p).

Public API:
    draw_face(d, cx, cy, r, mood, skin=(255, 205, 160),
              hair=(40, 30, 25), blink=0)

``d`` is a PIL.ImageDraw, ``(cx, cy)`` the face centre and ``r`` the face
radius in pixels.  Designed to stay readable when the face is large in a
480p frame (r >= ~45) and still distinguishable much smaller: every mood
differs in at least two of {brows, eyes, mouth, extra marks}.

Moods (12):
    happy, laugh, proud, calm, worried, sad,
    angry, shock, tired, question, focus, awe

``blink`` is 0..1 (0 = open, 1 = fully closed).  It only closes eyes that
are open in the mood; moods whose eyes are already arcs (laugh/calm)
ignore it.  Unknown moods fall back to ``calm``.
"""
import math

MOODS = (
    "happy", "laugh", "proud", "calm", "worried", "sad",
    "angry", "shock", "tired", "question", "focus", "awe",
)

INK = (52, 36, 28)          # outlines / pupils
WHITE = (255, 255, 255)
MOUTH_DARK = (122, 44, 40)
TONGUE = (238, 120, 130)
BLUSH = (244, 150, 140)
BLUSH_RED = (232, 96, 84)
TEAR = (110, 190, 240)
SWEAT = (140, 205, 245)
GOLD = (250, 190, 60)


def _lw(r, frac=0.07):
    return max(2, int(round(r * frac)))


def _line(d, pts, fill, width):
    d.line(pts, fill=fill, width=width, joint="curve")
    # round caps
    rad = width / 2.0
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=fill)


def _arc(d, cx, cy, rx, ry, start, end, fill, width):
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start, end,
          fill=fill, width=width)


def _ellipse(d, cx, cy, rx, ry, **kw):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)


def _star(d, cx, cy, r, fill=GOLD):
    pts = []
    for i in range(8):
        ang = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.34
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def _drop(d, cx, cy, r, fill=TEAR):
    """Teardrop / sweat drop, point up."""
    d.polygon([(cx, cy - r * 1.5),
               (cx - r * 0.72, cy + r * 0.45),
               (cx + r * 0.72, cy + r * 0.45)], fill=fill)
    _ellipse(d, cx, cy + r * 0.45, r * 0.72, r * 0.72, fill=fill)
    _ellipse(d, cx - r * 0.25, cy + r * 0.35, r * 0.2, r * 0.3,
             fill=(255, 255, 255))


def _question_mark(d, cx, cy, r, fill=(70, 110, 200)):
    w = _lw(r, 0.34)
    _arc(d, cx, cy - r * 0.35, r * 0.62, r * 0.62, 150, 395, fill, w)
    _line(d, [(cx + r * 0.55, cy - r * 0.05), (cx, cy + r * 0.42)],
          fill, w)
    _ellipse(d, cx, cy + r * 0.95, w * 0.62, w * 0.62, fill=fill)


def _zzz(d, cx, cy, r, fill=(110, 120, 190)):
    for i, s in enumerate((0.55, 0.8, 1.1)):
        x = cx + i * r * 0.55
        y = cy - i * r * 0.48
        h = r * s
        w = max(2, int(r * 0.16 * s))
        _line(d, [(x - h / 2, y - h / 2), (x + h / 2, y - h / 2),
                  (x - h / 2, y + h / 2), (x + h / 2, y + h / 2)],
              fill, w)


def _vein(d, cx, cy, r, fill=BLUSH_RED):
    """Anger vein: four bulging lobes around a centre."""
    w = _lw(r, 0.30)
    for dx, dy in ((-0.55, -0.55), (0.55, -0.55), (-0.55, 0.55), (0.55, 0.55)):
        _arc(d, cx + dx * r, cy + dy * r, r * 0.62, r * 0.62,
             0, 360, fill, w)


# ---------------------------------------------------------------- eyes
def _eye_open(d, ex, ey, r, look=(0.0, 0.0), scale=1.0, lid=0.0,
              pupil_scale=1.0, sparkle=False, skin=(255, 205, 160)):
    """White + pupil. lid 0..1 lowers the upper eyelid."""
    rx, ry = r * 0.195 * scale, r * 0.255 * scale
    _ellipse(d, ex, ey, rx, ry, fill=WHITE, outline=INK, width=_lw(r, 0.035))
    px = ex + look[0] * rx * 0.55
    py = ey + look[1] * ry * 0.55
    pr = rx * 0.62 * pupil_scale
    _ellipse(d, px, py, pr, pr * 1.15, fill=INK)
    _ellipse(d, px - pr * 0.32, py - pr * 0.4, pr * 0.34, pr * 0.34,
             fill=WHITE)
    if sparkle:
        _star(d, px + pr * 0.45, py + pr * 0.5, pr * 0.55, fill=WHITE)
    if lid > 0:
        # skin-coloured lid covering the top `lid` fraction of the eye,
        # bounded by the eye ellipse, with a heavy lash line on its edge.
        ly = ey - ry + 2 * ry * lid
        k = max(-1.0, min(1.0, (ly - ey) / ry))
        a0 = math.asin(k)                     # right chord point angle
        pts = []
        for i in range(17):                   # arc over the top, R -> L
            a = a0 - i / 16.0 * (math.pi + 2 * a0)
            pts.append((ex + rx * math.cos(a), ey + ry * math.sin(a)))
        d.polygon(pts, fill=skin)
        hw = rx * math.sqrt(max(0.0, 1 - k * k))
        _line(d, [(ex - hw, ly - ry * 0.06), (ex, ly + ry * 0.10),
                  (ex + hw, ly - ry * 0.06)], INK, _lw(r, 0.06))


def _eye_arc(d, ex, ey, r, happy=True, scale=1.0):
    """Closed eye: happy = upside-down U, calm/sad = shallow U."""
    rx = r * 0.20 * scale
    if happy:
        _arc(d, ex, ey + r * 0.05, rx, r * 0.18 * scale, 180, 360,
             INK, _lw(r, 0.09))
    else:
        _arc(d, ex, ey - r * 0.09, rx, r * 0.13 * scale, 25, 155,
             INK, _lw(r, 0.06))


def _eye_star(d, ex, ey, r):
    _star(d, ex, ey, r * 0.26)
    _ellipse(d, ex, ey, r * 0.045, r * 0.045, fill=(200, 130, 20))


# ---------------------------------------------------------------- brows
def _brow(d, ex, ey, r, kind, side):
    """side: -1 left eye, +1 right eye. Inner end is toward nose."""
    w = _lw(r, 0.10)
    hw = r * 0.23                      # half width
    inner_x = ex - side * hw
    outer_x = ex + side * hw
    if kind == "flat":                 # focus: straight, low, level
        _line(d, [(outer_x, ey), (inner_x, ey + r * 0.01)], INK, w)
    elif kind == "angry":              # inner ends slammed down (V)
        _line(d, [(outer_x, ey - r * 0.14), (inner_x, ey + r * 0.17)],
              INK, w)
    elif kind == "sad":                # inner ends raised  /  \
        _line(d, [(outer_x, ey + r * 0.14), (inner_x, ey - r * 0.16)],
              INK, w)
    elif kind == "high":               # shock / awe: high arcs
        _arc(d, ex, ey + r * 0.06, hw, r * 0.13, 190, 350, INK, w)
    elif kind == "soft":               # happy / calm: gentle arc
        _arc(d, ex, ey + r * 0.05, hw, r * 0.10, 200, 340, INK, w)
    elif kind == "focus":              # V landai, beda dari angry curam
        _line(d, [(outer_x, ey - r * 0.05), (inner_x, ey + r * 0.09)],
              INK, w)
    elif kind == "smug":               # proud: relaxed, slightly slanted
        _line(d, [(outer_x, ey + r * 0.03), (inner_x, ey - r * 0.05)],
              INK, w)


# ---------------------------------------------------------------- mouths
def _mouth_smile(d, cx, cy, r, scale=1.0, open_mouth=False):
    if open_mouth:
        rx, ry = r * 0.36 * scale, r * 0.34 * scale
        d.pieslice([cx - rx, cy - ry, cx + rx, cy + ry], 0, 180,
                   fill=MOUTH_DARK, outline=INK, width=_lw(r, 0.04))
        # teeth strip + tongue
        d.rectangle([cx - rx * 0.92, cy, cx + rx * 0.92, cy + ry * 0.30],
                    fill=WHITE)
        _ellipse(d, cx, cy + ry * 0.78, rx * 0.55, ry * 0.34, fill=TONGUE)
        _line(d, [(cx - rx, cy), (cx + rx, cy)], INK, _lw(r, 0.045))
    else:
        _arc(d, cx, cy - r * 0.12 * scale, r * 0.33 * scale,
             r * 0.30 * scale, 15, 165, INK, _lw(r, 0.09))


def _mouth_frown(d, cx, cy, r, scale=1.0):
    _arc(d, cx, cy + r * 0.20 * scale, r * 0.31 * scale,
         r * 0.28 * scale, 195, 345, INK, _lw(r, 0.09))


def _mouth_o(d, cx, cy, r, scale=1.0):
    _ellipse(d, cx, cy, r * 0.17 * scale, r * 0.22 * scale,
             fill=MOUTH_DARK, outline=INK, width=_lw(r, 0.04))
    _ellipse(d, cx, cy + r * 0.07 * scale, r * 0.07 * scale,
             r * 0.07 * scale, fill=TONGUE)


def _mouth_wavy(d, cx, cy, r):
    pts = []
    for i in range(25):
        t = i / 24.0
        pts.append((cx - r * 0.32 + t * r * 0.64,
                    cy + math.sin(t * math.pi * 3) * r * 0.075))
    _line(d, pts, INK, _lw(r, 0.08))


def _mouth_grit(d, cx, cy, r):
    """Angry clenched teeth."""
    rx, ry = r * 0.35, r * 0.17
    d.rounded_rectangle([cx - rx, cy - ry, cx + rx, cy + ry],
                        radius=int(ry * 0.7), fill=WHITE,
                        outline=INK, width=_lw(r, 0.045))
    _line(d, [(cx - rx, cy), (cx + rx, cy)], INK, _lw(r, 0.035))
    for fx in (-0.5, 0.0, 0.5):
        _line(d, [(cx + fx * rx, cy - ry), (cx + fx * rx, cy + ry)],
              INK, _lw(r, 0.03))


def _mouth_smirk(d, cx, cy, r):
    pts = []
    for i in range(21):
        t = i / 20.0
        pts.append((cx - r * 0.26 + t * r * 0.58,
                    cy + r * (0.06 - 0.20 * t * t
                              + 0.03 * math.sin(t * math.pi))))
    _line(d, pts, INK, _lw(r, 0.065))


def _mouth_flat(d, cx, cy, r, scale=1.0):
    _line(d, [(cx - r * 0.27 * scale, cy), (cx + r * 0.27 * scale, cy)],
          INK, _lw(r, 0.085))


# ---------------------------------------------------------------- face
def draw_face(d, cx, cy, r, mood, skin=(255, 205, 160),
              hair=(40, 30, 25), blink=0):
    if mood not in MOODS:
        mood = "calm"
    blink = max(0.0, min(1.0, float(blink)))
    _tint = {"angry": (255, 165, 140), "shock": (255, 238, 220),
             "sad": (232, 222, 225), "tired": (238, 224, 205),
             "worried": (250, 228, 200)}.get(mood)
    if _tint:
        skin = tuple(int(a * 0.45 + b * 0.55) for a, b in zip(skin, _tint))
    skin_dark = tuple(max(0, c - 28) for c in skin)
    outline_w = _lw(r, 0.045)

    # ears
    for side in (-1, 1):
        _ellipse(d, cx + side * r * 0.98, cy + r * 0.05,
                 r * 0.17, r * 0.22, fill=skin, outline=INK,
                 width=outline_w)
        _ellipse(d, cx + side * r * 0.98, cy + r * 0.05,
                 r * 0.08, r * 0.12, fill=skin_dark)

    # head (slightly taller than wide)
    d.ellipse([cx - r, cy - r, cx + r, cy + r * 1.08],
              fill=skin, outline=INK, width=outline_w)

    # hair cap with scalloped fringe + tuft; hairline stays above brows
    d.pieslice([cx - r, cy - r * 1.02, cx + r, cy + r * 0.10],
               180, 360, fill=hair)
    for fx, fr in ((-0.60, 0.26), (-0.30, 0.30), (0.0, 0.32),
                   (0.30, 0.30), (0.60, 0.26)):
        _ellipse(d, cx + fx * r, cy - r * 0.60, r * fr, r * fr * 0.58,
                 fill=hair)
    for side in (-1, 1):
        _ellipse(d, cx + side * r * 0.94, cy - r * 0.30,
                 r * 0.09, r * 0.24, fill=hair)
    _arc(d, cx + r * 0.10, cy - r * 1.02, r * 0.22, r * 0.16,
         300, 80, hair, _lw(r, 0.09))          # cowlick
    _arc(d, cx, cy - r * 0.02, r * 0.995, r * 1.0, 182, 358,
         INK, outline_w)                        # hair outline (top)

    _dy = {"sad": 0.07, "tired": 0.05, "worried": 0.03,
           "proud": -0.05, "laugh": -0.03, "awe": -0.02}.get(mood, 0.0) * r
    eye_y = cy - r * 0.02 + _dy
    brow_y = cy - r * 0.32 + _dy
    mouth_y = cy + r * 0.48 + _dy
    lx, rx_ = cx - r * 0.37, cx + r * 0.37

    # cheeks (before features so features sit on top)
    cheek = {
        "happy": BLUSH, "laugh": BLUSH, "proud": BLUSH,
        "awe": BLUSH, "angry": BLUSH_RED, "shock": None,
        "sad": None, "tired": None,
    }.get(mood, (248, 185, 165))
    if cheek:
        a = 0.21 if mood in ("happy", "laugh", "awe", "angry") else 0.15
        for side in (-1, 1):
            _ellipse(d, cx + side * r * 0.62, cy + r * 0.30,
                     r * a, r * a * 0.62, fill=cheek)

    closed = blink > 0.55     # blink wins over open-eye moods

    def eyes_open(look=(0, 0), scale=1.0, lid=0.0, pupil=1.0,
                  sparkle=False):
        if closed:
            _eye_arc(d, lx, eye_y, r, happy=False)
            _eye_arc(d, rx_, eye_y, r, happy=False)
        else:
            _eye_open(d, lx, eye_y, r, look, scale, lid, pupil, sparkle, skin)
            _eye_open(d, rx_, eye_y, r, look, scale, lid, pupil, sparkle, skin)

    if mood == "happy":
        _brow(d, lx, brow_y, r, "soft", -1)
        _brow(d, rx_, brow_y, r, "soft", 1)
        eyes_open(look=(0, 0), scale=1.05, sparkle=True)
        _mouth_smile(d, cx, mouth_y - r * 0.08, r, scale=0.95, open_mouth=True)

    elif mood == "laugh":
        _brow(d, lx, brow_y - r * 0.03, r, "soft", -1)
        _brow(d, rx_, brow_y - r * 0.03, r, "soft", 1)
        _eye_arc(d, lx, eye_y, r, happy=True, scale=1.15)
        _eye_arc(d, rx_, eye_y, r, happy=True, scale=1.15)
        _mouth_smile(d, cx, mouth_y - r * 0.10, r, scale=1.25,
                     open_mouth=True)
        _drop(d, cx - r * 1.18, cy - r * 0.18, r * 0.16)   # joy tears
        _drop(d, cx + r * 1.18, cy - r * 0.18, r * 0.16)

    elif mood == "proud":
        _brow(d, lx, brow_y - r * 0.07, r, "high", -1)   # satu alis naik
        _brow(d, rx_, brow_y + r * 0.04, r, "smug", 1)
        eyes_open(look=(0.4, 0.05), lid=0.30)   # smug sideways glance
        _mouth_smirk(d, cx, mouth_y, r)
        _star(d, cx + r * 1.12, cy - r * 0.60, r * 0.24)

    elif mood == "calm":
        _brow(d, lx, brow_y + r * 0.02, r, "soft", -1)
        _brow(d, rx_, brow_y + r * 0.02, r, "soft", 1)
        eyes_open(look=(0, 0.1), scale=0.92, lid=0.32)
        _mouth_smile(d, cx, mouth_y, r, scale=0.62)

    elif mood == "worried":
        _brow(d, lx, brow_y, r, "sad", -1)
        _brow(d, rx_, brow_y, r, "sad", 1)
        eyes_open(look=(0.3, 0.2), scale=0.95, pupil=0.82)
        _mouth_wavy(d, cx, mouth_y, r)
        _drop(d, cx + r * 1.16, cy - r * 0.52, r * 0.19, fill=SWEAT)

    elif mood == "sad":
        _brow(d, lx, brow_y - r * 0.02, r, "sad", -1)
        _brow(d, rx_, brow_y - r * 0.02, r, "sad", 1)
        eyes_open(look=(0, 0.4), scale=0.98, lid=0.28, pupil=0.92)
        _mouth_frown(d, cx, mouth_y + r * 0.06, r)
        _line(d, [(lx, eye_y + r * 0.22), (lx - r * 0.03, eye_y + r * 0.62)], TEAR, _lw(r, 0.07))
        _line(d, [(rx_, eye_y + r * 0.22), (rx_ + r * 0.03, eye_y + r * 0.52)], TEAR, _lw(r, 0.07))
        _drop(d, lx - r * 0.04, eye_y + r * 0.72, r * 0.15)  # falling tear
        _drop(d, rx_ + r * 0.04, eye_y + r * 0.60, r * 0.12)

    elif mood == "angry":
        _brow(d, lx, brow_y + r * 0.06, r, "angry", -1)
        _brow(d, rx_, brow_y + r * 0.06, r, "angry", 1)
        eyes_open(look=(0, 0.1), scale=0.9, lid=0.34, pupil=0.72)
        _mouth_grit(d, cx, mouth_y + r * 0.04, r)
        _vein(d, cx + r * 1.14, cy - r * 0.66, r * 0.25)

    elif mood == "shock":
        _brow(d, lx, brow_y - r * 0.05, r, "high", -1)
        _brow(d, rx_, brow_y - r * 0.05, r, "high", 1)
        eyes_open(scale=1.42, pupil=0.38)        # huge whites, tiny pupils
        _mouth_o(d, cx, mouth_y + r * 0.05, r, scale=1.30)
        _drop(d, cx - r * 1.18, cy - r * 0.45, r * 0.17, fill=SWEAT)
        _drop(d, cx + r * 1.18, cy - r * 0.45, r * 0.17, fill=SWEAT)

    elif mood == "tired":
        _brow(d, lx, brow_y + r * 0.08, r, "flat", -1)
        _brow(d, rx_, brow_y + r * 0.08, r, "flat", 1)
        eyes_open(look=(0, 0.3), scale=0.98, lid=0.64, pupil=0.88)
        for ex in (lx, rx_):                     # eye bags
            _arc(d, ex, eye_y + r * 0.16, r * 0.15, r * 0.10,
                 30, 150, (150, 130, 150), _lw(r, 0.04))
        _mouth_o(d, cx, mouth_y + r * 0.03, r, scale=1.05)  # yawn
        _zzz(d, cx + r * 0.95, cy - r * 0.62, r * 0.32)

    elif mood == "question":
        _brow(d, lx, brow_y - r * 0.06, r, "high", -1)   # one brow up...
        _brow(d, rx_, brow_y + r * 0.07, r, "flat", 1)   # ...one brow down
        if closed:
            _eye_arc(d, lx, eye_y, r, happy=False)
            _eye_arc(d, rx_, eye_y, r, happy=False)
        else:
            _eye_open(d, lx, eye_y, r, look=(-0.35, -0.45), scale=1.08, skin=skin)
            _eye_open(d, rx_, eye_y, r, look=(-0.35, -0.45), scale=0.92,
                      lid=0.25, skin=skin)
        _mouth_o(d, cx - r * 0.05, mouth_y, r, scale=0.66)
        _question_mark(d, cx + r * 1.14, cy - r * 0.66, r * 0.42)

    elif mood == "focus":
        _brow(d, lx, brow_y + r * 0.08, r, "focus", -1)
        _brow(d, rx_, brow_y + r * 0.08, r, "focus", 1)
        eyes_open(look=(0, 0.25), scale=0.95, lid=0.36, pupil=0.92)
        for fx in (-0.07, 0.07):
            _line(d, [(cx + fx * r, brow_y + r * 0.02),
                      (cx + fx * r, brow_y + r * 0.16)], INK, _lw(r, 0.045))
        _mouth_flat(d, cx, mouth_y + r * 0.05, r, scale=0.9)
        _drop(d, cx + r * 1.14, cy - r * 0.30, r * 0.15, fill=SWEAT)

    elif mood == "awe":
        _brow(d, lx, brow_y - r * 0.04, r, "high", -1)
        _brow(d, rx_, brow_y - r * 0.04, r, "high", 1)
        if closed:
            _eye_arc(d, lx, eye_y, r, happy=True)
            _eye_arc(d, rx_, eye_y, r, happy=True)
        else:
            _eye_star(d, lx, eye_y, r)
            _eye_star(d, rx_, eye_y, r)
        _mouth_o(d, cx, mouth_y + r * 0.02, r, scale=0.8)
        _star(d, cx - r * 1.14, cy - r * 0.55, r * 0.21)
        _star(d, cx + r * 1.16, cy - r * 0.30, r * 0.17)
        _star(d, cx + r * 1.08, cy + r * 0.35, r * 0.14)

    # nose (on top, tiny)
    _arc(d, cx + r * 0.02, cy + r * 0.20, r * 0.07, r * 0.09,
         300, 110, skin_dark, _lw(r, 0.04))


# ---------------------------------------------------------------- sheet
def make_sheet(path, cols=4, cell=340, label_h=54, ss=3):
    """Render a labelled grid of all moods (supersampled, then shrunk)."""
    from PIL import Image, ImageDraw, ImageFont

    rows = (len(MOODS) + cols - 1) // cols
    W, H = cols * cell, rows * (cell + label_h)
    img = Image.new("RGB", (W * ss, H * ss), (238, 242, 248))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34 * ss)
    except OSError:
        font = ImageFont.load_default(size=34 * ss)

    for i, mood in enumerate(MOODS):
        col, row = i % cols, i // cols
        x0, y0 = col * cell * ss, row * (cell + label_h) * ss
        d.rounded_rectangle(
            [x0 + 10 * ss, y0 + 10 * ss,
             x0 + (cell - 10) * ss, y0 + (cell + label_h - 10) * ss],
            radius=24 * ss, fill=(255, 255, 255), outline=(205, 212, 224),
            width=2 * ss)
        draw_face(d, x0 + cell * ss / 2, y0 + (cell / 2 + 6) * ss,
                  118 * ss, mood)
        tw = d.textlength(mood, font=font)
        d.text((x0 + (cell * ss - tw) / 2, y0 + (cell + 4) * ss),
               mood, font=font, fill=(40, 48, 64))

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path)
    return path


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "expressions_sheet.png")
    print(make_sheet(out))
