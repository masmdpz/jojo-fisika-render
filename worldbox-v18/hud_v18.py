"""HUD v18 WorldBox Owo (salin+patch hud_v17, swarm1) — kartu kecil di tepi,
peta tidak pernah ditimpa.

MASALAH v17 (screenshot mas + audit): kartu vonis/kas/pilihan 620-700px
(65-73% lebar) di tengah peta menimpa pulau/kota/label, kartu OWO-17
160x237 menutupi kiri pulau, overlap HUD 6,8 dtk, 3 lapis teks
(vonis + label OWO + subtitle; pill + anchor + subtitle), kartu ditimpa
vonis di beat 64/80.

PERBAIKAN v18 — geometri band/rail, bbox statis terukur:
- Semua panel data pindah ke BAND ATAS y0..44 (di luar peta y44..462,
  di luar subtitle y476..540): vonis/kas/pilihan/toast/strip/hook jadi
  chip kiri+kanan maks 326px = 34,0% lebar frame 960. Dunia, kota, dan
  label peta terlihat utuh selama vonis — angka tetap besar (30px).
- Kartu Owo dua layout: 'rail' portrait 140x188 di ruang air pulau
  tunggal (pulau x156..804, rail x8..148 / x812..952), dan 'chip'
  wajah 180x40 di band atas tengah untuk mode split/card (di split
  tidak ada ruang air selebar kartu portrait; chip tidak menimpa apa pun).
- Maks 2 lapis teks: 1 lapis data + subtitle. Saat vonis/pilihan tampil,
  chip Owo wajah-saja tanpa label teks; pill mati selama anchor/vonis/
  toast/strip/hook. Lihat active_text_layers() / text_layer_count().
- Prioritas satu fakta: hook > verdict > toast > strip > owo > pill.
  Satu-satunya koeksistensi: wajah Owo (tanpa teks) bersama vonis.
- Animasi slide/bob dihapus: bbox STATIS selama layer tampil (fade alpha
  saja), supaya QA bisa mengukur overlap=0 persis dari bbox().
  Gerak hidup dari dunia/agen/partikel renderer, bukan dari kartu.
- Toast: sub-teks dibuang (satu fakta: label+delta; sub dibawa narasi/
  subtitle). Hook: judul dipecah chip BANSOS | VS·10 TAHUN | INFRASTRUKTUR.

API drop-in hud_v17 (nama + signature sama, kwarg baru opsional):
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
CHIP_C = (390, 3, 570, 43)                      # w180: Owo chip / pill
CHIP_VS = (452, 3, 508, 43)                     # w56: VS+TH vonis tanpa Owo
# Kartu Owo portrait di rail air (hanya pulau tunggal / peta ber-rail).
OWO_RAIL_L = (8, 266, 148, 454)                 # w140 h188
OWO_RAIL_R = (812, 266, 952, 454)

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
        rects = [CHIP_C]
    elif layer == 'owo':
        rects = [OWO_RAIL_R if side == 1 else OWO_RAIL_L] \
            if layout == 'rail' else [CHIP_C]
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
# Satu fakta satu lapis. 'owo' = wajah (bukan fakta data): boleh bersama
# verdict/choice/kas sebagai wajah-saja tanpa teks, tidak bersama
# hook/toast/strip (beat itu punya wajah/banner sendiri). Pill paling
# rendah: mati bila layer lain apa pun tampil (termasuk owo).
LAYER_PRIORITY = ('hook', 'verdict', 'toast', 'strip', 'owo', 'pill')
_DATA_LAYERS = ('hook', 'verdict', 'toast', 'strip', 'pill')

def should_show(layer, beat):
    """beat: dict flag layer yang *ingin* tampil, mis.
    {'hook':False,'verdict':True,'toast':True,'strip':False,'owo':True,
     'pill':True,'subtitle':True}. True hanya untuk layer yang menang
    prioritas; subtitle tampil kecuali saat hook."""
    if layer == 'subtitle':
        return bool(beat.get('subtitle', True)) and not beat.get('hook')
    if layer == 'owo':
        return bool(beat.get('owo')) and not (
            beat.get('hook') or beat.get('toast') or beat.get('strip'))
    if layer not in LAYER_PRIORITY or not beat.get(layer):
        return False
    for higher in LAYER_PRIORITY:
        if higher == layer:
            return True
        if beat.get(higher):
            return False
    return False

def active_text_layers(beat):
    """Lapis teks HUD yang tampil: maks 2 by construction.
    Label Owo hanya dihitung (dan hanya digambar) bila tidak ada vonis;
    saat vonis chip Owo wajah-saja. Label peta milik renderer — matikan
    label_alpha selama hook/card agar tidak jadi lapis ketiga."""
    layers = [l for l in _DATA_LAYERS if should_show(l, beat)]
    if should_show('owo', beat) and not beat.get('verdict'):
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
 12: dict(side=0, icon='heart', label='KEPUASAN KIRI 37%', delta='-21 poin',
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
TOAST_DUR = 3.6
TOAST_DELAY = 0.9

def toast_window(line, bounds):
    """Jendela toast utuh di dalam beat baris `line` — tidak menyeberangi
    potongan. bounds = BOUNDS alignment (len 34)."""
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
    """Chip tahun band atas tengah (v17: y50..82 di atas peta, bisa
    menimpa label). Lebar pelat mengikuti teks, selalu di dalam
    bbox('pill') = CHIP_C."""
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
CARD_KIND = {
    14: 'toast',    # th1 78/57  -> toast baris 6 saja
    27: 'toast',    # th3 37%    -> toast baris 12 saja
    41: 'verdict',  # th5 11/76  -> vonis akhir periode 1
    63: 'kas',      # th9 kas kiri minus -> draw_kas_card
    71: 'verdict',  # th10 12/77 -> vonis akhir
    79: 'choice',   # penutup    -> draw_choice_card, tanpa %
}
VERDICT_VALUES = {41: (11, 76, 'KEPUASAN RAKYAT — TAHUN 5'),
                  71: (12, 77, 'KEPUASAN RAKYAT — TAHUN 10')}

def card_kind(beat_index, meta=None):
    if meta and meta.get('card_kind'):
        return meta['card_kind']
    return CARD_KIND.get(beat_index, 'none')

def pill_allowed(beat, mode):
    """Chip tahun hanya di peta dan hanya bila tidak ada layer lain
    (termasuk wajah Owo — v17 pill+anchor+subtitle = 3 lapis teks)."""
    return mode != 'side' and should_show('pill', beat)

def owo_allowed(beat, mode):
    """Wajah Owo hanya di peta/card; adegan samping sudah punya wajah."""
    return mode != 'side' and should_show('owo', beat)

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

def draw_owo_chip(im, portrait=None, age=17, alpha=1.0, show_label=True,
                  face_box=None):
    """Wajah Owo chip band atas tengah 180x40 — layout split/card.
    show_label=False saat vonis/pilihan tampil (wajah-saja, lapis teks
    tetap 2). portrait: Image crop Owo dari renderer; None = wajah mini.
    face_box: kotak wajah di koordinat portrait; default kotak kiri-atas
    (wajah Owo 17 di crop anchor v17 (292,196,442,392) ada di kiri-atas)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rect = bbox('owo', W, H, layout='chip')[0]
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=GOLD)
    im2 = _done(im, ov)
    fh = int((y1 - y0) - 6 * k)
    if show_label:
        fx, fy = int(x0 + 6 * k), int(y0 + 3 * k)
    else:
        fx, fy = int((x0 + x1) / 2 - fh / 2), int(y0 + 3 * k)
    if portrait is not None:
        p = portrait.convert('RGB')
        if face_box is None:
            s = int(min(p.size[0] * 0.62, p.size[1] * 0.46))
            fx0, fy0 = int(p.size[0] * 0.03), int(p.size[1] * 0.12)
            face_box = (fx0, fy0, fx0 + s, fy0 + s)
        face = p.crop(face_box).resize((fh, fh), Image.NEAREST)
        im2.paste(face, (fx, fy))
    else:
        d2 = ImageDraw.Draw(im2, 'RGBA')
        _mini_face(d2, fx + fh / 2, fy + fh / 2, fh / 2 - 2, 70, alpha)
    if show_label:
        d2 = ImageDraw.Draw(im2, 'RGBA')
        d2.text((fx + fh + 10 * k, (y0 + y1) / 2), f'OWO · {age}',
                font=font(18 * k), fill=(255, 226, 130), anchor='lm')
    return im2

def draw_owo_card(im, portrait=None, side=0, age=17, alpha=1.0):
    """Kartu Owo portrait 140x188 di rail ruang air pulau tunggal
    (v17: 160x237 + bob menutupi pulau). HANYA mode single_*/peta
    ber-rail; mode split pakai draw_owo_chip. Bbox statis, tanpa bob."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    rect = bbox('owo', W, H, side=side, layout='rail')[0]
    x0, y0, x1, y1 = _plate(d, rect, alpha, accent=GOLD)
    im2 = _done(im, ov)
    px0, py0 = int(x0 + 8 * k), int(y0 + 8 * k)
    px1, py1 = int(x1 - 8 * k), int(y1 - 34 * k)
    if portrait is not None:
        im2.paste(_portrait_fit(portrait, px1 - px0, py1 - py0), (px0, py0))
    else:
        d2 = ImageDraw.Draw(im2, 'RGBA')
        d2.rectangle([px0, py0, px1, py1], fill=(24, 60, 44))
        _mini_face(d2, (px0 + px1) / 2, (py0 + py1) / 2, 34 * k, 70, alpha)
    d2 = ImageDraw.Draw(im2, 'RGBA')
    d2.text(((x0 + x1) / 2, y1 - 17 * k), f'OWO · {age}',
            font=font(18 * k), fill=(255, 226, 130), anchor='mm')
    return im2
