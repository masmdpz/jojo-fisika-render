# v23 SUBTITLE+TIMING — 1 pulau yang sama, 2 universe (bansos Wowo vs infrastruktur Wiwi)
"""Subtitle v23: teks dari narasi-universe.txt (subagen naskah), timing lama
dipertahankan PERSIS per baris (line_bounds alignment tidak diubah).

Integrasi render_v23 (ganti blok subtitle render_v22 baris ~1050):
    import subtitle_v23 as SUB
    _sub = SUB.load()                 # sekali di awal, bukan per frame
    ...
    if not _hook:
        im = SUB.draw_subtitle(im, t, _sub)   # gaya identik v22

Perilaku:
- Sumber teks: narasi-universe.txt bila ada; selain itu fallback
  narasi-polos.txt (teks lama, HANYA untuk uji mekanisme — status
  'fallback' tercatat di _sub['source'] dan CLI check, jangan render
  final dari fallback).
- Timing: alignment-v16.json bila ada (yang benar-benar dipakai
  render_v22, total 481,8 dtk), selain itu alignment.json (479,74 dtk).
  line_bounds dipakai apa adanya; tidak pernah diskalakan ulang.
- Jumlah kalimat per baris teks baru boleh beda dari alignment lama:
  bila beda, batas kalimat DI DALAM baris itu dibagi ulang proporsional
  panjang karakter kalimat (batas awal/akhir baris tetap persis), dan
  barisnya tercatat di _sub['rescaled_lines']. Bila sama, sentence_bounds
  lama dipakai apa adanya.
- Frasa terlarang konsep lama (dua pulau / kiri / kanan / pemilu coblos)
  dicek di teks subtitle; mode strict (default untuk narasi-universe.txt)
  menolak teks yang masih mengandungnya. Fallback teks lama hanya
  dilaporkan, tidak ditolak, supaya mekanisme bisa diuji.
"""
import json, os, re, textwrap, time

HERE = os.path.dirname(os.path.abspath(__file__))
UNIVERSE_TXT = os.path.join(HERE, 'narasi-universe.txt')
FALLBACK_TXT = os.path.join(HERE, 'narasi-polos.txt')

# Frasa terlarang di teks yang TERLIHAT penonton (subtitle/HUD/label).
# 'kiri'/'kanan' sebagai kata utuh: konsepnya versi/universe, bukan sisi.
FORBIDDEN = [
    (r'\bdua\s+pulau\b', 'dua pulau'),
    (r'\bkedua\s+pulau\b', 'kedua pulau'),
    (r'\bpulau\s+(kiri|kanan)\b', 'pulau kiri/kanan'),
    (r'\b(kiri|kanan)\b', 'kiri/kanan'),
    (r'\bpemilu\b', 'pemilu (konsep: perbandingan kebijakan, tanpa coblos)'),
    (r'\bcoblos\w*\b', 'coblos'),
    # 'dua masa depan' / 'dua universe' SAH: memang konsepnya.
]
_FORBIDDEN_RE = [(re.compile(p, re.I), label) for p, label in FORBIDDEN]

# Pengganti EXTRA render_v22 (judul per baris) yang bersih konsep universe:
# 'TAHUN 1: KIRI MENANG'->'TAHUN 1: BANSOS MENANG', 'KAS KIRI MINUS'->
# 'KAS BANSOS MINUS', 'PEMILU PERTAMA/KEDUA'->perbandingan kebijakan.
EXTRA_V23 = ['SATU PULAU DUA UNIVERSE', 'KENALKAN OWO', 'DUA JANJI, SATU PULAU',
 'BANSOS 75%', 'BANGUN JALAN 75%', 'PESTA vs CANGKUL', 'TAHUN 1: BANSOS MENANG',
 'HARGA NAIK DIAM-DIAM', 'PASAR IBU OWO', 'ANTREAN MAKIN PANJANG', 'ASPAL PERTAMA',
 'PETANI KE KOTA', 'TITIK BALIK', 'JEMBATAN & IRIGASI', 'KAS MENIPIS',
 'BANJIR TAHUN 4', 'BANTUAN TIGA ARAH', 'DUA KEHIDUPAN', 'ANGKA PERIODE PERTAMA',
 'BANDINGKAN LAGI', 'ANGKUTAN & PASAR', 'DUA ANAK, DUA JALAN', 'RUMAH MEMBAIK',
 'BERLARI DI LUMPUR', 'BADAI TAHUN 8', 'SESUDAH BADAI', 'KAS BANSOS MINUS',
 'PASAR YANG HIDUP', 'OWO 17 TAHUN', 'ANGKA AKHIR', 'SIAPA YANG MENANG?',
 'PELAJARANNYA', 'PILIHANMU?']


def sentences(line):
    """Sama persis render_v22.sentences()."""
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', line) if s.strip()]


def find_forbidden(text):
    """[(label, potongan)] untuk semua frasa terlarang di satu teks."""
    hits = []
    for rx, label in _FORBIDDEN_RE:
        for m in rx.finditer(text):
            hits.append((label, m.group(0)))
    return hits


def wait_for_universe(timeout_s=0, poll_s=5):
    """Tunggu narasi-universe.txt dari subagen naskah. True bila muncul."""
    deadline = time.time() + timeout_s
    while True:
        if os.path.isfile(UNIVERSE_TXT) and os.path.getsize(UNIVERSE_TXT) > 0:
            return True
        if time.time() >= deadline:
            return False
        time.sleep(min(poll_s, max(0.1, deadline - time.time())))


def _alignment_path():
    p = os.path.join(HERE, 'alignment-v16.json')
    return p if os.path.isfile(p) else os.path.join(HERE, 'alignment.json')


def _rescale_sentence_bounds(line_text, t0, t1):
    """Batas kalimat proporsional panjang karakter, ujung baris persis."""
    sents = sentences(line_text)
    weights = [max(1, len(s)) for s in sents]
    total = float(sum(weights))
    bounds, acc = [t0], 0.0
    for w in weights[:-1]:
        acc += w
        bounds.append(t0 + (t1 - t0) * acc / total)
    bounds.append(t1)
    return bounds


def load(strict=None, wait_s=0):
    """Muat teks + timing. strict=None -> strict hanya untuk teks universe."""
    if wait_s:
        wait_for_universe(wait_s)
    universe = os.path.isfile(UNIVERSE_TXT) and os.path.getsize(UNIVERSE_TXT) > 0
    src = UNIVERSE_TXT if universe else FALLBACK_TXT
    lines = [l.strip() for l in open(src, encoding='utf-8').read().strip().split('\n')
             if l.strip()]
    al_path = _alignment_path()
    align = json.load(open(al_path))
    bounds, sent_bounds = align['line_bounds'], [list(b) for b in align['sentence_bounds']]
    if len(lines) != len(bounds) - 1:
        raise ValueError(
            f'{os.path.basename(src)}: {len(lines)} baris, alignment '
            f'{os.path.basename(al_path)} butuh {len(bounds) - 1} baris '
            f'(timing per baris dipertahankan, jumlah baris tidak boleh beda)')
    rescaled = []
    for i, line in enumerate(lines):
        if len(sentences(line)) != len(sent_bounds[i]) - 1:
            sent_bounds[i] = _rescale_sentence_bounds(line, bounds[i], bounds[i + 1])
            rescaled.append(i + 1)  # 1-based untuk laporan
    violations = [(i + 1, label, frag) for i, line in enumerate(lines)
                  for label, frag in find_forbidden(line)]
    if strict is None:
        strict = universe
    if strict and violations:
        raise ValueError(f'teks subtitle masih mengandung frasa terlarang: {violations}')
    return dict(lines=lines, bounds=bounds, sent_bounds=sent_bounds,
                source=os.path.basename(src), universe=universe,
                alignment=os.path.basename(al_path), total_s=bounds[-1],
                rescaled_lines=rescaled, violations=violations)


def subtitle_at(t, sub):
    """(indeks_baris, indeks_kalimat, teks) pada waktu t (detik)."""
    bounds, lines = sub['bounds'], sub['lines']
    li = len(lines) - 1
    for i in range(len(lines)):
        if t < bounds[i + 1]:
            li = i
            break
    sents, sb = sentences(lines[li]), sub['sent_bounds'][li]
    si = len(sents) - 1
    for i in range(len(sents)):
        if t < sb[i + 1]:
            si = i
            break
    return li, si, sents[si]


_FONT_CANDIDATES = ['/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
                    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
                    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
_font_cache = {}


def _font(sz):
    if sz not in _font_cache:
        from PIL import ImageFont
        path = next((p for p in _FONT_CANDIDATES if os.path.exists(p)),
                    _FONT_CANDIDATES[1])
        _font_cache[sz] = ImageFont.truetype(path, sz)
    return _font_cache[sz]


def draw_subtitle(im, t, sub, alpha=1.0):
    """Gambar subtitle per kalimat — gaya/geometri identik render_v22:
    band bawah 64px, font bold 20, wrap 72 (86 bila >2 baris), maks 2 baris."""
    from PIL import Image, ImageDraw
    W, H = im.size
    _, _, txt = subtitle_at(t, sub)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rectangle([0, H - 64, W, H], fill=(5, 10, 22, int(225 * alpha)))
    wrapped = textwrap.wrap(txt, 72)
    if len(wrapped) > 2:
        wrapped = textwrap.wrap(txt, 86)[:2]
    y = H - 42 if len(wrapped) == 1 else H - 52
    for ln in wrapped:
        d.text((W / 2, y), ln, font=_font(20),
               fill=(255, 255, 255, int(255 * alpha)), anchor='mm')
        y += 27
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')


def to_srt(sub):
    """SRT per kalimat dari timing yang sama (untuk QA/upload)."""
    def ts(x):
        ms = int(round(x * 1000))
        return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    out, n = [], 0
    for i, line in enumerate(sub['lines']):
        sb = sub['sent_bounds'][i]
        for j, s in enumerate(sentences(line)):
            n += 1
            out.append(f'{n}\n{ts(sb[j])} --> {ts(sb[j + 1])}\n{s}\n')
    return '\n'.join(out)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Subtitle v23 universe')
    ap.add_argument('cmd', choices=['check', 'srt'], nargs='?', default='check')
    ap.add_argument('--wait', type=float, default=0,
                    help='detik menunggu narasi-universe.txt sebelum fallback')
    ap.add_argument('--out', default=os.path.join(HERE, 'subtitle-v23.srt'))
    a = ap.parse_args()
    sub = load(wait_s=a.wait)
    print(json.dumps(dict(
        source=sub['source'], universe=sub['universe'],
        alignment=sub['alignment'], lines=len(sub['lines']),
        sentences=sum(len(sentences(l)) for l in sub['lines']),
        total_s=sub['total_s'], rescaled_lines=sub['rescaled_lines'],
        violations=sub['violations'],
        extra_v23_violations=[(i + 1, x) for i, e in enumerate(EXTRA_V23)
                              for x in find_forbidden(e)],
    ), ensure_ascii=False, indent=1))
    if a.cmd == 'srt':
        open(a.out, 'w', encoding='utf-8').write(to_srt(sub))
        print('srt ->', a.out)
