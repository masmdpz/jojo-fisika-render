"""HUD v19 WorldBox Owo + patch v22 (kartu pojok DIHAPUS).

V22 (koreksi mas): foto/kartu wajah pojok kanan-bawah di akhir dan
sejenisnya DIHAPUS TOTAL. draw_owo_card/draw_owo_chip kini no-op
(shim kompatibilitas, tidak menggambar apa pun), owo_allowed() dan
should_show('owo') selalu False, bbox('owo') kosong — renderer lama
yang masih memanggilnya tidak akan memunculkan kartu pojok lagi.
Wajah hanya dari adegan samping. Label versi universe jelas lewat
draw_universe_chip() di band atas (tengah, disjoint dari pill kiri
dan chip data kiri/kanan) + rect banner universe untuk reservasi
label peta (UNIVERSE_BANNER_RECTS, dipakai labels_v19).

HUD v19 WorldBox Owo (salin+patch hud_v18) — kartu kecil di tepi,
peta tidak pernah ditimpa.

MASALAH v18 (QA angka v18, FAIL nyata): overlap HUD 15,2 dtk — chip
tahun (draw_year_chip) dan chip wajah Owo sama-sama digambar renderer
di rect tengah CHIP_C (390,3,570,43) pada beat anchor split 71/74/77,
chip tahun tertutup penuh. Lapis teks 3 selama 10,9 dtk — beat
single 72/76: chip tahun + label "OWO · 17" kartu rail (draw_owo_card
v18 selalu menggambar label, mengabaikan anchor_label_allowed:false
beatplan) + subtitle. Akarnya: should_show()/pill_allowed() v18 memang
mematikan pill saat Owo tampil, tetapi renderer tidak memakainya untuk
chip tahun (elif chip_allowed), dan QA bbox v18 hanya menguji kombinasi
menurut should_show, bukan kombinasi yang benar-benar digambar.

PERBAIKAN v19 — jaminan geometri + label, bukan sekadar flag:
- Chip tahun (pill) pindah ke slot KIRI band atas PILL_RECT
  (8,3,188,43); chip Owo tetap tengah CHIP_C (390,3,570,43). Keduanya
  disjoint (celah 202px), jadi overlap chip = 0 by construction walau
  renderer menggambar keduanya bersamaan (beat 71/74/77). Slot kiri
  hanya berbagi zona dengan chip data kiri (toast/strip/vonis/kas/
  pilihan/hook) yang tidak pernah ko-scheduled dengan pill: satu lapis
  data per beat (beatplan hud.layer) + rantai elif renderer.
- Wajah Owo WAJAH-SAJA di semua layout: draw_owo_chip dan
  draw_owo_card kini show_label=False secara default (label hanya bila
  eksplisit diminta). Beat 72/76 kembali 2 lapis: pill + subtitle.
  Portrait rail mengisi penuh kartu (tanpa strip label kosong).
- should_show('pill') kini jujur terhadap renderer: pill boleh bersama
  wajah Owo (disjoint), mati hanya saat hook/vonis/toast/strip atau
  bila label Owo eksplisit diminta (owo_label) — maks 2 lapis teks
  (subtitle + 1) untuk semua kombinasi flag.
- CARD_KIND/VERDICT_VALUES diselaraskan ke beatplan (vonis 41/70,
  kas 63, pilihan 78; v18 basi 71/79). Dispatch tetap dari
  hud.card.kind beatplan, bukan indeks.
- Jadwal: parallel/beatplan-v19.json (timing/mode/toast identik v18,
  toast tetap utuh di dalam beat). Bukti overlap/lapis/toast:
  parallel/qa_hud_v19.py (sapuan analitik dari beatplan, memodelkan
  rantai elif renderer; mode v18 mereproduksi 15,2/10,9 dtk).

PERBAIKAN v18 yang dipertahankan — geometri band/rail, bbox statis:
- Semua panel data pindah ke BAND ATAS y0..44 (di luar peta y44..462,
  di luar subtitle y476..540): vonis/kas/pilihan/toast/strip/hook jadi
  chip kiri+kanan maks 326px = 34,0% lebar frame 960. Dunia, kota, dan
  label peta terlihat utuh selama vonis — angka tetap besar (30px).
- Kartu Owo dua layout: 'rail' portrait 140x188 di ruang air pulau
  tunggal (pulau x156..804, rail x8..148 / x812..952), dan 'chip'
  wajah 180x40 di band atas tengah untuk mode split/card (di split
  tidak ada ruang air selebar kartu portrait; chip tidak menimpa apa pun).
- Maks 2 lapis teks: 1 lapis data + subtitle; wajah Owo tanpa teks
  boleh koeksis dengan pill/vonis/pilihan/kas. Lihat
  active_text_layers() / text_layer_count().
- Prioritas satu fakta: hook > verdict > toast > strip > pill;
  wajah Owo (tanpa teks) koeksis kecuali hook/toast/strip.
- Animasi slide/bob dihapus: bbox STATIS selama layer tampil (fade alpha
  saja), supaya QA bisa mengukur overlap=0 persis dari bbox().
  Gerak hidup dari dunia/agen/partikel renderer, bukan dari kartu.
- Toast: sub-teks dibuang (satu fakta: label+delta; sub dibawa narasi/
  subtitle). Hook: judul dipecah chip BANSOS | VS·10 TAHUN | INFRASTRUKTUR.

API drop-in hud_v18 (nama + signature sama, kwarg baru opsional):
draw_hook_title, draw_toast, draw_strip_episodic, draw_verdict_bar,
draw_kas_card, draw_choice_card, draw_year_chip, should_show,
pill_allowed, toast_window/alpha, strip_alpha, card_kind, POPUPS_V16,
CARD_KIND, VERDICT_VALUES. Baru: draw_owo_card, draw_owo_chip,
owo_allowed, bbox, all_bboxes, overlap_area, active_text_layers,
konstanta geometri (TOP_BAND, MAP_RECT, SINGLE_ISLAND_RECT, ...).

Rect = (x0,y0,x1,y1) half-open [x0,x1)x[y0,y1), acuan frame 960x540,
diskala ke ukuran frame. bbox() adalah bbox LUAR termasuk bayangan
pelat; semua draw_* menggambar di dalam bbox()-nya sendiri.
"""
import math, os, re
from PIL import Image, ImageDraw, ImageFont

# --- font (fallback sama dengan render_v17.py) ---
_FONT = next((p for p in [
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    if os.path.exists(p)), '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
_FONT_R = _FONT.replace('-Bold', '-Regular')
_fc = {}
def font(sz, bold=True):
    k = (int(sz), bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(_FONT if bold else _FONT_R, int(sz))
    return _fc[k]

INK    = (8, 14, 26)        # pelat gelap
PAPER  = (255, 244, 214)    # teks utama krem
MUTED  = (178, 198, 222)
LEFT   = (255, 138, 76)     # bansos
RIGHT  = (92, 214, 140)     # infrastruktur
GOLD   = (255, 210, 80)
BAD    = (235, 95, 80)
GOOD   = (92, 214, 140)

def _clamp01(x): return max(0.0, min(1.0, x))
def _ss(x):
    x = _clamp01(x); return x * x * (3 - 2 * x)
def _a(alpha): return int(255 * _clamp01(alpha))

# ---------------------------------------------------------------- geometri
# Acuan 960x540, sama dengan render_v17: peta CY0=44 CH=418 (y44..462),
# subtitle band y476..540, progress y~469..475, pulau tunggal pw=647
# terpusat x156..804 sehingga ruang air kiri/kanan selebar 156px.
FRAME_W, FRAME_H = 960, 540
TOP_BAND           = (0, 0, 960, 44)       # satu-satunya zona panel data
MAP_RECT           = (0, 44, 960, 462)     # peta split/zoom (full-bleed)
SINGLE_ISLAND_RECT = (156, 44, 804, 462)   # pulau tunggal fit-contain
RAIL_L             = (0, 44, 156, 462)     # ruang air kiri pulau tunggal
RAIL_R             = (804, 44, 960, 462)   # ruang air kanan pulau tunggal
PROGRESS_RECT      = (0, 466, 960, 476)
SUBTITLE_RECT      = (0, 476, 960, 540)

MAX_PANEL_W_FRAC = 0.34
MAX_PANEL_W = int(FRAME_W * MAX_PANEL_W_FRAC)   # 326

# Chip band atas: kiri/kanan maks 34% lebar, tengah untuk VS/Owo/pill.
CHIP_L = (8, 3, 8 + MAX_PANEL_W, 43)            # (8,3,334,43)   w326 h40
CHIP_R = (960 - 8 - MAX_PANEL_W, 3, 952, 43)    # (626,3,952,43) w326 h40
CHIP_C = (390, 3, 570, 43)                      # w180: Owo chip / hook VS
OWO_CHIP_RECT = CHIP_C
HOOK_C = CHIP_C
# v19: pill tahun slot kiri, DISJOINT dari OWO_CHIP_RECT (celah 202px)
# dan dari CHIP_VS. Berbagi zona x dengan CHIP_L hanya secara abstrak:
# pill tidak pernah ko-scheduled dengan lapis data kiri (satu hud.layer
# per beat + elif renderer) — dibuktikan qa_hud_v19.py dari beatplan.
PILL_RECT = (8, 3, 188, 43)                     # w180 h40
CHIP_VS = (452, 3, 508, 43)                     # w56: VS+TH vonis tanpa Owo
# Kartu Owo portrait di rail air (hanya pulau tunggal / peta ber-rail).
OWO_RAIL_L = (8, 266, 148, 454)                 # DEPRECATED v22: tidak digambar
OWO_RAIL_R = (812, 266, 952, 454)               # DEPRECATED v22: tidak digambar
# v22 label versi universe: chip tengah band atas (satu versi) atau
# chip kiri+kanan (dua versi, hanya tanpa lapis data lain). Teks sama
# dengan banner renderer agar tidak ada dua istilah.
UNIVERSE_TEXT = {0: 'VERSI BANSOS \u00b7 WOWO',
                 1: 'VERSI INFRASTRUKTUR \u00b7 WIWI'}
UNIVERSE_CHIP_C = CHIP_C                        # (390,3,570,43)
# Rect banner universe yang digambar renderer di atas peta
# (_universe_label/_split_banner render_v22): union kasus tunggal
# (teks terpanjang x195..765) + split (tengah 250..710, sub-chip
# kiri 128..352 / kanan 580..861) + knob VS divider. Label peta
# WAJIB menghindari rect ini (labels_v19.hud_rects_frame) supaya
# tidak tertutup banner — v21 label GUNUNG/HUTAN tertimpa banner.
UNIVERSE_BANNER_RECTS = [(195, 46, 765, 82), (128, 86, 352, 116),
                         (580, 86, 861, 116), (462, 268, 498, 302)]

def _scale_rect(rect, W, H):
    kx, ky = W / FRAME_W, H / FRAME_H
    return (round(rect[0] * kx), round(rect[1] * ky),
            round(rect[2] * kx), round(rect[3] * ky))

def bbox(layer, W=FRAME_W, H=FRAME_H, side=0, layout=None, center='vs'):
    """Bbox luar (termasuk bayangan) yang digambar `layer`, list of rect.

    layer: hook|verdict|kas|choice|toast|strip|pill|owo|subtitle.
    side: sisi toast / kartu Owo rail (0 kiri, 1 kanan).
    layout: khusus owo — 'chip' (band atas, default, aman di semua mode
    peta) atau 'rail' (portrait ruang air, hanya pulau tunggal).
    center: khusus verdict/choice — 'vs' chip VS tengah ikut digambar,
    'none' tengah dikosongkan untuk chip Owo renderer.
    QA: overlap_area(bbox(a), [MAP_RECT]) == 0 untuk semua layer data;
    owo rail overlap 0 terhadap SINGLE_ISLAND_RECT (bukan MAP_RECT split).
    """
    if layer == 'hook':
        rects = [CHIP_L, CHIP_R, CHIP_C]
    elif layer in ('verdict', 'choice'):
        rects = [CHIP_L, CHIP_R] + ([CHIP_VS] if center == 'vs' else [])
    elif layer == 'kas':
        rects = [CHIP_L]
    elif layer == 'toast':
        rects = [CHIP_R if side == 1 else CHIP_L]
    elif layer == 'strip':
        rects = [CHIP_L, CHIP_R]
    elif layer == 'pill':
        rects = [PILL_RECT]
    elif layer == 'owo':
        rects = []          # v22: kartu pojok dihapus, tidak ada bbox
    elif layer == 'universe':
        # layout='split': dua chip versi kiri+kanan; selain itu chip
        # versi tunggal di tengah (disjoint pill/chip data L/R).
        rects = [CHIP_L, CHIP_R] if layout == 'split' else [CHIP_C]
    elif layer == 'subtitle':
        rects = [SUBTITLE_RECT]
    else:
        raise ValueError(f'layer tidak dikenal: {layer!r}')
    return [_scale_rect(r, W, H) for r in rects]

def overlap_area(rects_a, rects_b):
    """Total luas irisan (px^2) dua daftar rect half-open; sentuh tepi = 0."""
    total = 0
    for a in rects_a:
        for b in rects_b:
            w = min(a[2], b[2]) - max(a[0], b[0])
            h = min(a[3], b[3]) - max(a[1], b[1])
            if w > 0 and h > 0:
                total += w * h
    return total

def all_bboxes(flags, W=FRAME_W, H=FRAME_H, side=0, owo_layout='chip'):
    """{layer: [rect]} hanya layer yang benar-benar tampil menurut
    should_show — untuk QA overlap antar-HUD per frame/beat."""
    out = {}
    center = 'none' if should_show('owo', flags) else 'vs'
    for layer in ('hook', 'verdict', 'toast', 'strip', 'owo', 'pill',
                  'subtitle'):
        if should_show(layer, flags):
            out[layer] = bbox(layer, W, H, side=side,
                              layout=owo_layout, center=center)
    return out

# ---------------------------------------------------------------- prioritas
# Satu fakta satu lapis data. 'owo' = wajah-saja (bukan fakta, tanpa
# teks secara default): boleh bersama pill/verdict/choice/kas, tidak
# bersama hook/toast/strip. Pill (chip tahun, slot kiri) boleh bersama
# wajah Owo (slot tengah, disjoint) — inilah kombinasi beat 71/74/77
# yang di v18 overlap karena pill masih di CHIP_C. Pill mati saat lapis
# data lain tampil, dan saat label Owo eksplisit diminta (owo_label),
# supaya lapis teks tidak pernah 3.
LAYER_PRIORITY = ('hook', 'verdict', 'toast', 'strip', 'pill')
_DATA_LAYERS = ('hook', 'verdict', 'toast', 'strip', 'pill')

def should_show(layer, beat):
    """beat: dict flag layer yang *ingin* tampil, mis.
    {'hook':False,'verdict':True,'toast':True,'strip':False,'owo':True,
     'pill':True,'subtitle':True}. True hanya untuk layer yang menang
    prioritas; subtitle tampil kecuali saat hook. Flag 'owo_label'
    (default False) hanya True bila label Owo eksplisit digambar.
    Catatan: jendela waktu tetap milik beatplan hud.window — flag di
    sini menyatakan koeksistensi, bukan jadwal."""
    if layer == 'subtitle':
        return bool(beat.get('subtitle', True)) and not beat.get('hook')
    if layer == 'owo':
        return False        # v22: kartu pojok dihapus total
    if layer == 'universe':
        # chip versi tengah: bebas bersama pill/toast/strip/kas,
        # mati saat hook (judul sudah menyebut dua versi) dan vonis/
        # pilihan (chip VS menempati tengah).
        return bool(beat.get('universe')) and not (
            beat.get('hook') or beat.get('verdict'))
    if layer == 'pill':
        return bool(beat.get('pill')) and not (
            beat.get('hook') or beat.get('verdict') or beat.get('toast')
            or beat.get('strip') or beat.get('owo_label'))
    if layer not in LAYER_PRIORITY or not beat.get(layer):
        return False
    for higher in LAYER_PRIORITY:
        if higher == layer:
            return True
        if beat.get(higher):
            return False
    return False

def owo_label_allowed(beat):
    """Label Owo hanya boleh digambar (show_label=True) bila tidak ada
    lapis data/pill lain; bersama vonis/pilihan/kas wajah Owo wajib
    wajah-saja. Default v19 label mati di semua beat terjadwal."""
    return False            # v22: tidak ada kartu/label wajah pojok

def active_text_layers(beat):
    """Lapis teks HUD yang tampil: maks 2 by construction
    (subtitle + 1). Wajah Owo tidak dihitung: show_label=False adalah
    default draw_owo_chip/draw_owo_card v19 dan beatplan
    owo_label_allowed=false di semua beat; label hanya dihitung bila
    flag owo_label eksplisit True (dan saat itu pill mati). Label peta
    milik renderer — matikan selama hook/card/toast/strip
    (hud.suppress_map_labels) agar tidak jadi lapis ketiga."""
    layers = [l for l in _DATA_LAYERS if should_show(l, beat)]
    if owo_label_allowed(beat):
        layers.append('owo-label')
    if should_show('subtitle', beat):
        layers.append('subtitle')
    return layers

def text_layer_count(beat):
    return len(active_text_layers(beat))

# ---------------------------------------------------------------- ikon pixel
# Bitmap 7x7, '#' = piksel menyala. Digambar sebagai kotak-kotak keras.
_ICONS = {
 'heart': ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...', '.......'],
 'coin':  ['..###..', '.#...#.', '#..#..#', '#.###.#', '#..#..#', '.#...#.', '..###..'],
 'sack':  ['..###..', '..#.#..', '.#####.', '#######', '##.#.##', '#######', '.#####.'],
 'road':  ['...#...', '..#.#..', '..#.#..', '.#...#.', '.#.#.#.', '#.....#', '#..#..#'],
 'chart': ['......#', '.....##', '....#..', '..##...', '.#.....', '##.....', '#######'],
 'wave':  ['.......', '.##..##', '#######', '..##..#', '#######', '.##..##', '.......'],
 'storm': ['...##..', '..###..', '.#####.', '#######', '..###..', '.##....', '##.....'],
 'home':  ['...#...', '..###..', '.#####.', '#######', '.##.##.', '.##.##.', '.#####.'],
 'drop':  ['...#...', '..###..', '..###..', '.#####.', '.#####.', '.#####.', '..###..'],
 'bus':   ['.#####.', '#######', '#.#.#.#', '#######', '#######', '.#...#.', '.......'],
}
def draw_icon(d, kind, x, y, cell=4, color=PAPER, alpha=1.0):
    """Ikon pixel 7x7 di (x,y), tiap sel `cell` px. Kembalikan lebar px."""
    rows = _ICONS.get(kind, _ICONS['chart'])
    c = color + (_a(alpha),)
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch == '#':
                d.rectangle([x + rx * cell, y + ry * cell,
                             x + (rx + 1) * cell - 1, y + (ry + 1) * cell - 1], fill=c)
    return 7 * cell

# ---------------------------------------------------------------- primitif
def _plate(d, outer, alpha=1.0, accent=GOLD, fill=INK):
    """Pelat pixel di dalam bbox luar `outer` (bayangan keras 3px ikut
    di dalam bbox): sudut bertangga, outline 3px. Kembalikan rect dalam."""
    x0, y0, x1, y1 = [int(v) for v in outer]
    ix1, iy1 = x1 - 3, y1 - 3
    s = min(6, max(2, (iy1 - y0) // 6))
    pts = [(x0 + s, y0), (ix1 - s, y0), (ix1, y0 + s), (ix1, iy1 - s),
           (ix1 - s, iy1), (x0 + s, iy1), (x0, iy1 - s), (x0, y0 + s)]
    d.polygon([(px + 3, py + 3) for px, py in pts],
              fill=(0, 0, 0, int(150 * _clamp01(alpha))))
    d.polygon(pts, fill=fill + (int(238 * _clamp01(alpha)),))
    d.line(pts + [pts[0]], fill=accent + (_a(alpha),), width=3, joint='curve')
    return (x0, y0, ix1, iy1)

def _seg_bar(d, x, y, w, h, frac, color, alpha=1.0, blocks=10):
    """Bar tersegmentasi ala game: `blocks` kotak, terisi sebanding frac."""
    gap = 3
    bw = (w - gap * (blocks - 1)) / blocks
    lit = round(_clamp01(frac) * blocks)
    for i in range(blocks):
        bx = x + i * (bw + gap)
        c = color if i < lit else (255, 255, 255)
        a = alpha if i < lit else alpha * 0.16
        d.rectangle([bx, y, bx + bw, y + h], fill=c + (_a(a),))

def _overlay(im):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    return ov, ImageDraw.Draw(ov)
def _done(im, ov):
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
def _scale(im):  # acuan desain 960x540
    return im.size[0] / 960.0

def _fit_font(d, text, max_w, start_sz, min_sz=13, bold=True):
    sz = start_sz
    while sz > min_sz and d.textlength(text, font=font(sz, bold)) > max_w:
        sz -= 1
    return font(sz, bold)

def _mini_face(d, cx, cy, r, val, alpha):
    col = GOOD if val >= 60 else GOLD if val >= 35 else BAD
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 214, 150, _a(alpha)),
              outline=col + (_a(alpha),), width=3)
    for sgn in (-1, 1):
        d.ellipse([cx + sgn * r * 0.32 - 2, cy - r * 0.28,
                   cx + sgn * r * 0.32 + 2, cy - r * 0.28 + 4], fill=(50, 40, 30, _a(alpha)))
    if val >= 60:
        d.arc([cx - r * 0.45, cy - r * 0.05, cx + r * 0.45, cy + r * 0.65], 15, 165,
              fill=(50, 40, 30, _a(alpha)), width=3)
    elif val >= 35:
        d.line([cx - r * 0.38, cy + r * 0.4, cx + r * 0.38, cy + r * 0.4],
               fill=(50, 40, 30, _a(alpha)), width=3)
    else:
        d.arc([cx - r * 0.45, cy + r * 0.2, cx + r * 0.45, cy + r * 0.9], 195, 345,
              fill=(50, 40, 30, _a(alpha)), width=3)

# ---------------------------------------------------------------- hook
def draw_hook_title(im, alpha=1.0, progress=1.0):
    """Judul premis frame 0 sebagai tiga chip band atas (v17: pelat
    640x118 menimpa pulau): BANSOS | VS · 10 TAHUN | INFRASTRUKTUR.
    progress diabaikan (bbox statis, fade alpha saja). Selama hook:
    pill/strip/toast/subtitle mati (should_show)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rects = bbox('hook', W, H)
    for rect, txt, accent in ((rects[0], 'BANSOS', LEFT),
                              (rects[1], 'INFRASTRUKTUR', RIGHT)):
        x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), txt,
               font=_fit_font(d, txt, (x1 - x0) - 24 * k, 26 * k),
               fill=PAPER + (_a(alpha),), anchor='mm',
               stroke_width=max(1, int(2 * k)), stroke_fill=(0, 0, 0, _a(alpha)))
    x0, y0, x1, y1 = _plate(d, rects[2], alpha, accent=GOLD)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), 'VS · 10 TAHUN',
           font=font(17 * k), fill=GOLD + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- toast
# Sama seperti v17 (11 toast, kunci = indeks baris 0-based). 'sub' tetap
# di dict untuk referensi narasi tapi TIDAK digambar v18 (satu fakta).
POPUPS_V16 = {
 3:  dict(side=0, icon='sack',  label='BANSOS 75%',        delta='dari anggaran',
          sub='sembako tiap bulan'),
 4:  dict(side=1, icon='road',  label='INFRASTRUKTUR 75%', delta='dari anggaran',
          sub='jalan, jembatan, irigasi'),
 6:  dict(side=0, icon='heart', label='KEPUASAN TAHUN 1',  delta='78% vs 57%',
          sub='kiri menang telak'),
 7:  dict(side=0, icon='chart', label='HARGA PASAR NAIK',  delta=None,
          sub='ongkos angkut makin mahal'),
 10: dict(side=1, icon='road',  label='ASPAL PERTAMA',     delta='+1 desa',
          sub='truk sayur tiap pagi'),
 12: dict(side=0, icon='heart', label='KEPUASAN BANSOS 37%', delta='-21 poin',
          sub='inflasi menembus 140'),
 13: dict(side=1, icon='drop',  label='IRIGASI MENGALIR',  delta='panen 2x',
          sub='sawah kering jadi hidup'),
 15: dict(side=0, icon='wave',  label='BANJIR TAHUN 4',    delta=None,
          sub='bantuan kiri terlambat, jalan putus'),
 16: dict(side=1, icon='road',  label='JALUR PULIH',       delta='3 hari',
          sub='bantuan dari tiga arah'),
 20: dict(side=1, icon='bus',   label='ANGKUTAN DESA',     delta='+ rute kota',
          sub='sekolah lebih dekat'),
 24: dict(side=0, icon='storm', label='BADAI TAHUN 8',     delta=None,
          sub='pelabuhan tutup, jalan darat diuji'),
}
POPUPS_V18 = POPUPS_V16
POPUPS_V19 = POPUPS_V16
TOAST_DUR = 3.6
TOAST_DELAY = 0.9

def hud_window(beat):
    """Jendela HUD terjadwal dari dict beat beatplan (hud.window),
    atau None. Inilah jadwal yang wajib dipakai renderer v19 untuk
    semua lapis data (hook/verdict/card/toast/strip/chip): window
    sudah utuh di dalam beat-nya, toast tidak menyeberang potongan."""
    hud = (beat or {}).get('hud') or {}
    win = hud.get('window')
    return tuple(win) if win else None

def toast_window(line, bounds):
    """LEGACY (jangan dipakai renderer): jendela dari batas BARIS
    alignment, bukan beat — akar toast menyeberang v17 dan FAIL basi
    checker lama. Pakai hud_window(beat) dari beatplan-v19.
    bounds = BOUNDS alignment (len 34)."""
    if line not in POPUPS_V16 or line + 1 >= len(bounds):
        return None
    t0 = bounds[line] + TOAST_DELAY
    t1 = min(t0 + TOAST_DUR, bounds[line + 1] - 0.35)
    return (t0, t1) if t1 - t0 >= 2.2 else None

def toast_alpha(t, t0, t1):
    """Envelope toast: masuk 0,25 dtk, keluar 0,3 dtk, selesai sebelum cut."""
    if not (t0 <= t <= t1):
        return 0.0
    return min(_ss((t - t0) / 0.25), _ss((t1 - t) / 0.30))

def draw_toast(im, toast, alpha=1.0, slide=0.0):
    """Toast chip band atas sisi toast['side']: ikon+label+delta, maks
    326px. slide diabaikan (bbox statis). Sub-teks tidak digambar."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    side = toast.get('side', 0)
    accent = LEFT if side == 0 else RIGHT
    ov, d = _overlay(im)
    rect = bbox('toast', W, H, side=side)[0]
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
    cy = (y0 + y1) / 2
    draw_icon(d, toast.get('icon', 'chart'), x0 + 12 * k, cy - 14 * k,
              cell=max(3, int(4 * k)), color=accent, alpha=alpha)
    tx = x0 + 52 * k
    dw = (d.textlength(toast['delta'], font=font(16 * k)) + 14 * k
          if toast.get('delta') else 0)
    d.text((tx, cy), toast['label'],
           font=_fit_font(d, toast['label'], (x1 - tx) - dw - 10 * k, 21 * k),
           fill=PAPER + (_a(alpha),), anchor='lm')
    if toast.get('delta'):
        d.text((x1 - 12 * k, cy), toast['delta'], font=font(16 * k),
               fill=GOLD + (_a(alpha),), anchor='rm')
    return _done(im, ov)

# ---------------------------------------------------------------- strip episodik
STRIP_LINES = (9, 22)           # tahun 2, 7 saja (th5/th10 = vonis)
STRIP_DUR = 3.5

def strip_alpha(t, line, bounds):
    if line not in STRIP_LINES or line + 1 >= len(bounds):
        return 0.0
    t0 = bounds[line] + 0.4
    t1 = min(t0 + STRIP_DUR, bounds[line + 1] - 0.35)
    if not (t0 <= t <= t1):
        return 0.0
    return min(_ss((t - t0) / 0.3), _ss((t1 - t) / 0.35))

def draw_strip_episodic(im, left_val, right_val, alpha=1.0, year=None):
    """Dua chip kepuasan band atas (v17: 208x46 di atas peta y52).
    left/right_val = % puas saat ini."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    for rect, val, label, accent in zip(
            bbox('strip', W, H), (left_val, right_val),
            ('BANSOS', 'INFRASTRUKTUR'), (LEFT, RIGHT)):
        x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
        _mini_face(d, x0 + 24 * k, (y0 + y1) / 2, 13 * k, val, alpha)
        d.text((x0 + 46 * k, y0 + 11 * k), label, font=font(13 * k),
               fill=MUTED + (_a(alpha),), anchor='lm')
        d.text((x0 + 46 * k, y0 + 27 * k), f'{val:.0f}% puas',
               font=font(17 * k), fill=PAPER + (_a(alpha),), anchor='lm')
        col = GOOD if val >= 60 else GOLD if val >= 35 else BAD
        _seg_bar(d, x0 + 150 * k, y0 + 15 * k, (x1 - x0) - 164 * k, 9 * k,
                 val / 100.0, col, alpha)
    return _done(im, ov)

# ---------------------------------------------------------------- vonis
def _year_from_label(label):
    m = re.search(r'TAHUN\s*(\d+)', label or '')
    return int(m.group(1)) if m else None

def _verdict_chip(d, rect, val, name, accent, alpha, progress, k):
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
    cy = (y0 + y1) / 2
    d.text((x0 + 14 * k, cy), f'{val:.0f}%', font=font(30 * k),
           fill=PAPER + (_a(alpha),), anchor='lm',
           stroke_width=max(1, int(2 * k)), stroke_fill=(0, 0, 0, _a(alpha)))
    tx = x0 + 96 * k
    d.text((tx, y0 + 11 * k), name,
           font=_fit_font(d, name, (x1 - tx) - 12 * k, 14 * k),
           fill=accent + (_a(alpha),), anchor='lm')
    _seg_bar(d, tx, y0 + 22 * k, (x1 - tx) - 14 * k, 8 * k,
             (val / 100.0) * _ss(progress), accent, alpha)

def draw_verdict_bar(im, left, right, label, alpha=1.0, progress=1.0,
                     left_name='BANSOS', right_name='INFRASTRUKTUR',
                     center='vs', year=None):
    """Vonis SATU metrik sebagai dua chip band atas + chip VS tengah
    (v17: pelat 700x238 menimpa kedua pulau). Angka FINAL sejak frame
    pertama; progress hanya mengisi bar. center='none' bila renderer
    menggambar chip Owo di tengah (wajah-saja). label dipakai mengambil
    tahun untuk chip VS (atau kwarg year). Selama vonis toast/strip/
    pill mati (should_show)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rects = bbox('verdict', W, H, center=center)
    _verdict_chip(d, rects[0], left, left_name, LEFT, alpha, progress, k)
    _verdict_chip(d, rects[1], right, right_name, RIGHT, alpha, progress, k)
    if center == 'vs' and len(rects) > 2:
        x0, y0, x1, y1 = _plate(d, rects[2], alpha, accent=GOLD)
        yr = year if year is not None else _year_from_label(label)
        d.text(((x0 + x1) / 2, y0 + 12 * k), 'VS', font=font(17 * k),
               fill=GOLD + (_a(alpha),), anchor='mm')
        if yr is not None:
            d.text(((x0 + x1) / 2, y0 + 28 * k), f'TH{yr}',
                   font=font(12 * k), fill=PAPER + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- pill chip
def draw_year_chip(im, year, age=None, alpha=1.0):
    """Chip tahun band atas slot KIRI PILL_RECT (8,3,188,43) — v19,
    disjoint dari chip Owo tengah CHIP_C sehingga beat anchor split
    71/74/77 tidak lagi overlap (v18: keduanya di CHIP_C, 15,2 dtk).
    Lebar pelat mengikuti teks, selalu di dalam bbox('pill')."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    txt = f'TAHUN {year}' + (f' · OWO {age}' if age is not None else '')
    outer = bbox('pill', W, H)[0]
    pw = min(outer[2] - outer[0], int(d.textlength(txt, font=font(16 * k)) + 30 * k))
    cx = (outer[0] + outer[2]) // 2
    rect = (cx - pw // 2, outer[1], cx - pw // 2 + pw, outer[3])
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=GOLD)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=font(16 * k),
           fill=PAPER + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- kartu v17 dispatch
# Indeks beat beatplan-v18/v19 (v18 tabel ini basi: 71/79, padahal
# vonis th10 beat 70 dan pilihan beat 78). Dispatch utama tetap
# hud.card.kind beatplan; tabel ini hanya fallback card_kind().
CARD_KIND = {
    15: 'toast',    # th1 78/57  -> toast baris 6 saja
    28: 'toast',    # th3 37%    -> toast baris 12 saja
    41: 'verdict',  # th5 11/76  -> vonis akhir periode 1
    63: 'kas',      # th9 kas kiri minus -> draw_kas_card
    70: 'verdict',  # th10 12/77 -> vonis akhir
    78: 'choice',   # penutup    -> draw_choice_card, tanpa %
}
VERDICT_VALUES = {41: (11, 76, 'KEPUASAN RAKYAT — TAHUN 5'),
                  70: (12, 77, 'KEPUASAN RAKYAT — TAHUN 10')}

def card_kind(beat_index, meta=None):
    if meta and meta.get('card_kind'):
        return meta['card_kind']
    return CARD_KIND.get(beat_index, 'none')

def pill_allowed(beat, mode):
    """Chip tahun hanya di peta, hanya tanpa lapis data lain; boleh
    bersama wajah Owo wajah-saja (slot kiri vs tengah disjoint, lapis
    teks pill+subtitle = 2). Jadwal window tetap dari beatplan."""
    return mode != 'side' and should_show('pill', beat)

def owo_allowed(beat, mode):
    """v22: selalu False — kartu foto pojok dihapus (koreksi mas).
    Wajah hanya tampil di adegan samping, bukan tempelan di peta."""
    return False

def draw_kas_card(im, alpha=1.0, progress=1.0, center='none'):
    """Kas th9 SATU fakta sebagai chip kiri band atas (v17: 620x238
    tengah peta). Tanpa angka karangan. progress diabaikan."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rect = bbox('kas', W, H)[0]
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=BAD)
    cy = (y0 + y1) / 2
    draw_icon(d, 'coin', x0 + 12 * k, cy - 14 * k,
              cell=max(3, int(4 * k)), color=BAD, alpha=alpha)
    dw = d.textlength('MINUS', font=font(21 * k)) + 24 * k
    d.text((x0 + 52 * k, cy), 'KAS BANSOS · TAHUN 9',
           font=_fit_font(d, 'KAS BANSOS · TAHUN 9', (x1 - x0) - 52 * k - dw, 19 * k),
           fill=PAPER + (_a(alpha),), anchor='lm')
    d.text((x1 - 12 * k, cy), 'MINUS', font=font(21 * k),
           fill=BAD + (_a(alpha),), anchor='rm')
    return _done(im, ov)

def draw_choice_card(im, alpha=1.0, progress=1.0, center='vs'):
    """Pilihan penutup sebagai dua chip band atas TANPA % (v17: 700x238).
    center='none' bila chip Owo wajah-saja di tengah."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rects = bbox('choice', W, H, center=center)
    for rect, icon, txt, accent in (
            (rects[0], 'sack', 'BANTUAN SEKARANG', LEFT),
            (rects[1], 'road', 'JALAN SELAMANYA', RIGHT)):
        x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
        cy = (y0 + y1) / 2
        draw_icon(d, icon, x0 + 12 * k, cy - 14 * k,
                  cell=max(3, int(4 * k)), color=accent, alpha=alpha)
        d.text((x0 + 52 * k, cy), txt,
               font=_fit_font(d, txt, (x1 - x0) - 64 * k, 20 * k),
               fill=PAPER + (_a(alpha),), anchor='lm')
    if center == 'vs' and len(rects) > 2:
        x0, y0, x1, y1 = _plate(d, rects[2], alpha, accent=GOLD)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), '?', font=font(24 * k),
               fill=GOLD + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- kartu Owo
def _portrait_fit(portrait, w, h):
    """Crop-tengah portrait ke aspek w:h lalu resize NEAREST (pixel)."""
    p = portrait.convert('RGB')
    tw, th = max(1, int(w)), max(1, int(h))
    scale = max(tw / p.size[0], th / p.size[1])
    cw, ch = min(p.size[0], int(tw / scale)), min(p.size[1], int(th / scale))
    x0, y0 = (p.size[0] - cw) // 2, (p.size[1] - ch) // 2
    return p.crop((x0, y0, x0 + cw, y0 + ch)).resize((tw, th), Image.NEAREST)

def draw_owo_chip(im, portrait=None, age=17, alpha=1.0, show_label=False,
                  face_box=None):
    """v22 NO-OP: chip/kartu foto wajah pojok dihapus total (koreksi
    mas). Shim agar pemanggil lama tidak error dan tidak menggambar
    apa pun; wajah hanya dari adegan samping."""
    return im.convert('RGB')

def draw_owo_card(im, portrait=None, side=0, age=17, alpha=1.0,
                  show_label=False):
    """v22 NO-OP: kartu foto pojok kanan-bawah di akhir (dan sejenisnya)
    dihapus total (koreksi mas). Shim kompatibilitas: tidak menggambar
    apa pun di layout/sisi mana pun."""
    return im.convert('RGB')

# ---------------------------------------------------------------- universe
def draw_universe_chip(im, side=None, alpha=1.0):
    """Label versi universe JELAS di band atas, tidak menutupi peta.
    side=0/1: satu chip tengah CHIP_C 'VERSI BANSOS \u00b7 WOWO' /
    'VERSI INFRASTRUKTUR \u00b7 WIWI' (disjoint pill kiri 8..188 dan chip
    data kiri ..334 / kanan 626..; jangan bersama hook/vonis-pilihan
    yang memakai tengah — lihat should_show('universe')).
    side=None: dua chip kiri+kanan sekaligus, hanya bila tidak ada
    lapis data/pill lain di band atas."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    if side in (0, 1):
        jobs = [(bbox('universe', W, H)[0], UNIVERSE_TEXT[side],
                 LEFT if side == 0 else RIGHT)]
    else:
        rects = bbox('universe', W, H, layout='split')
        jobs = [(rects[0], UNIVERSE_TEXT[0], LEFT),
                (rects[1], UNIVERSE_TEXT[1], RIGHT)]
    for rect, txt, accent in jobs:
        x0, y0, x1, y1 = _plate(d, rect, alpha, accent=accent)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), txt,
               font=_fit_font(d, txt, (x1 - x0) - 20 * k, 17 * k),
               fill=PAPER + (_a(alpha),), anchor='mm',
               stroke_width=max(1, int(2 * k)),
               stroke_fill=(0, 0, 0, _a(alpha)))
    return _done(im, ov)
