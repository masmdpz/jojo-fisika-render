#!/usr/bin/env python3
"""Universe label + transisi WorldBox Owo v22 (tugas 1/7).

KONSEP (koreksi mas): SATU pulau, SATU dunia, DUA versi/universe —
geografi identik, yang beda hanya nasibnya:
  side 0 = VERSI BANSOS (WOWO)        aksen oranye (255,150,90)
  side 1 = VERSI INFRASTRUKTUR (WIWI) aksen hijau  (100,220,150)
BUKAN dua pulau kembar berdampingan. Layar split HANYA dipakai sebagai
perbandingan dua universe dari pulau yang sama, dan wajib berlabel
versi yang jelas di kedua sisi (draw_split_banner).

API (dipakai render_v22.py, frame acuan 960x540, diskala ke ukuran im):
  im = draw_universe_label(im, side, alpha=1.0)
      Label versi BESAR satu baris di bawah band HUD atas (y~50):
      "PULAU YANG SAMA — VERSI BANSOS (WOWO)" /
      "PULAU YANG SAMA — VERSI INFRASTRUKTUR (WIWI)".
      Font auto-fit (32px @960, turun hanya bila tidak muat), pelat
      gelap + border aksen versi. side: 0/1 atau 'bansos'/'wowo'/
      'infra'/'infrastruktur'/'wiwi' (juga 'left'/'right').
  im = draw_split_banner(im, alpha=1.0, divider_x=None)
      Untuk frame split yang SUDAH berisi versi Bansos di kiri dan
      versi Infrastruktur di kanan: dua pelat versi (baris kecil
      "PULAU YANG SAMA" + baris besar "VERSI ... (...)"), garis
      pemisah vertikal menyala di divider_x (default tengah frame)
      + lencana "VS". Menegaskan: ini perbandingan dua universe,
      bukan dua pulau.
  im = universe_transition(im_a, im_b, u, mode='crack')
      Transisi antar versi pulau yang sama, u 0..1 (u<=0 -> im_a,
      u>=1 -> im_b, salinan persis). mode:
        'crack' (default): retakan menyala menyapu kiri->kanan,
            versi B terungkap di belakang garis retak bergerigi +
            percikan; geografi tidak bergeser, hanya nasibnya flip.
        'wipe' : tepi lurus menyala menyapu kiri->kanan.
        'flip' : kartu pulau berputar sumbu vertikal (menyempit,
            lalu membuka sebagai versi B).
      im_b di-resize ke ukuran im_a bila beda. Deterministik murni
      fungsi u: frame yang sama selalu menghasilkan gambar sama.
  universe_label_text(side) -> str label persis.
  universe_label_bbox(size) / split_banner_bbox(size) -> rect
      (x0,y0,x1,y1) yang ditempati overlay, untuk QA anti-tabrakan
      HUD/label peta.

Semua fungsi mengembalikan Image RGB BARU (input tidak diubah).
Jalankan langsung untuk still bukti:
  python3 universe_v22.py   -> stills/universe-test.png (2x3 panel:
  label Bansos, label Infrastruktur, split banner, crack u=0.5,
  wipe u=0.5, flip u=0.75; basis bases-v20 tahun 10 bila ada).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

# Font sama dengan render_v22.py / hud_v19.py.
_FONT = next((p for p in [
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    if os.path.exists(p)),
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
_fc = {}


def _font(sz):
    sz = max(8, int(round(sz)))
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(_FONT, sz)
    return _fc[sz]


def _clamp01(x):
    return max(0.0, min(1.0, float(x)))


# --- identitas versi -------------------------------------------------
VERSIONS = {
    0: {'key': 'bansos', 'leader': 'WOWO', 'accent': (255, 150, 90),
        'short': 'VERSI BANSOS (WOWO)',
        'label': 'PULAU YANG SAMA — VERSI BANSOS (WOWO)'},
    1: {'key': 'infrastruktur', 'leader': 'WIWI', 'accent': (100, 220, 150),
        'short': 'VERSI INFRASTRUKTUR (WIWI)',
        'label': 'PULAU YANG SAMA — VERSI INFRASTRUKTUR (WIWI)'},
}
_SIDE_ALIASES = {
    '0': 0, 'left': 0, 'kiri': 0, 'bansos': 0, 'wowo': 0,
    '1': 1, 'right': 1, 'kanan': 1, 'infra': 1, 'infrastruktur': 1,
    'wiwi': 1,
}
PLATE = (8, 16, 30)          # pelat gelap, sama keluarga HUD v19
LABEL_Y = 50                 # di bawah band HUD atas y0..44 (@540)
LABEL_H = 58
SPLIT_Y = 50
SPLIT_H = 64


def normalize_side(side):
    """0/1 dari int atau alias string; ValueError bila tidak dikenal."""
    if isinstance(side, bool):
        raise ValueError('side tidak dikenal: %r' % (side,))
    if isinstance(side, (int, float)) and int(side) in VERSIONS:
        return int(side)
    key = str(side).strip().lower()
    if key in _SIDE_ALIASES:
        return _SIDE_ALIASES[key]
    raise ValueError('side tidak dikenal: %r' % (side,))


def universe_label_text(side):
    return VERSIONS[normalize_side(side)]['label']


def _fit_font(draw, text, max_w, start_px, min_px=14):
    """Font terbesar <= start_px yang membuat text muat max_w."""
    px = start_px
    while px > min_px and draw.textlength(text, font=_font(px)) > max_w:
        px -= 1
    return _font(px), px


def _plate(draw, rect, accent, alpha, radius=14, border=3):
    a = _clamp01(alpha)
    draw.rounded_rectangle(rect, radius=radius,
                           fill=PLATE + (int(232 * a),),
                           outline=accent + (int(255 * a),), width=border)


def universe_label_bbox(size):
    """Rect label versi untuk frame `size` (w,h)."""
    w, h = size
    s = w / 960.0
    # Lebar pelat mengikuti teks terpanjang agar bbox stabil antar versi.
    probe = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    text = VERSIONS[1]['label']
    f, _ = _fit_font(probe, text, w - 72 * s, 32 * s)
    tw = probe.textlength(text, font=f)
    pw = min(w - 24 * s, tw + 76 * s)
    x0 = (w - pw) / 2.0
    y0 = LABEL_Y * (h / 540.0)
    return (x0, y0, x0 + pw, y0 + LABEL_H * (h / 540.0))


def draw_universe_label(im, side, alpha=1.0):
    """Overlay label versi besar. Lihat docstring modul."""
    v = VERSIONS[normalize_side(side)]
    out = im.convert('RGB').copy()
    a = _clamp01(alpha)
    if a <= 0:
        return out
    w, h = out.size
    sx, sy = w / 960.0, h / 540.0
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    text = v['label']
    f, px = _fit_font(d, text, w - 72 * sx, 32 * sx)
    tw = d.textlength(text, font=f)
    pw = min(w - 24 * sx, tw + 76 * sx)
    ph = LABEL_H * sy
    x0, y0 = (w - pw) / 2.0, LABEL_Y * sy
    _plate(d, [x0, y0, x0 + pw, y0 + ph], v['accent'], a,
           radius=max(4, int(14 * sx)), border=max(2, int(3 * sx)))
    # Penanda versi: titik aksen di kiri teks (oranye/hijau = Wowo/Wiwi).
    cx = x0 + 24 * sx
    cy = y0 + ph / 2.0
    r = 8 * sx
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              fill=v['accent'] + (int(255 * a),))
    d.text(((w + 26 * sx) / 2.0, cy), text, font=f,
           fill=(255, 255, 255, int(255 * a)), anchor='mm',
           stroke_width=max(1, int(1 * sx)),
           stroke_fill=(0, 0, 0, int(160 * a)))
    out.paste(Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB'),
              (0, 0))
    return out


def split_banner_bbox(size):
    """Rect dua pelat split banner (garis pemisah tidak termasuk)."""
    w, h = size
    sy = h / 540.0
    return (10 * w / 960.0, SPLIT_Y * sy, w - 10 * w / 960.0,
            (SPLIT_Y + SPLIT_H) * sy)


def draw_split_banner(im, alpha=1.0, divider_x=None):
    """Banner perbandingan dua universe untuk frame split. Lihat modul."""
    out = im.convert('RGB').copy()
    a = _clamp01(alpha)
    if a <= 0:
        return out
    w, h = out.size
    sx, sy = w / 960.0, h / 540.0
    dx = w / 2.0 if divider_x is None else float(divider_x)
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Garis pemisah universe: glow oranye|hijau + inti putih.
    for off, col, wd, al in ((-5, VERSIONS[0]['accent'], 5, 110),
                              (5, VERSIONS[1]['accent'], 5, 110),
                              (0, (255, 255, 255), 3, 235)):
        d.line([dx + off * sx, 0, dx + off * sx, h],
               fill=col + (int(al * a),), width=max(1, int(wd * sx)))

    # Dua pelat versi, masing-masing di separuh frame-nya.
    y0, ph = SPLIT_Y * sy, SPLIT_H * sy
    halves = [(10 * sx, dx - 14 * sx, VERSIONS[0]),
              (dx + 14 * sx, w - 10 * sx, VERSIONS[1])]
    for x0, x1, v in halves:
        _plate(d, [x0, y0, x1, y0 + ph], v['accent'], a,
               radius=max(4, int(13 * sx)), border=max(2, int(3 * sx)))
        cx = (x0 + x1) / 2.0
        small = 'PULAU YANG SAMA'
        fs, _ = _fit_font(d, small, (x1 - x0) - 24 * sx, 16 * sx)
        d.text((cx, y0 + ph * 0.27), small, font=fs,
               fill=v['accent'] + (int(255 * a),), anchor='mm')
        fb, _ = _fit_font(d, v['short'], (x1 - x0) - 20 * sx, 26 * sx)
        d.text((cx, y0 + ph * 0.68), v['short'], font=fb,
               fill=(255, 255, 255, int(255 * a)), anchor='mm',
               stroke_width=max(1, int(1 * sx)),
               stroke_fill=(0, 0, 0, int(160 * a)))

    # Lencana VS tepat di bawah pelat, di garis pemisah.
    r = 21 * sx
    cy = y0 + ph + r + 8 * sy
    d.ellipse([dx - r, cy - r, dx + r, cy + r],
              fill=(255, 225, 130, int(255 * a)),
              outline=(90, 70, 20, int(255 * a)),
              width=max(2, int(3 * sx)))
    d.text((dx, cy), 'VS', font=_font(20 * sx),
           fill=(90, 70, 20, int(255 * a)), anchor='mm')
    out.paste(Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB'),
              (0, 0))
    return out


def _crack_x(y, edge, amp):
    """Offset gerigi retakan deterministik: hash per segmen (patah
    tajam khas retakan) dicampur gelombang halus agar tetap menyapu."""
    seg = int(y // 18)
    hashed = math.sin(seg * 12.9898) * 43758.5453
    hashed = (hashed - math.floor(hashed)) * 2.0 - 1.0
    return edge + amp * (0.58 * hashed
                         + 0.42 * math.sin(y * 0.021 + 1.7))


def universe_transition(im_a, im_b, u, mode='crack'):
    """Transisi antar versi pulau yang sama. Lihat docstring modul."""
    u = _clamp01(u)
    a_img = im_a.convert('RGB').copy()
    if u <= 0:
        return a_img
    b_img = im_b.convert('RGB')
    if b_img.size != a_img.size:
        b_img = b_img.resize(a_img.size, Image.BILINEAR)
    if u >= 1:
        return b_img.copy()
    w, h = a_img.size
    sx = w / 960.0
    mode = str(mode).strip().lower()
    glow = math.sin(math.pi * u)          # 0 di ujung, 1 di tengah

    if mode == 'flip':
        src = a_img if u < 0.5 else b_img
        factor = max(0.04, abs(math.cos(math.pi * u)))
        nw = max(2, int(round(w * factor)))
        card = src.resize((nw, h), Image.BILINEAR)
        out = Image.new('RGB', (w, h), (10, 20, 38))
        x0 = (w - nw) // 2
        out.paste(card, (x0, 0))
        ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        accent = VERSIONS[0 if u < 0.5 else 1]['accent']
        for x in (x0, x0 + nw):
            d.line([x, 0, x, h], fill=accent + (int(220 * glow),),
                   width=max(2, int(4 * sx)))
        return Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB')

    if mode not in ('crack', 'wipe'):
        raise ValueError("mode tidak dikenal: %r (crack|wipe|flip)" % (mode,))

    # Tepi sapuan bergerak melewati kedua sisi frame agar u=0/1 bersih.
    edge = -70 * sx + u * (w + 140 * sx)
    amp = (34 * sx * (0.35 + 0.65 * glow)) if mode == 'crack' else 0.0
    pts = [(_crack_x(y, edge, amp), y)
           for y in range(0, h + 1, max(6, int(16 * sx)))]
    if pts[-1][1] != h:
        pts.append((_crack_x(h, edge, amp), h))

    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).polygon([(0, 0)] + pts + [(0, h)], fill=255)
    out = a_img.copy()
    out.paste(b_img, (0, 0), mask)

    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Kilau sesaat di tengah transisi + garis retak menyala.
    d.rectangle([0, 0, w, h], fill=(255, 250, 230, int(26 * glow * glow)))
    mix = tuple(int(VERSIONS[0]['accent'][i] * (1 - u)
                    + VERSIONS[1]['accent'][i] * u) for i in range(3))
    d.line(pts, fill=mix + (int(120 * glow),),
           width=max(3, int(13 * sx)), joint='curve')
    d.line(pts, fill=(255, 240, 190, int(215 * glow)),
           width=max(2, int(5 * sx)), joint='curve')
    d.line(pts, fill=(255, 255, 255, int(255 * glow)),
           width=max(1, int(2 * sx)), joint='curve')
    if mode == 'crack':
        # Percikan deterministik di sepanjang retakan.
        for i in range(30):
            y = (i * 173 + 41) % max(1, h)
            x = _crack_x(y, edge, amp) + 26 * sx * math.sin(i * 2.39)
            r = (1.5 + (i % 3)) * sx
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 235, 170, int(200 * glow)))
    return Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB')


# --- still bukti ------------------------------------------------------
def _base_frame(side):
    """Frame 960x540 dari bases-v20 tahun 10; fallback gradasi laut."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, 'bases-v20', 'base-%d-10.png' % side)
    if os.path.isfile(path):
        im = Image.open(path).convert('RGB')
        ch = int(im.width * 9 / 16)
        y0 = (im.height - ch) // 2
        return im.crop((0, y0, im.width, y0 + ch)).resize(
            (960, 540), Image.NEAREST)
    im = Image.new('RGB', (960, 540), (24, 90, 140))
    d = ImageDraw.Draw(im)
    d.ellipse([180, 70, 780, 470], fill=(86, 160, 84))
    return im


def _caption(im, text):
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, 540 - 30, 960, 540], fill=(5, 10, 22, 215))
    d.text((12, 540 - 15), text, font=_font(17),
           fill=(220, 233, 248), anchor='lm')
    return im


def make_test_still(path=None):
    """Contact sheet 2x3 membuktikan label, banner split, 3 transisi."""
    here = os.path.dirname(os.path.abspath(__file__))
    if path is None:
        path = os.path.join(here, 'stills', 'universe-test.png')
    fa, fb = _base_frame(0), _base_frame(1)
    split = fa.copy()
    split.paste(fb.crop((480, 0, 960, 540)), (480, 0))
    panels = [
        _caption(draw_universe_label(fa, 0),
                 'draw_universe_label(im, 0)'),
        _caption(draw_universe_label(fb, 1),
                 'draw_universe_label(im, 1)'),
        _caption(draw_split_banner(split),
                 'draw_split_banner(split)'),
        _caption(universe_transition(fa, fb, 0.5, 'crack'),
                 "universe_transition(a, b, 0.5, 'crack')"),
        _caption(universe_transition(fa, fb, 0.5, 'wipe'),
                 "universe_transition(a, b, 0.5, 'wipe')"),
        _caption(universe_transition(fa, fb, 0.75, 'flip'),
                 "universe_transition(a, b, 0.75, 'flip')"),
    ]
    sheet = Image.new('RGB', (1920, 1620), (10, 20, 38))
    for i, p in enumerate(panels):
        sheet.paste(p, ((i % 2) * 960, (i // 2) * 540))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sheet.save(path)
    return path


if __name__ == '__main__':
    print(make_test_still())
