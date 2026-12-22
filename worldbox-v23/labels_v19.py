#!/usr/bin/env python3
"""Label peta anti-tabrakan WorldBox Owo v19 + patch v22.

V22: kartu foto pojok dihapus — hud_rects_frame mengabaikan
owo_anchor/owo_layout (tidak ada reservasi rail pojok lagi).
Banner label versi universe renderer (y46..116 + knob VS)
direservasi lewat UNIVERSE_RECTS (default universe=True) supaya
pelat label tidak tertutup/bertumpuk banner — v21 GUNUNG/HUTAN
tertimpa banner. Antar-pelat tetap gap 8px keras (tidak tumpuk).

Label peta anti-tabrakan WorldBox Owo v19 (tugas 4/7).

Basis labels_v18.py (anggaran global maks 6, prioritas beat, klaster kota
eksklusif, nama unik antar-panel, offset leader, alpha biner — semua
dipertahankan). Perbaikan v19 dari QA visual v18 ("kotak label hitam
besar menutupi fitur: DESA OWO menutupi desa, SAWAH menutupi sawah"):

  * Pelat LEBIH KECIL: font 17px @960 (=15,1px di preview 854x480, bold
    + stroke 1px tetap terbaca), tinggi 25px (v18: 30), pad-x 7 (v18:
    11) -> luas pelat turun ~30% (PELABUHAN 132x30 -> ~118x25).
    Isi pelat translusen alpha 0,80 (v18: 0,90): fitur di bawah tepi
    pelat masih terlihat, teks krem di atas pelat gelap tetap kontras.
  * TIDAK MENUTUPI FITUR: tiap nama punya radius fitur dunia
    (FEATURE_R: desa 165, sawah 210, kota 205, gunung 230, ...).
    Kandidat posisi diskor dari fraksi kotak pelat yang menimpa cakram
    fitur (sendiri + fitur lain di panel yang sama, sampel grid 9x4)
    dan kandidat yang menimpa INTI fitur (0,55*radius, maks 30px
    layar) atau menelan titik jangkar label mana pun DITOLAK keras.
    Bila tak ada kandidat lolos inti (zoom sangat dekat, fitur memenuhi
    panel), fallback memilih kandidat anti-tabrakan dengan tumpang
    fitur terkecil — label fokus tidak hilang, tapi tidak pernah
    bertumpuk pelat/HUD/keluar panel.
  * Offset lebih jauh & halus: 12 arah (v18: 8) x 4 jarak tepi
    20/36/54/74px (v18: 12/28/46), leader maks 124px dengan penalti
    panjang di skor. Gap antar pelat 8px (v18: 6). Leader tidak boleh
    menembus pelat lain (tetap), dan dihukum bila melintasi inti fitur
    lain.
  * MAKS 6 KERAS: max_total pemanggil di-clamp ke 6; anggaran per
    panel tetap split 3+3, zoom 4+2, pulau tunggal 5, samping/kartu/
    hook 0. OWO terhitung anggaran, DESA OWO+OWO berdekatan digabung.
  * hud_rects_frame() diperbarui ke geometri hud_v18.py (band atas
    y3..43; toast/strip/vonis/kas/hook/chip Owo semua di band atas,
    kartu Owo rail hanya pulau tunggal di ruang air). Rect lama v18
    (toast 392x78 di bawah, strip y52, anchor 160x237) sudah tidak ada
    di layar — reservasi basi itu memaksa label menjauh/ditolak tanpa
    alasan dan menutupi fitur lain. Parameter baru opsional
    owo_layout='chip'|'rail' (default chip = aman split & tunggal;
    rail hanya bila renderer benar-benar menggambar kartu rail).
    CATATAN INTEGRASI: bila hud_v19 mengubah geometri HUD keluar band
    atas/rail, sesuaikan hud_rects_frame() di sini.

API sama persis v18 (drop-in, render cukup ganti import):
  placed = plan_labels(panels, mode=..., hud_rects=..., owo_points=...)
  im = draw_labels(im, placed)
  rects = hud_rects_frame(hook=, card=, toast_side=, strip=, chip=,
                          owo_anchor=, owo_layout=, subtitle=)
placed[i] dapat kunci tambahan 'feature_overlap' (0..1, untuk QA).
Deterministik murni fungsi pose beat: stabil selama hold kamera.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

W, H, CH, CY0 = 960, 540, 418, 44
IW, IH = 1800, 1350
MAX_TOTAL = 6          # audit Cecill: label peta <=6 per FRAME (keras)
FONT_PX = 17           # 17 @960 -> 15,1px di preview 854x480 (bold+stroke)
PLATE_H = 25           # v18: 30 — kotak kecil, tidak menutupi fitur
PAD_X = 7              # v18: 11
PLATE_ALPHA = 0.80     # isi translusen: fitur di bawah tepi tetap terlihat
GAP = 8                # jarak minimum antar pelat (v18: 6)
HUD_GAP = 6            # jarak minimum pelat ke rect HUD
PANEL_MARGIN = 6       # inset kotak pelat dari tepi panel
MAX_LEADER = 124       # leader lebih panjang dari ini = menyesatkan

# Koordinat dunia persis render_v17.py (MTN/LAKE/TOWN/PORT/V1/MARKET/SAWAH)
LABEL_POINTS = {
    'GUNUNG': (430, 340),
    'HUTAN': (1300, 300),
    'DANAU': (1430, 600),
    'SAWAH': (1226, 430),
    'DESA OWO': (620, 760),
    'PASAR': (1010, 1035),
    'PELABUHAN': (1010, 1165),
    'KOTA': (1010, 1075),
}
CITY_CLUSTER = ('PASAR', 'KOTA', 'PELABUHAN')   # se-x, dy 40/90 dunia
# Radius fitur dunia (px canvas 1800x1350): sebaran rumah desa / blok
# sawah / gedung kota / lereng gunung dari draw_base render. Pelat
# dihukum/ditolak menimpa cakram ini (diskala ke px layar, di-cap).
FEATURE_R = {
    'GUNUNG': 230, 'HUTAN': 260, 'DANAU': 155, 'SAWAH': 210,
    'DESA OWO': 165, 'PASAR': 140, 'PELABUHAN': 165, 'KOTA': 205,
    'OWO': 30,
}
FEATURE_R_CAP = 64     # cap radius fitur di layar (zoom dekat)
CORE_R_CAP = 30        # cap radius inti yang haram ditimpa pelat

# Urutan prioritas per focus_label beatplan-v17. Nama pertama = fokus
# beat; sisanya konteks. Klaster kota: hanya wakil pertama yang lolos
# (kecuali zoom sangat dekat, lihat _cluster_ok).
FOCUS_PRIORITY = {
    'pasar':    ['PASAR', 'DESA OWO', 'SAWAH', 'KOTA', 'GUNUNG', 'DANAU'],
    'kota':     ['KOTA', 'DESA OWO', 'SAWAH', 'PASAR', 'GUNUNG', 'HUTAN'],
    'pelabuhan': ['PELABUHAN', 'KOTA', 'DESA OWO', 'SAWAH', 'DANAU', 'GUNUNG'],
    'desa_owo': ['DESA OWO', 'SAWAH', 'KOTA', 'GUNUNG', 'HUTAN', 'DANAU'],
    'sawah':    ['SAWAH', 'DESA OWO', 'HUTAN', 'DANAU', 'KOTA', 'GUNUNG'],
    'ladang':   ['SAWAH', 'DESA OWO', 'HUTAN', 'KOTA', 'GUNUNG', 'DANAU'],
    'pulau':    ['DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU'],
    'jalan':    ['DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU'],
    'antre':    ['DESA OWO', 'PASAR', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN'],
    'balai':    ['DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU'],
    'sekolah':  ['DESA OWO', 'SAWAH', 'KOTA', 'GUNUNG', 'HUTAN', 'DANAU'],
    'desa2':    ['DESA OWO', 'KOTA', 'SAWAH', 'HUTAN', 'GUNUNG', 'DANAU'],
    'desa3':    ['DESA OWO', 'KOTA', 'SAWAH', 'DANAU', 'HUTAN', 'GUNUNG'],
    'desa4':    ['DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU'],
}
DEFAULT_PRIORITY = FOCUS_PRIORITY['pulau']
# Zoom jauh: hanya orientasi besar; detail PASAR/PELABUHAN hanya bila
# memang fokus beat (crop jauh + pelat detail = ramai, screenshot mas).
FAR_WHITELIST = ('DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU')

# Arah offset pilihan (dx,dy satuan): menjauhi klaster/penanda lain.
PREFERRED_DIR = {
    'GUNUNG': (0, -1), 'HUTAN': (0, -1), 'DANAU': (1, 0),
    'SAWAH': (0, -1), 'DESA OWO': (-0.7, -0.7), 'PASAR': (-1, 0),
    'KOTA': (1, 0), 'PELABUHAN': (0.7, 0.7), 'OWO': (0, -1),
}

_FONT = next((p for p in [
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    if os.path.exists(p)), '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
_fc = {}
_tw = {}


def font(sz=FONT_PX):
    sz = int(sz)
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(_FONT, sz)
    return _fc[sz]


def text_w(name):
    if name not in _tw:
        d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
        _tw[name] = d.textlength(name, font=font())
    return _tw[name]


def plate_size(name):
    return (text_w(name) + 2 * PAD_X, PLATE_H)


# --------------------------------------------------------------- HUD rect
# Rect banner versi universe renderer (union tunggal+split, sama
# dengan hud_v19.UNIVERSE_BANNER_RECTS) + knob VS divider tengah.
UNIVERSE_RECTS = [(195, 46, 765, 82), (128, 86, 352, 116),
                  (580, 86, 861, 116), (462, 268, 498, 302)]


def hud_rects_frame(hook=False, card=None, toast_side=None, strip=False,
                    chip=True, owo_anchor=None, owo_layout='chip',
                    subtitle=True, universe=True):
    """Rect HUD koordinat frame, geometri hud_v18.py: SEMUA panel data
    di band atas y3..43 (di luar peta y44..462), kartu Owo rail hanya
    di ruang air pulau tunggal. Reservasi konservatif per beat/baris
    (anti pop label), tapi tidak lagi memblokir peta seperti rect
    hud_v17 di v18. owo_anchor: 'kiri'/'kanan' + owo_layout 'chip'
    (band atas, default) atau 'rail' (portrait ruang air)."""
    chip_l = (8, 3, 334, 43)          # hud_v19 CHIP_L w326
    chip_r = (626, 3, 952, 43)        # hud_v19 CHIP_R
    chip_c = (390, 3, 570, 43)        # hud_v19 CHIP_C (VS/universe)
    pill = (8, 3, 188, 43)            # hud_v19 PILL_RECT chip tahun
    r = []
    if hook:      # BANSOS | VS 10 TAHUN | INFRASTRUKTUR, band atas
        r += [chip_l, chip_r, chip_c]
    if card in ('verdict', 'choice'):   # dua chip + VS tengah
        r += [chip_l, chip_r, (452, 3, 508, 43)]
    elif card == 'kas':                 # chip kiri saja
        r.append(chip_l)
    if toast_side is not None:          # toast chip band atas
        r.append(chip_r if toast_side == 1 else chip_l)
    if strip:     # dua chip kepuasan band atas
        r += [chip_l, chip_r]
    if chip:      # chip tahun slot kiri + chip versi universe tengah
        r += [pill, chip_c]
    # v22: owo_anchor/owo_layout DIABAIKAN — kartu foto pojok dihapus,
    # tidak ada reservasi rail/chip wajah lagi (parameter dipertahankan
    # hanya agar pemanggil lama tidak error).
    if universe:  # banner versi universe di atas peta: label menjauh
        r += UNIVERSE_RECTS
    if subtitle:  # band subtitle y>=H-64 (di bawah panel, jaga-jaga)
        r.append((0, H - 64, W, H))
    # dedupe, urutan tetap
    seen, out = set(), []
    for rect in r:
        if rect not in seen:
            seen.add(rect)
            out.append(rect)
    return out


# --------------------------------------------------------------- geometri
def _panel_transform(panel):
    """Replika persis clamp panel() render_v17: zw/zh/cx/cy/scale."""
    pw = float(panel['pw'])
    zw = min(float(panel['zw']), pw * IH / CH, IW)
    zh = zw * CH / max(40.0, pw)
    cx = max(zw / 2, min(IW - zw / 2, float(panel['cx'])))
    cy = max(zh / 2, min(IH - zh / 2, float(panel['cy'])))
    return zw, zh, cx, cy, pw / zw


def world_to_frame(panel, wx, wy):
    zw, zh, cx, cy, sc = _panel_transform(panel)
    return (panel['x0'] + (wx - cx) * sc + panel['pw'] / 2,
            CY0 + (wy - cy) * sc + CH / 2, sc)


def _overlap(a, b, gap=0.0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0]
                or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def _seg_hits_box(p, q, box):
    """Segmen leader menembus kotak pelat lain? (sampel kasar cukup:
    leader pendek, kotak >=47px)."""
    for i in range(1, 8):
        u = i / 8
        x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
        if box[0] - 2 <= x <= box[2] + 2 and box[1] - 2 <= y <= box[3] + 2:
            return True
    return False


_DIRS = [(0, -1), (-0.39, -0.92), (0.39, -0.92), (-0.7, -0.7),
         (0.7, -0.7), (-0.92, -0.39), (0.92, -0.39), (-1, 0), (1, 0),
         (-0.92, 0.39), (0.92, 0.39), (-0.7, 0.7), (0.7, 0.7),
         (-0.39, 0.92), (0.39, 0.92), (0, 1)]
_GAPS = (20, 36, 54, 74)   # jarak jangkar -> tepi pelat (v18: 12/28/46)


def _feature_overlap(box, features, own_name):
    """Fraksi kotak pelat yang menimpa cakram fitur (sampel grid 9x4).
    features: [(name, ax, ay, r_layar)]. Fitur sendiri bobot 1, fitur
    lain 0,7. 0 = pelat sepenuhnya di tanah/air kosong."""
    if not features:
        return 0.0
    hit = 0.0
    n = 0
    for i in range(9):
        x = box[0] + (box[2] - box[0]) * (i + 0.5) / 9
        for j in range(4):
            y = box[1] + (box[3] - box[1]) * (j + 0.5) / 4
            n += 1
            w = 0.0
            for name, ax, ay, r in features:
                if (x - ax) ** 2 + (y - ay) ** 2 <= r * r:
                    w = max(w, 1.0 if name == own_name else 0.7)
            hit += w
    return hit / n


def _box_hits_disc(box, ax, ay, r):
    """Kotak bersentuhan cakram (ax,ay,r)? Titik terdekat kotak ke pusat."""
    nx = max(box[0], min(ax, box[2]))
    ny = max(box[1], min(ay, box[3]))
    return (nx - ax) ** 2 + (ny - ay) ** 2 < r * r


def _candidates(name, anchor, panel, placed_boxes, hud_rects,
                features=(), strict=True):
    """Semua posisi pelat yang sah, terurut skor (kecil = baik).
    Sah = kotak utuh di dalam panel, tidak menabrak pelat lain (gap
    8px) / rect HUD, leader tidak menembus pelat lain, panjang leader
    <= MAX_LEADER. strict=True juga menolak pelat yang menimpa inti
    fitur mana pun / menelan titik jangkar; strict=False (fallback
    zoom dekat) hanya menghukumnya berat di skor. Skor menghukum
    tumpang fitur, jarak, arah tak-pilihan, dan geseran clamp."""
    pw, ph = plate_size(name)
    x_lo = panel['x0'] + PANEL_MARGIN
    x_hi = panel['x0'] + panel['pw'] - PANEL_MARGIN
    y_lo, y_hi = CY0 + PANEL_MARGIN, CY0 + CH - PANEL_MARGIN
    if pw > x_hi - x_lo:
        return []
    pref = PREFERRED_DIR.get(name, (0, -1))
    out = []
    for dx, dy in _DIRS:
        dir_pen = (1 - (dx * pref[0] + dy * pref[1])) * 14
        for gap in _GAPS:
            cx = anchor[0] + dx * (pw / 2 + gap) if dx else anchor[0]
            cy = anchor[1] + dy * (ph / 2 + gap) if dy else anchor[1]
            if dx and dy:   # diagonal: jangan dobel jarak
                cx = anchor[0] + dx * (pw / 2 * 0.72 + gap)
                cy = anchor[1] + dy * (ph / 2 + gap * 0.72)
            box = (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2)
            sx = max(x_lo - box[0], 0) + min(x_hi - box[2], 0)
            sy = max(y_lo - box[1], 0) + min(y_hi - box[3], 0)
            if abs(sx) > 34 or abs(sy) > 26:
                continue
            box = (box[0] + sx, box[1] + sy, box[2] + sx, box[3] + sy)
            center = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
            leader_len = math.hypot(center[0] - anchor[0],
                                    center[1] - anchor[1])
            if leader_len > MAX_LEADER:
                continue
            if any(_overlap(box, b, GAP) for b in placed_boxes):
                continue
            if any(_overlap(box, r, HUD_GAP) for r in hud_rects):
                continue
            if any(_seg_hits_box(anchor, center, b) for b in placed_boxes):
                continue
            # inti fitur + titik jangkar: haram ditimpa (strict)
            core_hit = any(
                _box_hits_disc(box, ax, ay, min(r * 0.55, CORE_R_CAP))
                for _n, ax, ay, r in features)
            anchor_hit = any(
                box[0] - 5 <= ax <= box[2] + 5
                and box[1] - 5 <= ay <= box[3] + 5
                for _n, ax, ay, _r in features)
            if strict and (core_hit or anchor_hit):
                continue
            fov = _feature_overlap(box, features, name)
            # leader melintasi inti fitur lain: hukuman, bukan tolak
            lead_pen = 0.0
            for n2, ax, ay, r in features:
                if n2 == name:
                    continue
                if _seg_hits_box(anchor, center,
                                 (ax - r * 0.4, ay - r * 0.4,
                                  ax + r * 0.4, ay + r * 0.4)):
                    lead_pen += 10
            score = (gap * 0.55 + dir_pen + abs(sx) * 0.6 + abs(sy) * 0.6
                     + leader_len * 0.18 + fov * 90 + lead_pen
                     + (70 if core_hit else 0)
                     + (70 if anchor_hit else 0))
            out.append((score, box, center, leader_len, fov))
    out.sort(key=lambda z: z[0])
    seen, uniq = set(), []
    for item in out:
        k = tuple(round(v) for v in item[1])
        if k not in seen:
            seen.add(k)
            uniq.append(item)
    return uniq


def _budgets(panels, mode):
    """Anggaran per panel; total selalu <= MAX_TOTAL."""
    vis = [p for p in panels if p['pw'] >= 200]
    if not vis:
        return {}
    if len(vis) == 1:
        return {vis[0]['side']: 5}
    a, b = vis[0], vis[1]
    if abs(a['pw'] - b['pw']) < 80:      # split simetris 480/480
        return {a['side']: 3, b['side']: 3}
    big, small = (a, b) if a['pw'] > b['pw'] else (b, a)
    return {big['side']: 4, small['side']: 2}   # zoom 640/320


def _priority(panel, owo_anchor_frame):
    focus = panel.get('focus_label') or ''
    order = list(FOCUS_PRIORITY.get(focus, DEFAULT_PRIORITY))
    # sisa nama yang belum masuk daftar konteks, urutan tetap
    for n in ('DESA OWO', 'KOTA', 'SAWAH', 'GUNUNG', 'HUTAN', 'DANAU',
              'PASAR', 'PELABUHAN'):
        if n not in order:
            order.append(n)
    zw = panel['zw']
    if zw >= 1250 and focus not in ('pasar', 'pelabuhan'):
        order = [n for n in order if n in FAR_WHITELIST]
    if owo_anchor_frame is not None:
        # OWO tepat sesudah label fokus; digabung/dihapus di plan bila
        # DESA OWO tampil dekat penanda.
        order.insert(1, 'OWO')
    return order


def plan_labels(panels, mode='split', hud_rects=(), owo_points=None,
                max_total=MAX_TOTAL, debug=False):
    """Rencanakan pelat label satu frame. Kembalikan list placed:
    dict(name, side, box, anchor, center, leader, font_px, focus).
    debug=True -> (placed, rejected[(name, side, alasan)])."""
    rejected = []
    max_total = min(int(max_total), MAX_TOTAL)   # maks 6 KERAS v19
    if mode in ('side', 'card', 'hook'):
        # adegan samping punya signage sendiri; kartu/hook = satu
        # fakta HUD, label peta di belakangnya hanya terpotong.
        return ([], rejected) if debug else []
    owo_points = owo_points or {}
    budgets = _budgets(panels, mode)
    placed, placed_boxes = [], []

    # kandidat per panel dalam urutan prioritas beat
    queues = {}
    for panel in panels:
        side = panel['side']
        if side not in budgets:
            continue
        owo_pt = owo_points.get(side)
        owo_fr = world_to_frame(panel, *owo_pt)[:2] if owo_pt else None
        q = []
        for rank, name in enumerate(_priority(panel, owo_fr)):
            wx, wy = (owo_pt if name == 'OWO' else LABEL_POINTS[name])
            ax, ay, sc = world_to_frame(panel, wx, wy)
            q.append(dict(name=name, rank=rank, anchor=(ax, ay),
                          panel=panel, scale=sc))
        queues[side] = q

    # cakram fitur per panel (semua nama + penanda Owo), radius layar
    # di-cap: acuan anti-menutupi-fitur untuk _candidates.
    features = {}
    for panel in panels:
        side = panel['side']
        if side not in budgets:
            continue
        fl = []
        for n, (wx, wy) in LABEL_POINTS.items():
            ax, ay, sc = world_to_frame(panel, wx, wy)
            fl.append((n, ax, ay, min(FEATURE_R[n] * sc, FEATURE_R_CAP)))
        if owo_points.get(side):
            ax, ay, sc = world_to_frame(panel, *owo_points[side])
            fl.append(('OWO', ax, ay,
                       min(FEATURE_R['OWO'] * sc, FEATURE_R_CAP)))
        features[side] = fl

    def try_place(cand, cluster_placed):
        name, panel = cand['name'], cand['panel']
        ax, ay = cand['anchor']
        # jangkar wajib di dalam panel: tidak ada label terpotong
        if not (panel['x0'] + 4 <= ax <= panel['x0'] + panel['pw'] - 4
                and CY0 + 4 <= ay <= CY0 + CH - 4):
            rejected.append((name, panel['side'], 'jangkar-di-luar-panel'))
            return False
        # klaster kota saling eksklusif kecuali zoom sangat dekat
        # (skala >=0,85: dy PASAR-KOTA 40 dunia >=34px layar) dan
        # kandidat lolos cek kotak di bawah.
        if name in CITY_CLUSTER and cluster_placed.get(panel['side'], 0):
            # maks 2 anggota klaster, dan anggota kedua hanya zoom
            # sangat dekat; tiga pelat se-kolom = screenshot mas.
            if cand['scale'] < 0.85 or cluster_placed[panel['side']] >= 2:
                rejected.append((name, panel['side'], 'klaster-kota'))
                return False
        if name != 'OWO' and any(p['name'] == name for p in placed):
            rejected.append((name, panel['side'], 'duplikat-antar-panel'))
            return False
        # gabung DESA OWO + OWO yang berdekatan
        if name == 'OWO':
            for p in placed:
                if p['name'] == 'DESA OWO' and p['side'] == panel['side'] \
                        and math.hypot(p['anchor'][0] - ax,
                                       p['anchor'][1] - ay) < 110:
                    rejected.append((name, panel['side'], 'digabung-desa-owo'))
                    return False
        feats = features.get(panel['side'], ())
        cands = _candidates(name, (ax, ay), panel, placed_boxes,
                            hud_rects, features=feats, strict=True)
        if not cands:
            # zoom sangat dekat: fitur memenuhi panel, inti tak bisa
            # dihindari — ambil tumpang fitur terkecil, anti-tabrakan
            # pelat/HUD/panel tetap keras.
            cands = _candidates(name, (ax, ay), panel, placed_boxes,
                                hud_rects, features=feats, strict=False)
        if not cands:
            rejected.append((name, panel['side'], 'tak-ada-tempat-sah'))
            return False
        score, box, center, leader_len, fov = cands[0]
        placed.append(dict(name=name, side=panel['side'], box=box,
                           anchor=(ax, ay), center=center,
                           leader=leader_len > 20, font_px=FONT_PX,
                           focus=(cand['rank'] == 0),
                           feature_overlap=round(fov, 3)))
        placed_boxes.append(box)
        if name in CITY_CLUSTER:
            cluster_placed[panel['side']] = \
                cluster_placed.get(panel['side'], 0) + 1
        return True

    cluster_placed = {}
    panel_order = sorted(queues, key=lambda s: (
        not next(p for p in panels if p['side'] == s).get('is_focus'),
        -next(p for p in panels if p['side'] == s)['pw']))
    # putaran 1: anggaran per panel, prioritas tertinggi dulu lintas
    # panel (rank 0 kedua panel sebelum rank 1, dst) agar fokus beat
    # tidak kalah oleh konteks panel sebelah.
    used = {s: 0 for s in budgets}
    max_rank = max((len(q) for q in queues.values()), default=0)
    for rank in range(max_rank):
        for side in panel_order:
            if used[side] >= budgets[side] or len(placed) >= max_total:
                continue
            cand = next((c for c in queues[side] if c['rank'] == rank), None)
            if cand and try_place(cand, cluster_placed):
                used[side] += 1
    # putaran 2: sisa anggaran global (panel sebelah kehabisan tempat
    # sah) boleh dipakai panel lain, maks +1 di atas anggaran awal dan
    # tidak pernah melewati max_total.
    if len(placed) < max_total:
        for side in panel_order:
            cap = min(budgets[side] + 1, 5 if len(queues) == 1 else 4)
            for cand in queues[side]:
                if len(placed) >= max_total or used[side] >= cap:
                    break
                if any(p['name'] == cand['name'] and p['side'] == side
                       for p in placed):
                    continue
                if try_place(cand, cluster_placed):
                    used[side] += 1
    return (placed, rejected) if debug else placed


# --------------------------------------------------------------- gambar
def draw_labels(im, placed, alpha=1.0):
    """Gambar leader + titik jangkar + pelat. Panggil SESUDAH panel/
    side-blend/ambient, SEBELUM HUD (rect HUD sudah direservasi di
    plan, jadi HUD tidak akan menimpa pelat)."""
    if not placed or alpha <= 0.02:
        return im.convert('RGB')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = int(255 * max(0.0, min(1.0, alpha)))
    for p in placed:
        ax, ay = p['anchor']
        cx, cy = p['center']
        if p['leader']:
            d.line([ax, ay, cx, cy], fill=(8, 16, 30, int(a * 0.85)),
                   width=4)
            d.line([ax, ay, cx, cy], fill=(255, 240, 190, a), width=2)
            d.ellipse([ax - 3.5, ay - 3.5, ax + 3.5, ay + 3.5],
                      fill=(255, 214, 64, a), outline=(8, 16, 30, a),
                      width=2)
        box = p['box']
        outline = (255, 214, 64, a) if p['focus'] else (255, 240, 190, int(a * 0.75))
        d.rounded_rectangle(box, 6, fill=(8, 16, 30, int(a * PLATE_ALPHA)),
                            outline=outline, width=2)
        d.text((cx, cy), p['name'], font=font(p['font_px']),
               fill=(255, 240, 190, a), anchor='mm',
               stroke_width=1, stroke_fill=(8, 16, 30, a))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
