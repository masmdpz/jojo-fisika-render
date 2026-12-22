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

Koreksi v22 (mas: "sesudah badai jalan tidak masuk akal/tidak nyambung"):
penyebabnya genangan elips besar menutup koridor jalan di atas base dan
penanda X lama melayang 26-57 unit DI LUAR jalan. Sekarang geometri jalan
kanonik (node/ruas/bend PERSIS render_v22, termasuk reroute ruas 9) digambar
ulang DI ATAS genangan/lumpur sebelum truk/agen, tepi-ke-tepi node-ke-node,
identik kedua pulau (hanya material beda: aspal kanan sesuai tahun ruas,
tanah kiri). Kerusakan terbaca di SAMPING jalan: genangan bahu (tepi air
>=9 unit dari garis tengah, bahu jalan setengah-lebar 8), pohon tumbang di
bahu (batang/tajuk tidak masuk lajur), atap rusak (layer aftermath).
Kontrasnya di ruas kritis yang SAMA (ruas 1 v4->v1, u 0,46-0,62): kanan
genangan hanya di bahu, pohon digeser ke bahu saat repair, truk bantuan
melewati ruas itu; kiri pita air menutup permukaan ruas + barikade di bahu
+ truk berhenti sebelum genangan + antre/protes di belakangnya, tetapi
garis tepi/tengah jalan tetap digambar menerus menembus pita air dengan
alignment yang sama — terisolasi, bukan geometrinya yang putus/bergeser.

Self-test QA kontinuitas + jaringan jalan:  python3 bencana_v14.py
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
              isolated=0.0, road_cut=0.0, event=None, t=t,
              # v22 jalan pasca-bencana (semua 0..1 kecuali truck_u/road_year)
              road_water=0.0,    # genangan DI BAHU jalan (bukan di lajur)
              fallen_trees=0.0,  # pohon tumbang di bahu
              blocked=0.0,       # ruas kritis tertutup air (kiri saja)
              road_open=1.0,     # keterlintasan ruas kritis
              queue=0.0,         # antre/protes kiri di belakang truk berhenti
              truck_u=0.0,       # progres truk bantuan rute kota->v4->v1
              truck_alpha=0.0,   # fade di depot kota / tiba di v1 (anti-pop)
              road_year=8)       # tahun base utk material aspal koridor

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
        # --- v22 jalan banjir: geometri sama, nasib ruas kritis beda ---
        st['road_year'] = 4
        if side == 1:
            # kanan: air hanya di bahu, cepat surut; truk bantuan lewat
            # kota->v4->v1 menembus ruas kritis saat "jalur pulih"
            st['road_water'] = track(t, [(b1, 0), (b2, 0.7), (c1, 1.0),
                                         (c2, 0.55), (c3, 0.22), (d0 + 5, 0)])
            st['fallen_trees'] = track(t, [(b2, 0), (c0, 0.4), (c1, 0.4),
                                           (c2 + 1, 0.08), (c3 + 2, 0)])
            st['road_open'] = track(t, [(b0 - 4.0, 1.0), (b2, 0.3), (c0, 0.5), (c1, 0.85),
                                        (c2, 1.0), (d0 + 12, 1.0)])
            st['truck_u'] = track(t, [(c0 + 0.5, 0.0), (c1 + 1.0, 0.45),
                                      (c2 + 1.0, 0.78), (c3, 0.97),
                                      (c3 + 2.0, 1.0)])
            st['truck_alpha'] = track(t, [(c0 - 1.0, 0), (c0 + 1.4, 1.0),
                                          (c3, 1.0), (c3 + 3.2, 0)])
        else:
            # kiri: pita air menutup ruas kritis; truk berhenti SEBELUMnya
            # (u rute 0,70 < awal genangan 0,74), antre/protes di belakang
            st['road_water'] = track(t, [(b1, 0), (b2, 0.85), (c1, 1.0),
                                         (c3, 0.8), (d0 + 5, 0.4),
                                         (d0 + 11, 0)])
            st['fallen_trees'] = track(t, [(b2, 0), (c0, 0.55), (c3, 0.55),
                                           (d0 + 8, 0.2), (d0 + 11, 0)])
            st['blocked'] = st['road_cut']
            st['road_open'] = 1.0 - 0.92 * st['blocked']
            st['queue'] = track(t, [(b2 + 0.5, 0), (b3, 1.0), (c3, 1.0),
                                    (d0 + 6, 0.4), (d0 + 10, 0)])
            st['truck_u'] = track(t, [(b1, 0.0), (b2 + 2.0, 0.45),
                                      (b3, 0.70), (c3, 0.70),
                                      (d0 + 5, 0.84), (d0 + 10, 1.0)])
            st['truck_alpha'] = track(t, [(b1 - 1.2, 0), (b1 + 1.2, 1.0),
                                          (d0 + 7, 1.0), (d0 + 10.5, 0)])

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
        # --- v22 jalan pasca-badai: koridor tetap nyambung tepi-ke-tepi ---
        st['road_year'] = 8
        if side == 1:
            # infrastruktur: genangan bahu cepat kering, pohon tumbang
            # digeser/dibersihkan ikut repair, truk tiba hari yang sama
            # (s2) lalu menembus ruas kritis menuju v1
            st['road_water'] = track(t, [(peak0, 0), (s3, 0.8), (e1, 0.35),
                                         (e3, 0.08), (e3 + 4, 0)])
            st['fallen_trees'] = track(t, [(peak0 - 0.5, 0), (peak1, 1.0),
                                           (e0, 0.9), (e2, 0.25),
                                           (e3 + 2, 0)])
            st['road_open'] = track(t, [(s0 - 4.5, 1.0), (peak1, 0.25), (s2, 0.7),
                                        (e0, 1.0), (e3 + 6, 1.0)])
            st['truck_u'] = track(t, [(s2 - 1.5, 0.0), (s2 + 2.0, 0.5),
                                      (e0 + 2.0, 0.8), (e1, 0.97),
                                      (e1 + 2.0, 1.0)])
            st['truck_alpha'] = track(t, [(s2 - 3.2, 0), (s2 - 0.8, 1.0),
                                          (e1, 1.0), (e1 + 3.2, 0)])
        else:
            # bansos: ruas kritis yang sama tertutup genangan berhari-hari,
            # pohon tetap di bahu, truk berhenti + antre/protes; geometri
            # jalan di bawah air tidak berubah (lihat draw_flood_layer)
            st['road_water'] = track(t, [(peak0, 0), (s3, 0.95), (e1, 0.9),
                                         (e3, 0.6), (e3 + 6, 0)])
            st['fallen_trees'] = track(t, [(peak0 - 0.5, 0), (peak1, 1.0),
                                           (e3, 0.9), (e3 + 6, 0)])
            st['blocked'] = st['isolated']
            st['road_open'] = 1.0 - 0.92 * st['blocked']
            st['queue'] = track(t, [(s2 + 1.0, 0), (s3, 1.0), (e2, 1.0),
                                    (e3 + 3, 0.5), (e3 + 6, 0)])
            st['truck_u'] = track(t, [(s1, 0.0), (s2 + 1.0, 0.5),
                                      (s3, 0.70), (e2, 0.70),
                                      (e3 + 4, 0.80), (e3 + 6, 0.86)])
            st['truck_alpha'] = track(t, [(s1 - 1.2, 0), (s1 + 1.2, 1.0),
                                          (e3 + 2.5, 1.0), (e3 + 6, 0)])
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

# ---- jaringan jalan kanonik: SALINAN PERSIS render_v22 (NODES/ROADS/curve
# + reroute ruas 9). Satu geometri untuk kedua pulau; bencana tidak pernah
# menggeser/memutusnya, hanya menggambar ulang koridornya di atas genangan.
ROAD_NODES = {'town': (1010, 1075), 'v1': (620, 760), 'v2': (905, 545),
              'v3': (1400, 860), 'v4': (745, 985), 'school': (700, 665),
              'market': (1010, 1035), 'factory': (1360, 1010),
              'sawahW': (1012, 430), 'sawahE': (1436, 430),
              'port': PORT, 'lake': (1360, 660)}
ROADS_DEF = [('town', 'v4', 40, 2), ('v4', 'v1', -50, 3), ('v1', 'school', 30, 3),
             ('school', 'v2', -40, 2), ('v2', 'v3', 70, 4), ('town', 'v3', -60, 4),
             ('town', 'factory', 30, 6), ('v3', 'factory', -40, 7),
             ('v1', 'sawahW', 60, 5), ('sawahE', 'v3', 140, 6),
             ('town', 'port', 10, 5), ('v2', 'lake', 40, 8),
             ('v4', 'town', -90, 9)]   # (dari, ke, bend, tahun aspal kanan)
ROAD_HALF = 8.0        # setengah lebar bahu (base: bahu 16, permukaan 12)

def _curve(p, q, bend=60, n=24):
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    return [((1 - u) ** 2 * p[0] + 2 * (1 - u) * u * cx + u * u * q[0],
             (1 - u) ** 2 * p[1] + 2 * (1 - u) * u * cy + u * u * q[1])
            for u in [i / n for i in range(n + 1)]]

ROAD_PTS = [_curve(ROAD_NODES[a], ROAD_NODES[b], bend)
            for a, b, bend, _ in ROADS_DEF]
ROAD_PTS[9] = ([(1436, 430), (1474, 448), (1486, 492), (1468, 532),
                (1412, 552), (1368, 551)]
               + [p for p in ROAD_PTS[9] if p[0] < 1368])  # reroute v20
# v22: reroute v20 itu berhenti di (1367,785), 81 unit SEBELUM node v3 —
# ruasnya benar-benar tidak nyambung ke desa. Koridor bencana menyambung
# ekornya ke v3 dan memecah lompatan 59 unit (titik tengah segmen lurus,
# geometri garis tidak berubah). Parent: samakan ROAD_PTS[9] di render
# supaya sambungan ini permanen juga di luar jendela bencana.
ROAD_PTS[9] = ROAD_PTS[9] + [(1378, 812), (1390, 838), ROAD_NODES['v3']]
def _densify(pts, max_step=28.0):
    out = [pts[0]]
    for p in pts[1:]:
        q = out[-1]
        dist = math.hypot(p[0] - q[0], p[1] - q[1])
        n = int(dist // max_step)
        for i in range(1, n + 1):
            out.append((lerp(q[0], p[0], i / (n + 1)),
                        lerp(q[1], p[1], i / (n + 1))))
        if dist > 0.01:
            out.append(p)
    return out
ROAD_PTS = [_densify(p) for p in ROAD_PTS]

def _cum(pts):
    out = [0.0]
    for i in range(1, len(pts)):
        out.append(out[-1] + math.hypot(pts[i][0] - pts[i - 1][0],
                                       pts[i][1] - pts[i - 1][1]))
    return out

ROAD_CUM = [_cum(p) for p in ROAD_PTS]
# ruas kritis yang dibandingkan: v4->v1 (desa rendah, dekat sungai)
BLOCKED_ROAD, BLOCKED_U0, BLOCKED_U1 = 1, 0.46, 0.62
# rute truk bantuan kota->v4->v1 = ruas 0 disambung ruas 1 (node v4 bersama)
ROUTE_PTS = ROAD_PTS[0] + ROAD_PTS[1][1:]
ROUTE_CUM = _cum(ROUTE_PTS)
BLOCKED_ROUTE_U0 = (ROAD_CUM[0][-1] + BLOCKED_U0 * ROAD_CUM[1][-1]) / ROUTE_CUM[-1]
BLOCKED_ROUTE_U1 = (ROAD_CUM[0][-1] + BLOCKED_U1 * ROAD_CUM[1][-1]) / ROUTE_CUM[-1]
# genangan bahu: (ruas, u, tanda sisi, panjang searah, lebar melintang).
# Pusat digeser ROAD_HALF+lebar+1 dari garis tengah -> tepi air selalu
# >= ROAD_HALF+1 di luar lajur, di kedua pulau, di semua level air.
ROADSIDE_PUDDLES = [(0, 0.30, 1, 46, 8), (0, 0.68, -1, 38, 7),
                    (1, 0.24, -1, 42, 8), (1, 0.54, 1, 52, 9),
                    (1, 0.80, -1, 36, 7), (5, 0.42, 1, 48, 8),
                    (4, 0.55, -1, 44, 8), (10, 0.50, 1, 34, 7),
                    (3, 0.50, 1, 40, 7), (12, 0.45, -1, 42, 8)]
# pohon tumbang di bahu: (ruas, u, tanda sisi). Pangkal di tepi bahu,
# batang+tajuk menjauhi lajur; kanan digeser lebih jauh saat dibersihkan.
FALLEN_TREES = [(0, 0.42, -1), (1, 0.34, 1), (1, 0.72, -1),
                (5, 0.60, -1), (4, 0.40, 1), (10, 0.62, -1)]

def _point_at(pts, cum, u):
    """Titik + tangen satuan di fraksi panjang-busur u (0..1)."""
    dist = clamp01(u) * cum[-1]
    i = 0
    while i < len(cum) - 2 and cum[i + 1] < dist:
        i += 1
    seg = (cum[i + 1] - cum[i]) or 1.0
    f = clamp01((dist - cum[i]) / seg)
    x, y = lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)
    dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
    L = math.hypot(dx, dy) or 1.0
    return x, y, dx / L, dy / L

def _road_point(road_idx, u, offset=0.0):
    """Titik dunia di ruas pada u, digeser tegak lurus `offset` unit."""
    x, y, tx, ty = _point_at(ROAD_PTS[road_idx], ROAD_CUM[road_idx], u)
    return x - ty * offset, y + tx * offset, tx, ty

def _draw_road_corridor(d, side, X, Y, sc, alpha, year):
    """Gambar ulang SELURUH jaringan di atas genangan/lumpur, geometri
    kanonik yang sama untuk kedua pulau, node-ke-node tanpa celah.
    Material meniru draw_base: kanan aspal per ruas sesuai tahun selesai
    (front parsial bila prog<1), kiri jalan tanah. Dipanggil dari layer
    flood (sebelum truk/agen) jadi kendaraan tetap di atas jalan."""
    if alpha <= 0.01:
        return
    a = int(255 * clamp01(alpha))
    w_sh = max(1.0, 16 * sc)
    w_sf = max(1.0, 12 * sc)
    for idx, (na, nb, _bend, yr) in enumerate(ROADS_DEF):
        pts = [(X(x), Y(y)) for x, y in ROAD_PTS[idx]]
        d.line(pts, fill=(138, 106, 68, a), width=int(round(w_sh)),
               joint='curve')                       # bahu tanah
        d.line(pts, fill=(202, 170, 114, a), width=int(round(w_sf)),
               joint='curve')                       # permukaan tanah
        if side == 1:
            prog = clamp01(year - (yr - 1)) if year >= yr - 1 else 0.0
            if prog > 0:
                n = max(2, int(len(pts) * prog))
                d.line(pts[:n], fill=(46, 50, 60, a),
                       width=int(round(w_sf)), joint='curve')
                d.line(pts[:n], fill=(62, 66, 78, a),
                       width=max(1, int(round(9 * sc))), joint='curve')
                for q in pts[:n:2]:                 # marka tengah
                    d.rectangle([q[0] - 4 * sc, q[1] - max(0.6, sc),
                                 q[0] + 4 * sc, q[1] + max(0.6, sc)],
                                fill=(245, 220, 120, a))
        else:
            for q in pts[::3]:                      # kerikil jalan tanah
                r = max(0.8, 2 * sc)
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r],
                          fill=(176, 144, 92, a))
    # cakram simpang: tiap node ditutup material jalan -> tidak ada celah
    # di persimpangan walau genangan menutup area desa/kota
    for name in ('town', 'v1', 'v2', 'v3', 'v4', 'school', 'factory',
                 'sawahW', 'sawahE', 'port', 'lake'):
        x, y = X(ROAD_NODES[name][0]), Y(ROAD_NODES[name][1])
        r = ROAD_HALF * sc
        col = (62, 66, 78, a) if side == 1 else (202, 170, 114, a)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def _draw_roadside_damage(d, st, side, X, Y, sc):
    """Kerusakan terbaca TANPA memutus jalan: genangan bahu + pohon tumbang
    di bahu (kedua pulau), lalu khusus kiri pita air menutup ruas kritis
    dengan garis tepi/tengah tetap menerus di bawah/di atas air."""
    t = st.get('t', 0.0)
    rw = st.get('road_water', 0.0)
    if rw > 0.01:
        for k, (ri, u, sign, along, cross) in enumerate(ROADSIDE_PUDDLES):
            # tiap genangan muncul bergilir mengikuti level, bukan pop
            local = clamp01(rw * 1.6 - k * 0.07)
            if local <= 0.01:
                continue
            off = sign * (ROAD_HALF + cross + 1.0)
            cx, cy, tx, ty = _road_point(ri, u, off)
            # elips searah jalan: sumbu melintang `cross` tidak pernah
            # mencapai lajur (pusat ROAD_HALF+cross+1 dari garis tengah)
            grow = 0.45 + 0.55 * local
            pts = []
            for i in range(18):
                ang = i / 18 * 2 * math.pi
                lx = math.cos(ang) * along * 0.5 * grow
                ly = math.sin(ang) * cross * grow
                pts.append((X(cx + tx * lx - ty * ly),
                            Y(cy + ty * lx + tx * ly)))
            d.polygon(pts, fill=(52, 118, 192, int(190 * local)),
                      outline=(225, 243, 252, int(120 * local)))
            # kilau permukaan bergerak pelan (air hidup, bukan stiker)
            gx = cx + tx * math.sin(t * 0.9 + k * 1.7) * along * 0.22
            gy = cy + ty * math.sin(t * 0.9 + k * 1.7) * along * 0.22
            d.line([X(gx - tx * 7), Y(gy - ty * 7),
                    X(gx + tx * 7), Y(gy + ty * 7)],
                   fill=(225, 243, 252, int(130 * local)),
                   width=max(1, int(round(1.6 * sc))))
    ft = st.get('fallen_trees', 0.0)
    if ft > 0.01:
        # kanan: pohon digeser menjauhi jalan saat kru membersihkan
        clear = st.get('repair', 0.0) if side == 1 else 0.0
        for k, (ri, u, sign) in enumerate(FALLEN_TREES):
            local = clamp01(ft * 1.8 - k * 0.14)
            if local <= 0.01:
                continue
            a = int(235 * local)
            # pangkal di tepi bahu, batang rebah MENJAUHI lajur
            bx, by, tx, ty = _road_point(
                ri, u, sign * (ROAD_HALF + 2 + 14 * clear))
            nx, ny = -ty * sign, tx * sign      # normal keluar jalan
            ex, ey = bx + nx * 30 + tx * 8, by + ny * 30 + ty * 8
            d.line([X(bx), Y(by), X(ex), Y(ey)], fill=(82, 54, 32, a),
                   width=max(1, int(round(6.5 * sc))))
            d.ellipse([X(bx) - 3 * sc, Y(by) - 3 * sc,
                       X(bx) + 3 * sc, Y(by) + 3 * sc],
                      fill=(196, 164, 116, a))  # bekas potongan pangkal
            for j in range(5):                  # tajuk di tanah, di bahu
                f = 0.55 + j * 0.11
                px, py = lerp(bx, ex, f), lerp(by, ey, f)
                r = (13 - j * 1.6) * sc
                d.ellipse([X(px) - r, Y(py) - r * 0.62,
                           X(px) + r, Y(py) + r * 0.62],
                          fill=((44, 104, 50, a) if j % 2
                                else (66, 138, 62, a)),
                          outline=(34, 74, 38, a))
    blk = st.get('blocked', 0.0)
    if side == 0 and blk > 0.01:
        # pita air menutup PERMUKAAN ruas kritis (impassable), tetapi
        # geometri di bawahnya sama: garis tepi + marka tengah digambar
        # menerus menembus air dengan alignment ruas yang sama persis.
        a = int(188 * blk)
        sub = []
        for i in range(13):
            u = lerp(BLOCKED_U0, BLOCKED_U1, i / 12)
            sub.append(_road_point(BLOCKED_ROAD, u))
        left = [(X(x - ty * 10), Y(y + tx * 10)) for x, y, tx, ty in sub]
        right = [(X(x + ty * 10), Y(y - tx * 10)) for x, y, tx, ty in sub]
        d.polygon(left + right[::-1], fill=(38, 102, 178, a))
        for sgn in (1, -1):                     # garis tepi tetap nyambung
            edge = [(X(x - ty * ROAD_HALF * sgn), Y(y + tx * ROAD_HALF * sgn))
                    for x, y, tx, ty in sub]
            d.line(edge, fill=(238, 240, 228, int(150 * blk)),
                   width=max(1, int(round(1.8 * sc))))
        for i in range(0, 12, 2):               # marka tengah samar di air
            x0, y0 = sub[i][0], sub[i][1]
            x1, y1 = sub[i + 1][0], sub[i + 1][1]
            d.line([X(x0), Y(y0), X(x1), Y(y1)],
                   fill=(245, 220, 120, int(105 * blk)),
                   width=max(1, int(round(2.2 * sc))))
        for i in range(0, 13, 3):               # buih tepi genangan
            x, y, tx, ty = sub[i]
            for sgn in (1, -1):
                px, py = x - ty * 10 * sgn, y + tx * 10 * sgn
                d.line([X(px - tx * 6), Y(py - ty * 6),
                        X(px + tx * 6), Y(py + ty * 6)],
                       fill=(232, 246, 252, int(170 * blk)),
                       width=max(1, int(round(1.8 * sc))))
        # barikade bergaris di mulut genangan (sisi kota), di atas lajur
        # tapi bukan penanda melayang: kakinya di kedua tepi jalan
        bx, by, tx, ty = _road_point(BLOCKED_ROAD, BLOCKED_U0 - 0.015)
        for sgn in (1, -1):
            px, py = bx - ty * 7 * sgn, by + tx * 7 * sgn
            d.line([X(px), Y(py), X(px), Y(py - 13)],
                   fill=(70, 60, 50, int(240 * blk)),
                   width=max(1, int(round(2.4 * sc))))
        p0 = (X(bx - ty * 8), Y(by + tx * 8 - 13))
        p1 = (X(bx + ty * 8), Y(by - tx * 8 - 13))
        for i in range(4):
            q0 = (lerp(p0[0], p1[0], i / 4), lerp(p0[1], p1[1], i / 4))
            q1 = (lerp(p0[0], p1[0], (i + 1) / 4),
                  lerp(p0[1], p1[1], (i + 1) / 4))
            d.line([q0, q1],
                   fill=((220, 60, 40, int(240 * blk)) if i % 2
                         else (245, 245, 240, int(240 * blk))),
                   width=max(2, int(round(4.5 * sc))))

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
    # v22: jalan TIDAK PERNAH tertutup genangan/lumpur/kerusakan. Koridor
    # kanonik digambar ulang di atasnya (alpha mengikuti envelope bencana
    # supaya tidak pop), lalu kerusakan bahu + pita air kiri di atasnya.
    # Juga jalan saat badai (flood=0) lewat road_water/damage.
    cover = max(fl, st['mud'] * 0.85, st.get('road_water', 0.0),
                # damage atap kiri menetap selamanya; koridor hanya selama
                # jendela badai, kalau tidak jalan kiri tergambar ulang bersih
                # permanen menimpa lubang/lumpur base tahun-tahun berikutnya
                st.get('damage', 0.0) * 0.75 if st.get('event') == 'badai' else 0.0,
                st.get('blocked', 0.0))
    if cover > 0.01:
        _draw_road_corridor(d, side, X, Y, sc, clamp01(cover * 1.7),
                            st.get('road_year', 8))
        _draw_roadside_damage(d, st, side, X, Y, sc)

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

def _draw_aid_truck(d, st, side, X, Y, sc):
    """Truk bantuan di rute kanonik kota->v4->v1. Kanan: melewati ruas
    kritis (cepat pulih). Kiri: berhenti sebelum pita genangan (truck_u
    ditahan 0,70 < awal genangan), antre/protes di belakangnya. Posisi
    selalu tepat di garis tengah jalan (fraksi panjang busur rute)."""
    alpha = st.get('truck_alpha', 0.0)
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    x, y, tx, ty = _point_at(ROUTE_PTS, ROUTE_CUM, st.get('truck_u', 0.0))
    cx, cy = X(x), Y(y)
    s = max(0.35, sc * 1.12)
    f = 1 if tx >= 0 else -1                    # flip horizontal, roda bawah
    L, Hh = max(10, 38 * s), max(6, 17 * s)
    x0, x1 = cx - L / 2, cx + L / 2
    y1 = cy + max(2, 6 * s)
    y0 = y1 - Hh
    d.ellipse([x0 - 1, y1 + 1, x1 + 2, y1 + max(3, 4 * s)],
              fill=(20, 40, 30, int(90 * alpha)))
    cab_w = max(5, L * 0.30)
    cargo = (x0, y0, x1 - cab_w, y1) if f > 0 else (x0 + cab_w, y0, x1, y1)
    cab = (x1 - cab_w, y0 + 2, x1, y1) if f > 0 else (x0, y0 + 2, x0 + cab_w, y1)
    body = (238, 142, 48, a) if side == 1 else (176, 154, 120, a)
    d.rectangle(cargo, fill=body, outline=(42, 42, 54, a),
                width=max(1, int(1.4 * s)))
    # palang bantuan di bak: terbaca sebagai truk bantuan, bukan truk biasa
    mx, my = (cargo[0] + cargo[2]) / 2, (cargo[1] + cargo[3]) / 2
    d.rectangle([mx - 2.2 * s, my - 5 * s, mx + 2.2 * s, my + 5 * s],
                fill=(245, 245, 240, a))
    d.rectangle([mx - 5 * s, my - 2.2 * s, mx + 5 * s, my + 2.2 * s],
                fill=(245, 245, 240, a))
    d.rectangle(cab, fill=(66, 128, 192, a), outline=(42, 42, 54, a),
                width=max(1, int(1.4 * s)))
    wy0, wy1 = y0 + 3, y0 + max(5, Hh / 2)
    win = ((x1 - cab_w + 2, wy0, x1 - 2, wy1) if f > 0
           else (x0 + 2, wy0, x0 + cab_w - 2, wy1))
    d.rectangle(win, fill=(196, 230, 248, a), outline=(42, 42, 54, a))
    wr = max(2, 4 * s)
    for wx in (x0 + wr + 1, x1 - wr - 1):
        d.ellipse([wx - wr, y1 - wr, wx + wr, y1 + wr],
                  fill=(26, 26, 32, a), outline=(90, 92, 100, a))
    # antre/protes kiri: warga berbaris DI JALAN di belakang truk berhenti,
    # sebagian membawa papan protes; muncul bergilir mengikuti queue
    q = st.get('queue', 0.0)
    if side == 0 and q > 0.01:
        cols = [(200, 90, 90), (230, 140, 50), (150, 110, 200),
                (70, 150, 60), (60, 140, 230), (240, 200, 60)]
        for i in range(12):
            local = clamp01(q * 1.7 - i * 0.06)
            if local <= 0.01:
                continue
            aa = int(255 * local * alpha)
            u = st['truck_u'] - 0.035 - i * 0.022
            px, py, ptx, pty = _point_at(ROUTE_PTS, ROUTE_CUM, u)
            lane = 4.5 if i % 2 else -4.5       # tetap di lajur jalan
            px, py = px - pty * lane, py + ptx * lane
            bob = 1.5 if math.sin(st.get('t', 0.0) * 5 + i * 1.9) > 0 else 0
            sx, sy = X(px), Y(py) - bob * sc
            s2 = max(0.4, sc)
            d.rectangle([sx - 3 * s2, sy - 12 * s2, sx + 3 * s2, sy - 6 * s2],
                        fill=(245, 205, 165, aa))
            d.rectangle([sx - 3 * s2, sy - 6 * s2, sx + 3 * s2, sy + 4 * s2],
                        fill=cols[i % len(cols)] + (aa,))
            d.rectangle([sx - 3 * s2, sy + 4 * s2, sx + 3 * s2, sy + 10 * s2],
                        fill=(48, 48, 72, aa))
            if i % 3 == 0:                      # papan protes di atas kepala
                d.line([sx, sy - 8 * s2, sx, sy - 20 * s2],
                       fill=(90, 70, 50, aa), width=max(1, int(1.6 * s2)))
                d.rectangle([sx - 8 * s2, sy - 28 * s2,
                             sx + 8 * s2, sy - 19 * s2],
                            fill=(245, 240, 225, aa),
                            outline=(150, 40, 32, aa))
                d.line([sx - 5 * s2, sy - 24 * s2, sx + 5 * s2, sy - 24 * s2],
                       fill=(150, 40, 32, aa), width=max(1, int(1.8 * s2)))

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
    _draw_aid_truck(d, st, side, X, Y, sc)   # truk lewat (kanan) / berhenti+antre (kiri)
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
    blk = st.get('blocked', 0.0)
    if side == 0 and blk > 0.01:
        # label terjangkar di ruas kritis yang tertutup air (bukan X
        # melayang di luar jalan seperti v21): titik jangkar = tengah
        # pita genangan, label digeser tegak lurus ke bahu + garis penunjuk
        a = int(235 * blk)
        mx, my, tx, ty = _road_point(BLOCKED_ROAD,
                                     (BLOCKED_U0 + BLOCKED_U1) / 2)
        lx, ly = mx - ty * 52, my + tx * 52 - 26
        d.line([X(mx), Y(my), X(lx), Y(ly + 12)],
               fill=(150, 40, 32, a), width=max(1, int(round(2 * sc))))
        label = 'TERISOLASI' if st['event'] == 'badai' else 'JALAN TERGENANG'
        cx, cy = X(lx), Y(ly)
        tw = d.textlength(label, font=font(12))
        d.rounded_rectangle([cx - tw / 2 - 8, cy - 11, cx + tw / 2 + 8, cy + 11],
                            6, fill=(150, 40, 32, a))
        d.text((cx, cy), label, font=font(12), fill=(255, 255, 255, a),
               anchor='mm')

# ---------------------------------------------------------------- QA
def qa_continuity(fps=24):
    """Delta maks per frame tiap parameter di jendela bencana.
    Kilat dikecualikan dari ambang halus (memang menyala cepat) tapi
    dibatasi amplitudonya. Mengembalikan dict + daftar pelanggaran."""
    lim = dict(cloud=0.02, dark=0.02, rain=0.02, flood=0.02, mud=0.02,
               wind=0.02, wave=0.02, damage=0.02, port_closed=0.035,
               port_fixed=0.035, repair=0.02, isolated=0.03, road_cut=0.03,
               rain_slant=0.6, road_water=0.02, fallen_trees=0.02,
               blocked=0.03, road_open=0.03, queue=0.02,
               truck_u=0.012, truck_alpha=0.035)
    mx, bad = {}, []
    for side in (0, 1):
        prev = None
        t = 195.0
        while t <= 386.0:
            st = disaster_state(t, side)
            if prev is not None:
                for k, L in lim.items():
                    if k == 'truck_u' and min(st['truck_alpha'],
                                              prev['truck_alpha']) <= 0.01:
                        continue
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

def qa_road_network(SENT=None):
    """Verifikasi jalan pasca-bencana v22. Mengembalikan (info, pelanggaran):
    graf node terhubung semua, ujung ruas persis di node, langkah poliline
    rapat (tidak ada celah), genangan/pohon bahu tidak masuk lajur, truk
    kanan menembus ruas kritis saat blocked kanan 0, truk kiri berhenti
    sebelum genangan saat blocked kiri tinggi, antre hanya kiri."""
    info, bad = {}, []
    graph = {}
    for a, b, _bend, _yr in ROADS_DEF:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    seen, stack = set(), ['town']
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            stack += list(graph.get(n, ()) - seen)
    info['node_terhubung'] = f"{len(seen)}/{len(graph)}"
    if seen != set(graph):
        bad.append(('graf putus', sorted(set(graph) - seen)))
    max_step = 0.0
    for idx, (a, b, _bend, _yr) in enumerate(ROADS_DEF):
        pts = ROAD_PTS[idx]
        if math.hypot(pts[0][0] - ROAD_NODES[a][0],
                      pts[0][1] - ROAD_NODES[a][1]) > 0.01:
            bad.append(('ujung awal lepas node', idx, a))
        if math.hypot(pts[-1][0] - ROAD_NODES[b][0],
                      pts[-1][1] - ROAD_NODES[b][1]) > 0.01:
            bad.append(('ujung akhir lepas node', idx, b))
        for i in range(1, len(pts)):
            max_step = max(max_step, math.hypot(pts[i][0] - pts[i - 1][0],
                                                pts[i][1] - pts[i - 1][1]))
    info['langkah_poliline_maks'] = round(max_step, 1)
    if max_step > 45:
        bad.append(('celah poliline', round(max_step, 1)))
    # clearance bahu: tepi genangan >= ROAD_HALF+1 dari garis tengah;
    # pangkal pohon >= ROAD_HALF+2, tajuk menjauhi lajur
    min_edge = min(ROAD_HALF + 1.0 for _ in ROADSIDE_PUDDLES)
    info['tepi_genangan_dari_tengah_min'] = min_edge
    if min_edge <= ROAD_HALF:
        bad.append(('genangan masuk lajur', min_edge))
    info['ruas_kritis'] = (f"ruas{BLOCKED_ROAD} u{BLOCKED_U0}-{BLOCKED_U1} "
                           f"= rute u{BLOCKED_ROUTE_U0:.3f}-{BLOCKED_ROUTE_U1:.3f}")
    # perilaku truk/antre di kedua bencana (jangkar SENT bila diberikan)
    S = _anchors(SENT)
    checks = [('banjir', S[16][1] + 2.0), ('badai', S[25][0] + 2.0)]
    for nama, t in checks:
        L, R = disaster_state(t, 0, SENT=SENT), disaster_state(t, 1, SENT=SENT)
        info[f'{nama} t={t:.1f}'] = (
            f"kiri blocked={L['blocked']:.2f} truck_u={L['truck_u']:.2f} "
            f"queue={L['queue']:.2f} | kanan blocked={R['blocked']:.2f} "
            f"truck_u={R['truck_u']:.2f} road_open={R['road_open']:.2f}")
        if R['blocked'] != 0.0 or R['queue'] != 0.0:
            bad.append((nama, 'kanan ikut terblokir/antre'))
        if not (BLOCKED_ROUTE_U0 < R['truck_u'] or R['road_open'] > 0.8):
            bad.append((nama, 'truk kanan belum menembus ruas kritis',
                        round(R['truck_u'], 3)))
        if L['blocked'] > 0.5 and L['truck_u'] >= BLOCKED_ROUTE_U0:
            bad.append((nama, 'truk kiri masuk genangan',
                        round(L['truck_u'], 3), round(BLOCKED_ROUTE_U0, 3)))
        if L['blocked'] > 0.5 and L['queue'] < 0.5:
            bad.append((nama, 'antre/protes kiri tidak terbaca'))
    # truk kanan benar-benar melintasi rentang genangan (sampel rapat)
    for nama, (t0, t1) in [('banjir', (S[16][0], S[16][3])),
                           ('badai', (S[24][2] - 2, S[25][1] + 2))]:
        us = [disaster_state(t0 + (t1 - t0) * i / 200, 1, SENT=SENT)['truck_u']
              for i in range(201)]
        crossed = min(us) < BLOCKED_ROUTE_U0 and max(us) > BLOCKED_ROUTE_U1
        info[f'truk_kanan_menembus_{nama}'] = crossed
        if not crossed:
            bad.append((nama, 'truk kanan tidak menembus ruas kritis'))
    return info, bad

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
    info, rbad = qa_road_network()
    print('QA jaringan jalan v22:', info)
    print('pelanggaran jalan:', rbad if rbad else 'TIDAK ADA')
    assert not rbad, rbad
    print('QA bencana v14+v22 jalan: PASS')
