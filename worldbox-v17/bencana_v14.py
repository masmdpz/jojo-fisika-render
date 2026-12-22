#!/usr/bin/env python3
"""Efek bencana BERTAHAP WorldBox Owo v14 — banjir tahun 4 + badai tahun 8.

Masalah v13 (render_v13.py panel(), blok `if line in (15,16)` / `if line==24`
/ `if line==25`): bencana pop on/off per baris narasi. Elips banjir alpha 100
+ hujan 70 garis muncul seketika di t=204,16 dan hilang seketika di
t=231,44; overlay gelap badai alpha 100 + hujan 130 + awan + kilat muncul
seketika di t=341,20, hilang di t=361,47, diganti hujan 26 + papan tanda
yang juga pop. Tidak ada awan datang, air naik, surut, reda, atau perbaikan
yang terlihat bergerak.

Modul ini menggantinya dengan envelope kontinu murni fungsi t (deterministik,
aman chunk mana pun / mesin mana pun, tanpa state antar-frame):

  state = disaster_state(t, side, BOUNDS, SENT)   # semua parameter 0..1
  draw_flood_layer(d, state, side, X, Y, sc)      # SEBELUM truk/agen
  draw_weather_layer(d, state, t, sw, sh)         # SESUDAH agen
  draw_aftermath_layer(d, state, side, t, X, Y, sc, font)  # papan/atap/perbaikan

Timeline dipetakan ke batas KALIMAT narasi (alignment.json v13; bila BOUNDS/
SENT diberikan renderer v14, jangkar dihitung dari sana, jadi tetap benar
bila alignment diganti):

BANJIR (baris idx15 204,16-217,48 + idx16 217,48-231,44 + ekor idx17)
  200,5-204,2  awan datang dari kiri, langit menggelap, gerimis pertama
               (akhir baris "kas menipis", sebelum kata "banjir" disebut)
  204,2-206,8  "Tahun keempat, ujian datang." awan menutup, hujan mulai
  206,8-211,6  "Hujan tiga minggu, banjir merendam desa rendah..."
               hujan penuh, air NAIK bertahap (genangan membesar dari
               sungai/dataran rendah ke desa V4/V1/kota)
  211,6-217,5  "...bantuan terlambat, jalan putus, protes" puncak banjir,
               penanda jalan putus kiri memudar masuk
  217,5-223,5  "Di kanan banjir juga datang, bantuan tiga arah"
               hujan melemah; air kanan surut lebih cepat dari kiri
  223,5-226,1  "Dalam tiga hari jalur pulih" hujan reda, kru perbaikan
               kanan terlihat bekerja, genangan kanan hampir habis
  226,1-231,4  "Owo kanan sekolah, Owo kiri rumah tergenang" kanan kering
               (sisa lumpur), kiri masih tergenang sebagian
  231,4-242    ekor: awan pergi, genangan kiri surut pelan, lumpur memudar

BADAI (baris idx24 341,20-361,47 + idx25 361,47-376,49 + ekor idx26)
  337,5-341,2  langit menggelap bertahap, awan masuk, angin+ombak naik
  341,2-345,3  "badai besar menghantam" hujan miring menguat, kilat pertama
  345,3-352    PUNCAK: gelap penuh, hujan 150 garis miring 16px, gelombang
               pelabuhan + semburan, atap rusak BERTAHAP (damage 0->1,
               per rumah bergilir), puing beterbangan, papan PELABUHAN
               TUTUP meluncur masuk di kedua pulau, kilat 3x
  352-355,5    mulai reda (gelap/hujan/ombak turun) saat narasi menyebut
               truk kanan tiba hari yang sama lewat jalan darat
  355,5-361,5  "desa terluar kiri terisolasi berhari-hari" hujan sisa,
               penanda isolasi kiri masuk, kanan tetap bergerak
  361,5-367,5  "kanan memakai kas surplus memperbaiki..." hujan berhenti,
               awan pergi, perbaikan kanan terlihat: perancah + atap pulih
               bergilir + papan berganti PELABUHAN DIPERBAIKI (crossfade)
  367,5-372,4  "kiri sisa kas bantuan darurat" kiri hanya terpal biru
               sebagian (repair_L maks 0,25), pelabuhan kiri tetap tutup
  372,4-379    kontras sebab vs akibat ditahan, lalu papan memudar keluar
               (kerusakan atap kiri menetap — cocok base tahun>=8 v13 yang
               memang mengabukan atap kiri; atap kanan pulih karena base
               kanan tidak rusak, overlay damage-nya yang dicabut bertahap)

Semua partikel (hujan/puing/semburan) kontinu: posisi = f(t) dengan wrap,
seed per partikel — memperbaiki hujan v13 yang teleport tiap 2-3 frame
(seed int(t*9), temuan swarm4 v13). Jumlah partikel aktif tidak pop:
alpha partikel ke-i memudar menurut ambang intensitas.

Self-test QA kontinuitas:  python3 bencana_v14.py
"""
import math
import random

# ---------------------------------------------------------------- util
def clamp01(x):
    return max(0.0, min(1.0, x))

def ss(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)

def sss(x):
    x = clamp01(x)
    return x * x * x * (x * (x * 6 - 15) + 10)

def lerp(a, b, u):
    return a + (b - a) * u

def track(t, keys):
    """Interpolasi smootherstep antar keyframe [(t, nilai), ...] terurut.
    Di luar rentang: nilai ujung (konstan). Turunan nol di tiap keyframe,
    jadi tidak ada kink kecepatan yang terlihat."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return lerp(v0, v1, sss((t - t0) / max(1e-6, t1 - t0)))
    return keys[-1][1]

# Jangkar default = alignment.json v13 (detik). Renderer v14 sebaiknya
# meneruskan BOUNDS/SENT-nya sendiri; jangkar lalu dihitung ulang.
_DEF_SENT = {
    15: [204.159932, 206.8455325, 211.5894105, 217.4820975],   # banjir
    16: [217.4820975, 223.5367575, 226.1354765, 231.4417915],  # bantuan
    17: [231.4417915, 234.79788, 239.676508, 246.430896],      # dua kehidupan
    24: [341.1977325, 345.2937525, 355.5083105, 361.465544],   # badai
    25: [361.465544, 367.51161, 372.3780725, 376.4948415],     # sesudah badai
}

def _anchors(SENT):
    s = {i: (SENT[i] if SENT and len(SENT) > i else _DEF_SENT[i])
         for i in _DEF_SENT}
    return s

# ---------------------------------------------------------------- state
def disaster_state(t, side, BOUNDS=None, SENT=None):
    """Parameter efek bencana di waktu t untuk panel `side` (0 kiri, 1 kanan).

    Semua nilai 0..1 kecuali rain_n (jumlah garis maks) dan rain_slant (px).
    Di luar jendela bencana semua nol kecuali damage_L/repair yang menetap
    sesudah badai (disengaja, lihat docstring)."""
    S = _anchors(SENT)
    b0, b1, b2, b3 = S[15]          # banjir: mulai, hujan, puncak, akhir baris
    c0, c1, c2, c3 = S[16]          # bantuan tiga arah
    d0 = S[17][0]
    s0, s1, s2, s3 = S[24]          # badai
    e0, e1, e2, e3 = S[25]          # sesudah badai
    st = dict(cloud=0.0, dark=0.0, rain=0.0, rain_n=0, rain_slant=4.0,
              flood=0.0, mud=0.0, wind=0.0, wave=0.0, lightning=0.0,
              damage=0.0, port_closed=0.0, port_fixed=0.0, repair=0.0,
              isolated=0.0, road_cut=0.0, event=None)

    # ---------------- banjir tahun 4 ----------------
    if b0 - 4.0 < t < d0 + 12.0:
        st['event'] = 'banjir'
        st['cloud'] = track(t, [(b0 - 3.7, 0), (b0, 0.55), (b1, 0.85),
                                (b2, 1.0), (c0, 0.95), (c1, 0.6),
                                (c2, 0.35), (c3, 0.22), (d0 + 4, 0.08),
                                (d0 + 7, 0)])
        st['dark'] = track(t, [(b0 - 3.0, 0), (b0, 0.18), (b1, 0.34),
                               (b2, 0.42), (c0, 0.40), (c1, 0.24),
                               (c2, 0.12), (c3, 0.05), (d0 + 3, 0)])
        st['rain'] = track(t, [(b0 - 1.0, 0), (b0 + 0.6, 0.18), (b1, 0.45),
                               (b1 + 2.2, 1.0), (b2, 0.95), (c0, 0.85),
                               (c1, 0.45), (c2, 0.15), (c2 + 2.0, 0.04),
                               (c3, 0)])
        st['rain_n'] = int(round(95 * st['rain']))
        st['rain_slant'] = lerp(4.0, 8.0, st['rain'])
        st['wind'] = 0.35 * st['rain']
        # air naik bertahap; kanan surut jauh lebih cepat (jalan+irigasi),
        # kiri tertahan sampai baris berikutnya (rumah Owo masih tergenang)
        if side == 1:
            fl = track(t, [(b1 + 0.4, 0), (b2, 0.55), (b3 - 1.5, 1.0),
                           (c0 + 1.0, 0.92), (c1, 0.50), (c2, 0.16),
                           (c3 - 1.0, 0.03), (c3 + 1.5, 0)])
            st['repair'] = track(t, [(c1 - 1.5, 0), (c1 + 1.0, 0.55),
                                     (c2 + 1.5, 1.0), (c3 + 2.0, 1.0),
                                     (d0 + 6, 0)])  # kru bubar sesudahnya
            st['mud'] = track(t, [(c2, 0), (c3, 0.55), (d0 + 3, 0.35),
                                  (d0 + 6, 0)])
        else:
            fl = track(t, [(b1 + 0.4, 0), (b2, 0.58), (b3 - 1.5, 1.0),
                           (c0 + 1.0, 0.97), (c1, 0.82), (c2, 0.62),
                           (c3, 0.36), (d0 + 4, 0.14), (d0 + 8, 0.03),
                           (d0 + 11, 0)])
            st['repair'] = track(t, [(d0 + 2, 0), (d0 + 7, 0.35),
                                     (d0 + 11, 0)])  # kiri lambat & sedikit
            st['road_cut'] = track(t, [(b2 + 1.0, 0), (b2 + 4.2, 1.0),
                                       (c3, 1.0), (d0 + 5, 0.4),
                                       (d0 + 9, 0)])
            st['mud'] = track(t, [(c3 - 2, 0), (d0 + 2, 0.7),
                                  (d0 + 7, 0.45), (d0 + 11, 0)])
        # permukaan air hidup: osilasi kecil, amplitudo ikut level
        st['flood'] = clamp01(fl + 0.018 * math.sin(t * 1.7) * fl)
        st['wave'] = 0.25 * st['rain']

    # ---------------- badai tahun 8 ----------------
    if s0 - 4.5 < t < e3 + 6.0:
        st['event'] = 'badai'
        peak0, peak1 = s1 + 1.2, s1 + 6.7        # puncak ~346,5-352,0
        st['cloud'] = track(t, [(s0 - 3.7, 0), (s0, 0.6), (s1, 0.92),
                                (peak0, 1.0), (peak1, 0.95), (s2, 0.72),
                                (s3, 0.45), (e0 + 2.5, 0.22), (e1, 0.08),
                                (e1 + 3, 0)])
        st['dark'] = track(t, [(s0 - 3.2, 0), (s0, 0.28), (s1, 0.68),
                               (peak0, 0.92), (peak1, 0.88), (s2, 0.52),
                               (s3, 0.28), (e0 + 2.0, 0.10), (e1, 0)])
        st['wind'] = track(t, [(s0 - 3.0, 0), (s0, 0.35), (s1, 0.8),
                               (peak0, 1.0), (peak1, 0.92), (s2, 0.55),
                               (s3, 0.28), (e0 + 2.5, 0.08), (e1, 0)])
        st['rain'] = track(t, [(s0 - 1.2, 0), (s0 + 0.8, 0.3), (s1, 0.78),
                               (peak0, 1.0), (peak1, 0.95), (s2, 0.5),
                               (s3, 0.18), (e0 + 1.6, 0.05), (e0 + 3.0, 0)])
        st['rain_n'] = int(round(155 * st['rain']))
        st['rain_slant'] = lerp(4.0, 17.0, st['wind'])
        st['wave'] = track(t, [(s0 - 2.5, 0), (s0, 0.4), (s1, 0.85),
                               (peak0, 1.0), (peak1, 0.95), (s2, 0.55),
                               (s3, 0.32), (e1, 0.10), (e2, 0)])
        # kilat: pulsa ganda deterministik, meluruh ~3 frame (bukan 1 frame
        # alpha 70 seperti v13), hanya saat gelap cukup pekat
        flash = 0.0
        for ts in (s1 - 0.7, peak0 + 0.7, peak0 + 4.3, peak1 - 0.4):
            dt = t - ts
            if 0 <= dt < 0.45:
                flash = max(flash, math.exp(-dt * 14) +
                            0.55 * math.exp(-abs(dt - 0.16) * 22))
        st['lightning'] = clamp01(flash) * clamp01(st['dark'] * 1.6)
        # kerusakan atap muncul bertahap selama puncak, kedua pulau sama
        dmg = track(t, [(peak0 - 0.5, 0), (peak0 + 3.5, 1.0)])
        if side == 1:
            # kanan diperbaiki terlihat selama baris sesudah badai
            st['repair'] = track(t, [(e0 + 0.6, 0), (e1 - 1.0, 0.7),
                                     (e2 - 0.5, 1.0), (e3 + 1.5, 1.0),
                                     (e3 + 5.5, 0)])
            st['damage'] = dmg * (1.0 - track(t, [(e0 + 1.0, 0),
                                                  (e2, 0.92), (e3, 1.0)]))
            st['port_closed'] = track(t, [(peak0 + 0.8, 0), (peak0 + 3.6, 1.0),
                                          (e0 + 2.6, 1.0), (e0 + 5.2, 0)])
            st['port_fixed'] = track(t, [(e0 + 2.8, 0), (e0 + 5.4, 1.0),
                                         (e3, 1.0), (e3 + 3.6, 0)])
        else:
            # kiri: hanya terpal sebagian; kerusakan & pelabuhan tutup menetap
            st['repair'] = track(t, [(e1 + 0.5, 0), (e2 + 1.0, 0.25),
                                     (e3 + 1.5, 0.25), (e3 + 5.5, 0)])
            st['damage'] = dmg * (1.0 - 0.30 * track(t, [(e1 + 0.5, 0),
                                                         (e3, 1.0)]))
            st['port_closed'] = track(t, [(peak0 + 0.8, 0), (peak0 + 3.6, 1.0),
                                          (e3, 1.0), (e3 + 3.6, 0)])
            st['isolated'] = track(t, [(s2 + 0.4, 0), (s2 + 3.4, 1.0),
                                       (e2, 1.0), (e3 + 2.5, 0.35),
                                       (e3 + 5, 0)])
            st['road_cut'] = st['isolated']
        st['mud'] = track(t, [(e0, 0), (e1, 0.4 if side == 0 else 0.25),
                              (e3 + 3, 0)])
    if t >= e3 + 6.0 and side == 0:
        st['damage'] = 0.70   # atap kiri tidak pernah pulih penuh (base th>=8)
    return st

# ---------------------------------------------------------------- partikel
_rng = random.Random(20261221)
_RAIN = [(_rng.random(), _rng.random(), _rng.uniform(0.75, 1.25),
          _rng.uniform(0.7, 1.3)) for _ in range(170)]
_DEBRIS = [(_rng.random(), _rng.random(), _rng.uniform(0.5, 1.4),
            _rng.uniform(0, 6.28)) for _ in range(46)]
_SPRAY = [(_rng.random(), _rng.uniform(0.4, 1.0), _rng.uniform(0, 6.28))
          for _ in range(60)]
_CLOUDS = [(_rng.random(), _rng.uniform(0.02, 0.16), _rng.uniform(0.7, 1.5),
            _rng.uniform(0.6, 1.0)) for _ in range(9)]

def _frac(x):
    return x - math.floor(x)

# ---------------------------------------------------------------- gambar
# Titik genangan dunia (sama desa rendah v13: V4, V1, TOWN) + radius maks.
PONDS = [((745, 985), 205), ((620, 760), 185), ((1010, 1075), 215),
         ((905, 1010), 150)]   # + dataran sungai bawah
PORT = (1010, 1165)
ROOF_SPOTS = [(620, 760), (745, 985), (1010, 1075), (905, 545), (1400, 860)]

def _pond_poly(cx, cy, r, seed):
    rng = random.Random(seed)
    pts = []
    for i in range(26):
        a = i / 26 * 2 * math.pi
        rr = r * (0.78 + 0.30 * rng.random())
        pts.append((cx + rr * math.cos(a), cy + rr * 0.52 * math.sin(a)))
    return pts

def draw_flood_layer(d, st, side, X, Y, sc):
    """Genangan membesar/menyusut mengikuti flood level. Panggil SEBELUM
    truk/agen supaya kendaraan/orang tetap di atas air (bukan tertutup)."""
    fl = st['flood']
    if fl > 0.005:
        for k, ((vx, vy), rmax) in enumerate(PONDS):
            r = rmax * (fl ** 0.62) * sc      # tepi air bergerak keluar
            if r < 3:
                continue
            cx, cy = X(vx), Y(vy + 18)
            for ring, (rf, col) in enumerate([
                    (1.0, (74, 138, 196, int(58 + 52 * fl))),
                    (0.72, (56, 118, 186, int(70 + 58 * fl))),
                    (0.44, (42, 98, 172, int(80 + 62 * fl)))]):
                pts = [(cx + (px - vx) * sc * rf, cy + (py - vy) * sc * rf)
                       for px, py in _pond_poly(vx, vy, rmax, 700 + k)]
                # skala ulang ke radius saat ini
                pts = [(cx + (px - cx) * (r / max(1.0, rmax * sc)),
                        cy + (py - cy) * (r / max(1.0, rmax * sc)))
                       for px, py in pts]
                d.polygon(pts, fill=col)
            # garis buih tepi air (putus-putus, bergerak pelan)
            pts = _pond_poly(vx, vy, rmax, 700 + k)
            pts = [(cx + (px - vx) * sc * (r / max(1.0, rmax * sc)),
                    cy + (py - vy) * sc * (r / max(1.0, rmax * sc)))
                   for px, py in pts]
            for i in range(0, len(pts) - 1, 2):
                d.line([pts[i], pts[i + 1]],
                       fill=(228, 244, 252, int(120 * fl)), width=2)
    if st['mud'] > 0.01:   # bekas lumpur sesudah surut, memudar
        a = int(66 * st['mud'])
        for k, ((vx, vy), rmax) in enumerate(PONDS):
            r = rmax * 0.8 * sc
            pts = [(X(vx) + (px - vx) * sc * 0.8, Y(vy + 18) + (py - vy) * sc * 0.8)
                   for px, py in _pond_poly(vx, vy, rmax, 700 + k)]
            d.polygon(pts, fill=(122, 96, 62, a))

def draw_weather_layer(d, st, t, sw, sh, X=None, Y=None, sc=1.0):
    """Gelap + awan + hujan kontinu + kilat + puing + gelombang pelabuhan.
    Panggil SESUDAH agen/truk. X/Y/sc opsional untuk gelombang di dunia."""
    if st['dark'] > 0.005:
        d.rectangle([0, 0, sw, sh], fill=(22, 32, 56, int(118 * st['dark'])))
    if st['lightning'] > 0.01:
        d.rectangle([0, 0, sw, sh],
                    fill=(255, 255, 238, int(52 * st['lightning'])))
    if st['cloud'] > 0.01:
        drift = t * (6 + 26 * st['wind'])
        enter = (1.0 - st['cloud']) * -0.55    # awan masuk dari kiri
        for i, (u0, v0, size, dens) in enumerate(_CLOUDS):
            cx = (_frac(u0 + drift / (sw * 3.2)) + enter) * (sw + 220) - 110
            cy = v0 * sh + 6
            r = 34 * size * (0.55 + 0.45 * st['cloud'])
            grey = int(lerp(178, 52, st['dark']))
            a = int(215 * st['cloud'] * dens)
            # awan pixel bertangga (bukan blob elips halus v13): baris
            # persegi 7px dengan profil lebar membulat, alas rata
            step = 7
            prof = [0.42, 0.72, 0.95, 1.0, 0.97, 0.88]
            for ri, rf in enumerate(prof):
                wrow = r * 2.6 * rf
                x0 = cx - wrow / 2 + ((i * 37 + ri * 53) % 3 - 1) * step
                y0 = cy - r * 0.62 + ri * step * 1.55
                shade = grey + ri * 5
                d.rectangle([x0, y0, x0 + wrow, y0 + step * 1.55],
                            fill=(shade, shade + 6, shade + 16, a))
            d.rectangle([cx - r * 1.18, cy + r * 0.30, cx + r * 1.18,
                         cy + r * 0.30 + step],
                        fill=(grey + 26, grey + 32, grey + 42, a))
    if st['rain'] > 0.01 and st['rain_n'] > 0:
        slant = st['rain_slant']
        for i, (u0, v0, spd, ln) in enumerate(_RAIN):
            # alpha per partikel memudar menurut ambang -> jumlah aktif
            # bertambah/berkurang tanpa pop
            a = int(165 * clamp01((st['rain'] - i / len(_RAIN)) * 7))
            if a <= 4:
                continue
            vy = (430 + 260 * st['wind']) * spd
            vx = -slant * 26 * spd
            x = _frac(u0 + vx * t / (sw + 60)) * (sw + 60) - 30
            y = _frac(v0 + vy * t / (sh + 40)) * (sh + 40) - 20
            L = (8 + 7 * st['rain']) * ln
            d.line([x, y, x - slant * L / 12.0, y + L],
                   fill=(192, 222, 250, a), width=1)
    if st['wind'] > 0.45:    # puing/daun beterbangan saat badai puncak
        inten = clamp01((st['wind'] - 0.45) / 0.55)
        for i, (u0, v0, spd, ph) in enumerate(_DEBRIS):
            a = int(200 * clamp01((inten - i / len(_DEBRIS)) * 6))
            if a <= 4:
                continue
            x = _frac(u0 + t * 0.14 * spd) * (sw + 40) - 20
            y = (v0 * 0.75 + 0.12) * sh + math.sin(t * 3.1 + ph) * 14
            d.rectangle([x, y, x + 4, y + 2], fill=(150, 128, 84, a))
    if st['wave'] > 0.03 and X is not None:
        # gelombang pelabuhan: busur membesar + semburan, amplitudo ikut wave
        px, py = X(PORT[0]), Y(PORT[1] + 46)
        for k in range(4):
            ph = _frac(t * (0.32 + 0.30 * st['wave']) + k * 0.27)
            r = (26 + ph * 95 * st['wave']) * sc
            a = int(215 * st['wave'] * (1 - ph))
            if a > 4 and r > 3:
                d.arc([px - r, py - r * 0.36, px + r, py + r * 0.36],
                      8, 172, fill=(240, 250, 255, a),
                      width=max(1, int(1 + 2 * st['wave'])))
        if st['wave'] > 0.55:
            for i, (u0, spd, ph) in enumerate(_SPRAY):
                a = int(190 * clamp01((st['wave'] - 0.55) / 0.45
                                      - i / len(_SPRAY)))
                if a <= 4:
                    continue
                cyc = _frac(t * 0.9 * spd + ph)
                x = px + (u0 - 0.5) * 190 * sc
                y = py - (cyc * (1 - cyc) * 4) * 34 * sc * st['wave']
                d.ellipse([x - 2, y - 2, x + 2, y + 2],
                          fill=(238, 248, 255, a))

def draw_aftermath_layer(d, st, side, t, X, Y, sc, font):
    """Atap rusak/pulih bergilir, kru perbaikan, papan pelabuhan, isolasi.
    font(sz) -> ImageFont, sama seperti helper renderer."""
    dmg = st['damage']
    if dmg > 0.01:
        for i, (hx, hy) in enumerate(ROOF_SPOTS):
            # tiap kampung rusak/pulih bergiliran, bukan serentak pop
            local = clamp01(dmg * 1.7 - i * 0.16)
            if local <= 0.01:
                continue
            w = 46 * sc
            col = (104, 96, 88, int(225 * local)) if side == 0 or st['repair'] < 0.3 \
                else (96, 110, 140, int(225 * local))  # kanan: terpal saat diperbaiki
            d.polygon([(X(hx) - w, Y(hy - 30)), (X(hx) + w * 0.15, Y(hy - 62)),
                       (X(hx) + w, Y(hy - 28))], fill=col)
            if local > 0.5:   # lubang atap
                d.polygon([(X(hx) - w * 0.3, Y(hy - 44)),
                           (X(hx) + w * 0.25, Y(hy - 56)),
                           (X(hx) + w * 0.45, Y(hy - 40))],
                          fill=(52, 46, 42, int(230 * local)))
    if st['repair'] > 0.02:
        # kru + perancah di kampung yang sedang diperbaiki (bergilir)
        ncrew = int(round(6 * st['repair']))
        for i in range(ncrew):
            hx, hy = ROOF_SPOTS[i % len(ROOF_SPOTS)]
            bob = 2 if math.sin(t * 6 + i * 1.7) > 0 else 0
            x, y = X(hx - 34 + (i // len(ROOF_SPOTS)) * 22 + i * 3), Y(hy + 22)
            s = max(0.5, sc)
            d.rectangle([x - 3 * s, y - 12 * s - bob, x + 3 * s, y - 6 * s - bob],
                        fill=(245, 205, 165, 255))
            d.rectangle([x - 3 * s, y - 6 * s - bob, x + 3 * s, y + 4 * s],
                        fill=(250, 180, 40, 255))     # rompi kuning kru
            d.rectangle([x - 3 * s, y + 4 * s, x + 3 * s, y + 10 * s],
                        fill=(48, 48, 72, 255))
        if side == 1 and st['event'] == 'badai':
            hx, hy = ROOF_SPOTS[2]     # perancah kota kanan
            for k in range(4):
                x = X(hx - 52 + k * 34)
                d.line([x, Y(hy + 26), x, Y(hy - 58)],
                       fill=(196, 164, 110, int(210 * st['repair'])), width=2)
            d.line([X(hx - 56), Y(hy - 34), X(hx + 54), Y(hy - 34)],
                   fill=(196, 164, 110, int(210 * st['repair'])), width=2)
    # papan pelabuhan meluncur + memudar (bukan pop), crossfade tutup->diperbaiki
    for val, label, col in [(st['port_closed'], 'PELABUHAN TUTUP', (150, 40, 32)),
                            (st['port_fixed'], 'PELABUHAN DIPERBAIKI', (28, 120, 70))]:
        if val > 0.01:
            slide = (1 - ss(val)) * 26
            cx, cy = X(PORT[0]), Y(PORT[1]) - 78 * max(0.6, sc) + slide
            tw = d.textlength(label, font=font(12))
            d.rounded_rectangle([cx - tw / 2 - 9, cy - 12, cx + tw / 2 + 9,
                                 cy + 12], 6,
                                fill=col + (int(228 * val),))
            d.text((cx, cy), label, font=font(12),
                   fill=(255, 255, 255, int(255 * val)), anchor='mm')
    if st['isolated'] > 0.01:
        # penanda jalan putus/isolasi kiri: X merah + label, memudar masuk
        a = int(235 * st['isolated'])
        for (rx, ry) in [(700, 880), (830, 950)]:
            x, y = X(rx), Y(ry)
            r = 13 * max(0.6, sc)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 40, 32, a),
                      outline=(255, 255, 255, a), width=2)
            d.line([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55],
                   fill=(255, 255, 255, a), width=3)
            d.line([x - r * 0.55, y + r * 0.55, x + r * 0.55, y - r * 0.55],
                   fill=(255, 255, 255, a), width=3)
        label = 'TERISOLASI'
        cx, cy = X(700), Y(880) - 30 * max(0.6, sc)
        tw = d.textlength(label, font=font(12))
        d.rounded_rectangle([cx - tw / 2 - 8, cy - 11, cx + tw / 2 + 8, cy + 11],
                            6, fill=(150, 40, 32, a))
        d.text((cx, cy), label, font=font(12), fill=(255, 255, 255, a),
               anchor='mm')
    if st['road_cut'] > 0.01 and st['event'] == 'banjir':
        a = int(220 * st['road_cut'])
        x, y = X(790), Y(920)
        r = 12 * max(0.6, sc)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(170, 90, 30, a),
                  outline=(255, 255, 255, a), width=2)
        d.line([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55],
               fill=(255, 255, 255, a), width=3)
        d.line([x - r * 0.55, y + r * 0.55, x + r * 0.55, y - r * 0.55],
               fill=(255, 255, 255, a), width=3)

# ---------------------------------------------------------------- QA
def qa_continuity(fps=24):
    """Delta maks per frame tiap parameter di jendela bencana.
    Kilat dikecualikan dari ambang halus (memang menyala cepat) tapi
    dibatasi amplitudonya. Mengembalikan dict + daftar pelanggaran."""
    lim = dict(cloud=0.02, dark=0.02, rain=0.02, flood=0.02, mud=0.02,
               wind=0.02, wave=0.02, damage=0.02, port_closed=0.035,
               port_fixed=0.035, repair=0.02, isolated=0.03, road_cut=0.03,
               rain_slant=0.6)
    mx, bad = {}, []
    for side in (0, 1):
        prev = None
        t = 195.0
        while t <= 386.0:
            st = disaster_state(t, side)
            if prev is not None:
                for k, L in lim.items():
                    dlt = abs(st[k] - prev[k])
                    mx[k] = max(mx.get(k, 0), dlt)
                    if dlt > L:
                        bad.append((side, round(t, 2), k, round(dlt, 4)))
                mx['lightning'] = max(mx.get('lightning', 0), st['lightning'])
                mx['rain_n'] = max(mx.get('rain_n', 0),
                                   abs(st['rain_n'] - prev['rain_n']))
            prev = st
            t += 1.0 / fps
    return mx, bad

if __name__ == '__main__':
    mx, bad = qa_continuity()
    print('delta maks/frame @24fps:', {k: round(v, 4) for k, v in mx.items()})
    print('pelanggaran kontinuitas:', bad if bad else 'TIDAK ADA')
    for t in (199, 202, 204.16, 206.85, 209, 211.59, 215, 217.48, 220,
              223.54, 226.14, 229, 231.44, 236, 242,
              336, 339, 341.2, 345.29, 348, 350, 352, 355.51, 358, 361.47,
              364, 367.51, 370, 372.38, 376.49, 380):
        L, R = disaster_state(t, 0), disaster_state(t, 1)
        print(f"t={t:7.2f} {str(L['event']):7s} cloud={L['cloud']:.2f} "
              f"dark={L['dark']:.2f} rain={L['rain']:.2f}/{L['rain_n']:3d} "
              f"slant={L['rain_slant']:.0f} floodL={L['flood']:.2f} "
              f"floodR={R['flood']:.2f} wave={L['wave']:.2f} "
              f"dmgL={L['damage']:.2f} dmgR={R['damage']:.2f} "
              f"repL={L['repair']:.2f} repR={R['repair']:.2f} "
              f"portL={L['port_closed']:.2f} fixR={R['port_fixed']:.2f} "
              f"iso={L['isolated']:.2f}")
    assert not bad, bad
    assert disaster_state(199, 0)['cloud'] == 0
    assert disaster_state(336, 1)['dark'] == 0
    print('QA bencana v14: PASS')
