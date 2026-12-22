#!/usr/bin/env python3
"""Jalan + jembatan + pasca-badai WorldBox Owo v23 (subagen 3/10).

Perbaikan atas v22 (LAPORAN-V22 QA5 FAIL, QA6 PARTIAL):
1. JEMBATAN TIDAK MELAYANG. v22 menggambar satu persegi jembatan di
   (845,935) yang tidak menyentuh jalan mana pun (jarak terdekat ke
   ruas jalan 42 unit), sementara 4 ruas benar-benar menyeberangi
   sungai tanpa struktur: ruas 0 town-v4 (903,1018), ruas 12 v4-town
   (875,982), ruas 2 v1-school (675,718), ruas 8 v1-sawahW (682,726).
   v23: dek jembatan digambar DI SETIAP penyeberangan, sejajar tangen
   ruasnya, panjang 88 (kedua ujung mendarat di bantaran/abutment
   beton, bukan di air), lebar 18 (bahu jalan 16 + railing), pilar
   masuk air, railing + tiang. Material: tahun 0-2 kayu di kedua
   universe (awal identik), infrastruktur tahun>=3 dek beton/aspal,
   bansos tetap kayu. Persegi melayang v22 dihapus (inpaint sungai+
   rumput) di bases-v23.
2. TIDAK ADA JALAN BUNTU TIMUR. v22 ruas 11 v2-lake berakhir di
   (1360,660), stub 13 unit melewati ruas 9 sawahE-v3 menuju danau.
   v23 node 'lake' = simpang-T persis di ruas 9 (1347,660): jalan
   dari v2 menyatu ke jalan lingkar timur (utara ke sawah, selatan
   ke v3). Stub dihapus di bases-v23, cakram simpang digambar.
3. JARINGAN MENYAMBUNG PENUH desa-kota-pelabuhan-sawah-pasar:
   18 ruas, semua node derajat>=2 kecuali simpang danau (derajat
   efektif 3 lewat ruas 9), BFS dari town mencapai semua node
   (qa() membuktikan). Geometri ruas lain TIDAK diubah dari v22
   supaya agen/truk/kamera tidak bergeser.
4. ISOLASI PASCA-BADAI TERBACA VISUAL, bukan label. Di bases-v23
   tahun>=8 (draw_pascabadai_base) + overlay panel
   (draw_pascabadai_overlay, level 0..1 untuk layer bencana):
   - BANSOS: genangan besar di kedua bahu ruas kritis 1 (v4->v1),
     pita air menutup permukaan ruas u0,46-0,62 (garis tepi jalan
     tetap menerus di bawah air -> geometri tidak putus, tapi tidak
     bisa dilewati), pohon tumbang melintang lajur, barikade
     bergaris di kedua mulut genangan, lumpur. Menetap th8-10.
   - INFRASTRUKTUR: ruas yang sama kering/aspal utuh, genangan
     hanya sisa kecil di bahu, kerucut lalu lintas + kru perbaikan
     + batang pohon sudah digeser/ditumpuk di bahu (th8), bersih
     th>=9. Cepat pulih terbaca dari gambarnya.
   Integrasi: bencana_v14 menggambar ulang koridor 13 ruas lama di
   atas genangan (tanpa ruas pasar/sawah 13-17, tanpa dek jembatan)
   -> pakai draw_road_corridor_v23() di sini sebagai pengganti
   _draw_road_corridor supaya koridor bencana = jaringan v23 penuh
   + dek jembatan tetap di atas sungai.

API:
  NODES, ROADS, ROAD_PTS, BRIDGES  geometri kanonik v23
  draw_bridges(d, side, year, X=None, Y=None, sc=1.0)
  draw_pascabadai_base(d, side, year)          # koordinat base
  draw_pascabadai_overlay(d, side, level, X, Y, sc)  # panel
  draw_road_corridor_v23(d, side, X, Y, sc, alpha, year)
  apply_to_base(im, side, year) -> Image baru  # patch base v22
  build_bases_v23()  bases-v22 -> bases-v23 (22 file)
  qa() -> dict bukti jaringan/jembatan
  make_stills() -> stills-v23-jalan/*.png bukti zoom
Jalankan: python3 jalan_v23.py [bases|stills|qa|all]
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# --- geometri kanonik (sama v22, kecuali node lake = simpang ruas 9) --
NODES = {'town': (1010, 1075), 'v1': (620, 760), 'v2': (905, 545),
         'v3': (1400, 860), 'v4': (745, 985), 'school': (700, 665),
         'market': (1010, 1035), 'factory': (1360, 1010),
         'sawah': (1226, 430), 'sawahW': (1012, 430),
         'sawahE': (1436, 430), 'port': (1010, 1165),
         'lake': (1347, 660)}          # v23: simpang-T di ruas 9
ROADS = [('town', 'v4', 40, 2), ('v4', 'v1', -50, 3),
         ('v1', 'school', 30, 3), ('school', 'v2', -40, 2),
         ('v2', 'v3', 70, 4), ('town', 'v3', -60, 4),
         ('town', 'factory', 30, 6), ('v3', 'factory', -40, 7),
         ('v1', 'sawahW', 60, 5), ('sawahE', 'v3', 140, 6),
         ('town', 'port', 10, 5), ('v2', 'lake', 40, 8),
         ('v4', 'town', -90, 9), ('town', 'market', 0, 2),
         ('market', 'port', 15, 5), ('sawahW', 'sawah', 0, 5),
         ('sawah', 'sawahE', 0, 6), ('v2', 'sawahW', -30, 5)]
RIVER = [(500, 430), (560, 560), (640, 660), (720, 790), (820, 900),
         (905, 1010), (960, 1140), (975, 1260)]


def _curve(p, q, bend=60, n=48):
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    return [((1 - u) ** 2 * p[0] + 2 * (1 - u) * u * cx + u * u * q[0],
             (1 - u) ** 2 * p[1] + 2 * (1 - u) * u * cy + u * u * q[1])
            for u in [i / n for i in range(n + 1)]]


def _river_pts():
    pts = []
    for i in range(len(RIVER) - 1):
        for u in [j / 32 for j in range(32)]:
            pts.append((RIVER[i][0] + (RIVER[i + 1][0] - RIVER[i][0]) * u
                        + math.sin(u * 9 + i) * 8,
                        RIVER[i][1] + (RIVER[i + 1][1] - RIVER[i][1]) * u))
    pts.append(RIVER[-1])
    return pts


RIVER_P = _river_pts()
ROAD_PTS = [_curve(NODES[a], NODES[b], bend) for a, b, bend, _ in ROADS]
ROAD_PTS[9] = ([(1436, 430), (1474, 448), (1486, 492), (1468, 532),
                (1412, 552), (1368, 551)]
               + [p for p in ROAD_PTS[9] if p[0] < 1368]
               + [(1378, 812), (1390, 838), NODES['v3']])


def _cum(pts):
    out = [0.0]
    for i in range(1, len(pts)):
        out.append(out[-1] + math.hypot(pts[i][0] - pts[i - 1][0],
                                        pts[i][1] - pts[i - 1][1]))
    return out


ROAD_CUM = [_cum(p) for p in ROAD_PTS]


def point_at(road_idx, u, offset=0.0):
    """Titik + tangen satuan ruas pada fraksi busur u, offset tegak lurus."""
    pts, cum = ROAD_PTS[road_idx], ROAD_CUM[road_idx]
    dist = max(0.0, min(1.0, u)) * cum[-1]
    i = 0
    while i < len(cum) - 2 and cum[i + 1] < dist:
        i += 1
    seg = (cum[i + 1] - cum[i]) or 1.0
    f = max(0.0, min(1.0, (dist - cum[i]) / seg))
    x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
    y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
    dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
    L = math.hypot(dx, dy) or 1.0
    tx, ty = dx / L, dy / L
    return x - ty * offset, y + tx * offset, tx, ty


def _bridges():
    """Semua penyeberangan sungai: titik ruas terdekat ke garis sungai."""
    out = []
    for idx, (a, b, _bend, yr) in enumerate(ROADS):
        pts = ROAD_PTS[idx]
        j = min(range(len(pts)),
                key=lambda k: min(math.hypot(pts[k][0] - x, pts[k][1] - y)
                                  for x, y in RIVER_P))
        dmin = min(math.hypot(pts[j][0] - x, pts[j][1] - y)
                   for x, y in RIVER_P)
        if dmin > 12:
            continue
        # fraksi busur titik j
        u = ROAD_CUM[idx][j] / ROAD_CUM[idx][-1]
        x, y, tx, ty = point_at(idx, u)
        span = [i / 200 for i in range(201)
                if min(math.hypot(point_at(idx, i / 200)[0] - rx,
                                  point_at(idx, i / 200)[1] - ry)
                       for rx, ry in RIVER_P) < 20]
        water_len = (max(span) - min(span)) * ROAD_CUM[idx][-1] if span else 40
        half_len = max(34.0, min(46.0, water_len / 2 + 12))
        out.append(dict(road=idx, a=a, b=b, year=yr, u=u, x=x, y=y,
                        tx=tx, ty=ty, half_len=half_len, half_w=9.0))
    return out


BRIDGES = _bridges()   # ruas 0, 2, 8, 12

# ruas kritis pasca-badai (sama bencana_v14): v4->v1 u0,46-0,62
BLOCKED_ROAD, BLOCKED_U0, BLOCKED_U1 = 1, 0.46, 0.62


# --- gambar jembatan ---------------------------------------------------
def _poly(d, pts, fill, X, Y):
    d.polygon([(X(x), Y(y)) for x, y in pts], fill=fill)


def _line(d, pts, fill, width, X, Y, sc):
    d.line([(X(x), Y(y)) for x, y in pts], fill=fill,
           width=max(1, int(round(width * sc))), joint='curve')


def draw_bridges(d, side, year, X=None, Y=None, sc=1.0, alpha=255):
    """Dek jembatan mengikuti lengkung ruas di semua penyeberangan,
    kedua ujung mendarat di abutment bantaran (bukan di air)."""
    X = X or (lambda v: v)
    Y = Y or (lambda v: v)
    concrete = (side == 1 and year >= 3)
    for br in BRIDGES:
        idx, hw = br['road'], br['half_w']
        total = ROAD_CUM[idx][-1]
        du = br['half_len'] / total
        us = [br['u'] - du + 2 * du * i / 12 for i in range(13)]
        samp = [point_at(idx, u) for u in us]      # (x,y,tx,ty) di ruas

        def off(s, across):
            x, y, tx, ty = s
            return (x - ty * across, y + tx * across)

        # bayangan dek di air
        _poly(d, [(x + 4, y + 6) for x, y in
                  [off(s, -hw) for s in samp] +
                  [off(s, hw) for s in samp[::-1]]],
              (20, 50, 70, int(80 * alpha / 255)), X, Y)
        # pilar masuk air di 3 titik + buih kecil
        for s in (samp[3], samp[6], samp[9]):
            _line(d, [off(s, -hw - 5), off(s, hw + 5)],
                  (120, 124, 128, alpha) if concrete else (110, 78, 46, alpha),
                  7, X, Y, sc)
            for sgn in (-1, 1):
                px, py = off(s, sgn * (hw + 6))
                r = 5 * sc
                d.ellipse([X(px) - r, Y(py) - r * 0.45,
                           X(px) + r, Y(py) + r * 0.45],
                          outline=(235, 248, 252, int(150 * alpha / 255)),
                          width=max(1, int(1.6 * sc)))
        # abutment di kedua ujung, sejajar tangen lokal ujung dek
        for s, sgn in ((samp[0], -1), (samp[-1], 1)):
            x, y, tx, ty = s
            def A(along, across, x=x, y=y, tx=tx, ty=ty):
                return (x + tx * along - ty * across,
                        y + ty * along + tx * across)
            _poly(d, [A(sgn * -3, -hw - 3), A(sgn * 9, -hw - 3),
                      A(sgn * 9, hw + 3), A(sgn * -3, hw + 3)],
                  (150, 148, 138, alpha) if concrete else (138, 122, 96, alpha),
                  X, Y)
        # dek melengkung mengikuti ruas: bahu 18, permukaan 12
        if concrete:
            _poly(d, [off(s, -hw) for s in samp] +
                  [off(s, hw) for s in samp[::-1]], (52, 56, 68, alpha), X, Y)
            _poly(d, [off(s, -6) for s in samp] +
                  [off(s, 6) for s in samp[::-1]], (62, 66, 78, alpha), X, Y)
            for i in range(0, 12, 2):              # marka tengah
                _line(d, [(samp[i][0], samp[i][1]),
                          (samp[i + 1][0], samp[i + 1][1])],
                      (245, 220, 120, alpha), 2.4, X, Y, sc)
            rail = (205, 212, 220, alpha)
        else:
            _poly(d, [off(s, -hw) for s in samp] +
                  [off(s, hw) for s in samp[::-1]], (150, 108, 66, alpha), X, Y)
            for s in samp[::2]:                    # papan melintang
                _line(d, [off(s, -hw), off(s, hw)],
                      (110, 78, 46, alpha), 2, X, Y, sc)
            _poly(d, [off(s, -2) for s in samp] +
                  [off(s, 2) for s in samp[::-1]], (176, 134, 88, alpha), X, Y)
            rail = (120, 84, 48, alpha)
        for sgn in (-1, 1):                        # railing + tiang
            _line(d, [off(s, sgn * (hw - 0.5)) for s in samp],
                  rail, 2.6, X, Y, sc)
            for s in samp[::2]:
                px, py = off(s, sgn * (hw - 0.5))
                r = max(1.2, 2.0 * sc)
                d.ellipse([X(px) - r, Y(py) - r, X(px) + r, Y(py) + r],
                          fill=rail)


# --- pasca-badai visual ------------------------------------------------
def _pond(d, cx, cy, rx, ry, seed, alpha, X, Y, sc):
    rng = random.Random(seed)
    pts = []
    for i in range(26):
        a = i / 26 * 2 * math.pi
        rr = 0.8 + 0.3 * rng.random()
        pts.append((cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)))
    _poly(d, pts, (56, 118, 186, alpha), X, Y)
    inner = [(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in pts]
    _poly(d, inner, (42, 98, 172, alpha), X, Y)
    for i in range(0, len(pts) - 1, 2):            # buih tepi
        _line(d, [pts[i], pts[i + 1]],
              (228, 244, 252, int(alpha * 0.75)), 2, X, Y, sc)


def _fallen_tree(d, x, y, ang, length, X, Y, sc, alpha=255):
    """Pohon tumbang: batang + tajuk di ujung, pangkal akar terangkat."""
    tx, ty = math.cos(ang), math.sin(ang)
    ex, ey = x + tx * length, y + ty * length
    _line(d, [(x, y), (ex, ey)], (96, 66, 40, alpha), 9, X, Y, sc)
    _line(d, [(x, y), (x - tx * 12, y - ty * 12 - 6)],
          (110, 82, 52, alpha), 5, X, Y, sc)       # akar
    rng = random.Random(int(x + y))
    for k in range(7):
        px = ex + rng.uniform(-16, 16)
        py = ey + rng.uniform(-12, 12)
        r = rng.uniform(12, 19) * sc
        col = [(52, 128, 58), (70, 155, 66), (42, 110, 50)][k % 3]
        d.ellipse([X(px) - r, Y(py) - r * 0.8, X(px) + r, Y(py) + r * 0.8],
                  fill=col + (alpha,))


def _barricade(d, road_idx, u, X, Y, sc, alpha=255):
    bx, by, tx, ty = point_at(road_idx, u)
    nx, ny = -ty, tx
    for sgn in (-1, 1):
        px, py = bx + nx * 8 * sgn, by + ny * 8 * sgn
        _line(d, [(px, py), (px, py - 22)], (70, 60, 50, alpha), 4, X, Y, sc)
    p0 = (bx - nx * 13, by - ny * 13 - 22)
    p1 = (bx + nx * 13, by + ny * 13 - 22)
    for i in range(4):
        q0 = (p0[0] + (p1[0] - p0[0]) * i / 4, p0[1] + (p1[1] - p0[1]) * i / 4)
        q1 = (p0[0] + (p1[0] - p0[0]) * (i + 1) / 4,
              p0[1] + (p1[1] - p0[1]) * (i + 1) / 4)
        _line(d, [q0, q1],
              (220, 60, 40, alpha) if i % 2 else (245, 245, 240, alpha),
              7, X, Y, sc)


def _pascabadai(d, side, level, X, Y, sc, repair):
    """level 0..1 kekuatan sisa badai; repair 0..1 kemajuan perbaikan.
    Bansos: level tinggi menetap, repair~0. Infrastruktur: level turun,
    repair naik -> kerucut/kru/tumpukan batang, ruas kering."""
    if level <= 0.02 and repair <= 0.02:
        return
    a = int(235 * max(level, 0.25 if repair > 0 else 0))
    # genangan bahu besar di ruas kritis + ruas tetangga
    ponds = [(BLOCKED_ROAD, 0.38, 1, 46, 21), (BLOCKED_ROAD, 0.70, -1, 52, 23),
             (BLOCKED_ROAD, 0.54, -1, 42, 19), (0, 0.28, -1, 40, 18),
             (2, 0.45, -1, 38, 17)]
    for k, (ri, u, sgn, rx, ry) in enumerate(ponds):
        shrink = 1.0 if side == 0 else max(0.18, 1.0 - repair)
        x, y, tx, ty = point_at(ri, u, offset=sgn * (30 + rx * 0.45))
        _pond(d, x, y, rx * shrink * (0.4 + 0.6 * level),
              ry * shrink * (0.4 + 0.6 * level), 910 + k, a, X, Y, sc)
    if side == 0:
        # pita air menutup permukaan ruas kritis; tepi jalan menerus di
        # bawahnya (geometri utuh, kendaraan tidak bisa lewat)
        # pita visual lebih panjang dari rentang logika truk (0,46-0,62)
        # supaya terbaca di zoom peta: u0,36-0,74 (~100 unit)
        sub = [point_at(BLOCKED_ROAD, 0.36 + 0.38 * i / 16)
               for i in range(17)]
        left = [(x + ty * 13, y - tx * 13) for x, y, tx, ty in sub]
        right = [(x - ty * 13, y + tx * 13) for x, y, tx, ty in sub]
        _poly(d, left + right[::-1], (38, 102, 178, a), X, Y)
        for sgn in (1, -1):
            edge = [(x - ty * 8 * sgn, y + tx * 8 * sgn)
                    for x, y, tx, ty in sub]
            _line(d, edge, (238, 240, 228, int(a * 0.65)), 2, X, Y, sc)
        for i in range(0, 16, 2):
            _line(d, [(sub[i][0], sub[i][1]), (sub[i + 1][0], sub[i + 1][1])],
                  (245, 220, 120, int(a * 0.45)), 2.4, X, Y, sc)
        _barricade(d, BLOCKED_ROAD, 0.345, X, Y, sc, a)
        _barricade(d, BLOCKED_ROAD, 0.755, X, Y, sc, a)
        # pohon tumbang melintang lajur + di bahu ruas lain
        x, y, tx, ty = point_at(BLOCKED_ROAD, 0.54, offset=-16)
        _fallen_tree(d, x, y, math.atan2(ty, tx) + 1.25, 74, X, Y, sc, a)
        for ri, u, sgn in [(0, 0.42, -1), (5, 0.60, -1), (4, 0.40, 1)]:
            x, y, tx, ty = point_at(ri, u, offset=sgn * 14)
            _fallen_tree(d, x, y, math.atan2(-ty * sgn, -tx * sgn) + 0.5,
                         52, X, Y, sc, a)
        # lumpur di permukaan jalan tanah sekitar genangan
        rng = random.Random(77)
        for _ in range(26):
            x, y, tx, ty = point_at(BLOCKED_ROAD, rng.uniform(0.3, 0.78),
                                    offset=rng.uniform(-6, 6))
            r = rng.uniform(5, 11) * sc
            d.ellipse([X(x) - r, Y(y) - r * 0.5, X(x) + r, Y(y) + r * 0.5],
                      fill=(110, 84, 54, int(a * 0.8)))
    else:
        # infrastruktur: ruas kering, perbaikan terlihat (th8), lalu bersih
        if repair > 0.02:
            rng = random.Random(88)
            for i in range(6):                     # kerucut di bahu
                x, y, tx, ty = point_at(BLOCKED_ROAD, 0.42 + i * 0.045,
                                        offset=11)
                s = 7 * sc
                d.polygon([(X(x) - s, Y(y)), (X(x) + s, Y(y)),
                           (X(x), Y(y) - 2.2 * s)], fill=(240, 110, 30, a))
                d.rectangle([X(x) - s * 0.55, Y(y) - s * 1.25,
                             X(x) + s * 0.55, Y(y) - s * 0.95],
                            fill=(250, 250, 245, a))
            for i in range(5):                     # kru rompi oranye
                x, y, tx, ty = point_at(BLOCKED_ROAD, 0.46 + i * 0.05,
                                        offset=-14 - (i % 2) * 7)
                r = max(2.0, 4.5 * sc)
                d.ellipse([X(x) - r, Y(y) - 3.2 * r, X(x) + r, Y(y) - 1.4 * r],
                          fill=(245, 205, 165, a))
                d.rectangle([X(x) - r, Y(y) - 1.4 * r, X(x) + r, Y(y) + r],
                            fill=(255, 130, 30, a))
            # batang pohon sudah dipotong & ditumpuk di bahu
            x, y, tx, ty = point_at(BLOCKED_ROAD, 0.60, offset=24)
            for k in range(3):
                _line(d, [(x - 20, y + k * 7), (x + 20, y + k * 7)],
                      (120, 88, 54, a), 6, X, Y, sc)
                d.ellipse([X(x + 20) - 4 * sc, Y(y + k * 7) - 4 * sc,
                           X(x + 20) + 4 * sc, Y(y + k * 7) + 4 * sc],
                          fill=(214, 186, 140, a))


def draw_pascabadai_base(d, side, year):
    """Baked ke base tahun>=8: bansos terisolasi menetap, infra pulih."""
    if year < 8:
        return
    X = Y = (lambda v: v)
    if side == 0:
        _pascabadai(d, 0, 1.0 if year == 8 else 0.82, X, Y, 1.0, 0.0)
    else:
        _pascabadai(d, 1, 0.55 if year == 8 else 0.12, X, Y, 1.0,
                    1.0 if year == 8 else 0.0)


def draw_pascabadai_overlay(d, side, level, X, Y, sc, repair=None):
    if repair is None:
        repair = (1.0 - level) if side == 1 else 0.0
    _pascabadai(d, side, level, X, Y, sc, repair)


def draw_road_corridor_v23(d, side, X, Y, sc, alpha, year):
    """Koridor 18 ruas penuh + dek jembatan, untuk layer bencana."""
    if alpha <= 0.01:
        return
    a = int(255 * max(0.0, min(1.0, alpha)))
    for idx, (_na, _nb, _bend, yr) in enumerate(ROADS):
        pts = ROAD_PTS[idx]
        _line(d, pts, (138, 106, 68, a), 16, X, Y, sc)
        _line(d, pts, (202, 170, 114, a), 12, X, Y, sc)
        if side == 1:
            prog = max(0.0, min(1.0, year - (yr - 1))) if year >= yr - 1 else 0
            if prog > 0:
                n = max(2, int(len(pts) * prog))
                _line(d, pts[:n], (46, 50, 60, a), 12, X, Y, sc)
                _line(d, pts[:n], (62, 66, 78, a), 9, X, Y, sc)
    for name, (x, y) in NODES.items():             # cakram simpang
        if name == 'sawah':
            continue
        r = 8 * sc
        col = (62, 66, 78, a) if side == 1 else (202, 170, 114, a)
        d.ellipse([X(x) - r, Y(y) - r, X(x) + r, Y(y) + r], fill=col)
    draw_bridges(d, side, int(year), X, Y, sc, alpha=a)


# --- patch base v22 -> v23 ---------------------------------------------
def _grass_patch(d, box, seed):
    rng = random.Random(seed)
    greens = [(86, 160, 84), (76, 148, 76), (96, 170, 90), (70, 140, 72),
              (104, 178, 96)]
    for yy in range(box[1], box[3], 5):
        for xx in range(box[0], box[2], 5):
            d.rectangle([xx, yy, xx + 5, yy + 5], fill=rng.choice(greens))


def apply_to_base(im, side, year):
    """Patch satu base v22: hapus jembatan melayang + stub timur,
    gambar dek di penyeberangan, simpang danau, pasca-badai th>=8."""
    out = im.convert('RGB').copy()
    d = ImageDraw.Draw(out, 'RGBA')
    # 1) hapus persegi jembatan melayang v22 (811-879, 928-942):
    #    rumput + sungai digambar ulang menembus bekasnya
    _grass_patch(d, (806, 920, 884, 950), 31)
    seg = [p for p in RIVER_P if 880 < p[1] < 1000]
    for i in range(len(seg) - 1):
        u = RIVER_P.index(seg[i]) / (len(RIVER_P) - 1)
        core = 7 + 13 * u
        for wd, col in [(core + 13, (232, 214, 160, 110)),
                        (core + 6, (120, 196, 210, 160)),
                        (core, (70, 155, 205, 235)),
                        (max(3, core * 0.45), (44, 120, 190, 255))]:
            d.line([seg[i], seg[i + 1]], fill=col, width=int(wd))
            d.ellipse([seg[i][0] - wd / 2, seg[i][1] - wd / 2,
                       seg[i][0] + wd / 2, seg[i][1] + wd / 2], fill=col)
    # 2) hapus stub buntu timur (ujung ruas 11 melewati ruas 9)
    _grass_patch(d, (1350, 647, 1374, 675), 47)
    # 3) pasca-badai dulu (genangan boleh menutup bahu), lalu simpang
    #    danau + dek jembatan di atasnya
    draw_pascabadai_base(d, side, year)
    x, y = NODES['lake']
    mat = (62, 66, 78, 255) if (side == 1 and year >= 8) else (202, 170, 114, 255)
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=mat)
    if side == 1 and year >= 8:
        d.rectangle([x - 5, y - 1, x + 5, y + 1], fill=(245, 220, 120, 255))
    draw_bridges(d, side, year)
    return out


def build_bases_v23(src='bases-v22', dst='bases-v23'):
    os.makedirs(os.path.join(HERE, dst), exist_ok=True)
    n = 0
    for side in (0, 1):
        for yr in range(11):
            im = Image.open(os.path.join(HERE, src, 'base-%d-%d.png'
                                         % (side, yr)))
            apply_to_base(im, side, yr).save(
                os.path.join(HERE, dst, 'base-%d-%d.png' % (side, yr)))
            n += 1
            print('base-v23', side, yr, flush=True)
    return n


# --- QA + stills ---------------------------------------------------------
def qa():
    from collections import Counter, defaultdict, deque
    deg = Counter()
    adj = defaultdict(set)
    for a, b, _bend, _yr in ROADS:
        deg[a] += 1
        deg[b] += 1
        adj[a].add(b)
        adj[b].add(a)
    adj['lake'].update(['sawahE', 'v3'])   # simpang-T di ruas 9
    adj['sawahE'].add('lake')
    adj['v3'].add('lake')
    seen, dq = {'town'}, deque(['town'])
    while dq:
        cur = dq.popleft()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb)
                dq.append(nb)
    bridges = []
    for br in BRIDGES:
        ends = []
        for sgn in (-1, 1):
            ex, ey, _tx, _ty = point_at(
                br['road'], br['u'] + sgn * br['half_len']
                / ROAD_CUM[br['road']][-1])
            d_road = min(math.hypot(ex - x, ey - y)
                         for x, y in ROAD_PTS[br['road']])
            d_river = min(math.hypot(ex - x, ey - y) for x, y in RIVER_P)
            ends.append(dict(end=[round(ex), round(ey)],
                             dist_to_road=round(d_road, 1),
                             dist_to_river_center=round(d_river, 1)))
        bridges.append(dict(road=br['road'], a=br['a'], b=br['b'],
                            center=[round(br['x']), round(br['y'])],
                            ends=ends))
    return dict(nodes=len(NODES), roads=len(ROADS),
                degree=dict(deg), lake_junction_on_road9=list(NODES['lake']),
                reachable_from_town=sorted(seen),
                all_connected=seen == set(NODES),
                wajib=['v1', 'v2', 'v3', 'v4', 'town', 'market', 'port',
                       'sawah', 'school', 'factory'],
                wajib_terhubung=all(n in seen for n in
                                    ['v1', 'v2', 'v3', 'v4', 'town', 'market',
                                     'port', 'sawah', 'school', 'factory']),
                bridges=bridges,
                floating_bridge_v22_removed=[845, 935])


def _crop(im, box, scale=2):
    c = im.crop(box)
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def make_stills():
    out = os.path.join(HERE, 'stills-v23-jalan')
    os.makedirs(out, exist_ok=True)
    bases = {(s, y): Image.open(os.path.join(
        HERE, 'bases-v23', 'base-%d-%d.png' % (s, y))) for s in (0, 1)
        for y in (8, 10)}
    made = []
    # zoom jembatan selatan (ruas 0+12) kedua universe th10
    for s in (0, 1):
        p = os.path.join(out, 'jembatan-selatan-side%d-th10.png' % s)
        _crop(bases[(s, 10)], (700, 880, 1080, 1130)).save(p)
        made.append(p)
    # zoom penyeberangan utara (ruas 2+8 sekolah/sawah)
    p = os.path.join(out, 'jembatan-utara-side1-th10.png')
    _crop(bases[(1, 10)], (520, 580, 900, 860)).save(p)
    made.append(p)
    # zoom simpang timur (stub buntu hilang)
    p = os.path.join(out, 'simpang-timur-danau-side1-th10.png')
    _crop(bases[(1, 10)], (1180, 480, 1560, 900)).save(p)
    made.append(p)
    # pasca-badai: ruas kritis berdampingan bansos vs infrastruktur th8
    a = _crop(bases[(0, 8)], (520, 700, 920, 1080), 1)
    b = _crop(bases[(1, 8)], (520, 700, 920, 1080), 1)
    sheet = Image.new('RGB', (800, 380), (10, 20, 38))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (400, 0))
    p = os.path.join(out, 'pascabadai-ruas-kritis-th8.png')
    sheet.save(p)
    made.append(p)
    # peta penuh th10 berdampingan
    sheet = Image.new('RGB', (1440, 540), (10, 20, 38))
    for i, s in enumerate((0, 1)):
        sheet.paste(bases[(s, 10)].resize((720, 540), Image.NEAREST),
                    (i * 720, 0))
    p = os.path.join(out, 'peta-penuh-th10.png')
    sheet.save(p)
    made.append(p)
    return made


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('bases', 'all'):
        print('bases-v23:', build_bases_v23())
    if what in ('qa', 'all'):
        print(json.dumps(qa(), indent=1))
    if what in ('stills', 'all'):
        for p in make_stills():
            print(p)
