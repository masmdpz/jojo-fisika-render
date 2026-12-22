"""HUD v17 WorldBox Owo (drop-in hud_v16, API sama + kartu kas/pilihan) — bahasa game pixel, satu fakta satu lapis.

Pengganti overlay v15 (strip permanen + pill + pop-up + subtitle berebut,
18 pop-up berawalan NAIK/TURUN salah semantik, kartu vonis count-up
bertentangan strip). Semua fungsi PIL murni: terima Image RGB/RGBA
(960x540 acuan, diskala dari ukuran frame), kembalikan Image RGB baru.
Tidak membaca file cerita/alignment; renderer yang memasok angka & waktu.

ATURAN SATU FAKTA SATU LAPIS (prioritas lapis data, tertinggi menang):
    hook > verdict > toast > strip > pill
- Maksimal SATU lapis data tampil per frame. Subtitle bukan lapis data
  (itu narasi) tapi ditipiskan renderer & dimatikan saat hook, karena
  judul premis sudah jadi teks frame 0.
- Vonis: angka FINAL sejak frame pertama (tanpa count-up yang
  bertentangan strip); hanya lebar bar yang beranimasi. Strip & toast
  wajib mati selama vonis — fakta yang sama tidak diulang lapis lain.
- Toast episodik 3,6 dtk, utuh di dalam beat-nya (toast_window
  meng-clamp ke batas baris, tidak menyeberangi potongan).
- Strip episodik: hanya jendela awal baris pergantian tahun tertentu
  (STRIP_LINES), menyusut dari 252x54 (v15) jadi 208x46, lalu hilang.
- Pill tahun menyusut jadi chip kecil; mati saat hook/vonis.
Pakai should_show(layer, beat) di renderer sebelum menggambar tiap lapis.

PERBAIKAN v17 (swarm2, dari LAPORAN-V16 kekurangan HUD):
1. Beat `card` TIDAK lagi semuanya vonis kepuasan. Dispatch per
   CARD_KIND[beat_index]: hanya th5/th10 kartu kepuasan besar; th1/th3
   turun jadi toast yang sudah ada (78/57, 37%); th9 kartu KAS MINUS;
   penutup kartu PILIHAN tanpa %. Toast kas (baris 26) dihapus karena
   kartu kas yang membawa fakta itu (dulu toast ekornya muncul sesudah
   kartu = fakta dobel).
2. Pill digerbangi should_show('pill') + mati total di adegan samping
   (banner/signage adegan milik adegan, mis. DEBAT BALAI DESA di
   y42-112 tertutup chip y50-80 di v16) dan mati saat toast/strip.
   Strip tidak lagi menggambar tahun tengah sendiri (dobel chip).
3. Strip kepuasan hanya th2/th7 (STRIP_LINES 9,22); th5/th10 strip
   dihapus karena vonis besar menyusul di baris berikutnya.
4. Teks minimum naik untuk preview 480p (854x480, skala 0,889):
   toast sub >=15, delta 18, strip label 13/nilai 17, chip 16
   (di 960; x0,889 di 480p). Label peta di renderer: lihat patch
   (font 12->16, maks 4/panel).

Bahasa visual: sudut bertangga (bukan rounded dashboard), outline 3px,
bayangan keras offset, bar tersegmentasi 10 blok, ikon bitmap 7x7.
Kiri/bansos = oranye, kanan/infrastruktur = hijau (konsisten v15).
"""
import math, os
from PIL import Image, ImageDraw, ImageFont

# --- font (fallback sama dengan render_v15.py) ---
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

# ---------------------------------------------------------------- prioritas
LAYER_PRIORITY = ('hook', 'verdict', 'toast', 'strip', 'pill')

def should_show(layer, beat):
    """beat: dict flag lapis yang *ingin* tampil di frame ini, mis.
    {'hook':False,'verdict':True,'toast':True,'strip':True,'pill':True,
     'subtitle':True}. Kembalikan True hanya untuk lapis data berprioritas
    tertinggi yang aktif; subtitle tampil kecuali saat hook."""
    if layer == 'subtitle':
        return bool(beat.get('subtitle', True)) and not beat.get('hook')
    if layer not in LAYER_PRIORITY or not beat.get(layer):
        return False
    for higher in LAYER_PRIORITY:
        if higher == layer:
            return True
        if beat.get(higher):
            return False
    return False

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
def _plate(d, box, alpha=1.0, accent=GOLD, fill=INK):
    """Pelat pixel: sudut bertangga 6px, outline 3px, bayangan keras."""
    x0, y0, x1, y1 = [int(v) for v in box]
    s = 6
    pts = [(x0 + s, y0), (x1 - s, y0), (x1, y0 + s), (x1, y1 - s),
           (x1 - s, y1), (x0 + s, y1), (x0, y1 - s), (x0, y0 + s)]
    d.polygon([(px + 4, py + 5) for px, py in pts], fill=(0, 0, 0, int(150 * _clamp01(alpha))))
    d.polygon(pts, fill=fill + (int(238 * _clamp01(alpha)),))
    d.line(pts + [pts[0]], fill=accent + (_a(alpha),), width=3, joint='curve')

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

# ---------------------------------------------------------------- hook
def draw_hook_title(im, alpha=1.0, progress=1.0):
    """Judul premis frame 0: 'BANSOS vs INFRASTRUKTUR — 10 TAHUN'.
    progress 0..1 = pelat meluncur turun; alpha untuk fade keluar ke pill.
    Selama hook tampil: pill/strip/toast/subtitle mati (should_show)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    pw, ph = int(640 * k), int(118 * k)
    x = (W - pw) // 2
    y = int((30 - (1 - _ss(progress)) * 150) * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=GOLD)
    # aksen belah: oranye kiri / hijau kanan di tepi atas pelat
    d.rectangle([x + 10 * k, y + 8 * k, x + pw / 2 - 4 * k, y + 14 * k], fill=LEFT + (_a(alpha),))
    d.rectangle([x + pw / 2 + 4 * k, y + 8 * k, x + pw - 10 * k, y + 14 * k], fill=RIGHT + (_a(alpha),))
    d.text((W / 2, y + 52 * k), 'BANSOS vs INFRASTRUKTUR',
           font=font(41 * k), fill=PAPER + (_a(alpha),), anchor='mm',
           stroke_width=max(1, int(2 * k)), stroke_fill=(0, 0, 0, _a(alpha)))
    d.text((W / 2, y + 92 * k), '— 10 TAHUN · DUA PULAU IDENTIK —',
           font=font(19 * k), fill=GOLD + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- toast
# 11 toast (v16: 12, v15: 18). Kunci = indeks baris 0-based sama seperti POPUPS v15
# (baris narasi ke-N = kunci N-1). Tanpa awalan NAIK/TURUN: arah hanya dari
# delta bertanda yang benar-benar terukur dari SAT_L/SAT_R renderer
# (L: 55,78,58,37,24,11,... R: 55,57,63,68,72,76,...) atau kuantitas cerita.
# delta=None untuk fakta nilai/event yang arahnya bukan angka — labelnya
# sendiri yang bicara (HARGA NAIK = harga memang naik, bukan awalan tempel).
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
 # baris 26 KAS KIRI MINUS dihapus v17: fakta dibawa kartu kas th9
 # (draw_kas_card); toast lama berekor sesudah kartu = dobel.
}
TOAST_DUR = 3.6      # detik tampil penuh (v15: 5,0 & menyeberangi potongan)
TOAST_DELAY = 0.9    # muncul sesudah kalimat fakta terucap, bukan di cut

def toast_window(line, bounds):
    """Jendela toast utuh di dalam beat baris `line` — tidak menyeberangi
    potongan. bounds = BOUNDS alignment (len 34). None bila tak ada toast
    atau beat terlalu pendek untuk toast utuh."""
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
    """Toast episodik ikon+label+delta, sisi sesuai toast['side'].
    slide 0..1 = geser masuk dari tepi sisi itu. Posisi di atas band
    subtitle (H-170 acuan), tidak menutup tengah dunia."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    side = toast.get('side', 0)
    accent = LEFT if side == 0 else RIGHT
    ov, d = _overlay(im)
    pw, ph = int(392 * k), int(78 * k)  # v17: lebar agar sub>=15 tak nabrak delta
    x = int(22 * k) if side == 0 else W - int(22 * k) - pw
    x += int((1 - _ss(slide if slide else alpha)) * (pw + 30 * k)) * (-1 if side == 0 else 1)
    y = H - int(172 * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=accent)
    draw_icon(d, toast.get('icon', 'chart'), x + 16 * k, y + 17 * k,
              cell=max(3, int(6 * k)), color=accent, alpha=alpha)
    tx = x + 72 * k
    sz = 23 * k  # label menyusut agar tak menabrak delta (baris bawah-kanan)
    while d.textlength(toast['label'], font=font(sz)) > pw - 88 * k and sz > 15 * k:
        sz -= 1
    d.text((tx, y + 24 * k), toast['label'], font=font(sz),
           fill=PAPER + (_a(alpha),), anchor='lm')
    sub = toast.get('sub', '')
    ssz = 16 * k
    dw = d.textlength(toast['delta'], font=font(18 * k)) + 12 * k if toast.get('delta') else 0
    while d.textlength(sub, font=font(ssz, bold=False)) > pw - 88 * k - dw and ssz > 15 * k:
        ssz -= 1
    d.text((tx, y + 54 * k), sub, font=font(ssz, bold=False),
           fill=MUTED + (_a(alpha),), anchor='lm')
    if toast.get('delta'):
        d.text((x + pw - 14 * k, y + 54 * k), toast['delta'], font=font(18 * k),
               fill=GOLD + (_a(alpha),), anchor='rm')
    return _done(im, ov)

# ---------------------------------------------------------------- strip episodik
# Hanya awal baris pergantian tahun tanpa toast/vonis; di luar jendela ini
# tidak ada strip sama sekali (v15: permanen di semua mode).
STRIP_LINES = (9, 22)           # tahun 2, 7 saja v17 (th5/th10 = vonis besar)
STRIP_DUR = 3.5

def strip_alpha(t, line, bounds):
    """Alpha strip episodik untuk frame t di baris `line`; 0 di luar
    jendela data. Tetap gerbangi dengan should_show('strip', beat)."""
    if line not in STRIP_LINES or line + 1 >= len(bounds):
        return 0.0
    t0 = bounds[line] + 0.4
    t1 = min(t0 + STRIP_DUR, bounds[line + 1] - 0.35)
    if not (t0 <= t <= t1):
        return 0.0
    return min(_ss((t - t0) / 0.3), _ss((t1 - t) / 0.35))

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

def draw_strip_episodic(im, left_val, right_val, alpha=1.0, year=None):
    """Dua strip kepuasan ringkas di sudut atas (208x46, v15 252x54),
    hanya selama jendela strip_alpha. left/right_val = % puas saat ini."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    pw, ph, y = int(208 * k), int(46 * k), int(52 * k)
    for side, val, label in ((0, left_val, 'BANSOS'), (1, right_val, 'INFRASTRUKTUR')):
        x = int(14 * k) if side == 0 else W - int(14 * k) - pw
        accent = LEFT if side == 0 else RIGHT
        _plate(d, [x, y, x + pw, y + ph], alpha, accent=accent)
        _mini_face(d, x + 26 * k, y + ph / 2, 15 * k, val, alpha)
        d.text((x + 50 * k, y + 14 * k), label, font=font(13 * k),
               fill=MUTED + (_a(alpha),), anchor='lm')
        d.text((x + 50 * k, y + 33 * k), f'{val:.0f}% puas', font=font(17 * k),
               fill=PAPER + (_a(alpha),), anchor='lm')
        col = GOOD if val >= 60 else GOLD if val >= 35 else BAD
        _seg_bar(d, x + 136 * k, y + 27 * k, 58 * k, 10 * k, val / 100.0, col, alpha)
    # v17: tahun tengah TIDAK digambar di sini (dobel chip di v16);
    # chip mati selama strip, tahun terbaca dari narasi/subtitle.
    return _done(im, ov)

# ---------------------------------------------------------------- vonis
def draw_verdict_bar(im, left, right, label, alpha=1.0, progress=1.0,
                     left_name='BANSOS', right_name='INFRASTRUKTUR'):
    """Vonis SATU metrik raksasa (pengganti kartu tabel 4 baris v15):
    label metrik + dua angka final raksasa + bar tersegmentasi sebanding.
    left/right = nilai % final (th5: 11/76, th10: 12/77). Angka tidak
    count-up — progress hanya mengisi bar, jadi tidak pernah bertentangan
    strip/narasi. Selama vonis: toast & strip mati (should_show)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    pw, ph = int(700 * k), int(238 * k)
    x, y = (W - pw) // 2, int(96 * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=GOLD)
    d.text((W / 2, y + 34 * k), label, font=font(24 * k),
           fill=GOLD + (_a(alpha),), anchor='mm')
    col_w = pw / 2
    for i, (val, name, accent) in enumerate(
            ((left, left_name, LEFT), (right, right_name, RIGHT))):
        cx = x + col_w * i + col_w / 2
        d.text((cx, y + 72 * k), name, font=font(17 * k),
               fill=accent + (_a(alpha),), anchor='mm')
        d.text((cx, y + 138 * k), f'{val:.0f}%', font=font(84 * k),
               fill=PAPER + (_a(alpha),), anchor='mm',
               stroke_width=max(1, int(2 * k)), stroke_fill=(0, 0, 0, _a(alpha)))
        bw = int(272 * k)
        _seg_bar(d, cx - bw / 2, y + 192 * k, bw, 20 * k,
                 (val / 100.0) * _ss(progress), accent, alpha)
    # chip VS di tengah
    r = int(26 * k); cy = y + int(138 * k)
    d.ellipse([W / 2 - r, cy - r, W / 2 + r, cy + r],
              fill=GOLD + (_a(alpha),), outline=INK + (_a(alpha),), width=3)
    d.text((W / 2, cy), 'VS', font=font(22 * k), fill=INK + (_a(alpha),), anchor='mm')
    return _done(im, ov)

# ---------------------------------------------------------------- pill chip
def draw_year_chip(im, year, age=None, alpha=1.0):
    """Pill v15 menyusut jadi chip tahun kecil di atas-tengah; tanpa
    EXTRA label panjang yang berebut dengan toast/subtitle."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    txt = f'TAHUN {year}' + (f' · OWO {age}' if age is not None else '')
    tw = d.textlength(txt, font=font(16 * k))
    pw, ph = int(tw + 30 * k), int(32 * k)
    x, y = (W - pw) // 2, int(50 * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=GOLD)
    d.text((W / 2, y + ph / 2), txt, font=font(16 * k),
           fill=PAPER + (_a(alpha),), anchor='mm')
    return _done(im, ov)


# ---------------------------------------------------------------- kartu v17
# Dispatch beat `card` beatplan-v16 (indeks 0-based di BEATS/BEAT_META).
# Dulu render_v16: _verdict = mode=='card' untuk SEMUA -> kas th9 &
# pilihan tampil sebagai kepuasan 12/77, dan kepuasan besar muncul 4x
# (th1/3/5/10) + toast/strip fakta sama. Sekarang:
CARD_KIND = {
    14: 'toast',    # th1 78/57  -> toast baris 6 saja, tanpa kartu besar
    27: 'toast',    # th3 37%    -> toast baris 12 saja
    41: 'verdict',  # th5 11/76  -> vonis besar akhir periode 1
    63: 'kas',      # th9 kas kiri minus -> draw_kas_card
    71: 'verdict',  # th10 12/77 -> vonis besar akhir
    79: 'choice',   # penutup    -> draw_choice_card, tanpa %
}
# Nilai vonis hanya untuk kind='verdict' (jangan turunkan dari LINE_YEAR
# untuk beat lain — itulah bug v16).
VERDICT_VALUES = {41: (11, 76, 'KEPUASAN RAKYAT — TAHUN 5'),
                  71: (12, 77, 'KEPUASAN RAKYAT — TAHUN 10')}

def card_kind(beat_index, meta=None):
    """Jenis kartu beat ini; 'toast'/'none' = tanpa kartu besar.
    meta boleh membawa card_kind eksplisit dari beatplan v17 (menang)."""
    if meta and meta.get('card_kind'):
        return meta['card_kind']
    return CARD_KIND.get(beat_index, 'none')

def pill_allowed(beat, mode):
    """Chip tahun hanya di peta, dan hanya bila lapis data lain mati.
    mode = cam['mode']; adegan samping punya banner/signage sendiri
    (debat: banner y42-112 x215-745; chip lama y50-80 menutupinya)."""
    return mode != 'side' and should_show('pill', beat)

def draw_kas_card(im, alpha=1.0, progress=1.0):
    """Kartu kas th9 SATU fakta: kas bansos minus (tanpa angka karangan,
    narasi tidak menyebut nominal). Bar kiri kosong merah; kanan tidak
    diklaim di sini (kas kanan = baris narasi berikutnya)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    pw, ph = int(620 * k), int(238 * k)
    x, y = (W - pw) // 2, int(96 * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=BAD)
    draw_icon(d, 'coin', x + 44 * k, y + 40 * k, cell=max(3, int(9 * k)),
              color=BAD, alpha=alpha)
    d.text((x + 128 * k, y + 52 * k), 'TAHUN 9 · PULAU BANSOS',
           font=font(20 * k), fill=LEFT + (_a(alpha),), anchor='lm')
    d.text((x + 128 * k, y + 92 * k), 'KAS MINUS', font=font(64 * k),
           fill=PAPER + (_a(alpha),), anchor='lm',
           stroke_width=max(1, int(2 * k)), stroke_fill=(0, 0, 0, _a(alpha)))
    # bar kas kosong: 10 blok mati, satu blok merah berkedip via progress
    _seg_bar(d, x + 46 * k, y + 150 * k, 528 * k, 20 * k, 0.0, BAD, alpha)
    if progress > 0.15:
        d.rectangle([x + 46 * k, y + 150 * k, x + 94 * k, y + 170 * k],
                    fill=BAD + (_a(alpha),))
        d.text((x + 46 * k, y + 186 * k), 'di bawah nol', font=font(17 * k),
               fill=BAD + (_a(alpha),), anchor='lm')
    d.text((W / 2, y + 206 * k), 'bantuan masih dibagikan — jumlahnya tak lagi pasti',
           font=font(19 * k), fill=MUTED + (_a(alpha),), anchor='mm')
    return _done(im, ov)

def draw_choice_card(im, alpha=1.0, progress=1.0):
    """Kartu pilihan penutup: dua pilihan, TANPA % kepuasan (fakta vonis
    sudah selesai di th10; ini pertanyaan ke penonton)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    k = _scale(im); W, H = im.size
    ov, d = _overlay(im)
    pw, ph = int(700 * k), int(238 * k)
    x, y = (W - pw) // 2, int(96 * k)
    _plate(d, [x, y, x + pw, y + ph], alpha, accent=GOLD)
    d.text((W / 2, y + 36 * k), 'KAMU PILIH YANG MANA?', font=font(27 * k),
           fill=GOLD + (_a(alpha),), anchor='mm')
    col_w = pw / 2
    for i, (icon, big, sub, accent) in enumerate((
            ('sack', 'BANTUAN\nSEKARANG', 'sembako tiap bulan', LEFT),
            ('road', 'JALAN\nSELAMANYA', 'bangun untuk besok', RIGHT))):
        cx = x + col_w * i + col_w / 2
        draw_icon(d, icon, cx - 21 * k, y + 62 * k, cell=max(3, int(6 * k)),
                  color=accent, alpha=alpha)
        d.multiline_text((cx, y + 148 * k), big, font=font(34 * k),
                         fill=PAPER + (_a(alpha),), anchor='mm', align='center',
                         spacing=int(4 * k))
        d.text((cx, y + 208 * k), sub, font=font(17 * k),
               fill=accent + (_a(alpha),), anchor='mm')
    r = int(26 * k); cy = y + int(148 * k)
    d.ellipse([W / 2 - r, cy - r, W / 2 + r, cy + r],
              fill=GOLD + (_a(alpha),), outline=INK + (_a(alpha),), width=3)
    d.text((W / 2, cy), '?', font=font(30 * k), fill=INK + (_a(alpha),), anchor='mm')
    return _done(im, ov)
