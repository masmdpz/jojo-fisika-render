#!/usr/bin/env python3
"""v23 PIXEL KERAS untuk bases dunia (gunung/bangunan/jalan/sungai).

Masalah v22 (LAPORAN-V22 QA7 PARTIAL): terrain tile bertangga PASS, tapi
gunung = polygon faset halus + salju polygon mulus, sungai = 4 layer alpha
gradasi tepi, jalan = d.line joint='curve' mulus, atap = segitiga polygon
mulus. PIL ImageDraw memang tanpa anti-alias, jadi "halus"-nya geometris:
diagonal/kurva 1px. Perbaikannya geometris juga, BUKAN blok kasar 3x3
posterize v12 yang ditolak mas:

1. stepped_polygon: polygon digambar per baris sel (5px = 1 tile dunia,
   terrain sel 10px) -> tepi diagonal jadi tangga tile, menyatu terrain.
2. stepped_line: polyline di-stempel kotak axis-aligned, pusat terkuantisasi
   ke grid 5px -> kurva jalan/sungai/kanal jadi tangga, lebar tetap.
3. stepped_roof: atap per baris 4px, inset terkuantisasi, shading kiri
   terang / kanan gelap diskret + garis genteng per baris.
4. hard_palette: posterize palet selektif HANYA di base (sebelum HUD/agen/
   label panel digambar) langkah 16 -> warna alpha-blend/AA teks jadi
   tangga diskret; geometri 1px detail tetap, bukan downscale blok.
5. hard_text: teks papan bangunan di-threshold dari mask -> huruf pixel
   tepi keras, bukan AA mulus.

Semua deterministik, tanpa alpha gradasi (bayangan kontak = warna solid
diskret di pemanggil).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

CELL = 5            # 1 tile dunia (terrain sel 10px = 2 tile)
PALETTE_STEP = 16   # tangga palet base; detail geometri tetap 1px


def q(v, cell=CELL):
    """Kuantisasi ke grid tile."""
    return int(round(v / cell)) * cell


def _shade(col, d):
    return tuple(max(0, min(255, c + d)) for c in col[:3])


def stepped_polygon(d, pts, fill, cell=CELL, outline=None):
    """Polygon -> baris-baris sel: tepi diagonal bertangga tile.

    Scanline di tengah tiap baris sel, rentang x terkuantisasi ke grid.
    outline: sel tepi kiri/kanan tiap baris digambar warna outline.
    """
    ys = [p[1] for p in pts]
    y0, y1 = q(min(ys), cell), q(max(ys), cell)
    n = len(pts)
    for y in range(y0, y1, cell):
        yc = y + cell / 2.0
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                xs.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
        if len(xs) < 2:
            continue
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa, xb = q(xs[k], cell), q(xs[k + 1], cell)
            if xb <= xa:
                xb = xa + cell
            d.rectangle([xa, y, xb - 1, y + cell - 1], fill=fill)
            if outline is not None:
                d.rectangle([xa, y, xa + cell - 1, y + cell - 1], fill=outline)
                d.rectangle([xb - cell, y, xb - 1, y + cell - 1], fill=outline)


def stepped_line(d, pts, fill, width, cell=CELL, step=2.0):
    """Polyline kurva -> stempel kotak, pusat terkuantisasi grid tile.

    Lebar visual sama seperti d.line width=width, tapi tepi kurva jadi
    tangga sel, bukan kurva mulus joint='curve'.
    """
    half = width // 2
    seen = set()
    for i in range(len(pts) - 1):
        x_a, y_a = pts[i]
        x_b, y_b = pts[i + 1]
        dist = math.hypot(x_b - x_a, y_b - y_a)
        m = max(1, int(dist / step))
        for j in range(m + 1):
            cx = q(x_a + (x_b - x_a) * j / m, cell)
            cy = q(y_a + (y_b - y_a) * j / m, cell)
            if (cx, cy) in seen:
                continue
            seen.add((cx, cy))
            d.rectangle([cx - half, cy - half,
                         cx - half + width - 1, cy - half + width - 1],
                        fill=fill)


def stepped_roof(d, x, top, half_w, height, roof, row=4):
    """Atap segitiga -> baris bertangga: kiri terang, kanan gelap, genteng.

    x = pusat, top = y eaves (bawah atap), puncak di top-height.
    """
    dark = _shade(roof, -55)
    rows = max(2, int(round(height / row)))
    for k in range(rows):
        # k=0 baris eaves (terlebar), k=rows-1 dekat puncak
        y1 = top - k * row
        y0 = y1 - row
        u = (k + 0.5) / rows
        hw = max(row, int(round(half_w * (1.0 - u) / row)) * row)
        cx = int(round(x))
        # isian diskret: kiri +18, kanan -28 (faset, bukan gradasi)
        d.rectangle([cx - hw, y0, cx - 1, y1 - 1], fill=_shade(roof, 18))
        d.rectangle([cx, y0, cx + hw - 1, y1 - 1], fill=_shade(roof, -28))
        # garis genteng bawah baris + tepi tangga gelap
        d.rectangle([cx - hw, y1 - 2, cx + hw - 1, y1 - 1],
                    fill=_shade(roof, -42))
        d.rectangle([cx - hw, y0, cx - hw + 2, y1 - 1], fill=dark)
        d.rectangle([cx + hw - 3, y0, cx + hw - 1, y1 - 1], fill=dark)
    # bubungan
    cx = int(round(x))
    d.rectangle([cx - row, top - rows * row - 2, cx + row - 1,
                 top - rows * row + 1], fill=dark)


def hard_text(im, xy, text, font, fill, anchor='mm'):
    """Teks papan: threshold mask -> huruf tepi keras tanpa AA mulus."""
    mask = Image.new('L', im.size, 0)
    md = ImageDraw.Draw(mask)
    md.text(xy, text, font=font, fill=255, anchor=anchor)
    a = np.asarray(mask)
    solid = Image.new('RGB', im.size, fill[:3])
    im.paste(solid, (0, 0), Image.fromarray(
        np.where(a >= 110, 255, 0).astype(np.uint8)))


def hard_palette(im, step=PALETTE_STEP):
    """Posterize palet selektif base: tangga warna diskret, geometri utuh.

    Diterapkan di akhir draw_base saja (terrain sudah tile PASS, geometri
    elemen sudah bertangga) untuk membunuh sisa warna campuran alpha/AA.
    Bukan downscale blok: resolusi & detail 1px tetap.
    """
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    a = np.clip(np.round(a / step) * step, 0, 255).astype(np.uint8)
    return Image.fromarray(a)
