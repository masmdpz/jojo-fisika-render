"""WorldBox Owo v21 — big readable side-action characters (PIL only).

API
---
draw_character(d, x, y, h, mood, action, phase, shirt, pants, skin, hair,
               flip=False, prop=None)

x, y   : ground point under the character's centre (feet rest near y,
         except jump/kneel/sit poses which are staged around it)
h      : total standing height in px (head diameter ~= 0.32*h, deliberately
         big so face/mood reads at video scale)
mood   : happy|neutral|sad|angry|surprised|tired|proud|worried|shout
action : one of ACTIONS (16 distinct poses; phase moves limbs AND props,
         never just a whole-body bob / generic wave)
phase  : 0..1 loop phase
shirt/pants/skin/hair : RGB tuples or '#rrggbb'
flip   : mirror horizontally (character faces left)
prop   : optional extra hand prop: crate|bag|book|sign|money|veg|hammer|
         shovel|paper|food  (drawn at the front hand; actions already carry
         their own inherent prop, so this is for variants)

s2 expressions: ../s2 was empty when this was written, so the face is drawn
here. If s2 later provides draw_face(d, cx, cy, r, mood, flip), it is picked
up automatically and this module's API does not change.
"""
import math
import os
import sys

try:  # optional s2 expressions, if/when it appears
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from expressions import draw_face as _s2_face  # type: ignore
except Exception:
    _s2_face = None

ACTIONS = [
    "walk_carry", "queue", "point_promise", "count_money",
    "load_crate", "dig", "coblos", "protest",
    "run_mud", "eat_stand_walk", "pack_veg", "study",
    "repair_roof", "sell_market", "wait_sad", "celebrate",
]


def _rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c[:3])


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in _rgb(c))


# ---------------------------------------------------------------- poses
# Coordinates are in units of h, origin at ground centre, +x = facing dir,
# +y = up.  a = sin(2*pi*phase) is +1 at phase .25 and -1 at .75, so the two
# contact-sheet phases always show opposite extremes of the motion.
def _pose(action, p):
    a = math.sin(2 * math.pi * p)
    b = math.cos(2 * math.pi * p)
    lift = (1 + a) / 2            # 1 at phase .25, 0 at .75 (opposite extremes)
    P = dict(
        hip=(0.0, 0.42), sho=(0.0, 0.67), head=(0.01, 0.845),
        aL=((-0.16, 0.52), (-0.15, 0.38)), aR=((0.16, 0.52), (0.15, 0.38)),
        lL=((-0.10, 0.22), (-0.11, 0.02)), lR=((0.10, 0.22), (0.11, 0.02)),
        jump=0.0,
    )

    def walk(stride, arm_swing, lean=0.03, hip_y=0.42):
        P["hip"] = (lean * 0.4, hip_y + 0.008 * abs(b))
        P["sho"] = (lean, hip_y + 0.25)
        P["head"] = (lean + 0.01, hip_y + 0.425)
        P["lR"] = ((stride * a * 0.55, 0.22), (stride * a, 0.02 + 0.07 * max(0, -b)))
        P["lL"] = ((-stride * a * 0.55, 0.22), (-stride * a, 0.02 + 0.07 * max(0, b)))
        P["aR"] = ((lean + arm_swing * -a * 0.6, 0.52), (lean + arm_swing * -a, 0.40))
        P["aL"] = ((lean + arm_swing * a * 0.6, 0.52), (lean + arm_swing * a, 0.40))

    if action == "walk_carry":
        walk(0.20, 0.0, lean=0.05)
        bob = 0.012 * b
        P["aR"] = ((0.17, 0.55 + bob), (0.27, 0.47 + bob))   # hands under crate
        P["aL"] = ((0.10, 0.52 + bob), (0.20, 0.44 + bob))
    elif action == "queue":
        tap = max(0.0, a)
        P["lR"] = ((0.09, 0.22), (0.14, 0.02 + 0.07 * tap))  # impatient foot tap
        P["lL"] = ((-0.08, 0.22), (-0.10, 0.02))
        P["head"] = (0.02 + 0.02 * a, 0.845)                   # looking ahead/up queue
        P["aR"] = ((0.15, 0.53 + 0.03 * a), (0.20, 0.42 + 0.09 * a))  # raises ticket to check it
        P["aL"] = ((-0.15, 0.53), (-0.07, 0.44))               # other hand on hip-ish
    elif action == "point_promise":
        P["lR"] = ((0.13, 0.22), (0.18, 0.02)); P["lL"] = ((-0.12, 0.22), (-0.17, 0.02))
        P["sho"] = (0.02, 0.68); P["head"] = (0.04, 0.86)
        jab = 0.035 * a
        P["aR"] = ((0.20 + jab, 0.76), (0.34 + jab, 0.88))     # pointing up-forward, jabbing
        P["aL"] = ((-0.17, 0.54), (-0.01, 0.63))               # hand on chest (promise)
    elif action == "count_money":
        P["head"] = (0.03, 0.83)
        P["aL"] = ((-0.08, 0.54), (0.08, 0.50))                # holds the stack
        P["aR"] = ((0.17, 0.55), (0.20 + 0.045 * a, 0.56 + 0.03 * b))  # thumb flicks bills
    elif action == "load_crate":
        # deep bend -> lift: hip/shoulder/head and crate all travel together
        k = lift
        P["hip"] = (-0.06 + 0.04 * k, 0.34 + 0.08 * k)
        P["sho"] = (0.16 - 0.10 * k, 0.52 + 0.14 * k)
        P["head"] = (0.24 - 0.14 * k, 0.66 + 0.17 * k)
        P["lR"] = ((0.10, 0.18), (0.16, 0.02)); P["lL"] = ((-0.14, 0.18), (-0.18, 0.02))
        cy = 0.16 + 0.26 * k
        P["aR"] = ((0.24 - 0.06 * k, cy + 0.16), (0.30 - 0.04 * k, cy))
        P["aL"] = ((0.16 - 0.05 * k, cy + 0.13), (0.21 - 0.03 * k, cy - 0.02))
    elif action == "dig":
        k = lift
        P["hip"] = (-0.04, 0.40); P["sho"] = (0.10 - 0.04 * k, 0.62 + 0.03 * k)
        P["head"] = (0.17 - 0.05 * k, 0.78 + 0.03 * k)
        P["lR"] = ((0.12, 0.20), (0.20, 0.02)); P["lL"] = ((-0.13, 0.20), (-0.18, 0.02))
        hx, hy = 0.34 - 0.09 * k, 0.38 + 0.19 * k              # top grip travels with handle
        P["aR"] = ((0.22 - 0.04 * k, hy + 0.02), (hx, hy))
        P["aL"] = ((0.02, 0.46 + 0.06 * k), (0.39 - 0.08 * k, 0.25 + 0.15 * k))  # lower grip
    elif action == "coblos":
        k = lift
        P["lR"] = ((0.09, 0.22), (0.13, 0.02)); P["lL"] = ((-0.09, 0.22), (-0.12, 0.02))
        P["sho"] = (0.04, 0.67); P["head"] = (0.07, 0.84)
        P["aR"] = ((0.20, 0.60 - 0.06 * k), (0.31, 0.58 - 0.17 * k))  # inserts ballot down
        P["aL"] = ((-0.12, 0.53), (-0.02, 0.47))               # spare papers at waist
    elif action == "protest":
        P["lR"] = ((0.13, 0.22), (0.19, 0.02 + 0.05 * max(0, a)))   # marching stamp
        P["lL"] = ((-0.12, 0.22), (-0.17, 0.02 + 0.05 * max(0, -a)))
        P["sho"] = (0.02, 0.68); P["head"] = (0.04, 0.855)
        P["aR"] = ((0.19, 0.80 + 0.05 * a), (0.21, 0.97 + 0.09 * a))  # fist pumps
        P["aL"] = ((-0.17, 0.58), (-0.21, 0.72))               # grips sign pole
    elif action == "run_mud":
        walk(0.30, 0.20, lean=0.11, hip_y=0.44)
        # bent elbows pumping, knees high
        P["aR"] = ((0.02 - 0.14 * a, 0.55), (0.16 - 0.18 * a, 0.62))
        P["aL"] = ((0.02 + 0.14 * a, 0.55), (0.16 + 0.18 * a, 0.62))
        P["lR"] = ((0.20 * a, 0.26), (0.30 * a - 0.05, 0.04 + 0.16 * max(0, -b)))
        P["lL"] = ((-0.20 * a, 0.26), (-0.30 * a - 0.05, 0.04 + 0.16 * max(0, b)))
        P["jump"] = 0.03 * abs(b)
    elif action == "eat_stand_walk":
        walk(0.19, 0.10, lean=0.04)
        k = lift
        P["aL"] = ((0.10, 0.54), (0.22, 0.52))                 # bowl held steady
        P["aR"] = ((0.18, 0.58), (0.13 + 0.10 * (1 - k), 0.68 + 0.09 * k))  # skewer to mouth
        P["head"] = (0.05, 0.845 - 0.015 * k)
    elif action == "pack_veg":
        k = lift
        P["hip"] = (-0.05, 0.38); P["sho"] = (0.12, 0.60); P["head"] = (0.19, 0.76)
        P["lR"] = ((0.08, 0.19), (0.14, 0.02)); P["lL"] = ((-0.13, 0.19), (-0.17, 0.02))
        P["aR"] = ((0.22, 0.54 - 0.08 * k), (0.33 - 0.05 * k, 0.52 - 0.26 * k))  # veg into crate
        P["aL"] = ((-0.02, 0.48), (0.10, 0.36))                # steadies crate rim
    elif action == "study":
        P["hip"] = (-0.02, 0.30); P["sho"] = (0.03, 0.55); P["head"] = (0.08, 0.71)
        P["lR"] = ((0.20, 0.28), (0.21, 0.02)); P["lL"] = ((0.12, 0.27), (0.12, 0.02))  # seated
        P["aR"] = ((0.16, 0.44), (0.24 + 0.03 * a, 0.42 + 0.02 * b))  # page-turn hand
        P["aL"] = ((-0.06, 0.44), (0.08, 0.41))
    elif action == "repair_roof":
        k = lift
        P["hip"] = (-0.03, 0.30); P["sho"] = (0.08, 0.55); P["head"] = (0.13, 0.71)
        P["lR"] = ((0.16, 0.14), (0.10, 0.03))                 # kneeling shin flat
        P["lL"] = ((-0.16, 0.16), (-0.24, 0.05))               # braced back foot
        P["aR"] = ((0.20, 0.62 + 0.10 * k), (0.30 - 0.05 * k, 0.72 + 0.16 * k))  # hammer swing
        P["aL"] = ((0.10, 0.42), (0.24, 0.30))                 # holds plank / nail
    elif action == "sell_market":
        P["sho"] = (0.02, 0.68); P["head"] = (0.04, 0.855)
        offer = 0.04 * a
        P["aR"] = ((0.20 + offer, 0.62), (0.34 + offer, 0.66 + 0.03 * b))  # offers veg out
        P["aL"] = ((-0.14, 0.54), (-0.05, 0.46))               # hand on counter
    elif action == "wait_sad":
        sway = 0.015 * a
        P["hip"] = (sway, 0.40); P["sho"] = (0.03 + sway, 0.63); P["head"] = (0.07 + sway, 0.76)
        P["lR"] = ((0.07, 0.20), (0.10, 0.02)); P["lL"] = ((-0.08, 0.20), (-0.13, 0.02))
        P["aR"] = ((0.13 + sway, 0.47), (0.11 + sway, 0.32))  # arms hang limp
        P["aL"] = ((-0.12 + sway, 0.47), (-0.14 + sway, 0.32))
    elif action == "celebrate":
        k = lift
        P["jump"] = 0.11 * k
        P["hip"] = (0.0, 0.42); P["sho"] = (0.0, 0.68); P["head"] = (0.0, 0.86)
        P["aR"] = ((0.20, 0.84 + 0.04 * b), (0.28, 1.00 + 0.05 * b))   # both arms V-up
        P["aL"] = ((-0.20, 0.84 - 0.04 * b), (-0.28, 1.00 - 0.05 * b))
        P["lR"] = ((0.16, 0.24), (0.22, 0.06 + 0.08 * k))      # legs split/kick in air
        P["lL"] = ((-0.16, 0.24), (-0.22, 0.02 + 0.10 * k))
    return P


# ---------------------------------------------------------------- drawing
def draw_character(d, x, y, h, mood, action, phase, shirt, pants, skin, hair,
                   flip=False, prop=None):
    if action not in ACTIONS:
        raise ValueError(f"unknown action {action!r}; expected one of {ACTIONS}")
    p = phase % 1.0
    s = -1.0 if flip else 1.0
    a = math.sin(2 * math.pi * p); b = math.cos(2 * math.pi * p)
    lift = (1 + a) / 2
    P = _pose(action, p)
    jump = P["jump"] * h
    shirt, pants, skin, hair = map(_rgb, (shirt, pants, skin, hair))

    def pt(q):
        return (x + s * q[0] * h, y - q[1] * h - jump)

    def limb(points, color, w):
        pts = [pt(q) for q in points]
        d.line(pts, fill=color, width=max(2, int(w * h)), joint="curve")
        r = w * h / 2
        for cx, cy in pts:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

    def box(q0, q1, fill, outline=None, w=2):
        (x0, y0), (x1, y1) = pt(q0), pt(q1)
        d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)],
                    fill=fill, outline=outline, width=w)

    def circ(q, r, fill, outline=None):
        cx, cy = pt(q); r *= h
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=outline)

    hip, sho, head = P["hip"], P["sho"], P["head"]
    shoL = (sho[0] - 0.105, sho[1] - 0.01); shoR = (sho[0] + 0.105, sho[1] - 0.01)
    hipL = (hip[0] - 0.065, hip[1]); hipR = (hip[0] + 0.065, hip[1])

    # ground shadow (shrinks when jumping)
    sw = 0.30 * h * (1 - 0.5 * P["jump"] * 4)
    d.ellipse([x - sw, y - 0.025 * h, x + sw, y + 0.025 * h], fill=(0, 0, 0, 60))

    # ---- back-stage props (behind body)
    if action == "study":  # stool
        box((-0.20, 0.30), (0.10, 0.26), (150, 105, 60), (90, 60, 30))
        box((-0.17, 0.26), (-0.12, 0.0), (120, 82, 45)); box((0.02, 0.26), (0.07, 0.0), (120, 82, 45))
    if action == "repair_roof":  # sloped roof plane + plank
        d.polygon([pt((-0.34, 0.00)), pt((0.40, 0.15)), pt((0.40, 0.05)), pt((-0.34, -0.09))],
                  fill=(176, 84, 62), outline=(120, 50, 36))
        for i in range(4):
            d.line([pt((-0.34 + i * 0.19, 0.00 + i * 0.038)), pt((-0.15 + i * 0.19, -0.09 + i * 0.038))],
                   fill=(140, 62, 44), width=max(2, int(0.012 * h)))
        d.polygon([pt((0.10, 0.24)), pt((0.42, 0.31)), pt((0.42, 0.25)), pt((0.10, 0.18))],
                  fill=(196, 150, 92), outline=(130, 95, 50))
    if action == "protest":  # placard on pole, gripped by back hand
        hx, hy = P["aL"][1]
        limb([(hx, hy - 0.18), (hx - 0.02, hy + 0.28)], (120, 85, 50), 0.028)
        box((hx - 0.24, hy + 0.46), (hx + 0.20, hy + 0.26), (250, 248, 235), (60, 60, 60), 3)
        for i, wd in enumerate((0.34, 0.26)):
            yy = hy + 0.40 - i * 0.08
            d.line([pt((hx - wd / 2, yy)), pt((hx + wd / 2, yy))],
                   fill=(200, 50, 45), width=max(3, int(0.035 * h)))

    # ---- back limbs (darker)
    limb([hipL, P["lL"][0], P["lL"][1]], _shade(pants, 0.78), 0.105)
    _shoe(d, pt(P["lL"][1]), h, s, _shade((70, 55, 45), 0.85))

    # ---- torso (shirt) — trapezoid hip->shoulder, follows lean
    d.polygon([pt((hip[0] - 0.115, hip[1] - 0.03)), pt((hip[0] + 0.115, hip[1] - 0.03)),
               pt((sho[0] + 0.135, sho[1] + 0.035)), pt((sho[0] - 0.135, sho[1] + 0.035))],
              fill=shirt)
    circ(sho, 0.125, shirt)  # rounded shoulders/chest
    d.line([pt((hip[0] - 0.115, hip[1] - 0.02)), pt((hip[0] + 0.115, hip[1] - 0.02))],
           fill=_shade(pants, 0.9), width=max(3, int(0.045 * h)))  # waistband

    limb([shoL, P["aL"][0]], _shade(shirt, 0.8), 0.095)   # back arm over torso edge
    limb([P["aL"][0], P["aL"][1]], _shade(skin, 0.88), 0.075)

    # ---- front leg
    limb([hipR, P["lR"][0], P["lR"][1]], pants, 0.11)
    _shoe(d, pt(P["lR"][1]), h, s, (70, 55, 45))

    # ---- head + face
    _head(d, pt(head), 0.16 * h, mood, skin, hair, s)

    # ---- front arm
    limb([shoR, P["aR"][0]], shirt, 0.10)
    limb([P["aR"][0], P["aR"][1]], skin, 0.08)

    # ---- front-stage props (in/over hands)
    handR, handL = P["aR"][1], P["aL"][1]
    if action == "walk_carry":
        _crate(d, pt, (0.24, 0.56 + 0.012 * b), 0.30, 0.24, h)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "queue":
        _paper(d, pt, (handR[0] + 0.03, handR[1] + 0.05), 0.11, 0.15, 0.15 * a)
        circ(handR, 0.042, skin)
    elif action == "point_promise":
        circ(handR, 0.045, skin)
        fx, fy = pt((handR[0] + 0.07, handR[1] + 0.045))  # pointing finger
        d.line([pt(handR), (fx, fy)], fill=skin, width=max(3, int(0.032 * h)))
        circ(handL, 0.042, _shade(skin, 0.88))
    elif action == "count_money":
        for i in range(4):  # fanned bills; top bill flicks with phase
            ang = -0.5 + i * 0.28 + (0.45 * a if i == 3 else 0)
            _bill(d, pt, (0.13, 0.52), ang, h)
        circ(handL, 0.042, _shade(skin, 0.88)); circ(handR, 0.042, skin)
    elif action == "load_crate":
        cy = 0.16 + 0.26 * lift
        _crate(d, pt, (0.27 - 0.04 * lift, cy + 0.10), 0.32, 0.26, h)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "dig":
        hx, hy = handR
        blade = (0.44 - 0.06 * lift, 0.03 + 0.10 * lift)
        limb([(hx + 0.05, hy + 0.07), blade], (140, 95, 55), 0.035)
        bx, by = pt(blade)
        d.polygon([(bx, by), (bx + s * 0.10 * h, by + 0.05 * h), (bx + s * 0.03 * h, by + 0.13 * h)],
                  fill=(150, 155, 160), outline=(90, 95, 100))
        for i in range(5):  # dirt clods fly when blade lifts
            circ((blade[0] + 0.05 + 0.03 * i, 0.05 + lift * (0.10 + 0.03 * ((i * 7) % 3))), 0.022,
                 (120, 85, 55))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "coblos":
        box((0.22, 0.50), (0.48, 0.10), (235, 235, 230), (90, 90, 90), 3)  # ballot box
        box((0.22, 0.50), (0.48, 0.42), (200, 45, 45))
        d.line([pt((0.29, 0.50)), pt((0.41, 0.50))], fill=(40, 40, 40),
               width=max(3, int(0.02 * h)))  # slot
        _paper(d, pt, (handR[0] + 0.02, handR[1] + 0.07), 0.12, 0.16, 0.0)
        _paper(d, pt, (handL[0] + 0.02, handL[1] + 0.04), 0.11, 0.14, -0.2)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "protest":
        circ(handR, 0.052, skin)  # fist
        circ(handL, 0.042, _shade(skin, 0.88))
    elif action == "run_mud":
        for foot in (P["lR"][1], P["lL"][1]):  # mud splashes kick up behind feet
            for i in range(4):
                circ((foot[0] - 0.03 - 0.022 * i, 0.03 + 0.035 * ((i + (1 if foot[0] > 0 else 0)) % 3)
                      + 0.04 * abs(a)), 0.02 + 0.008 * (i % 2), (110, 78, 48))
        circ(handR, 0.045, skin); circ(handL, 0.043, _shade(skin, 0.88))
    elif action == "eat_stand_walk":
        bx, by = pt((handL[0] + 0.07, handL[1] + 0.04))  # bowl
        d.pieslice([bx - 0.10 * h, by - 0.085 * h, bx + 0.10 * h, by + 0.085 * h],
                   0, 180, fill=(60, 130, 200), outline=(35, 80, 130))
        circ((handL[0] + 0.07, handL[1] + 0.055), 0.05, (250, 240, 210))  # rice mound
        d.line([pt(handR), pt((handR[0] + 0.09, handR[1] + 0.10))],
               fill=(160, 115, 65), width=max(2, int(0.016 * h)))  # skewer stick, angled out
        for i in range(3):
            circ((handR[0] + 0.045 + i * 0.028, handR[1] + 0.045 + i * 0.032), 0.032, (205, 110, 55))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "pack_veg":
        _crate(d, pt, (0.30, 0.16), 0.34, 0.28, h)
        for i in range(4):
            circ((0.20 + 0.07 * i, 0.31), 0.045, (80, 175, 80) if i % 2 else (240, 140, 50))
        circ((handR[0], handR[1] - 0.03), 0.05, (80, 175, 80))  # veg being packed
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "study":
        _book(d, pt, (0.17, 0.44), h, a)
        circ(handR, 0.04, skin); circ(handL, 0.038, _shade(skin, 0.88))
    elif action == "repair_roof":
        hx, hy = handR
        ang = -0.9 + 0.9 * lift  # hammer head arcs with the swing
        ex, ey = hx + 0.16 * math.cos(ang), hy + 0.16 * math.sin(ang) + 0.10
        limb([(hx, hy), (ex, ey)], (150, 105, 60), 0.032)
        cx, cy = pt((ex, ey))
        d.rectangle([cx - 0.055 * h, cy - 0.035 * h, cx + 0.055 * h, cy + 0.035 * h],
                    fill=(140, 145, 150), outline=(85, 90, 95))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "sell_market":
        box((-0.34, 0.44), (0.40, 0.40), (165, 115, 65), (105, 70, 38), 3)   # counter top
        box((-0.30, 0.40), (0.36, -0.03), (140, 95, 55), (105, 70, 38), 2)   # stall body
        for i, col in enumerate([(80, 175, 80), (240, 140, 50), (220, 60, 55), (250, 205, 60)]):
            for j in range(3):
                circ((-0.22 + i * 0.15 + (j % 2) * 0.05, 0.47 + (j // 2) * 0.06), 0.042, col)
        circ((handR[0] + 0.04, handR[1] + 0.02), 0.05, (80, 175, 80))  # offered veg
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))
    elif action == "wait_sad":
        circ(handR, 0.04, skin); circ(handL, 0.038, _shade(skin, 0.88))
        ex, ey = pt((head[0] + 0.09, head[1] - 0.05))  # tear drop falls with phase
        ty = ey + (0.05 + 0.14 * lift) * h
        d.polygon([(ex, ty - 0.035 * h), (ex - 0.02 * h, ty + 0.02 * h), (ex + 0.02 * h, ty + 0.02 * h)],
                  fill=(90, 170, 240))
    elif action == "celebrate":
        cols = [(235, 70, 70), (250, 200, 60), (70, 180, 90), (70, 140, 240), (200, 90, 220)]
        for i in range(14):  # confetti falls/twirls with phase
            fx = -0.38 + (i * 0.061) % 0.78
            fy = 1.13 - ((p + i * 0.13) % 1.0) * 0.42
            cx, cy = pt((fx, fy))
            d.rectangle([cx - 0.018 * h, cy - 0.008 * h, cx + 0.018 * h, cy + 0.008 * h],
                        fill=cols[i % len(cols)])
        circ(handR, 0.045, skin); circ(handL, 0.043, _shade(skin, 0.88))
    else:
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.88))

    if prop:
        _extra_prop(d, pt, prop, handR, h, a)


def _shoe(d, foot_px, h, s, color):
    fx, fy = foot_px
    d.rounded_rectangle([fx - 0.045 * h, fy - 0.035 * h, fx + s * 0.11 * h if s > 0 else fx + 0.045 * h,
                         fy + 0.02 * h], radius=0.02 * h, fill=color) if s > 0 else \
        d.rounded_rectangle([fx - 0.11 * h, fy - 0.035 * h, fx + 0.045 * h, fy + 0.02 * h],
                            radius=0.02 * h, fill=color)


def _head(d, c, r, mood, skin, hair, s):
    cx, cy = c
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=skin, outline=_shade(skin, 0.75), width=2)
    # ears
    for e in (-1, 1):
        d.ellipse([cx + e * r - r * 0.16, cy - r * 0.05, cx + e * r + r * 0.16, cy + r * 0.3],
                  fill=skin)
    # hair cap + fringe bumps
    d.pieslice([cx - r * 1.02, cy - r * 1.08, cx + r * 1.02, cy + r * 0.75], 180, 360, fill=hair)
    for i, fx in enumerate((-0.62, -0.22, 0.2, 0.6)):
        br = r * (0.34 if i % 2 else 0.27)
        d.ellipse([cx + fx * r - br, cy - r * 0.52 - br * 0.4, cx + fx * r + br, cy - r * 0.52 + br],
                  fill=hair)
    if _s2_face is not None:
        _m={'surprised':'shock','shout':'angry','neutral':'calm','celebrate':'laugh'}.get(mood,mood)
        try:
            _s2_face(d, cx, cy, r, _m, skin=skin, hair=hair)
            return
        except Exception:
            pass
    # face (own simple version; big eyes/mouth so mood reads small)
    ink = (45, 35, 30)
    ex, ey = r * 0.36, cy + r * 0.02
    if mood in ("tired", "sad"):
        for e in (-1, 1):
            d.arc([cx + e * ex - r * 0.16, ey - r * 0.10, cx + e * ex + r * 0.16, ey + r * 0.18],
                  15, 165, fill=ink, width=max(2, int(r * 0.09)))
    elif mood == "surprised":
        for e in (-1, 1):
            d.ellipse([cx + e * ex - r * 0.15, ey - r * 0.18, cx + e * ex + r * 0.15, ey + r * 0.18],
                      fill=(255, 255, 255), outline=ink, width=2)
            d.ellipse([cx + e * ex - r * 0.06, ey - r * 0.06, cx + e * ex + r * 0.06, ey + r * 0.06],
                      fill=ink)
    else:
        for e in (-1, 1):
            d.ellipse([cx + e * ex - r * 0.11, ey - r * 0.16, cx + e * ex + r * 0.11, ey + r * 0.16],
                      fill=ink)
            d.ellipse([cx + e * ex + r * 0.01, ey - r * 0.11, cx + e * ex + r * 0.07, ey - r * 0.04],
                      fill=(255, 255, 255))
    brow_y = ey - r * 0.34
    tilt = {"angry": 0.16, "sad": -0.14, "worried": -0.12, "surprised": -0.06}.get(mood, 0.02)
    for e in (-1, 1):
        d.line([(cx + e * ex - r * 0.18, brow_y + e * tilt * r * (1 if e < 0 else -1) * -1),
                (cx + e * ex + r * 0.18, brow_y - e * tilt * r * (1 if e < 0 else -1) * -1)],
               fill=ink, width=max(2, int(r * 0.09)))
    my = cy + r * 0.42
    if mood in ("happy", "proud", "celebrate"):
        d.pieslice([cx - r * 0.34, my - r * 0.30, cx + r * 0.34, my + r * 0.34], 15, 165, fill=(140, 60, 55))
        d.rectangle([cx - r * 0.30, my - r * 0.02, cx + r * 0.30, my + r * 0.10], fill=(255, 255, 255))
    elif mood in ("shout", "angry"):
        d.ellipse([cx - r * 0.20, my - r * 0.16, cx + r * 0.20, my + r * 0.30], fill=(140, 55, 50))
    elif mood == "surprised":
        d.ellipse([cx - r * 0.13, my - r * 0.10, cx + r * 0.13, my + r * 0.22], fill=(140, 55, 50))
    elif mood in ("sad", "worried", "tired"):
        d.arc([cx - r * 0.28, my + r * 0.02, cx + r * 0.28, my + r * 0.44], 200, 340,
              fill=ink, width=max(2, int(r * 0.09)))
    else:
        d.arc([cx - r * 0.26, my - r * 0.22, cx + r * 0.26, my + r * 0.22], 20, 160,
              fill=ink, width=max(2, int(r * 0.08)))
    for e in (-1, 1):  # cheeks
        d.ellipse([cx + e * r * 0.58 - r * 0.16, cy + r * 0.30, cx + e * r * 0.58 + r * 0.16,
                   cy + r * 0.52], fill=tuple(min(255, int(v * 0.92 + 30)) for v in skin))


def _crate(d, pt, centre, w, hh, h):
    cx, cy = centre
    x0, y0 = pt((cx - w / 2, cy + hh / 2)); x1, y1 = pt((cx + w / 2, cy - hh / 2))
    lo, hi = min(x0, x1), max(x0, x1)
    d.rectangle([lo, y0, hi, y1], fill=(178, 132, 78), outline=(110, 78, 42), width=3)
    for f in (0.33, 0.66):
        d.line([(lo, y0 + (y1 - y0) * f), (hi, y0 + (y1 - y0) * f)],
               fill=(140, 100, 55), width=max(2, int(0.014 * h)))
    d.line([(lo, y0), (hi, y1)], fill=(140, 100, 55), width=max(2, int(0.014 * h)))
    d.line([(hi, y0), (lo, y1)], fill=(140, 100, 55), width=max(2, int(0.014 * h)))


def _paper(d, pt, centre, w, hh, tilt):
    cx, cy = centre
    pts = []
    for dx, dy in ((-w / 2, hh / 2), (w / 2, hh / 2), (w / 2, -hh / 2), (-w / 2, -hh / 2)):
        pts.append(pt((cx + dx * math.cos(tilt) - dy * math.sin(tilt),
                       cy + dx * math.sin(tilt) + dy * math.cos(tilt))))
    d.polygon(pts, fill=(252, 252, 248), outline=(120, 120, 120))


def _bill(d, pt, base, ang, h):
    bx, by = base
    tip = (bx + 0.20 * math.sin(ang), by + 0.20 * math.cos(ang))
    side = (0.055 * math.cos(ang), -0.055 * math.sin(ang))
    pts = [pt((bx - side[0], by - side[1])), pt((bx + side[0], by + side[1])),
           pt((tip[0] + side[0], tip[1] + side[1])), pt((tip[0] - side[0], tip[1] - side[1]))]
    d.polygon(pts, fill=(105, 190, 120), outline=(55, 120, 70))


def _book(d, pt, centre, h, a):
    cx, cy = centre
    d.polygon([pt((cx - 0.20, cy + 0.10)), pt((cx, cy + 0.05)), pt((cx, cy - 0.13)),
               pt((cx - 0.20, cy - 0.08))], fill=(252, 250, 240), outline=(90, 90, 90))
    # right page lifts as it turns
    lift_px = 0.07 * max(0.0, a)
    d.polygon([pt((cx, cy + 0.05)), pt((cx + 0.20 - lift_px, cy + 0.10 + lift_px)),
               pt((cx + 0.20 - lift_px, cy - 0.08 + lift_px)), pt((cx, cy - 0.13))],
              fill=(245, 242, 228), outline=(90, 90, 90))
    d.polygon([pt((cx - 0.20, cy - 0.09)), pt((cx + 0.20, cy - 0.09)), pt((cx + 0.20, cy - 0.13)),
               pt((cx - 0.20, cy - 0.13))], fill=(165, 55, 55))
    for i in range(3):
        yy = cy + 0.02 - i * 0.05
        d.line([pt((cx - 0.16, yy)), pt((cx - 0.04, yy - 0.02))], fill=(160, 160, 160), width=2)
        d.line([pt((cx + 0.04, yy - 0.02)), pt((cx + 0.15, yy))], fill=(160, 160, 160), width=2)


def _extra_prop(d, pt, prop, hand, h, a):
    hx, hy = hand
    if prop == "crate":
        _crate(d, pt, (hx + 0.05, hy + 0.10), 0.26, 0.22, h)
    elif prop == "bag":
        x0, y0 = pt((hx - 0.09, hy)); x1, y1 = pt((hx + 0.09, hy - 0.22))
        d.rectangle([min(x0, x1), y0, max(x0, x1), y1], fill=(240, 200, 90), outline=(160, 125, 50), width=2)
        d.arc([min(x0, x1) + 4, y0 - 0.07 * h, max(x0, x1) - 4, y0 + 0.05 * h], 180, 360,
              fill=(160, 125, 50), width=3)
    elif prop == "book":
        _book(d, pt, (hx + 0.03, hy + 0.06), h, a)
    elif prop == "sign":
        d.line([pt((hx, hy - 0.15)), pt((hx, hy + 0.30))], fill=(120, 85, 50), width=max(3, int(0.03 * h)))
        x0, y0 = pt((hx - 0.20, hy + 0.52)); x1, y1 = pt((hx + 0.20, hy + 0.30))
        d.rectangle([min(x0, x1), y0, max(x0, x1), y1], fill=(250, 248, 235), outline=(60, 60, 60), width=3)
    elif prop == "money":
        for i in range(3):
            _bill(d, pt, (hx, hy), -0.4 + i * 0.35 + 0.2 * a, h)
    elif prop == "veg":
        cx, cy = pt((hx + 0.03, hy + 0.04)); r = 0.055 * h
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(80, 175, 80), outline=(45, 120, 45))
    elif prop == "hammer":
        ex, ey = hx + 0.15, hy + 0.13
        d.line([pt((hx, hy)), pt((ex, ey))], fill=(150, 105, 60), width=max(3, int(0.032 * h)))
        cx, cy = pt((ex, ey))
        d.rectangle([cx - 0.055 * h, cy - 0.035 * h, cx + 0.055 * h, cy + 0.035 * h],
                    fill=(140, 145, 150), outline=(85, 90, 95))
    elif prop == "shovel":
        d.line([pt((hx + 0.04, hy + 0.06)), pt((hx + 0.20, hy - 0.30))],
               fill=(140, 95, 55), width=max(3, int(0.035 * h)))
    elif prop == "paper":
        _paper(d, pt, (hx + 0.03, hy + 0.07), 0.12, 0.16, 0.15 * a)
    elif prop == "food":
        cx, cy = pt((hx + 0.03, hy + 0.05)); r = 0.05 * h
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(205, 110, 55), outline=(150, 75, 35))


# ---------------------------------------------------------------- sheet
_MOODS = {
    "walk_carry": "tired", "queue": "worried", "point_promise": "proud",
    "count_money": "happy", "load_crate": "tired", "dig": "neutral",
    "coblos": "happy", "protest": "shout", "run_mud": "worried",
    "eat_stand_walk": "happy", "pack_veg": "neutral", "study": "neutral",
    "repair_roof": "neutral", "sell_market": "happy", "wait_sad": "sad",
    "celebrate": "happy",
}
_SHIRTS = [(220, 70, 60), (60, 130, 220), (240, 180, 40), (70, 180, 110),
           (150, 90, 200), (240, 130, 50), (220, 60, 60), (60, 60, 70),
           (50, 170, 190), (235, 110, 160), (90, 160, 70), (80, 110, 220),
           (200, 120, 60), (60, 180, 140), (120, 130, 150), (250, 90, 90)]


def contact_sheet(path, cell_w=430, cell_h=330, cols=4):
    from PIL import Image, ImageDraw
    rows = math.ceil(len(ACTIONS) / cols)
    img = Image.new("RGB", (cols * cell_w, rows * cell_h), (238, 242, 235))
    d = ImageDraw.Draw(img, "RGBA")
    for i, action in enumerate(ACTIONS):
        cx, cy = (i % cols) * cell_w, (i // cols) * cell_h
        d.rectangle([cx + 4, cy + 4, cx + cell_w - 4, cy + cell_h - 4],
                    fill=(250, 252, 248), outline=(190, 198, 188), width=2)
        ground = cy + cell_h - 46
        d.line([(cx + 14, ground), (cx + cell_w - 14, ground)], fill=(170, 180, 165), width=3)
        for j, phase in enumerate((0.25, 0.75)):
            draw_character(d, cx + cell_w * (0.27 + 0.46 * j), ground, 225,
                           _MOODS[action], action, phase,
                           _SHIRTS[i], (70, 80, 120), (242, 195, 150), (55, 40, 30))
            d.text((cx + cell_w * (0.27 + 0.46 * j) - 16, ground + 8),
                   f"{phase:.2f}", fill=(90, 100, 90))
        d.text((cx + 14, cy + 10), f"{i + 1:02d} {action}", fill=(40, 48, 42))
    img.save(path)
    return path


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contact_sheet.png")
    print(contact_sheet(out))
