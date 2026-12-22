# akhir_v23.py — AKHIR + CTA WorldBox Owo v23 (subagen 6/10)
"""Overlay akhir (baris 30-33 / beat 69-78) pengganti vonis+choice+banner v22.

Masalah v22 yang dibetulkan di sini (LAPORAN-V22.md poin 9 + catatan QA):
- CTA beat 76-77: split banner "VERSI BANSOS (WOWO) | VERSI
  INFRASTRUKTUR (WIWI)" tetap digambar di bawah kartu pilihan -> banner
  BANSOS menempel di CTA dan dua lapis teks berebut. Di sini CTA TANPA
  banner dan tanpa kata BANSOS sama sekali: "BANTUAN SEKARANG?" vs
  "JALAN SELAMANYA?" + wajah Wowo/Wiwi hadap depan + ajakan komentar.
- Vonis beat 69: angka 12%/77% cuma chip kecil 30px di band atas,
  bertumpuk split banner, label metrik tidak digambar. Di sini pelat
  besar: header "1 PULAU - 2 UNIVERSE", "KEPUASAN RAKYAT - TAHUN 10",
  angka 66px final sejak frame pertama (progress hanya mengisi bar),
  wajah Wowo sedih / Wiwi bangga hadap depan, fakta kas+desa.
- Wording konsep eksplisit "1 PULAU - 2 UNIVERSE" di semua beat akhir
  peta (v22 hanya "PULAU YANG SAMA - VERSI ...").
- TANPA inset foto/kartu pojok kanan bawah: tidak ada elemen di zona
  pojok (x>=760, y 380..475); elemen terbawah = pil komentar tengah
  y418..460, di atas subtitle (y>=476) dan progress bar (y~472).
- Wajah Owo/Wowo/Wiwi hadap depan: dua mata simetris, hidung tengah,
  mulut sesuai mood; nama tertulis (WOWO/OWO/WIWI), bukan cuma warna.

Integrasi render_v23.py (jangan gambar lapis lama di beat akhir):
    import akhir_v23 as AKHIR
    kind = AKHIR.AKHIR_BEATS.get(beat_index)
    if kind:
        # lewati: HUD.draw_verdict_bar / draw_choice_card /
        # draw_year_chip, UNI.draw_split_banner/draw_universe_label,
        # label peta (suppress), inset Owo (sudah mati sejak v22)
        im = AKHIR.apply_akhir(im, t, kind, alpha=alpha, progress=prog)
Beat samping 70/72/73/74 tidak di-overlay (papan adegan scene21 sudah
ada; menambah header = tumpuk teks). Subtitle/narasi "dua pulau" lama
BUKAN urusan modul ini (naskah utama subagen lain) — teks layar di sini
sudah wording 1 pulau 2 universe, subtitle menyusul TTS ulang.

Anti-freeze: wajah bob, bar berkilau jalan, lencana VS/? berdenyut,
panah pil komentar memantul — semua fungsi t, kamera tidak digerakkan.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 960, 540
PLATE = (8, 16, 30)
PAPER = (255, 255, 255)
MUTED = (200, 220, 245)
GOLD = (255, 210, 80)
LEFT = (255, 150, 90)     # aksen versi bantuan / Wowo
RIGHT = (100, 220, 150)   # aksen versi infrastruktur / Wiwi
SKIN = (245, 205, 165)
HAIR = (52, 38, 28)
INK = (30, 30, 40)
SHIRT = {'WOWO': (230, 170, 40), 'OWO': (60, 150, 230),
         'WIWI': (40, 140, 200)}

HEADER = '1 PULAU · 2 UNIVERSE'
VONIS = (12, 77)  # kepuasan tahun 10: versi bantuan vs infrastruktur

# beat_index (beatplan-v22, 79 beat) -> jenis overlay akhir
AKHIR_BEATS = {69: 'vonis',        # kartu vonis 12/77 (peta split)
               71: 'pelajaran',    # vonis pulau tunggal versi Wowo
               75: 'pelajaran',    # vonis pulau tunggal versi Wiwi
               76: 'cta_peta',     # "kamu pilih yang mana?" (split)
               77: 'cta_peta',     # kartu pilihan (split)
               78: 'cta_samping'}  # CTA Owo persimpangan (samping)

# Rect elemen (QA: tidak ada yang masuk zona inset pojok/subtitle)
AKHIR_RECTS = {
    'header': (300, 6, 660, 44),
    'vonis_kiri': (24, 52, 452, 188),
    'vonis_kanan': (508, 52, 936, 188),
    'cta_kiri': (24, 64, 452, 168),
    'cta_kanan': (508, 64, 936, 168),
    'pil_komentar': (225, 414, 735, 460),
}
INSET_ZONE = (760, 380, 960, 475)   # pojok kanan bawah: WAJIB kosong
SUBTITLE_Y = 476

_FONT = next((p for p in (
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    if os.path.exists(p)),
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
_fc = {}


def _font(sz):
    sz = max(8, int(round(sz)))
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(_FONT, sz)
    return _fc[sz]


def _clamp01(x):
    return max(0.0, min(1.0, float(x)))


def _ss(x):
    x = _clamp01(x)
    return x * x * (3 - 2 * x)


def _a(alpha):
    return int(255 * _clamp01(alpha))


def _fit(d, text, max_w, start_px, min_px=12):
    px = int(start_px)
    while px > min_px and d.textlength(text, font=_font(px)) > max_w:
        px -= 1
    return _font(px)


def face_front(d, cx, cy, r, name, mood, t, alpha=1.0):
    """Wajah+bahu hadap depan persis: simetris kiri-kanan, dua mata,
    hidung di tengah. mood: 'sad'|'proud'|'question'. Bob halus."""
    a = _a(alpha)
    cy = cy + int(2 * math.sin(t * 3.0 + cx * 0.05))
    shirt = SHIRT.get(name, (60, 150, 230))
    # bahu/badan di bawah kepala
    d.rounded_rectangle([cx - r * 0.95, cy + r * 0.72,
                         cx + r * 0.95, cy + r * 1.45], int(r * 0.3),
                        fill=shirt + (a,), outline=INK + (a,), width=3)
    d.polygon([(cx - r * 0.34, cy + r * 0.74), (cx + r * 0.34, cy + r * 0.74),
               (cx, cy + r * 1.12)], fill=PAPER + (a,))  # kerah V depan
    # kepala
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SKIN + (a,),
              outline=INK + (a,), width=3)
    d.pieslice([cx - r, cy - r, cx + r, cy + r * 0.55], 180, 360,
               fill=HAIR + (a,))  # rambut atas
    d.rectangle([cx - r, cy - r * 0.52, cx + r, cy - r * 0.34],
                fill=HAIR + (a,))
    blink = (t * 0.7 + cx * 0.01) % 3.4 < 0.12
    for ex in (-0.38, 0.38):  # dua mata simetris = hadap depan
        x = cx + ex * r
        if blink:
            d.line([x - r * 0.16, cy - r * 0.02, x + r * 0.16, cy - r * 0.02],
                   fill=INK + (a,), width=3)
        else:
            d.ellipse([x - r * 0.13, cy - r * 0.16, x + r * 0.13,
                       cy + r * 0.10], fill=INK + (a,))
            d.ellipse([x - r * 0.05, cy - r * 0.12, x + r * 0.03,
                       cy - r * 0.04], fill=PAPER + (a,))
    # alis sesuai mood (simetris)
    lift = {'sad': 0.10, 'proud': -0.04, 'question': -0.12}.get(mood, 0)
    for sgn in (-1, 1):
        x0 = cx + sgn * r * 0.58
        x1 = cx + sgn * r * 0.18
        d.line([x0, cy - r * (0.30 - lift), x1, cy - r * (0.30 + lift)],
               fill=INK + (a,), width=max(2, int(r * 0.09)))
    d.line([cx, cy + r * 0.08, cx, cy + r * 0.30], fill=(190, 140, 100, a),
           width=3)  # hidung tengah
    if mood == 'sad':
        d.arc([cx - r * 0.36, cy + r * 0.34, cx + r * 0.36, cy + r * 0.92],
              200, 340, fill=INK + (a,), width=4)
    elif mood == 'question':
        d.ellipse([cx - r * 0.13, cy + r * 0.42, cx + r * 0.13,
                   cy + r * 0.72], fill=(120, 60, 50, a),
                  outline=INK + (a,), width=2)
    else:  # proud: senyum lebar
        d.arc([cx - r * 0.42, cy + r * 0.10, cx + r * 0.42, cy + r * 0.78],
              15, 165, fill=INK + (a,), width=4)
    # pipi
    for sgn in (-1, 1):
        x = cx + sgn * r * 0.62
        d.ellipse([x - r * 0.16, cy + r * 0.24, x + r * 0.16,
                   cy + r * 0.44], fill=(245, 160, 140, int(a * 0.55)))


def _plate(d, rect, accent, alpha):
    d.rounded_rectangle(rect, 16, fill=PLATE + (int(236 * _clamp01(alpha)),),
                        outline=accent + (_a(alpha),), width=3)


def _header(d, suffix, alpha):
    """Pil header tengah band atas: wording konsep + konteks beat."""
    txt = HEADER + (' — ' + suffix if suffix else '')
    f = _fit(d, txt, 560, 21)
    tw = d.textlength(txt, font=f)
    pw = tw + 44
    x0, y0 = (W - pw) / 2, 6
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + 38], 19,
                        fill=PLATE + (int(236 * _clamp01(alpha)),),
                        outline=GOLD + (_a(alpha),), width=3)
    d.text((W / 2, y0 + 19), txt, font=f, fill=PAPER + (_a(alpha),),
           anchor='mm')


def _badge(d, cx, cy, txt, t, alpha):
    r = 27 + int(2 * math.sin(t * 4.5))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD + (_a(alpha),),
              outline=(90, 70, 20, _a(alpha)), width=3)
    d.text((cx, cy), txt, font=_font(24), fill=(90, 70, 20, _a(alpha)),
           anchor='mm')


def _bar(d, x0, y, x1, frac, accent, t, alpha):
    d.rounded_rectangle([x0, y, x1, y + 12], 6,
                        fill=(255, 255, 255, int(60 * _clamp01(alpha))))
    w = max(10, (x1 - x0) * _clamp01(frac))
    d.rounded_rectangle([x0, y, x0 + w, y + 12], 6,
                        fill=accent + (_a(alpha),))
    sx = x0 + ((t * 90) % max(20, w))  # kilau jalan anti-freeze
    d.rectangle([sx, y + 2, min(x0 + w, sx + 14), y + 10],
                fill=(255, 255, 255, int(110 * _clamp01(alpha))))


def draw_vonis(im, t, alpha=1.0, progress=1.0):
    """Beat 69: vonis angka akhir 12% vs 77% besar + wajah depan."""
    if alpha <= 0.01:
        return im.convert('RGB')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = _a(alpha)
    _header(d, 'KEPUASAN RAKYAT · TAHUN 10', alpha)
    pop = 0.94 + 0.06 * _ss(progress * 2)
    jobs = (
        (AKHIR_RECTS['vonis_kiri'], LEFT, 'WOWO', 'sad', VONIS[0],
         'VERSI BANTUAN · WOWO', 'kas MINUS · desa belum terhubung'),
        (AKHIR_RECTS['vonis_kanan'], RIGHT, 'WIWI', 'proud', VONIS[1],
         'VERSI INFRASTRUKTUR · WIWI', 'kas hampir 2× · 4/4 desa terhubung'),
    )
    for rect, accent, name, mood, val, title, sub in jobs:
        x0, y0, x1, y1 = rect
        _plate(d, rect, accent, alpha)
        face_front(d, x0 + 62, y0 + 54, 38, name, mood, t, alpha)
        tx = x0 + 122
        d.text((tx, y0 + 24), title, font=_fit(d, title, x1 - tx - 14, 19),
               fill=accent + (a,), anchor='lm')
        # angka FINAL sejak frame pertama, 66px terbaca dari jauh
        pct = '%d%%' % val
        pf = _font(int(58 * pop))
        d.text((tx, y0 + 64), pct, font=pf,
               fill=PAPER + (a,), anchor='lm', stroke_width=2,
               stroke_fill=(0, 0, 0, a))
        d.text((tx + d.textlength(pct, font=pf) + 10, y0 + 78), 'puas',
               font=_font(20), fill=MUTED + (a,), anchor='lm')
        _bar(d, tx, y0 + 98, x1 - 18, (val / 100.0) * _ss(progress),
             accent, t, alpha)
        d.text((x0 + 18, y0 + 124), sub, font=_fit(d, sub, x1 - x0 - 36, 17),
               fill=MUTED + (a,), anchor='lm')
    _badge(d, W // 2, 120, 'VS', t, alpha)
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def draw_pelajaran(im, t, alpha=1.0, progress=1.0):
    """Beat 71/75 peta satu universe: header konsep saja, TANPA banner
    dua versi (beat ini satu versi; banner split v22 menyesatkan)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    _header(d, 'PELAJARANNYA', alpha)
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def draw_cta_peta(im, t, alpha=1.0, progress=1.0):
    """Beat 76-77 CTA di peta: pilihan + wajah depan, TANPA banner
    BANSOS (kata itu tidak muncul sama sekali di CTA)."""
    if alpha <= 0.01:
        return im.convert('RGB')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = _a(alpha)
    _header(d, 'KAMU PILIH YANG MANA?', alpha)
    jobs = (
        (AKHIR_RECTS['cta_kiri'], LEFT, 'WOWO', 'question',
         'BANTUAN SEKARANG?', 'WOWO · dibagi tiap bulan, mulai hari ini'),
        (AKHIR_RECTS['cta_kanan'], RIGHT, 'WIWI', 'proud',
         'JALAN SELAMANYA?', 'WIWI · jalan + jembatan + irigasi dibangun'),
    )
    for rect, accent, name, mood, title, sub in jobs:
        x0, y0, x1, y1 = rect
        _plate(d, rect, accent, alpha)
        face_front(d, x0 + 60, y0 + 50, 38, name, mood, t, alpha)
        tx = x0 + 118
        d.text((tx, y0 + 38), title, font=_fit(d, title, x1 - tx - 14, 27),
               fill=PAPER + (a,), anchor='lm', stroke_width=1,
               stroke_fill=(0, 0, 0, a))
        d.text((tx, y0 + 72), sub, font=_fit(d, sub, x1 - tx - 14, 17),
               fill=MUTED + (a,), anchor='lm')
    _badge(d, W // 2, 116, '?', t, alpha)
    # pil ajakan komentar tengah bawah (bukan inset pojok)
    x0, y0, x1, y1 = AKHIR_RECTS['pil_komentar']
    bounce = int(2 * math.sin(t * 5))
    d.rounded_rectangle([x0, y0 + bounce, x1, y1 + bounce], 23,
                        fill=(180, 30, 40, int(238 * _clamp01(alpha))),
                        outline=PAPER + (a,), width=3)
    txt = 'TULIS PILIHANMU DI KOMENTAR + ALASANNYA'
    f = _fit(d, txt, x1 - x0 - 76, 22)
    tw = d.textlength(txt, font=f)
    ax = W / 2 - tw / 2 - 26  # segitiga gambar sendiri (glyph ▼ = tofu)
    ay = (y0 + y1) / 2 + bounce
    d.polygon([(ax - 10, ay - 8), (ax + 10, ay - 8), (ax, ay + 10)],
              fill=GOLD + (a,))
    d.text((W / 2 + 14, ay), txt, font=f, fill=PAPER + (a,), anchor='mm')
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


# posisi karakter scene21 baris 33 (x, nama, mood) — GY=452
CTA_SAMPING_POS = ((250, 'WOWO', LEFT), (480, 'OWO', GOLD),
                   (730, 'WIWI', RIGHT))


def draw_cta_samping(im, t, alpha=1.0, progress=1.0):
    """Beat 78 CTA samping: label nama di atas kepala tiap karakter
    (wajah scene21 sudah hadap depan) + pil konsep di bawah papan
    adegan. Tanpa inset pojok, tanpa banner."""
    if alpha <= 0.01:
        return im.convert('RGB')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = _a(alpha)
    txt = HEADER + ' — PILIH VERSIMU'
    f = _fit(d, txt, 480, 19)
    tw = d.textlength(txt, font=f)
    pw = tw + 40
    x0 = (W - pw) / 2
    d.rounded_rectangle([x0, 64, x0 + pw, 98], 17,
                        fill=PLATE + (int(232 * _clamp01(alpha)),),
                        outline=GOLD + (a,), width=3)
    d.text((W / 2, 81), txt, font=f, fill=PAPER + (a,), anchor='mm')
    for cx, name, accent in CTA_SAMPING_POS:
        bob = int(2 * math.sin(t * 3.2 + cx * 0.05))
        # label nama melayang di atas kepala (kepala mulai ~y258)
        d.rounded_rectangle([cx - 52, 216 + bob, cx + 52, 248 + bob], 10,
                            fill=PLATE + (int(232 * _clamp01(alpha)),),
                            outline=accent + (a,), width=3)
        d.text((cx, 232 + bob), name, font=_font(20), fill=PAPER + (a,),
               anchor='mm')
        d.polygon([(cx - 8, 248 + bob), (cx + 8, 248 + bob),
                   (cx, 260 + bob)], fill=accent + (a,))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


_DISPATCH = {'vonis': draw_vonis, 'pelajaran': draw_pelajaran,
             'cta_peta': draw_cta_peta, 'cta_samping': draw_cta_samping}


def apply_akhir(im, t, kind, alpha=1.0, progress=1.0):
    """kind dari AKHIR_BEATS; None/tak dikenal -> frame apa adanya."""
    fn = _DISPATCH.get(kind)
    return fn(im, t, alpha=alpha, progress=progress) if fn else im


def qa_akhir():
    """Cek statis: rect tidak masuk zona inset/subtitle, CTA bersih."""
    ix0, iy0, ix1, iy1 = INSET_ZONE
    for name, (x0, y0, x1, y1) in AKHIR_RECTS.items():
        assert y1 < SUBTITLE_Y, (name, 'nabrak subtitle')
        assert not (x0 < ix1 and x1 > ix0 and y0 < iy1 and y1 > iy0), \
            (name, 'masuk zona inset pojok')
    src = open(os.path.abspath(__file__)).read()
    cta = src.split('def draw_cta_peta')[1].split('def draw_cta_samping')[0]
    assert 'BANSOS' not in cta.split('"""')[2], 'kata BANSOS di CTA peta'
    print('qa_akhir PASS rect=%d vonis=%s beats=%s'
          % (len(AKHIR_RECTS), VONIS, sorted(AKHIR_BEATS)))


if __name__ == '__main__':
    qa_akhir()
