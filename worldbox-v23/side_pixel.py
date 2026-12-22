#!/usr/bin/env python3
"""Swarm4 v17: grade pixel/2.5D untuk adegan samping (side scenes).

Masalah v16: dunia = base sprite pixel kecil detail (panel: BOX zoom jauh /
NEAREST zoom dekat + Color 1.06 + Contrast 1.045), sedangkan adegan samping
ditempel utuh 960x540 hasil render halus (v15 three.js gradient mulus,
v16 PIL 2x lalu LANCZOS) + match-move BILINEAR. Hasilnya dua bahasa visual.

Metode (diterapkan SETELAH crop/scale match-move, di resolusi layar akhir,
sebelum HUD/subtitle digambar -> HUD tetap tajam, grid pixel selalu 2px
seragam dan tidak ikut membesar/mengecil saat kamera bergerak):

1. Turun ke grid pixel 480x270 (sel 2x2 px layar) dengan BOX (rata-rata area,
   tanpa ringing LANCZOS), grade warna sama persis panel dunia
   (Color 1.06, Contrast 1.045).
2. Posterize ber-dither Bayer 4x4 (langkah 14): gradient mulus langit/pohon/
   atap v15 jadi tangga shading pixel seperti terrain dunia, bidang datar
   dinding/lantai v16 dapat tekstur mikro checker halus, bukan polos vektor.
3. Noise mikro deterministik per-sel (hash posisi layar, BUKAN acak per
   frame -> nol flicker) hanya di area datar non-kulit: tekstur permukaan.
4. Naik lagi NEAREST (pixel tajam, bukan blok kasar 3x3 v12 yang ditolak).
5. Proteksi detail gelap resolusi penuh: piksel gelap bergradien tinggi
   (inti outline, mata, mulut, goresan teks label/papan nama) dari frame
   asli ditimpa kembali dengan alpha dari kekuatan gradien. Ini meniru
   dunia v16 sendiri: agen + label OWO digambar tajam di resolusi panel
   di atas base pixel. Wajah Owo/Wowo/Wiwi, teks toples, papan pemilu
   tetap terbaca; isian warna di sekelilingnya yang jadi pixel.

Deterministik penuh terhadap posisi layar: pola Bayer/noise tetap, jadi
area statis tidak berkedip antar-frame (diuji di make_stills.py).
"""
import numpy as np
from PIL import Image, ImageEnhance

CELL = 3            # v22: sel pixel keras terbaca WorldBox (320x180 grid)
STEP = 24.0         # v22: tangga warna diskret, tanpa gradasi nyampur
_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                   [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16.0
_cache = {}


def _patterns(w, h):
    """Pola Bayer + noise per-sel, tetap di layar (cache per ukuran)."""
    k = (w, h)
    if k not in _cache:
        sw, sh = w // CELL, h // CELL
        bayer = np.tile(_BAYER, (sh // 4 + 1, sw // 4 + 1))[:sh, :sw]
        rng = np.random.default_rng(20261222)          # seed tetap
        noise = rng.uniform(-5.0, 5.0, (sh, sw)).astype(np.float32)
        _cache[k] = (bayer, noise)
    return _cache[k]


def _dilate(m):
    out = m.copy()
    out[1:, :] = np.maximum(out[1:, :], m[:-1, :])
    out[:-1, :] = np.maximum(out[:-1, :], m[1:, :])
    out[:, 1:] = np.maximum(out[:, 1:], m[:, :-1])
    out[:, :-1] = np.maximum(out[:, :-1], m[:, 1:])
    return out


def pixel_grade(im, protect=True):
    """im: PIL RGB ukuran layar akhir (960x540). Return PIL RGB sama ukuran."""
    w, h = im.size
    sw, sh = w // CELL, h // CELL
    small = im.resize((sw, sh), Image.BOX)
    small = ImageEnhance.Color(small).enhance(1.06)      # = panel dunia
    small = ImageEnhance.Contrast(small).enhance(1.045)  # = panel dunia
    a = np.asarray(small).astype(np.float32)
    bayer, noise = _patterns(w, h)
    # area datar (gradien kecil di grid) -> boleh tekstur; kulit dilindungi
    lum_s = np.asarray(small.convert("L")).astype(np.float32)
    gx = np.abs(np.diff(lum_s, axis=1, prepend=lum_s[:, :1]))
    gy = np.abs(np.diff(lum_s, axis=0, prepend=lum_s[:1, :]))
    flat = np.clip(1.0 - (gx + gy) / 26.0, 0.0, 1.0)
    skin = ((a[:, :, 0] > 195) & (a[:, :, 1] > 155) & (a[:, :, 1] < 238)
            & (a[:, :, 0] - a[:, :, 2] > 28)).astype(np.float32)
    tex = (noise * flat * (1.0 - skin))[..., None]
    # dither diredam di kulit + hampir-putih/hitam (wajah & papan bersih,
    # tidak berbintik), penuh di permukaan berwarna/dinding/lantai/langit
    damp = (1.0 - 0.75 * skin) * np.clip((252.0 - lum_s) / 40.0, 0.25, 1.0) \
        * np.clip((lum_s - 4.0) / 40.0, 0.25, 1.0)
    # posterize + dither Bayer: tangga shading pixel, anti banding mulus
    a = np.round((a + (bayer[..., None] - 0.5) * STEP * damp[..., None]
                  + tex) / STEP) * STEP
    pix = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize(
        (w, h), Image.NEAREST)
    if not protect:
        return pix
    # --- proteksi detail gelap resolusi penuh (mata/teks/inti outline) ---
    orig = np.asarray(im).astype(np.float32)
    lum = np.asarray(im.convert("L")).astype(np.float32)
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    grad = np.maximum(gx, gy)
    # hanya detail GELAP berkontras: goresan teks, mata, mulut, outline.
    # Tepi berwarna (atap vs langit dsb) tetap pixel -> menyatu dunia.
    alpha = np.clip((grad - 16.0) / 34.0, 0.0, 1.0)
    alpha *= np.clip((135.0 - lum) / 70.0, 0.0, 1.0)  # + teks berwarna gelap (OWO biru, janji hijau)
    alpha = _dilate(alpha) * 0.92
    out = np.asarray(pix).astype(np.float32)
    out = out * (1.0 - alpha[..., None]) + orig * alpha[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def pixel_naive(im, cell=2):
    """Pembanding: pixelasi polos turun-naik tanpa grade/proteksi."""
    w, h = im.size
    return im.resize((w // cell, h // cell), Image.BOX).resize(
        (w, h), Image.NEAREST)
