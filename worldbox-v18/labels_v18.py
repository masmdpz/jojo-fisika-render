#!/usr/bin/env python3
"""Label peta anti-tabrakan WorldBox Owo v18 (swarm2).

Menggantikan blok label di panel() render_v17.py yang menyebabkan:
  * cap 4-5 label PER PANEL -> 8-10 pelat per frame split (audit: 8,
    target <=6), ditambah pelat "OWO" per panel yang tidak terhitung;
  * klaster PASAR(1010,1035)/KOTA(1010,1075)/PELABUHAN(1010,1165) se-x
    dengan offset tetap py-25 -> bertumpuk tak terbaca (screenshot mas);
  * cek tabrakan hanya jarak pusat <118/<36, mengabaikan lebar teks
    sebenarnya (PELABUHAN font16 = 98px, pelat 114px);
  * guard pusat 58<px<pw-58 -> label panjang terpotong tepi panel, dan
    label digambar SEBELUM HUD -> tertimpa chip/strip/toast/kartu vonis;
  * label_alpha kamera (1180-z)/260 terbalik: zoom jauh (orientasi
    paling dibutuhkan) alpha=0, zoom dekat alpha=1, dan alpha parsial
    (mis. 0,5 di z=1050) = teks hantu tak terbaca di 480p;
  * font 16 @960 = 14,2px di preview 854x480.

Desain v18:
  * Anggaran GLOBAL per frame: maks 6 pelat TOTAL termasuk "OWO"
    (split simetris 3+3, asimetris 4+2, pulau tunggal 5, samping/
    kartu/hook 0). Dua pulau geografi identik tidak lagi menggandakan
    semua nama di kedua sisi.
  * Prioritas per beat: focus_label beatplan menang (pasar->PASAR,
    pelabuhan->PELABUHAN, desa_owo->DESA OWO, sawah/ladang->SAWAH,
    pulau->set orientasi), lalu OWO, lalu konteks. Klaster kota
    PASAR/KOTA/PELABUHAN saling eksklusif kecuali zoom sangat dekat
    dan kotak hasil offset benar-benar tidak bersentuhan.
  * Nama tempat UNIK per frame: DESA OWO/SAWAH/KOTA tidak digandakan
    di kedua pulau identik (panel fokus menang, panel sebelah dapat
    nama konteks berikutnya) — 6 pelat = 6 informasi berbeda.
    Pengecualian OWO: penanda karakter tampil di kedua kehidupan.
  * DESA OWO dan OWO digabung: bila DESA OWO tampil dan penanda Owo
    dekat (<110px layar), pelat OWO disembunyikan (cincin+orang tetap
    digambar panel()); sebaliknya OWO terhitung anggaran.
  * Offset leader: 8 arah x 3 jarak dicoba per label, arah pilihan
    per nama (PASAR ke barat, KOTA ke timur, PELABUHAN ke selatan/
    air, DESA OWO ke barat laut menjauhi penanda Owo di timur).
    Kandidat yang menabrak pelat lain / rect HUD / keluar panel
    DITOLAK keras; label yang tidak dapat tempat disembunyikan,
    tidak pernah dipaksa bertumpuk. Leader + titik jangkar digambar
    bila pelat bergeser dari titiknya.
  * Clamp di dalam panel: kotak pelat utuh (bukan pusatnya) wajib di
    dalam panel inset 6px; jangkar di luar panel -> label sembunyi
    (tidak ada label terpotong / menunjuk kehampaan).
  * Rect HUD direservasi untuk SELURUH beat/baris (toast/strip/chip/
    kartu/anchor Owo) walau HUD-nya episodik, supaya set label tidak
    pop-in/pop-out di tengah hold kamera diam.
  * Font 18px @960 = 16,0px di 854x480, pelat tinggi 30px. Font tidak
    pernah menyusut: label yang tidak muat di panel sempit disembunyikan.
  * Alpha biner: tampil penuh atau tidak sama sekali. label_alpha
    kamera diabaikan (lihat LAPORAN.md); pergantian set label terjadi
    di batas beat di bawah iris transisi.

API:
  placed = plan_labels(panels, mode=..., hud_rects=..., owo_points=...)
  im = draw_labels(im, placed)
panels: list dict(side=0/1, x0=<px frame>, pw=<lebar panel>,
        cx=, cy=, zw=<lebar crop dunia>, focus_label=, is_focus=bool)
hud_rects: list (x0,y0,x1,y1) koordinat FRAME 960x540; pakai
        hud_rects_frame(...) yang mencerminkan geometri hud_v17.py.
owo_points: {side: (x,y) dunia titik penanda Owo} atau {}.
Semua koordinat placed dalam px frame. Murni deterministik: fungsi
pose beat saja, tanpa t -> stabil selama hold.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

W, H, CH, CY0 = 960, 540, 418, 44
IW, IH = 1800, 1350
MAX_TOTAL = 6          # audit Cecill: label peta <=6 per FRAME
FONT_PX = 18           # 18 @960 -> 16,0px di preview 854x480
PLATE_H = 30
PAD_X = 11
GAP = 6                # jarak minimum antar pelat
HUD_GAP = 6            # jarak minimum pelat ke rect HUD
PANEL_MARGIN = 6       # inset kotak pelat dari tepi panel
MAX_LEADER = 96        # leader lebih panjang dari ini = menyesatkan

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
def hud_rects_frame(hook=False, card=None, toast_side=None, strip=False,
                    chip=True, owo_anchor=None, subtitle=True):
    """Rect HUD koordinat frame, mencerminkan geometri hud_v17.py +
    _owo_anchor/subtitle render_v17.py. Reservasi konservatif: panggil
    dengan toast/strip/chip yang AKAN tampil di baris/beat ini, bukan
    hanya yang sedang tampil di frame ini (anti pop label)."""
    r = []
    if hook:      # draw_hook_title 640x118 di (160,30)
        r.append((160, 30, 800, 148))
    if card in ('verdict', 'choice'):   # 700x238 di (130,96)
        r.append((130, 96, 830, 334))
    elif card == 'kas':                 # 620x238 di (170,96)
        r.append((170, 96, 790, 334))
    if toast_side is not None:          # draw_toast 392x78, y=H-172
        x = 22 if toast_side == 0 else W - 22 - 392
        r.append((x, H - 172, x + 392, H - 172 + 78))
    if strip:     # draw_strip_episodic 208x46 y=52, dua sudut
        r.append((14, 52, 222, 98))
        r.append((W - 222, 52, W - 14, 98))
    if chip:      # draw_year_chip ~180x32 y=50 tengah (konservatif 200)
        r.append((W // 2 - 100, 50, W // 2 + 100, 82))
    if owo_anchor == 'kiri':            # _owo_anchor 160x237 + bob
        r.append((13, 230, 173, 472))
    elif owo_anchor == 'kanan':
        r.append((W - 173, 230, W - 13, 472))
    if subtitle:  # band subtitle y>=H-64 (di bawah panel, jaga-jaga)
        r.append((0, H - 64, W, H))
    return r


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


_DIRS = [(0, -1), (-0.7, -0.7), (0.7, -0.7), (-1, 0), (1, 0),
         (-0.7, 0.7), (0.7, 0.7), (0, 1)]
_GAPS = (12, 28, 46)   # jarak jangkar -> tepi pelat


def _candidates(name, anchor, panel, placed_boxes, hud_rects):
    """Semua posisi pelat yang sah, terurut skor (kecil = baik).
    Sah = kotak utuh di dalam panel, tidak menabrak pelat/HUD,
    leader tidak menembus pelat lain, panjang leader <= MAX_LEADER."""
    pw, ph = plate_size(name)
    x_lo = panel['x0'] + PANEL_MARGIN
    x_hi = panel['x0'] + panel['pw'] - PANEL_MARGIN
    y_lo, y_hi = CY0 + PANEL_MARGIN, CY0 + CH - PANEL_MARGIN
    if pw > x_hi - x_lo:
        return []
    pref = PREFERRED_DIR.get(name, (0, -1))
    out = []
    for dx, dy in _DIRS:
        # penalti arah: 0 searah pilihan, ~28 berlawanan
        dir_pen = (1 - (dx * pref[0] + dy * pref[1])) * 14
        for gap in _GAPS:
            # pusat pelat: jangkar + arah*(setengah pelat + gap)
            cx = anchor[0] + dx * (pw / 2 + gap) if dx else anchor[0]
            cy = anchor[1] + dy * (ph / 2 + gap) if dy else anchor[1]
            if dx and dy:   # diagonal: jangan dobel jarak
                cx = anchor[0] + dx * (pw / 2 * 0.72 + gap)
                cy = anchor[1] + dy * (ph / 2 + gap * 0.72)
            box = (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2)
            # clamp lembut ke panel; geseran besar = posisi bohong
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
            score = gap + dir_pen + abs(sx) * 0.6 + abs(sy) * 0.6
            out.append((score, box, center, leader_len))
    out.sort(key=lambda z: z[0])
    # dedupe kotak identik hasil clamp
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
        cands = _candidates(name, (ax, ay), panel, placed_boxes, hud_rects)
        if not cands:
            rejected.append((name, panel['side'], 'tak-ada-tempat-sah'))
            return False
        score, box, center, leader_len = cands[0]
        placed.append(dict(name=name, side=panel['side'], box=box,
                           anchor=(ax, ay), center=center,
                           leader=leader_len > 20, font_px=FONT_PX,
                           focus=(cand['rank'] == 0)))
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
                   width=5)
            d.line([ax, ay, cx, cy], fill=(255, 240, 190, a), width=2)
            d.ellipse([ax - 4, ay - 4, ax + 4, ay + 4],
                      fill=(255, 214, 64, a), outline=(8, 16, 30, a),
                      width=2)
        box = p['box']
        outline = (255, 214, 64, a) if p['focus'] else (255, 240, 190, int(a * 0.75))
        d.rounded_rectangle(box, 7, fill=(8, 16, 30, int(a * 0.90)),
                            outline=outline, width=2)
        d.text((cx, cy), p['name'], font=font(p['font_px']),
               fill=(255, 240, 190, a), anchor='mm')
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
