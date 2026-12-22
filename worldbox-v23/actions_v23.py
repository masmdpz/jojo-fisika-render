"""WorldBox Owo v23 (dari v22): +10 aksi baru anti-ulang peti,
kepala lebih besar (r=0.18h), standar tinggi NPC, POSE_PLAN_33
(aksi utama per baris: keluarga pegang-peti maks 2, >=12 aksi beda).

Koreksi mas: Wowo/Wiwi + NPC lihat ke depan — wajah DAN badan menghadap
kamera penonton. Jadi pose di sini simetris depan: kepala selalu di tengah
(dua mata + mulut dari expressions.draw_face), bahu/baju depan (kerah,
kancing tengah), dua kaki di bawah pinggul dengan sole menapak tanah
(y = titik tanah), sepatu menghadap penonton. ``flip`` TIDAK memutar badan
ke samping; flip hanya menukar sisi tangan aktif / prop (Wowo di kiri,
Wiwi di kanan, dua-duanya tetap menghadap kamera).

API (tidak berubah):
draw_character(d, x, y, h, mood, action, phase, shirt, pants, skin, hair,
               flip=False, prop=None)

x, y   : titik tanah di bawah tengah karakter; sole sepatu yang menapak
         persis di y (kecuali kaki yang sedang melangkah/lompat).
h      : tinggi berdiri px; diameter kepala selalu 0.32*h di semua aksi
         (ukuran konsisten, tidak menyusut saat membungkuk/duduk).
mood   : mood expressions.py (happy/laugh/proud/calm/worried/sad/angry/
         shock/tired/question/focus/awe) + alias lama
         (neutral/surprised/shout/celebrate).
action : salah satu ACTIONS (16 pose depan yang berbeda; phase
         menggerakkan lengan/kaki/prop, bukan bob badan generik).
phase  : 0..1
shirt/pants/skin/hair : RGB tuple atau '#rrggbb'
flip   : cerminkan sisi tangan aktif/prop saja, badan tetap depan.
prop   : prop tangan ekstra opsional: crate|bag|book|sign|money|veg|
         hammer|shovel|paper|food (di tangan aktif).
"""
import math
import os
import sys

try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from expressions_v23 import draw_face as _face
except Exception:  # pragma: no cover - expressions.py selalu ada di v22
    _face = None

ACTIONS = [
    "walk_carry", "queue", "point_promise", "count_money",
    "load_crate", "dig", "pilih_kebijakan", "protest",
    "run_mud", "eat_stand_walk", "pack_veg", "study",
    "repair_roof", "sell_market", "wait_sad", "celebrate",
    # v23 baru: pengganti pengulangan pegang-peti
    "wave_greet", "clap", "thumbs_up", "shrug", "cook_stir",
    "sweep", "plant_seed", "push_cart", "carry_shoulder", "read_paper",
]
CRATE_FAMILY = ("walk_carry", "load_crate", "pack_veg")  # pose pegang peti/karung depan

# Aksi utama per baris narasi (mood, action) — integrator scene pakai ini
# untuk aktor utama; aktor pendamping pilih aksi beda dari baris yang sama.
POSE_PLAN_33 = {
    1: ("proud", "pilih_kebijakan"), 2: ("happy", "wave_greet"),
    3: ("focus", "pilih_kebijakan"), 4: ("laugh", "celebrate"),
    5: ("focus", "dig"), 6: ("laugh", "queue"),
    7: ("proud", "carry_shoulder"), 8: ("shock", "count_money"),
    9: ("worried", "read_paper"), 10: ("tired", "queue"),
    11: ("happy", "thumbs_up"), 12: ("proud", "load_crate"),
    13: ("proud", "sell_market"), 14: ("awe", "plant_seed"),
    15: ("worried", "shrug"), 16: ("angry", "protest"),
    17: ("happy", "study"), 18: ("happy", "wave_greet"),
    19: ("proud", "clap"), 20: ("focus", "point_promise"),
    21: ("happy", "push_cart"), 22: ("worried", "cook_stir"),
    23: ("proud", "repair_roof"), 24: ("tired", "run_mud"),
    25: ("proud", "load_crate"), 26: ("focus", "sweep"),
    27: ("worried", "shrug"), 28: ("happy", "count_money"),
    29: ("tired", "read_paper"), 30: ("sad", "wait_sad"),
    31: ("happy", "sell_market"), 32: ("proud", "eat_stand_walk"),
    33: ("question", "point_promise"),
}

def audit_pose_plan(plan=POSE_PLAN_33):
    """Hitung pengulangan: peti <=2, aksi beda >=12, mood beda >=8."""
    from collections import Counter
    acts = Counter(a for _, a in plan.values())
    moods = Counter(m for m, _ in plan.values())
    crate = sum(acts[a] for a in CRATE_FAMILY)
    return {"lines": len(plan), "distinct_actions": len(acts),
            "crate_family": crate, "distinct_moods": len(moods),
            "actions": dict(acts), "moods": dict(moods),
            "pass": crate <= 2 and len(acts) >= 12 and len(moods) >= 8}

# Standar proporsi NPC (h pada kanvas 960x540; kepala selalu r=0.18h di
# semua aksi/usia -> wajah tidak menyusut, badan beda tinggi saja).
NPC_HEIGHTS = {"dewasa": 205, "pemimpin": 212, "ibu": 200, "nenek": 182,
               "remaja17": 198, "anak12": 168, "anak9": 150, "anak7": 138}
NPC_SKINS = [(255, 205, 160), (242, 195, 150), (224, 172, 128), (198, 145, 105)]
NPC_HAIRS = [(42, 32, 26), (25, 20, 18), (80, 58, 40), (150, 150, 155)]
NPC_SHIRTS = [(220, 70, 60), (60, 130, 220), (240, 180, 40), (70, 180, 110),
              (150, 90, 200), (240, 130, 50), (50, 170, 190), (235, 110, 160)]

def draw_npc(d, x, y, role, mood, action, phase, idx=0, flip=False, prop=None):
    """NPC proporsional konsisten: tinggi dari NPC_HEIGHTS (bukan angka
    bebas 150-215 campur), warna berputar deterministik dari idx."""
    h = NPC_HEIGHTS.get(role, 205)
    draw_character(d, x, y, h, mood, action, phase,
                   NPC_SHIRTS[idx % len(NPC_SHIRTS)], (70, 80, 120),
                   NPC_SKINS[idx % len(NPC_SKINS)],
                   NPC_HAIRS[idx % len(NPC_HAIRS)], flip=flip, prop=prop)
    return h

_MOOD_ALIAS = {"neutral": "calm", "surprised": "shock",
               "shout": "angry", "celebrate": "laugh"}


def _rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c[:3])


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in _rgb(c))


# ---------------------------------------------------------------- poses
# Koordinat satuan h, origin titik tanah tengah, +x = kanan layar,
# +y = ke atas. Badan DEPAN: kepala x~0, bahu +-0.155, pinggul +-0.075,
# kaki menapak di x~+-0.105 dengan ankle y=0.035 (sole persis di 0).
ANKLE = 0.035


def _base():
    return dict(
        hip=(0.0, 0.42), sho=(0.0, 0.67), head=(0.0, 0.845),
        aL=((-0.215, 0.52), (-0.20, 0.38)),   # (siku, tangan) kiri layar
        aR=((0.215, 0.52), (0.20, 0.38)),
        lL=((-0.095, 0.22), (-0.105, ANKLE)),  # (lutut, ankle)
        lR=((0.095, 0.22), (0.105, ANKLE)),
        jump=0.0,
    )


def _pose(action, p):
    a = math.sin(2 * math.pi * p)
    b = math.cos(2 * math.pi * p)
    lift = (1 + a) / 2            # 1 di phase .25, 0 di .75
    P = _base()

    def walk_front(stride_lift, arm_swing, bob=0.008):
        """Jalan menghadap kamera: kaki bergantian terangkat di bawah
        pinggulnya sendiri (tidak stride menyamping), satu kaki selalu
        menapak, lengan berayun kecil di sisi badan."""
        up_l, up_r = max(0.0, a), max(0.0, -a)
        P["hip"] = (0.006 * a, 0.42 + bob * abs(a))
        P["sho"] = (0.008 * a, 0.67 + bob * abs(a))
        P["head"] = (0.008 * a, 0.845 + bob * abs(a))
        P["lL"] = ((-0.095 + 0.012 * up_l, 0.22 + 0.055 * up_l),
                   (-0.105 + 0.015 * up_l, ANKLE + stride_lift * up_l))
        P["lR"] = ((0.095 - 0.012 * up_r, 0.22 + 0.055 * up_r),
                   (0.105 - 0.015 * up_r, ANKLE + stride_lift * up_r))
        P["aL"] = ((-0.215, 0.52), (-0.20 - 0.01 * a, 0.38 + arm_swing * a))
        P["aR"] = ((0.215, 0.52), (0.20 + 0.01 * a, 0.38 - arm_swing * a))

    if action == "walk_carry":
        walk_front(0.055, 0.0)
        bob = 0.008 * b
        # dua tangan memegang sisi bawah karung/krat di depan perut
        P["aL"] = ((-0.215, 0.52), (-0.155, 0.40 + bob))
        P["aR"] = ((0.215, 0.52), (0.155, 0.40 + bob))
    elif action == "queue":
        tap = max(0.0, a)
        P["lR"] = ((0.095, 0.22), (0.115, ANKLE + 0.045 * tap))  # kaki mengetuk
        P["aR"] = ((0.215, 0.54), (0.17, 0.52 + 0.10 * lift))    # angkat tiket cek
        P["aL"] = ((-0.22, 0.52), (-0.145, 0.43))                # tangan di pinggang
    elif action == "point_promise":
        P["lL"] = ((-0.10, 0.22), (-0.12, ANKLE))
        P["lR"] = ((0.10, 0.22), (0.12, ANKLE))
        jab = 0.025 * a
        P["aR"] = ((0.225, 0.78), (0.20, 0.94 + jab))            # tunjuk ke atas
        P["aL"] = ((-0.20, 0.53), (-0.035, 0.585))               # tangan di dada
    elif action == "count_money":
        P["head"] = (0.0, 0.835)
        P["aL"] = ((-0.20, 0.52), (-0.075, 0.50))                # pegang tumpukan
        P["aR"] = ((0.20, 0.53), (0.085 + 0.02 * a, 0.54 + 0.018 * b))  # kibas uang
    elif action == "load_crate":
        # membungkuk sedikit saja: kepala tetap depan & ukuran sama,
        # krat di tengah depan, dua tangan di sisi krat
        k = lift
        P["hip"] = (0.0, 0.40 + 0.02 * k)
        P["sho"] = (0.0, 0.635 + 0.035 * k)
        P["head"] = (0.0, 0.80 + 0.045 * k)
        P["lL"] = ((-0.105, 0.21), (-0.125, ANKLE))
        P["lR"] = ((0.105, 0.21), (0.125, ANKLE))
        cy = 0.20 + 0.17 * k
        P["aL"] = ((-0.215, 0.47 + 0.05 * k), (-0.175, cy))
        P["aR"] = ((0.215, 0.47 + 0.05 * k), (0.175, cy))
    elif action == "dig":
        k = lift
        P["sho"] = (0.0, 0.655 + 0.015 * k)
        P["head"] = (0.0, 0.825 + 0.02 * k)
        P["lL"] = ((-0.105, 0.21), (-0.13, ANKLE))
        P["lR"] = ((0.105, 0.21), (0.13, ANKLE))
        # dua tangan di gagang cangkul diagonal di depan badan
        P["aR"] = ((0.215, 0.55), (0.10, 0.56 + 0.07 * k))
        P["aL"] = ((-0.20, 0.50), (-0.015, 0.42 + 0.07 * k))
    elif action == "pilih_kebijakan":
        k = lift
        P["aR"] = ((0.225, 0.60), (0.295, 0.60 - 0.10 * k))      # menunjuk papan kebijakan di samping
        P["aL"] = ((-0.215, 0.52), (-0.17, 0.44))                # tangan mempersembahkan
    elif action == "protest":
        stamp = max(0.0, a)
        P["lR"] = ((0.10, 0.22), (0.12, ANKLE + 0.05 * stamp))   # hentak kaki
        P["aR"] = ((0.225, 0.80), (0.21, 0.96 + 0.05 * a))       # kepalan naik-turun
        P["aL"] = ((-0.225, 0.58), (-0.24, 0.70))                # pegang tiang papan
    elif action == "run_mud":
        # lari ke arah kamera: lutut bergantian naik, siku menekuk memompa
        up_l, up_r = max(0.0, a), max(0.0, -a)
        P["hip"] = (0.008 * a, 0.435 + 0.012 * abs(a))
        P["sho"] = (0.010 * a, 0.68 + 0.012 * abs(a))
        P["head"] = (0.010 * a, 0.855 + 0.012 * abs(a))
        P["lL"] = ((-0.10, 0.24 + 0.09 * up_l), (-0.11, ANKLE + 0.13 * up_l))
        P["lR"] = ((0.10, 0.24 + 0.09 * up_r), (0.11, ANKLE + 0.13 * up_r))
        P["aL"] = ((-0.23, 0.54), (-0.16, 0.60 + 0.05 * a))
        P["aR"] = ((0.23, 0.54), (0.16, 0.60 - 0.05 * a))
    elif action == "eat_stand_walk":
        walk_front(0.05, 0.0)
        k = lift
        P["aL"] = ((-0.21, 0.52), (-0.10, 0.50))                 # mangkok stabil
        P["aR"] = ((0.21, 0.55), (0.10 - 0.045 * k, 0.58 + 0.13 * k))  # sate ke mulut
        P["head"] = (0.0, 0.845 - 0.01 * k)
    elif action == "pack_veg":
        k = lift
        P["sho"] = (0.0, 0.645)
        P["head"] = (0.0, 0.815)
        P["lL"] = ((-0.105, 0.21), (-0.125, ANKLE))
        P["lR"] = ((0.105, 0.21), (0.125, ANKLE))
        P["aR"] = ((0.22, 0.52), (0.13, 0.50 - 0.20 * k))        # masukkan sayur ke krat
        P["aL"] = ((-0.215, 0.50), (-0.17, 0.34))                # pegang bibir krat
    elif action == "study":
        # duduk menghadap kamera: paha ke depan, betis tegak, kaki menapak
        P["hip"] = (0.0, 0.32); P["sho"] = (0.0, 0.57); P["head"] = (0.0, 0.745)
        P["lL"] = ((-0.145, 0.30), (-0.145, ANKLE))
        P["lR"] = ((0.145, 0.30), (0.145, ANKLE))
        P["aL"] = ((-0.20, 0.46), (-0.09, 0.42))
        P["aR"] = ((0.20, 0.46), (0.10 + 0.02 * a, 0.43 + 0.015 * b))  # balik halaman
    elif action == "repair_roof":
        # berlutut menghadap kamera di atas bidang atap depan
        k = lift
        P["hip"] = (0.0, 0.34); P["sho"] = (0.0, 0.59); P["head"] = (0.0, 0.765)
        P["lL"] = ((-0.13, 0.10), (-0.16, 0.045))                # lutut kiri di atap
        P["lR"] = ((0.14, 0.26), (0.15, 0.045))                  # kaki kanan menapak atap
        P["aR"] = ((0.225, 0.68 + 0.06 * k), (0.20, 0.84 + 0.10 * k))  # ayun palu
        P["aL"] = ((-0.21, 0.48), (-0.13, 0.34))                 # pegang papan/paku
    elif action == "sell_market":
        offer = 0.02 * a
        P["aR"] = ((0.225, 0.58), (0.26 + offer, 0.62 + 0.02 * b))  # tawarkan sayur
        P["aL"] = ((-0.22, 0.52), (-0.20, 0.47))                 # tangan di meja lapak
    elif action == "wait_sad":
        sway = 0.008 * a
        P["hip"] = (sway, 0.41); P["sho"] = (sway, 0.645); P["head"] = (sway, 0.815)
        P["aL"] = ((-0.205, 0.50), (-0.19, 0.35))                # lengan lemas di sisi
        P["aR"] = ((0.205, 0.50), (0.19, 0.35))
    elif action == "celebrate":
        k = lift
        P["jump"] = 0.085 * k
        P["aL"] = ((-0.225, 0.82), (-0.27, 0.98 + 0.03 * b))     # dua lengan V ke atas
        P["aR"] = ((0.225, 0.82), (0.27, 0.98 - 0.03 * b))
        P["lL"] = ((-0.11, 0.23), (-0.14, ANKLE + 0.05 * k))     # kaki menekuk saat lompat
        P["lR"] = ((0.11, 0.23), (0.14, ANKLE + 0.05 * k))
    elif action == "wave_greet":
        P["aR"] = ((0.23, 0.80), (0.24 + 0.07 * a, 0.97))        # lambaian lebar
        P["aL"] = ((-0.22, 0.52), (-0.145, 0.43))                # tangan di pinggang
    elif action == "clap":
        gap = 0.05 + 0.075 * abs(a)
        P["aL"] = ((-0.22, 0.56), (-gap, 0.66 + 0.02 * b))
        P["aR"] = ((0.22, 0.56), (gap, 0.66 + 0.02 * b))         # tepuk di depan dada
    elif action == "thumbs_up":
        P["lL"] = ((-0.10, 0.22), (-0.13, ANKLE)); P["lR"] = ((0.10, 0.22), (0.13, ANKLE))
        P["aR"] = ((0.24, 0.54), (0.25, 0.66 + 0.015 * a))       # jempol ke penonton
        P["aL"] = ((-0.22, 0.52), (-0.145, 0.43))
    elif action == "shrug":
        P["sho"] = (0.0, 0.695); P["head"] = (0.02 * a, 0.85)    # bahu terangkat
        P["aL"] = ((-0.26, 0.58), (-0.30, 0.72 + 0.02 * a))      # dua telapak ke atas
        P["aR"] = ((0.26, 0.58), (0.30, 0.72 + 0.02 * a))
    elif action == "cook_stir":
        P["aR"] = ((0.22, 0.56), (0.10 + 0.05 * b, 0.55 + 0.035 * a))  # aduk melingkar
        P["aL"] = ((-0.22, 0.52), (-0.16, 0.46))                 # pegang gagang panci
    elif action == "sweep":
        sway = 0.06 * a
        P["hip"] = (sway * 0.4, 0.415); P["sho"] = (sway * 0.6, 0.655)
        P["head"] = (sway * 0.6, 0.83)
        P["aR"] = ((0.22, 0.56), (0.12 + sway, 0.58))
        P["aL"] = ((-0.20, 0.50), (-0.02 + sway, 0.42))          # dua tangan di gagang sapu
    elif action == "plant_seed":
        P["hip"] = (0.0, 0.36); P["sho"] = (0.0, 0.60); P["head"] = (0.0, 0.775)
        P["lL"] = ((-0.14, 0.10), (-0.17, 0.045))                # lutut kiri di tanah
        P["lR"] = ((0.14, 0.26), (0.15, ANKLE))
        P["aR"] = ((0.22, 0.50), (0.16, 0.16 + 0.10 * lift))     # tanam benih ke tanah
        P["aL"] = ((-0.21, 0.50), (-0.13, 0.40))                 # kantong benih
    elif action == "push_cart":
        walk_front(0.05, 0.0)
        P["sho"] = (0.0, 0.66); P["head"] = (0.0, 0.835)
        P["aL"] = ((-0.22, 0.56), (-0.17, 0.52 + 0.01 * a))      # dorong gagang gerobak
        P["aR"] = ((0.22, 0.56), (0.17, 0.52 - 0.01 * a))
    elif action == "carry_shoulder":
        walk_front(0.055, 0.03)
        P["head"] = (-0.02, 0.845)
        P["aR"] = ((0.24, 0.72), (0.20, 0.88))                   # tahan karung di bahu kanan
        P["aL"] = ((-0.215, 0.52), (-0.20 - 0.02 * a, 0.38 + 0.04 * a))  # lengan bebas berayun
    elif action == "read_paper":
        P["head"] = (0.0, 0.83)
        P["aL"] = ((-0.21, 0.53), (-0.13, 0.52))
        P["aR"] = ((0.21, 0.53), (0.13, 0.52 + 0.01 * a))        # pegang kertas/map dua tangan
    return P


# ---------------------------------------------------------------- drawing
def draw_character(d, x, y, h, mood, action, phase, shirt, pants, skin, hair,
                   flip=False, prop=None):
    if action not in ACTIONS:
        raise ValueError(f"unknown action {action!r}; expected one of {ACTIONS}")
    p = phase % 1.0
    s = -1.0 if flip else 1.0     # cermin sisi tangan aktif saja; badan tetap depan
    a = math.sin(2 * math.pi * p); b = math.cos(2 * math.pi * p)
    lift = (1 + a) / 2
    P = _pose(action, p)
    jump = P["jump"] * h
    shirt, pants, skin, hair = map(_rgb, (shirt, pants, skin, hair))
    mood = _MOOD_ALIAS.get(mood, mood)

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
    shoL = (sho[0] - 0.155, sho[1] - 0.015)
    shoR = (sho[0] + 0.155, sho[1] - 0.015)
    hipL = (hip[0] - 0.075, hip[1])
    hipR = (hip[0] + 0.075, hip[1])

    # bayangan tanah (mengecil saat lompat; kaki menapak tepat di atasnya)
    sw = 0.21 * h * (1 - 0.45 * P["jump"] * 4)
    d.ellipse([x - sw, y - 0.022 * h, x + sw, y + 0.022 * h], fill=(0, 0, 0, 55))

    # ---- prop belakang badan
    if action == "study":  # bangku di belakang, kaki tetap terlihat menapak
        box((-0.21, 0.325), (0.21, 0.285), (150, 105, 60), (90, 60, 30))
        box((-0.19, 0.285), (-0.145, 0.0), (120, 82, 45))
        box((0.145, 0.285), (0.19, 0.0), (120, 82, 45))
    if action == "repair_roof":  # bidang atap di depan bawah, lutut/kaki di atasnya
        d.polygon([pt((-0.36, 0.055)), pt((0.36, 0.055)), pt((0.42, -0.02)), pt((-0.42, -0.02))],
                  fill=(176, 84, 62), outline=(120, 50, 36))
        for i in range(5):
            d.line([pt((-0.36 + i * 0.18, 0.055)), pt((-0.42 + i * 0.21, -0.02))],
                   fill=(140, 62, 44), width=max(2, int(0.011 * h)))
        d.polygon([pt((-0.24, 0.30)), pt((0.02, 0.30)), pt((0.02, 0.24)), pt((-0.24, 0.24))],
                  fill=(196, 150, 92), outline=(130, 95, 50))  # papan yang dipaku
    if action == "protest":  # papan di samping kepala, tidak menutupi wajah
        hx, hy = P["aL"][1]
        limb([(hx, hy - 0.22), (hx, hy + 0.30)], (120, 85, 50), 0.026)
        box((hx - 0.21, hy + 0.52), (hx + 0.21, hy + 0.30), (250, 248, 235), (60, 60, 60), 3)
        for i, wd in enumerate((0.32, 0.24)):
            yy = hy + 0.455 - i * 0.085
            d.line([pt((hx - wd / 2, yy)), pt((hx + wd / 2, yy))],
                   fill=(200, 50, 45), width=max(3, int(0.032 * h)))

    # ---- kaki depan (dua-duanya, simetris) + sepatu menghadap penonton
    limb([hipL, P["lL"][0], P["lL"][1]], _shade(pants, 0.88), 0.105)
    limb([hipR, P["lR"][0], P["lR"][1]], pants, 0.105)
    _shoe(d, pt(P["lL"][1]), h, _shade((70, 55, 45), 0.85))
    _shoe(d, pt(P["lR"][1]), h, (70, 55, 45))

    # ---- leher + torso DEPAN (bahu lebar simetris, kerah, kancing tengah)
    box((sho[0] - 0.045, sho[1] + 0.075), (sho[0] + 0.045, sho[1] - 0.02), skin)
    d.polygon([pt((hip[0] - 0.13, hip[1] - 0.035)), pt((hip[0] + 0.13, hip[1] - 0.035)),
               pt((sho[0] + 0.165, sho[1] + 0.03)), pt((sho[0] - 0.165, sho[1] + 0.03))],
              fill=shirt, outline=_shade(shirt, 0.62))
    circ(shoL, 0.072, shirt)   # bahu bulat kiri-kanan sama
    circ(shoR, 0.072, shirt)
    # kerah V + garis kancing tengah + saku: penanda dada menghadap kamera
    d.polygon([pt((sho[0] - 0.055, sho[1] + 0.045)), pt((sho[0] + 0.055, sho[1] + 0.045)),
               pt((sho[0], sho[1] - 0.045))], fill=_shade(shirt, 0.78))
    d.line([pt((sho[0], sho[1] - 0.04)), pt((hip[0], hip[1] - 0.03))],
           fill=_shade(shirt, 0.7), width=max(2, int(0.012 * h)))
    for i in range(3):
        circ((sho[0], sho[1] - 0.10 - i * 0.075), 0.011, _shade(shirt, 0.55))
    box((sho[0] + 0.065, sho[1] - 0.075), (sho[0] + 0.125, sho[1] - 0.145),
        _shade(shirt, 0.88), _shade(shirt, 0.65), 2)
    d.line([pt((hip[0] - 0.13, hip[1] - 0.025)), pt((hip[0] + 0.13, hip[1] - 0.025))],
           fill=_shade(pants, 0.9), width=max(3, int(0.04 * h)))  # ikat pinggang

    # ---- lengan dua sisi (lengan baju + lengan bawah kulit)
    limb([shoL, P["aL"][0]], _shade(shirt, 0.85), 0.095)
    limb([P["aL"][0], P["aL"][1]], _shade(skin, 0.92), 0.072)
    limb([shoR, P["aR"][0]], shirt, 0.095)
    limb([P["aR"][0], P["aR"][1]], skin, 0.072)

    # ---- kepala DEPAN di tengah, ukuran sama di semua aksi
    _head(d, pt((head[0], head[1] - 0.012)), 0.18 * h, mood, skin, hair)  # wajah besar v23

    # ---- prop depan (di depan badan, tangan menggenggam di atasnya)
    handR, handL = P["aR"][1], P["aL"][1]
    if action == "walk_carry":
        _crate(d, pt, (0.0, 0.50 + 0.008 * b), 0.34, 0.25, h)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "queue":
        _paper(d, pt, (handR[0] + 0.01, handR[1] + 0.07), 0.11, 0.15, 0.12 * a)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "point_promise":
        circ(handR, 0.044, skin)
        d.line([pt(handR), pt((handR[0], handR[1] + 0.085))],
               fill=skin, width=max(3, int(0.03 * h)))  # jari telunjuk ke atas
        circ(handL, 0.042, _shade(skin, 0.92))
    elif action == "count_money":
        for i in range(4):  # kipas uang di tengah dada
            ang = -0.55 + i * 0.36 + (0.4 * a if i == 3 else 0)
            _bill(d, pt, (0.0, 0.50), ang, h)
        circ(handL, 0.042, _shade(skin, 0.92)); circ(handR, 0.042, skin)
    elif action == "load_crate":
        cy = 0.20 + 0.17 * lift
        _crate(d, pt, (0.0, cy + 0.02), 0.36, 0.27, h)
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "dig":
        k = lift
        blade = (0.17, 0.045 + 0.05 * k)   # mata cangkul menyentuh tanah depan
        limb([(handR[0] + 0.02, handR[1] + 0.06), blade], (140, 95, 55), 0.034)
        bx, by = pt(blade)
        d.polygon([(bx - 0.055 * h, by - 0.02 * h), (bx + 0.055 * h, by - 0.02 * h),
                   (bx + 0.03 * h, by + 0.11 * h), (bx - 0.03 * h, by + 0.11 * h)],
                  fill=(150, 155, 160), outline=(90, 95, 100))
        for i in range(5):  # gumpalan tanah beterbangan saat cangkul terangkat
            circ((blade[0] + 0.04 + 0.035 * i, 0.04 + k * (0.08 + 0.03 * ((i * 7) % 3))),
                 0.02, (120, 85, 55))
        circ((0.20, 0.025), 0.045, (120, 85, 55))  # gundukan tanah di kaki
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "pilih_kebijakan":
        # papan kebijakan di samping: tiang + papan janji
        box((0.30, 0.42), (0.34, 0.0), (120, 85, 50))
        box((0.16, 0.78), (0.48, 0.44), (250, 246, 230), (90, 70, 40), 3)
        for _i in range(3):
            _yy=0.70-_i*0.09
            d.line([pt((0.20,_yy)),pt((0.44,_yy))],fill=(90,90,90),width=max(2,int(0.015*h)))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "protest":
        circ(handR, 0.052, skin)  # kepalan
        circ(handL, 0.042, _shade(skin, 0.92))
    elif action == "run_mud":
        for foot in (P["lR"][1], P["lL"][1]):  # cipratan lumpur di sekitar kaki
            for i in range(4):
                circ((foot[0] + (0.05 + 0.03 * i) * (1 if foot[0] > 0 else -1),
                      0.03 + 0.035 * ((i + (1 if foot[0] > 0 else 0)) % 3) + 0.03 * abs(a)),
                     0.018 + 0.008 * (i % 2), (110, 78, 48))
        circ(handR, 0.045, skin); circ(handL, 0.043, _shade(skin, 0.92))
    elif action == "eat_stand_walk":
        bx, by = pt((-0.02, 0.52))  # mangkok di tengah depan
        d.pieslice([bx - 0.105 * h, by - 0.085 * h, bx + 0.105 * h, by + 0.085 * h],
                   0, 180, fill=(60, 130, 200), outline=(35, 80, 130))
        circ((-0.02, 0.545), 0.05, (250, 240, 210))  # nasi
        d.line([pt(handR), pt((handR[0] + 0.055, handR[1] + 0.085))],
               fill=(160, 115, 65), width=max(2, int(0.016 * h)))  # tusuk sate
        for i in range(3):
            circ((handR[0] + 0.02 + i * 0.02, handR[1] + 0.035 + i * 0.03), 0.03, (205, 110, 55))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "pack_veg":
        _crate(d, pt, (0.0, 0.17), 0.38, 0.28, h)
        for i in range(4):
            circ((-0.13 + 0.085 * i, 0.325), 0.045, (80, 175, 80) if i % 2 else (240, 140, 50))
        circ((handR[0], handR[1] - 0.02), 0.05, (80, 175, 80))  # sayur yang dimasukkan
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "study":
        _book(d, pt, (0.0, 0.45), h, a)
        circ(handR, 0.04, skin); circ(handL, 0.038, _shade(skin, 0.92))
    elif action == "repair_roof":
        k = lift
        ang = 0.5 + 0.7 * k  # kepala palu berayun di samping kepala
        ex, ey = handR[0] + 0.13 * math.sin(ang), handR[1] + 0.13 * math.cos(ang)
        limb([handR, (ex, ey)], (150, 105, 60), 0.032)
        cx, cy = pt((ex, ey))
        d.rectangle([cx - 0.055 * h, cy - 0.035 * h, cx + 0.055 * h, cy + 0.035 * h],
                    fill=(140, 145, 150), outline=(85, 90, 95))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "sell_market":
        # meja lapak depan dengan ruang terbuka di bawah: kaki tetap menapak terlihat
        box((-0.36, 0.46), (0.36, 0.41), (165, 115, 65), (105, 70, 38), 3)
        box((-0.36, 0.41), (-0.29, 0.0), (140, 95, 55), (105, 70, 38), 2)
        box((0.29, 0.41), (0.36, 0.0), (140, 95, 55), (105, 70, 38), 2)
        for i, col in enumerate([(80, 175, 80), (240, 140, 50), (220, 60, 55), (250, 205, 60)]):
            for j in range(3):
                circ((-0.27 + i * 0.17 + (j % 2) * 0.05, 0.49 + (j // 2) * 0.055), 0.04, col)
        circ((handR[0] + 0.03, handR[1] + 0.03), 0.05, (80, 175, 80))  # sayur ditawarkan
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "wait_sad":
        circ(handR, 0.04, skin); circ(handL, 0.038, _shade(skin, 0.92))
        ex, ey = pt((head[0] + 0.085, head[1] - 0.06))  # air mata jatuh
        ty = ey + (0.04 + 0.13 * lift) * h
        d.polygon([(ex, ty - 0.035 * h), (ex - 0.02 * h, ty + 0.02 * h),
                   (ex + 0.02 * h, ty + 0.02 * h)], fill=(90, 170, 240))
    elif action == "celebrate":
        cols = [(235, 70, 70), (250, 200, 60), (70, 180, 90), (70, 140, 240), (200, 90, 220)]
        for i in range(14):
            fx = -0.38 + (i * 0.061) % 0.78
            fy = 1.13 - ((p + i * 0.13) % 1.0) * 0.42
            cx, cy = pt((fx, fy))
            d.rectangle([cx - 0.018 * h, cy - 0.008 * h, cx + 0.018 * h, cy + 0.008 * h],
                        fill=cols[i % len(cols)])
        circ(handR, 0.045, skin); circ(handL, 0.043, _shade(skin, 0.92))
    elif action == "wave_greet":
        circ(handR, 0.048, skin)
        for dx in (-0.03, 0.0, 0.03):  # jari terbuka
            d.line([pt(handR), pt((handR[0] + dx, handR[1] + 0.075))],
                   fill=skin, width=max(3, int(0.022 * h)))
        circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "clap":
        circ(handR, 0.05, skin); circ(handL, 0.048, _shade(skin, 0.92))
        for ang in (-0.7, 0.0, 0.7):  # garis tepuk
            circ((0.13 * math.sin(ang), 0.78 + 0.05 * math.cos(ang)), 0.016, (250, 190, 60))
    elif action == "thumbs_up":
        circ(handR, 0.052, skin)
        d.line([pt(handR), pt((handR[0], handR[1] + 0.13))],
               fill=skin, width=max(5, int(0.055 * h)))  # jempol tegak besar
        circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "shrug":
        circ(handR, 0.05, skin); circ(handL, 0.048, _shade(skin, 0.92))
    elif action == "cook_stir":
        bx, by = pt((0.0, 0.40))  # panci besar di depan, uap naik
        d.rounded_rectangle([bx - 0.19 * h, by - 0.06 * h, bx + 0.19 * h, by + 0.14 * h],
                            radius=int(0.04 * h), fill=(90, 95, 105), outline=(55, 60, 70), width=3)
        d.ellipse([bx - 0.19 * h, by - 0.09 * h, bx + 0.19 * h, by - 0.02 * h],
                  fill=(240, 200, 130), outline=(160, 120, 70))
        d.line([pt(handR), pt((0.02, 0.44))], fill=(150, 105, 60), width=max(3, int(0.03 * h)))
        for i in range(3):
            sx = -0.09 + i * 0.09
            _x0, _y1 = pt((sx - 0.035, 0.52)); _x1, _y0 = pt((sx + 0.035, 0.60 + 0.03 * lift))
            d.arc([min(_x0, _x1), min(_y0, _y1), max(_x0, _x1), max(_y0, _y1)], 180, 360,
                  fill=(200, 215, 225), width=max(3, int(0.02 * h)))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "sweep":
        sway = 0.06 * a
        limb([handR, (0.24 + sway, 0.06)], (150, 105, 60), 0.032)  # gagang sapu
        for i in range(6):  # bulu sapu menyentuh tanah
            d.line([pt((0.24 + sway, 0.10)), pt((0.13 + i * 0.045 + sway, 0.005))],
                   fill=(215, 180, 90), width=max(3, int(0.02 * h)))
        circ((0.38 + sway, 0.025), 0.04, (170, 150, 110))  # tumpukan sampah
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "plant_seed":
        circ((0.16, 0.02), 0.07, (110, 80, 52))  # gundukan tanah
        d.line([pt((0.16, 0.05)), pt((0.16, 0.16 + 0.05 * lift))],
               fill=(60, 160, 70), width=max(3, int(0.025 * h)))  # tunas tumbuh
        circ((0.12, 0.17 + 0.05 * lift), 0.035, (80, 190, 90))
        circ((0.20, 0.17 + 0.05 * lift), 0.035, (80, 190, 90))
        _bx, _by = pt((-0.16, 0.30))  # kantong benih kain (bukan peti)
        d.ellipse([_bx - 0.075 * h, _by - 0.09 * h, _bx + 0.075 * h, _by + 0.09 * h],
                  fill=(222, 196, 140), outline=(160, 132, 84), width=3)
        d.polygon([pt((-0.19, 0.38)), pt((-0.13, 0.38)), pt((-0.16, 0.44))],
                  fill=(200, 170, 115), outline=(160, 132, 84))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "push_cart":
        box((-0.34, 0.36), (0.34, 0.14), (165, 115, 65), (105, 70, 38), 3)  # bak gerobak
        for i, col in enumerate([(80, 175, 80), (240, 140, 50), (220, 60, 55)]):
            circ((-0.18 + i * 0.18, 0.40), 0.065, col)  # muatan sayur
        for wx in (-0.24, 0.24):
            circ((wx, 0.075), 0.075, (60, 55, 50)); circ((wx, 0.075), 0.03, (170, 170, 175))
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "carry_shoulder":
        _sb = 0.008 * b  # karung kain melorot di bahu, bukan peti di depan perut
        d.rounded_rectangle([pt((0.13, 0.98 + _sb))[0], pt((0.13, 0.98 + _sb))[1],
                             pt((0.42, 0.66 + _sb))[0], pt((0.42, 0.66 + _sb))[1]],
                            radius=int(0.09 * h), fill=(222, 196, 140),
                            outline=(160, 132, 84), width=3)
        d.polygon([pt((0.22, 0.98 + _sb)), pt((0.33, 0.98 + _sb)),
                   pt((0.275, 1.06 + _sb))], fill=(200, 170, 115),
                  outline=(160, 132, 84))  # simpul karung di atas
        d.line([pt((0.16, 0.82 + _sb)), pt((0.39, 0.82 + _sb))],
               fill=(190, 160, 105), width=max(2, int(0.016 * h)))  # jahitan
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))
    elif action == "read_paper":
        _paper(d, pt, (0.0, 0.56), 0.30, 0.34, 0.03 * a)
        for i in range(4):
            yy = 0.66 - i * 0.07
            d.line([pt((-0.11, yy)), pt((0.11, yy))], fill=(150, 150, 155),
                   width=max(2, int(0.014 * h)))
        circ(handR, 0.04, skin); circ(handL, 0.038, _shade(skin, 0.92))
    else:
        circ(handR, 0.042, skin); circ(handL, 0.04, _shade(skin, 0.92))

    if prop:
        _extra_prop(d, pt, prop, handR, h, a)


def _shoe(d, ankle_px, h, color):
    """Sepatu menghadap penonton: simetris, sole persis di ankle_y+0.035h
    (= titik tanah y untuk kaki yang menapak)."""
    fx, fy = ankle_px
    d.rounded_rectangle([fx - 0.058 * h, fy - 0.018 * h, fx + 0.058 * h, fy + 0.035 * h],
                        radius=0.014 * h, fill=color)
    d.ellipse([fx - 0.058 * h, fy + 0.002 * h, fx + 0.058 * h, fy + 0.035 * h],
              fill=_shade(color, 1.25))          # ujung sepatu (toe cap) ke penonton
    d.line([(fx - 0.058 * h, fy + 0.03 * h), (fx + 0.058 * h, fy + 0.03 * h)],
           fill=_shade(color, 0.6), width=max(2, int(0.012 * h)))  # sole


def _head(d, c, r, mood, skin, hair):
    """Satu kepala depan saja (expressions.draw_face menggambar telinga,
    kepala, rambut, dua mata, mulut). Tidak ada kepala dobel di bawahnya."""
    cx, cy = c
    if _face is not None:
        _face(d, cx, cy, r, mood, skin=skin, hair=hair)
        return
    # fallback sederhana tetap depan: dua mata + mulut tengah
    ink = (45, 35, 30)
    d.ellipse([cx - r, cy - r, cx + r, cy + r * 1.08], fill=skin, outline=ink, width=2)
    d.pieslice([cx - r, cy - r * 1.02, cx + r, cy + r * 0.1], 180, 360, fill=hair)
    for e in (-1, 1):
        d.ellipse([cx + e * r * 0.37 - r * 0.11, cy - r * 0.16,
                   cx + e * r * 0.37 + r * 0.11, cy + r * 0.16], fill=ink)
    d.arc([cx - r * 0.26, cy + r * 0.24, cx + r * 0.26, cy + r * 0.66],
          15, 165, fill=ink, width=max(2, int(r * 0.08)))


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
    d.polygon(pts, fill=(150, 225, 155), outline=(35, 110, 55))


def _book(d, pt, centre, h, a):
    cx, cy = centre
    d.polygon([pt((cx - 0.20, cy + 0.10)), pt((cx, cy + 0.05)), pt((cx, cy - 0.13)),
               pt((cx - 0.20, cy - 0.08))], fill=(252, 250, 240), outline=(90, 90, 90))
    lift_px = 0.07 * max(0.0, a)
    d.polygon([pt((cx, cy + 0.05)), pt((cx + 0.20 - lift_px, cy + 0.10 + lift_px)),
               pt((cx + 0.20 - lift_px, cy - 0.08 + lift_px)), pt((cx, cy - 0.13))],
              fill=(245, 242, 228), outline=(90, 90, 90))
    d.polygon([pt((cx - 0.20, cy - 0.09)), pt((cx + 0.20, cy - 0.09)),
               pt((cx + 0.20, cy - 0.13)), pt((cx - 0.20, cy - 0.13))], fill=(165, 55, 55))
    for i in range(3):
        yy = cy + 0.02 - i * 0.05
        d.line([pt((cx - 0.16, yy)), pt((cx - 0.04, yy - 0.02))], fill=(160, 160, 160), width=2)
        d.line([pt((cx + 0.04, yy - 0.02)), pt((cx + 0.15, yy))], fill=(160, 160, 160), width=2)


def _extra_prop(d, pt, prop, hand, h, a):
    hx, hy = hand
    if prop == "crate":
        _crate(d, pt, (hx, hy + 0.10), 0.26, 0.22, h)
    elif prop == "bag":
        x0, y0 = pt((hx - 0.09, hy)); x1, y1 = pt((hx + 0.09, hy - 0.22))
        d.rectangle([min(x0, x1), y0, max(x0, x1), y1], fill=(240, 200, 90),
                    outline=(160, 125, 50), width=2)
        d.arc([min(x0, x1) + 4, y0 - 0.07 * h, max(x0, x1) - 4, y0 + 0.05 * h],
              180, 360, fill=(160, 125, 50), width=3)
    elif prop == "book":
        _book(d, pt, (hx, hy + 0.06), h, a)
    elif prop == "sign":
        d.line([pt((hx, hy - 0.15)), pt((hx, hy + 0.30))], fill=(120, 85, 50),
               width=max(3, int(0.03 * h)))
        x0, y0 = pt((hx - 0.20, hy + 0.52)); x1, y1 = pt((hx + 0.20, hy + 0.30))
        d.rectangle([min(x0, x1), y0, max(x0, x1), y1], fill=(250, 248, 235),
                    outline=(60, 60, 60), width=3)
    elif prop == "money":
        for i in range(3):
            _bill(d, pt, (hx, hy), -0.4 + i * 0.35 + 0.2 * a, h)
    elif prop == "veg":
        cx, cy = pt((hx, hy + 0.04)); r = 0.055 * h
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(80, 175, 80), outline=(45, 120, 45))
    elif prop == "hammer":
        ex, ey = hx + 0.10, hy + 0.13
        d.line([pt((hx, hy)), pt((ex, ey))], fill=(150, 105, 60), width=max(3, int(0.032 * h)))
        cx, cy = pt((ex, ey))
        d.rectangle([cx - 0.055 * h, cy - 0.035 * h, cx + 0.055 * h, cy + 0.035 * h],
                    fill=(140, 145, 150), outline=(85, 90, 95))
    elif prop == "shovel":
        d.line([pt((hx, hy + 0.06)), pt((hx + 0.08, hy - 0.34))],
               fill=(140, 95, 55), width=max(3, int(0.035 * h)))
    elif prop == "paper":
        _paper(d, pt, (hx, hy + 0.07), 0.12, 0.16, 0.15 * a)
    elif prop == "food":
        cx, cy = pt((hx, hy + 0.05)); r = 0.05 * h
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(205, 110, 55), outline=(150, 75, 35))


# ---------------------------------------------------------------- sheet
_MOODS = {
    "walk_carry": "tired", "queue": "worried", "point_promise": "proud",
    "count_money": "happy", "load_crate": "tired", "dig": "focus",
    "pilih_kebijakan": "happy", "protest": "angry", "run_mud": "worried",
    "eat_stand_walk": "happy", "pack_veg": "calm", "study": "calm",
    "repair_roof": "focus", "sell_market": "happy", "wait_sad": "sad",
    "celebrate": "laugh", "wave_greet": "happy", "clap": "proud",
    "thumbs_up": "happy", "shrug": "question", "cook_stir": "happy",
    "sweep": "focus", "plant_seed": "awe", "push_cart": "happy",
    "carry_shoulder": "proud", "read_paper": "worried",
}
_SHIRTS = NPC_SHIRTS * 4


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
                           _SHIRTS[i], (70, 80, 120), (242, 195, 150), (55, 40, 30),
                           flip=bool(j))
            d.text((cx + cell_w * (0.27 + 0.46 * j) - 16, ground + 8),
                   f"{phase:.2f}", fill=(90, 100, 90))
        d.text((cx + 14, cy + 10), f"{i + 1:02d} {action}", fill=(40, 48, 42))
    img.save(path)
    return path


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contact_sheet.png")
    print(contact_sheet(out))
