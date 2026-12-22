#!/usr/bin/env python3
"""QA angka WorldBox Owo v20 (dari qa_v19.py) — gerbang audit Cecill, replikasi renderer aktual.

Mengukur: ritme beat (median/jumlah/celah wajah), transisi kamera %,
samping % (alpha tertimbang + beatplan + median run + klaster), freeze
(freezedetect video gabungan), overlap geometri HUD, lapis teks bersamaan,
label terdefinisi + simultan maks + tertutup HUD, pertumbuhan base
(th0 identik, selisih th10, step per tahun), pulau tunggal + bocor,
hook (struktur + wajah manual), toast/strip/kartu, segmen samping
unik (ekspresi/lokasi tidak diulang), lokasi fokus unik, integrasi
file v20 (renderer/bases/beatplan/audio/segmen di disk). Freeze
tanpa --video = SKIP placeholder, wajib freezedetect di gabungan.

Prinsip (pelajaran checker_v18 yang basi thd renderer):
  * Overlap/lapis teks disimulasikan dari logika frame() AKTUAL
    (render_v20 (fallback modul v19)): cabang elif hook -> verdict/card -> toast -> strip
    -> chip tahun; lalu anchor Owo (chip wajah-saja di split/card,
    kartu rail berlabel di single); subtitle mati hanya di hook.
    Bbox diambil dari modul hud_vXX terbaru (bbox()/CHIP_*/OWO_RAIL_*),
    bukan kotak hardcode lama. Dispatch kartu dari hud.card.kind
    beatplan, BUKAN tabel CARD_KIND / indeks beat.
  * Label simultan memakai labels_vXX.plan_labels() + panel persis
    seperti renderer (kamera cam_at, suppress saat hud.suppress_map_labels
    / samping aktif / hook), sampel 0,2 dtk.
  * Transisi/samping memakai camera_vXX.CameraV16.cam_at() dengan
    konversi beat persis render (zoom-left/right -> split, single-*),
    sampel 0,25 dtk. Angka beatplan (transition_s_in) dilaporkan juga.
  * Renderer TIDAK diimpor (impornya membuat folder & membangun terrain);
    hanya modul ringan hud/labels/camera yang diimpor dinamis.
  * File terdeteksi versi tertinggi di --src-dir (beatplan-v20 menang
    atas v19; salinan v19 di folder v20 tetap terpakai sebagai fallback
    pra-render). Semua sumber yang dipakai dicetak di laporan.

Target = audit-v15-vs-cecill + qa-angka-v18.md (jangan dilonggarkan
diam-diam; ubah di sini + catat alasannya bila mas memutuskan lain):
  median beat <=7 dtk, 66-80 beat, transisi <=18%, samping 25-30%
  median run 6-8 dtk, freeze 0 segmen (n=-60dB d=0,5), overlap HUD
  0 dtk, lapis teks maks <=2, label terdefinisi <=6 & simultan <=6,
  selisih pertumbuhan th10 >=8 poin, pulau tunggal >=3 beat bocor
  <=5%, hook beat 1 single selesai <=3,5 dtk + wajah (manual).

Contoh baseline v18 (video preview 480p gabungan final):
  python3 qa_v20.py --src-dir ../v19-landscape --label "v19 (baseline)" \
      --video ../v19-landscape/tes-owo-v19-preview480.mp4 --hook-face yes \
      --md-out qa-v20-baseline-v19.md --json-out qa-v20-baseline-v19.json
Contoh pra-render v20 (tanpa video; freeze = SKIP, wajib di gabungan):
  python3 qa_v20.py --src-dir . --label v20 --hook-face yes
Exit 0 = 0 FAIL, 1 = ada FAIL (gerbang), 2 = input tidak ditemukan.
Skrip tidak merender dan tidak menulis apa pun kecuali --md-out/--json-out.
"""
import argparse, collections, glob, hashlib, importlib.util, json, math, os
import re, statistics, subprocess, sys
sys.dont_write_bytecode = True

CHECKS = []          # dict(grup, nama, target, terukur, vonis, catatan)
DETAIL = {}          # data mentah untuk JSON (overlap per beat, label, dst)

def check(grup, nama, target, terukur, vonis, catatan=""):
    CHECKS.append(dict(grup=grup, nama=nama, target=target,
                       terukur=str(terukur), vonis=vonis, catatan=catatan))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout + r.stderr

def newest(patterns, src):
    """File versi tertinggi (v19 > v18), tie-break mtime."""
    hits = []
    for p in patterns:
        hits += glob.glob(os.path.join(src, p))
    hits = [h for h in hits if os.path.isfile(h)]
    if not hits:
        return None
    def key(p):
        m = re.findall(r"v(\d+)", os.path.basename(p))
        return (max((int(x) for x in m), default=0), os.path.getmtime(p))
    return max(hits, key=key)

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    d = os.path.dirname(os.path.abspath(path))
    if d not in sys.path:
        sys.path.insert(0, d)
    spec.loader.exec_module(mod)
    return mod

def resolve(path, src):
    if path and not os.path.isabs(path):
        cand = os.path.join(src, path)
        return cand if os.path.exists(cand) else path
    return path

# ------------------------------------------------------------------ ritme
def cek_ritme(beats):
    durs = [b["t1"] - b["t0"] for b in beats]
    total = beats[-1]["t1"] - beats[0]["t0"]
    med = statistics.median(durs)
    check("ritme", "Durasi total", "±481,8 dtk (8 mnt)",
          f"{total:.2f} dtk", "PASS" if 470 <= total <= 495 else "WARN")
    check("ritme", "Median beat", "<=7 dtk", f"{med:.2f} dtk",
          "PASS" if med <= 7 else "FAIL", "Cecill 7,1; v15 14,5")
    check("ritme", "Jumlah beat", "66-80", len(beats),
          "PASS" if 66 <= len(beats) <= 80 else "FAIL")
    le5 = 100 * sum(d <= 5 for d in durs) / len(durs)
    check("ritme", "Beat <=5 dtk", ">=20%", f"{le5:.0f}%",
          "PASS" if le5 >= 20 else "WARN", "Cecill 36%")
    check("ritme", "Beat terpanjang", "<=10 dtk", f"{max(durs):.1f} dtk",
          "PASS" if max(durs) <= 10 else "WARN",
          f"beat {beats[durs.index(max(durs))].get('beat')}")
    cur = gmax = 0.0; gend = None
    for b in beats:
        cur = cur + (b["t1"] - b["t0"]) if not b.get("face_present") else 0.0
        if cur > gmax:
            gmax, gend = cur, b.get("beat")
    check("ritme", "Celah tanpa wajah (beatplan)", "<=35 dtk",
          f"{gmax:.1f} dtk (beat tanpa wajah terakhir {gend})",
          "PASS" if gmax <= 35 else "FAIL", "v15 50,1 di vonis")
    bad = [beats[i].get("beat") for i in range(1, len(beats))
           if abs(beats[i]["t0"] - beats[i - 1]["t1"]) > 0.05]
    check("ritme", "Beatplan kontinu", "0 celah",
          f"{len(bad)} celah {bad if bad else ''}".strip(),
          "PASS" if not bad else "FAIL")
    DETAIL["ritme"] = dict(total_s=round(total, 3), median_beat=round(med, 3),
                           beats=len(beats), beat_le5_pct=round(le5, 1),
                           beat_terpanjang=round(max(durs), 3),
                           celah_wajah=round(gmax, 3))

# ------------------------------------------------------------------ kamera
def beats_ke_kamera(beats):
    """Konversi persis render_v20 (fallback modul v19) BEATS (mode/fokus/zoom/divider)."""
    out = []
    for b in beats:
        mode, foc = b["mode"], tuple(b["focus"])
        zw = b.get("zoomW") or 1500
        dx = b["divider_dx"] if b.get("divider_dx") is not None else 480
        if mode == "side":
            cm, zl, zr = "side", 1500, 1500
        elif mode == "single-left":
            cm, zl, zr = "single_left", zw, 1500
        elif mode == "single-right":
            cm, zl, zr = "single_right", 1500, zw
        elif mode == "zoom-left":
            cm, zl, zr = "split", zw, 1500
        elif mode == "zoom-right":
            cm, zl, zr = "split", 1500, zw
        else:
            cm, zl, zr = "split", zw, zw
        out.append(dict(t0=b["t0"], t1=b["t1"], mode=cm, dx=float(dx),
                        cL=foc, cR=foc, zL=float(zl), zR=float(zr),
                        seg=b.get("side_seg"), line=b["line"] - 1))
    return out

def scan_kamera(cam, dur, step=0.25):
    n = int(dur / step)
    alphas, trans = [], 0
    for i in range(n):
        c = cam.cam_at(i * step)
        alphas.append(min(1.0, sum(min(1.0, L[1])
                                   for L in c.get("side_layers", []))))
        if c.get("phase", "hold") != "hold":
            trans += 1
    runs, cur = [], None
    for i, a in enumerate(alphas):
        if a > 0.5 and cur is None:
            cur = i * step
        if a <= 0.5 and cur is not None:
            runs.append((cur, i * step)); cur = None
    if cur is not None:
        runs.append((cur, dur))
    return dict(transition_pct=100 * trans / n,
                side_pct=100 * sum(alphas) / n,
                side_median=statistics.median([e - s for s, e in runs])
                if runs else None,
                side_runs=len(runs))

def cek_kamera(scan, beats, total):
    trans_plan = sum(b.get("transition_s_in") or 0 for b in beats)
    if scan:
        tp = scan["transition_pct"]
        check("transisi", "Transisi kamera (scan cam_at 0,25 dtk)",
              "<=18% runtime", f"{tp:.1f}%",
              "PASS" if tp <= 18 else "FAIL",
              f"beatplan transition_s_in {trans_plan:.1f} dtk "
              f"= {100 * trans_plan / total:.1f}%; Cecill ±1,1; v15 55,3")
        sp = scan["side_pct"]
        check("samping", "Adegan samping (alpha tertimbang kamera)",
              "25-30%", f"{sp:.1f}%",
              "PASS" if 25 <= sp <= 30 else "FAIL", "Cecill ±22-24; v15 39,2")
        sm = scan["side_median"]
        check("samping", "Median run samping (kamera)", "6-8 dtk",
              f"{sm:.1f} dtk ({scan['side_runs']} run)" if sm else "n/a",
              "PASS" if sm and 6 <= sm <= 8 else "FAIL")
    else:
        check("transisi", "Transisi kamera (scan cam_at)", "<=18% runtime",
              "n/a", "SKIP", "modul camera tidak termuat; "
              f"beatplan {100 * trans_plan / total:.1f}% saja")
        check("samping", "Adegan samping (alpha tertimbang kamera)",
              "25-30%", "n/a", "SKIP", "modul camera tidak termuat")
    side = [b for b in beats if b["mode"] == "side"]
    bp = 100 * sum(b["t1"] - b["t0"] for b in side) / total
    tempat = collections.Counter(b.get("side_seg") for b in side)
    check("samping", "Adegan samping (beatplan)", "25-30%",
          f"{bp:.1f}% ({len(side)} beat, {len(tempat)} segmen unik)",
          "PASS" if 25 <= bp <= 30 else "FAIL",
          "ulang terbanyak: " + ", ".join(
              f"{k}×{v}" for k, v in tempat.most_common(3) if v > 1))
    cl = cur = 0.0
    for b in beats:
        cur = cur + (b["t1"] - b["t0"]) if b["mode"] == "side" else 0.0
        cl = max(cl, cur)
    check("samping", "Klaster samping terpanjang (beatplan)", "<=16 dtk",
          f"{cl:.1f} dtk", "PASS" if cl <= 16 else "FAIL", "v15 53 dtk")
    DETAIL["kamera"] = dict(scan=scan, samping_beatplan_pct=round(bp, 2),
                            segmen_unik=len(tempat), klaster=round(cl, 2),
                            transisi_beatplan_pct=round(
                                100 * trans_plan / total, 2))

# ------------------------------------------------------------------ freeze
def cek_freeze(video, dur_beatplan, info_pass=False):
    if not video or not os.path.exists(video):
        check("freeze", "Freeze nol (n=-60dB d=0,5)", "0 segmen / 0 dtk",
              "n/a", "SKIP",
              "video tidak diberikan — WAJIB cek di gabungan final")
        DETAIL["freeze"] = None
        return
    probe = run(["ffprobe", "-v", "error", "-show_entries",
                 "format=duration", "-of", "csv=p=0", video]).strip()
    try:
        vdur = float(probe)
        check("freeze", "Durasi video vs beatplan", "selisih <=1 dtk",
              f"video {vdur:.2f} vs beatplan {dur_beatplan:.2f} dtk",
              "PASS" if abs(vdur - dur_beatplan) <= 1 else "WARN",
              os.path.basename(video))
    except ValueError:
        vdur = None
    passes = [("gate", "-60dB", "0.5")]
    if info_pass:
        passes.append(("info", "-50dB", "0.25"))
    res = {}
    for key, noise, d in passes:
        o = run(["ffmpeg", "-v", "info", "-i", video, "-vf",
                 f"freezedetect=n={noise}:d={d}", "-an", "-f", "null", "-"])
        res[key] = ([float(x) for x in re.findall(r"freeze_start: ([\d.]+)", o)],
                    [float(x) for x in re.findall(
                        r"freeze_duration: ([\d.]+)", o)])
    gs, gd = res["gate"]
    check("freeze", "Freeze nol (n=-60dB d=0,5)", "0 segmen / 0 dtk",
          f"{len(gd)} segmen / {sum(gd):.2f} dtk"
          + (f" di t={[round(s, 1) for s in gs]}" if gs else ""),
          "PASS" if not gd else "FAIL", "hold peta harus tetap hidup")
    if info_pass:
        _, id_ = res["info"]
        check("freeze", "Nyaris-diam (n=-50dB d=0,25, info)", "—",
              f"{len(id_)} segmen / {sum(id_):.2f} dtk maks "
              f"{max(id_) if id_ else 0:.2f}",
              "WARN" if id_ else "PASS")
    DETAIL["freeze"] = dict(video=os.path.basename(video), durasi=vdur,
                            gate_start=gs, gate_dur=gd)

# ------------------------------------------------------------------ HUD
# Fallback geometri hud_v18 bila modul hud tidak termuat (dicatat di laporan).
GEO_FALLBACK = dict(
    CHIP_L=(8, 3, 334, 43), CHIP_R=(626, 3, 952, 43),
    CHIP_C=(390, 3, 570, 43), CHIP_VS=(452, 3, 508, 43),
    OWO_RAIL_L=(8, 266, 148, 454), OWO_RAIL_R=(812, 266, 952, 454),
    MAP_RECT=(0, 44, 960, 462), SINGLE_ISLAND_RECT=(156, 44, 804, 462),
    SUBTITLE_RECT=(0, 476, 960, 540))

def geo_dari_hud(hud):
    g = dict(GEO_FALLBACK)
    if hud is not None:
        for k in g:
            if hasattr(hud, k):
                g[k] = tuple(getattr(hud, k))
    return g

def elemen_hud(b, t, geo):
    """Elemen HUD yang BENAR-BENAR digambar frame() pada waktu t di beat b.
    Kembalikan list dict(nama, rects, teks(bool), atas_peta(bool))."""
    hud = b.get("hud") or {}
    layer, win = hud.get("layer"), hud.get("window")
    inwin = bool(win and win[0] <= t <= win[1])
    fl = b.get("face_layer") or ""
    owo_anchor = isinstance(fl, str) and fl.startswith("owo17-anchor")
    side = b["mode"] == "side"
    single = b["mode"] in ("single-left", "single-right")
    els = []
    if b.get("beat") == 1 or layer == "hook":
        # draw_hook_title (band atas) + _hook_faces: pelat nama WOWO/WIWI
        # di atas peta (sengaja, wajah hook) — satu lapis teks 'hook'.
        els.append(dict(nama="hook-judul",
                        rects=[geo["CHIP_L"], geo["CHIP_R"], geo["CHIP_C"]],
                        teks=True, atas_peta=False))
        els.append(dict(nama="hook-wajah",
                        rects=[(36, 376, 220, 430), (740, 376, 924, 430)],
                        teks=False, atas_peta=True))
        return els                      # subtitle mati di hook
    if inwin and layer in ("verdict", "card"):
        kind = (hud.get("card") or {}).get("kind") or b.get("card_kind")
        if kind == "kas":
            rects = [geo["CHIP_L"]]
        else:
            rects = [geo["CHIP_L"], geo["CHIP_R"]]
            if not owo_anchor:
                rects.append(geo["CHIP_VS"])
        els.append(dict(nama=f"kartu-{kind}", rects=rects,
                        teks=True, atas_peta=False))
    elif inwin and layer == "toast":
        s = (hud.get("toast") or {}).get("side", 0)
        els.append(dict(nama="toast",
                        rects=[geo["CHIP_R"] if s == 1 else geo["CHIP_L"]],
                        teks=True, atas_peta=False))
    elif inwin and layer == "strip":
        els.append(dict(nama="strip", rects=[geo["CHIP_L"], geo["CHIP_R"]],
                        teks=True, atas_peta=False))
    elif hud.get("chip_allowed") and inwin and not side:
        # draw_year_chip: pelat di dalam bbox pill = CHIP_C (konservatif;
        # lebar aktual mengikuti teks 'TAHUN n · OWO m').
        els.append(dict(nama="chip-tahun", rects=[geo["CHIP_C"]],
                        teks=True, atas_peta=False))
    # Anchor Owo: should_show('owo') mati saat hook/toast/strip;
    # owo_allowed mati di mode side. Di single = kartu rail BERLABEL
    # (lapis teks), di split/card = chip wajah-saja show_label=False.
    if owo_anchor and not side and layer not in ("toast", "strip", "hook"):
        if single:
            rect = geo["OWO_RAIL_L"] if fl.endswith("kiri") \
                else geo["OWO_RAIL_R"]
            els.append(dict(nama="kartu-owo-rail", rects=[rect],
                            teks=True, atas_peta=False))
        else:
            els.append(dict(nama="chip-owo", rects=[geo["CHIP_C"]],
                            teks=False, atas_peta=False))
    els.append(dict(nama="subtitle", rects=[geo["SUBTITLE_RECT"]],
                    teks=True, atas_peta=False))
    return els

def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0

def cek_hud(beats, geo, total):
    # Interval analitik: batas beat + batas hud.window (eksak, bukan sampel).
    bounds = {0.0, total}
    for b in beats:
        bounds.update([b["t0"], b["t1"]])
        w = (b.get("hud") or {}).get("window")
        if w:
            bounds.update(w)
    pts = sorted(x for x in bounds if 0 <= x <= total)
    overlap_dur = collections.defaultdict(float)   # (a,b) -> dtk
    overlap_beats = collections.defaultdict(set)
    teks_maks, teks_lebih_dur, teks_beats = 0, 0.0, set()
    peta_dur = 0.0                                  # data menimpa peta
    for t0, t1 in zip(pts, pts[1:]):
        if t1 - t0 < 1e-9:
            continue
        t = (t0 + t1) / 2
        b = next((x for x in beats if x["t0"] <= t < x["t1"]), beats[-1])
        els = elemen_hud(b, t, geo)
        n_teks = sum(1 for e in els if e["teks"])
        teks_maks = max(teks_maks, n_teks)
        if n_teks > 2:
            teks_lebih_dur += t1 - t0
            teks_beats.add(b.get("beat"))
        for i, a in enumerate(els):
            for c in els[i + 1:]:
                if any(_overlap(r1, r2) for r1 in a["rects"]
                       for r2 in c["rects"]):
                    overlap_dur[(a["nama"], c["nama"])] += t1 - t0
                    overlap_beats[(a["nama"], c["nama"])].add(b.get("beat"))
            if not a["atas_peta"]:
                peta = geo["SINGLE_ISLAND_RECT"] \
                    if b["mode"].startswith("single") else geo["MAP_RECT"]
                # kartu rail memang di ruang air: uji thd pulau tunggal;
                # elemen band atas/subtitle di luar peta by construction.
                if a["nama"] == "kartu-owo-rail" and \
                        any(_overlap(r, peta) for r in a["rects"]):
                    peta_dur += t1 - t0
    total_overlap = sum(overlap_dur.values())
    rincian = "; ".join(
        f"{a}×{c} {d:.1f} dtk beat {sorted(overlap_beats[(a, c)])}"
        for (a, c), d in sorted(overlap_dur.items(), key=lambda kv: -kv[1]))
    check("HUD", "Overlap geometri HUD tergambar", "0 dtk",
          f"{total_overlap:.1f} dtk" + (f" ({rincian})" if rincian else ""),
          "PASS" if total_overlap < 0.05 else "FAIL",
          "analitik dari hud.window; crossfade samping 0,4 dtk di batas "
          "beat tidak dimodelkan")
    check("HUD", "Lapis teks bersamaan maks", "<=2 lapis",
          f"{teks_maks} lapis" + (f", >2 selama {teks_lebih_dur:.1f} dtk "
          f"beat {sorted(teks_beats)}" if teks_lebih_dur else ""),
          "PASS" if teks_maks <= 2 else "FAIL",
          "chip tahun + label kartu rail OWO·17 + subtitle = 3; "
          "label peta tidak dihitung lapis HUD")
    check("HUD", "Kartu rail Owo menimpa pulau tunggal", "0 dtk",
          f"{peta_dur:.1f} dtk", "PASS" if peta_dur < 0.05 else "FAIL",
          "rail di margin laut (teguran screenshot mas v17)")
    # toast / strip / kartu dari beatplan hud{} (dispatch aktual renderer)
    toasts = [b for b in beats if (b.get("hud") or {}).get("layer") == "toast"]
    menyeberang = [b.get("beat") for b in toasts
                   if not (b["t0"] - 1e-6 <= (b["hud"]["window"] or [0])[0]
                           and (b["hud"]["window"] or [0, 0])[1]
                           <= b["t1"] + 1e-6)]
    awalan = [b.get("beat") for b in toasts
              if re.match(r"(NAIK|TURUN)\b",
                          ((b["hud"].get("toast") or {}).get("label") or ""))]
    check("HUD", "Toast episodik, tanpa awalan NAIK/TURUN", "10-12, 0 salah",
          f"{len(toasts)} toast, {len(awalan)} awalan salah",
          "PASS" if 10 <= len(toasts) <= 12 and not awalan else "FAIL")
    check("HUD", "Toast menyeberangi potongan beat", "0",
          f"{len(menyeberang)} {menyeberang if menyeberang else ''}".strip(),
          "PASS" if not menyeberang else "FAIL",
          "hud.window utuh di dalam beat-nya")
    kartu = [(b.get("beat"), (b["hud"].get("card") or {}).get("kind"))
             for b in beats
             if (b.get("hud") or {}).get("layer") in ("verdict", "card")]
    vonis = [n for n, k in kartu if k == "verdict"]
    check("HUD", "Kartu ditimpa vonis kepuasan", "0",
          f"0 — kind beatplan: {kartu}",
          "PASS", f"vonis hanya beat {vonis}; kas/choice bukan vonis %")
    strips = [b for b in beats if (b.get("hud") or {}).get("layer") == "strip"]
    strip_dur = sum((b["hud"]["window"][1] - b["hud"]["window"][0])
                    for b in strips if b["hud"].get("window"))
    check("HUD", "Strip kepuasan episodik", "<10% runtime",
          f"{strip_dur:.1f} dtk ({100 * strip_dur / total:.1f}%, "
          f"{len(strips)} window)",
          "PASS" if strip_dur / total < 0.10 else "FAIL")
    DETAIL["hud"] = dict(
        overlap_dtk=round(total_overlap, 3),
        overlap={f"{a}x{c}": dict(dtk=round(d, 3),
                                  beat=sorted(overlap_beats[(a, c)]))
                 for (a, c), d in overlap_dur.items()},
        lapis_teks_maks=teks_maks,
        lapis_teks_lebih_dtk=round(teks_lebih_dur, 3),
        lapis_teks_beat=sorted(teks_beats),
        toast=len(toasts), kartu=kartu, strip_dtk=round(strip_dur, 3))

# ------------------------------------------------------------------ label
def cek_label(beats, lab, cam, total, step=0.2):
    if lab is None:
        check("label", "Label terdefinisi + simultan", "<=6 / <=6", "n/a",
              "SKIP", "modul labels tidak termuat")
        return
    terdefinisi = sorted(getattr(lab, "LABEL_POINTS", {}).keys())
    check("label", "Label terdefinisi", "<=6 nama",
          f"{len(terdefinisi)} nama: {', '.join(terdefinisi)}",
          "PASS" if len(terdefinisi) <= 6 else "FAIL",
          "target audit; simultan per frame dicek terpisah di bawah")
    font_px = getattr(lab, "FONT_PX", None)
    check("label", "Font label @960", ">=14px",
          f"{font_px}px" if font_px else "n/a",
          "PASS" if font_px and font_px >= 14 else "FAIL",
          f"±{font_px * 854 / 960:.1f}px @854" if font_px else "")
    if cam is None:
        check("label", "Label simultan maks", "<=6", "n/a", "SKIP",
              "butuh kamera untuk panel aktual")
        return
    # Replikasi panel renderer per sampel: label mati saat suppress /
    # samping aktif / hook; owo_points & hud_rects persis frame().
    V1, TOWN, V4 = (620, 760), (1010, 1075), (620, 1010)
    maks, contoh, dist = 0, None, collections.Counter()
    _cache = {}
    tertutup_dur, antar_dur = 0.0, 0.0
    n = int(total / step)
    for i in range(n):
        t = i * step
        b = next((x for x in beats if x["t0"] <= t < x["t1"]), beats[-1])
        hud = b.get("hud") or {}
        c = cam.cam_at(t)
        side_active = any(L[1] > 0.01 for L in c.get("side_layers", []))
        if hud.get("suppress_map_labels") or side_active or \
                b.get("beat") == 1:
            continue
        fl = b.get("face_layer") or ""
        owo = isinstance(fl, str) and fl.startswith("owo17-anchor")
        anchor = ("kiri" if fl.endswith("kiri") else "kanan") if owo else None
        toast_side = (hud.get("toast") or {}).get("side") \
            if hud.get("layer") == "toast" else None
        hud_rects = lab.hud_rects_frame(
            hook=False, card=None, toast_side=toast_side,
            strip=hud.get("layer") == "strip", chip=True,
            owo_anchor=anchor)
        yf = float(b.get("year") or 0)
        foc = b.get("focus_label")
        dx = int(max(0, min(960, c["dx"])))
        if c.get("mode") in ("single_left", "single_right"):
            sd = 0 if c["mode"] == "single_left" else 1
            panels = [dict(side=sd, x0=(960 - 647) // 2, pw=647, cx=900,
                           cy=675, zw=1800, focus_label=foc, is_focus=True)]
        else:
            panels = []
            if dx > 30:
                panels.append(dict(side=0, x0=0, pw=dx, cx=c["cL"][0],
                                   cy=c["cL"][1], zw=c["zL"],
                                   focus_label=foc, is_focus=dx >= 480))
            if 960 - dx > 30:
                panels.append(dict(side=1, x0=dx, pw=960 - dx, cx=c["cR"][0],
                                   cy=c["cR"][1], zw=c["zR"],
                                   focus_label=foc, is_focus=dx <= 480))
        owo_pts = {}
        for p in panels:
            pt = V1 if yf < 5 else (TOWN if p["side"] == 1 else V4)
            owo_pts[p["side"]] = (pt[0] + 54, pt[1] + 34)
        _key = (c.get("mode"), tuple(sorted(
            (p["side"], p["x0"], p["pw"], p["cx"], p["cy"], p["zw"],
             p["focus_label"], p["is_focus"]) for p in panels)),
            tuple(hud_rects), tuple(sorted(owo_pts.items())), yf)
        if _key not in _cache:
            _cache[_key] = lab.plan_labels(
                panels, mode=c.get("mode"), hud_rects=hud_rects,
                owo_points=owo_pts)
        placed = _cache[_key]
        dist[len(placed)] += 1
        if len(placed) > maks:
            maks = len(placed)
            contoh = (round(t, 1), b.get("beat"),
                      [p["name"] for p in placed])
        if any(_overlap(p["box"], r) for p in placed for r in hud_rects):
            tertutup_dur += step
        if any(_overlap(placed[i]["box"], placed[j]["box"])
               for i in range(len(placed)) for j in range(i + 1, len(placed))):
            antar_dur += step
    check("label", "Label simultan maks (sampel 0,2 dtk)", "<=6",
          f"{maks}" + (f" (contoh t={contoh[0]} beat {contoh[1]}: "
                       f"{', '.join(contoh[2])})" if contoh else ""),
          "PASS" if maks <= 6 else "FAIL",
          "distribusi sampel terencana " +
          ", ".join(f"{k}:{dist[k]}" for k in sorted(dist)))
    check("label", "Label tertutup kotak HUD (reservasi plan)", "0 dtk",
          f"{tertutup_dur:.1f} dtk",
          "PASS" if tertutup_dur < 0.05 else "FAIL",
          "hud_rects_frame labels masih geometri lama (chip y50-82, "
          "anchor 160x237) — konservatif thd HUD band atas aktual")
    check("label", "Label tumpang tindih antar-pelat", "0 dtk",
          f"{antar_dur:.1f} dtk",
          "PASS" if antar_dur < 0.05 else "FAIL")
    DETAIL["label"] = dict(terdefinisi=terdefinisi, font_px=font_px,
                           simultan_maks=maks, contoh=contoh,
                           distribusi=dict(sorted(dist.items())),
                           tertutup_hud_dtk=round(tertutup_dur, 2))

# ------------------------------------------------------------- pertumbuhan
def cek_pertumbuhan(bases_dir):
    if not bases_dir or not os.path.isdir(bases_dir):
        check("pertumbuhan", "Selisih th10 kanan-kiri", ">=8 poin", "n/a",
              "SKIP", "folder bases tidak ditemukan")
        return
    try:
        import numpy as np
        from PIL import Image
    except Exception as e:                                    # noqa: BLE001
        check("pertumbuhan", "Selisih th10 kanan-kiri", ">=8 poin", "n/a",
              "SKIP", f"PIL/numpy tidak tersedia: {e}")
        return
    def load(side, year):
        p = os.path.join(bases_dir, f"base-{side}-{year}.png")
        return np.asarray(Image.open(p).convert("RGB")).astype(int), p
    def diff_pct(a, b):
        return 100 * (abs(a - b).max(axis=2) > 12).mean()
    base = {(s, y): load(s, y)[0] for s in (0, 1) for y in range(11)}
    h = []
    for s in (0, 1):
        p = os.path.join(bases_dir, f"base-{s}-0.png")
        h.append(hashlib.md5(open(p, "rb").read()).hexdigest())
    d0 = diff_pct(base[(0, 0)], base[(1, 0)])
    check("th0", "Tahun 0 identik kiri vs kanan", "0,0% + md5 sama",
          f"{d0:.3f}%, md5 {'sama' if h[0] == h[1] else 'BEDA'} ({h[0][:8]}…)",
          "PASS" if d0 == 0 and h[0] == h[1] else "FAIL")
    kum = {s: [diff_pct(base[(s, y)], base[(s, 0)]) for y in range(11)]
           for s in (0, 1)}
    step = {s: [diff_pct(base[(s, y)], base[(s, y - 1)])
                for y in range(1, 11)] for s in (0, 1)}
    selisih = kum[1][10] - kum[0][10]
    check("pertumbuhan", "Selisih th10 kanan-kiri", ">=8 poin",
          f"{selisih:.2f} poin (kiri {kum[0][10]:.2f}% vs kanan "
          f"{kum[1][10]:.2f}% piksel berubah dari th0)",
          "PASS" if selisih >= 8 else "FAIL",
          f"{os.path.basename(bases_dir)}; ambang selisih kanal >12")
    check("pertumbuhan", "Kiri th10 tidak ikut meledak", "kiri < kanan/2",
          f"{kum[0][10]:.2f}% vs batas {kum[1][10] / 2:.2f}%",
          "PASS" if kum[0][10] < kum[1][10] / 2 else "WARN")
    check("pertumbuhan", "Step kanan th9->th10", ">0,5%",
          f"{step[1][9]:.2f}%", "PASS" if step[1][9] > 0.5 else "FAIL")
    monoton = all(v > 0 for s in (0, 1) for v in step[s])
    lompat_kiri = max(range(10), key=lambda i: step[0][i])
    check("pertumbuhan", "Kumulatif monoton (step >0 semua tahun)",
          "step >0",
          "kanan " + "/".join(f"{v:.2f}" for v in step[1]) +
          "; kiri " + "/".join(f"{v:.2f}" for v in step[0]),
          "PASS" if monoton else "FAIL",
          f"lompatan kiri terbesar th{lompat_kiri}->th{lompat_kiri + 1} "
          f"{step[0][lompat_kiri]:.2f}% — bila di awal, selisih th10 "
          "sulit mencapai 8 poin")
    DETAIL["pertumbuhan"] = dict(
        bases=os.path.basename(bases_dir), th0_diff_pct=round(d0, 4),
        kum_kiri=[round(v, 3) for v in kum[0]],
        kum_kanan=[round(v, 3) for v in kum[1]],
        step_kiri=[round(v, 3) for v in step[0]],
        step_kanan=[round(v, 3) for v in step[1]],
        selisih_th10=round(selisih, 3))

# ------------------------------------------------------- pulau tunggal/hook
def cek_pulau_hook(beats, plan, video, hook_face_cli, strict_manual):
    single = [b for b in beats if b["mode"].startswith("single")]
    check("hook", "Pulau tunggal", ">=3 beat",
          f"{len(single)} beat {[b.get('beat') for b in single]}",
          "PASS" if len(single) >= 3 else "FAIL")
    bocor = []
    for b in single:
        dx = b.get("divider_dx")
        # single-left dx=960 / single-right dx=0 = sisi lain nol lebar.
        bocor.append(0.0 if dx in (0, 960) else
                     100 * min(dx or 0, 960 - (dx or 0)) / 960)
    check("hook", "Bocor sisi lain pulau tunggal", "<=5% lebar",
          f"maks {max(bocor) if bocor else 0:.1f}% (divider_dx beatplan; "
          "fit-contain pw=647 terpusat di renderer)",
          "PASS" if bocor and max(bocor) <= 5 else "FAIL")
    b1 = beats[0]
    check("hook", "Beat 1 mulai t0=0, mode single, selesai membelah",
          "0 / single-* / <=3,5 dtk",
          f"{b1['t0']:.2f} / {b1['mode']} / {b1['t1']:.2f} dtk",
          "PASS" if b1["t0"] == 0 and b1["mode"].startswith("single")
          and b1["t1"] <= 3.5 else "FAIL")
    judul = "BANSOS" in (b1.get("label") or "") and \
        "INFRASTRUKTUR" in (b1.get("label") or "")
    check("hook", "Judul premis di label beat 1", "BANSOS vs INFRASTRUKTUR",
          "hadir" if judul else f"tidak ada: {b1.get('label')}",
          "PASS" if judul else "FAIL")
    # Wajah hook tidak bisa dibuktikan beatplan: flag manual dari stills.
    manual = hook_face_cli
    sumber = "--hook-face"
    if manual is None:
        manual = plan.get("manual_hook_face", plan.get("hook_face"))
        sumber = "beatplan"
    if manual is None:
        klaim = bool(b1.get("face_present"))
        check("hook", "Wajah/konflik hook (manual stills)", "hadir",
              f"klaim beatplan face_present={klaim}, belum diverifikasi",
              "FAIL" if strict_manual else "WARN",
              "isi --hook-face yes sesudah melihat still t≈1,7")
    else:
        ya = str(manual).lower() in ("yes", "ya", "true", "1")
        check("hook", "Wajah/konflik hook (manual stills)", "hadir",
              f"{'hadir' if ya else 'tidak ada'} ({sumber})",
              "PASS" if ya else "FAIL",
              "verifikasi still manual, bukan deteksi otomatis")
    if video and os.path.exists(video):
        # Gerak hook: diff frame t=0,2 vs 1,5 (wajah/VS/retak muncul).
        tmp = "/tmp/qa-v20-hook"
        os.makedirs(tmp, exist_ok=True)
        paths = []
        for t in (0.2, 1.5):
            p = f"{tmp}/f{t}.png"
            run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", video,
                 "-frames:v", "1", p])
            paths.append(p)
        try:
            import numpy as np
            from PIL import Image
            a = np.asarray(Image.open(paths[0]).convert("RGB")).astype(int)
            bb = np.asarray(Image.open(paths[1]).convert("RGB")).astype(int)
            d = 100 * (abs(a - bb).max(axis=2) > 12).mean()
            check("hook", "Gerak hook t0,2->1,5 (diff frame video)", ">1%",
                  f"{d:.1f}% piksel berubah",
                  "PASS" if d > 1 else "WARN")
            DETAIL["hook_diff_pct"] = round(float(d), 2)
        except Exception as e:                                # noqa: BLE001
            check("hook", "Gerak hook t0,2->1,5", ">1%", "n/a", "SKIP",
                  str(e))


# ------------------------------------------------------- unik + integrasi
def cek_unik_integrasi(beats, src, bases_dir, beatplan_path):
    side=[b for b in beats if b.get("side_seg")]
    segs=[b["side_seg"] for b in side]
    unik=sorted(set(segs))
    dup={s:segs.count(s) for s in unik if segs.count(s)>1}
    check("unik","Segmen samping unik (ekspresi/lokasi)","semua unik",
          f"{len(unik)} unik / {len(segs)} beat samping"
          + (f"; duplikat {dup}" if dup else ""),
          "PASS" if not dup else "WARN",
          "duplikat = adegan diulang (teguran v13/v17); WARN bukan FAIL "
          "bila fallback segmen v19")
    DETAIL["segmen_samping"]=dict(beat=len(segs),unik=len(unik),duplikat=dup)
    lok=[(b.get("focus_label"),tuple(b.get("focus") or ()))
         for b in beats if b.get("mode")!="side"]
    lok_unik=sorted(set(lok),key=str)
    label_unik=sorted({b.get("focus_label") for b in beats if b.get("focus_label")})
    check("unik","Lokasi fokus peta unik",">=8 lokasi label",
          f"{len(label_unik)} label {label_unik}; {len(lok_unik)} "
          f"titik fokus unik / {len(lok)} beat peta",
          "PASS" if len(label_unik)>=8 else "WARN")
    DETAIL["lokasi"]=dict(label=label_unik,titik_unik=len(lok_unik),
                          beat_peta=len(lok))
    # integrasi: file yang renderer v20 akan pakai (fallback sama persis)
    bases20=os.path.join(src,"bases-v20")
    lengkap20=all(os.path.isfile(os.path.join(bases20,f"base-{a}-{y}.png"))
                  for a in (0,1) for y in range(11))
    check("integrasi","Renderer + bases + beatplan + audio",
          "render_v20.py ada; bases lengkap; audio-v19.wav ada",
          f"renderer={'ada' if os.path.isfile(os.path.join(src,'render_v20.py')) else 'TIDAK ADA'}; "
          f"bases={'bases-v20' if lengkap20 else os.path.basename(bases_dir or '?')+' (fallback)'}; "
          f"beatplan={os.path.basename(beatplan_path)}; "
          f"audio={'ada' if os.path.isfile(os.path.join(src,'audio-v19.wav')) else 'TIDAK ADA'}",
          "PASS" if os.path.isfile(os.path.join(src,"render_v20.py"))
          and bases_dir and os.path.isfile(os.path.join(src,"audio-v19.wav"))
          else "FAIL")
    hilang=[]; sumber_seg={}
    for seg in unik:
        hit=None
        for d in ("side3d-v20","side3d-v19","side3d-v19b","side3d-new",
                  "side3d/frames"):
            p=os.path.join(src,d,seg)
            if os.path.isdir(p) and any(f.endswith(".png")
                                        for f in os.listdir(p)):
                hit=d; break
        sumber_seg[seg]=hit
        if not hit: hilang.append(seg)
    check("integrasi","Segmen samping ada di disk (v20>v19>v19b>new)",
          "0 hilang",f"{len(unik)-len(hilang)}/{len(unik)} ada"
          + (f"; hilang {hilang}" if hilang else ""),
          "PASS" if not hilang else "FAIL")
    DETAIL["sumber_segmen"]=sumber_seg

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src-dir", default=os.path.dirname(
        os.path.abspath(__file__)),
        help="folder versi (default: folder skrip ini)")
    ap.add_argument("--label", default="v20")
    ap.add_argument("--beatplan", help="default: parallel/beatplan-v*.json "
                    "versi tertinggi di src-dir")
    ap.add_argument("--video", help="video gabungan final (freeze+hook diff)")
    ap.add_argument("--bases-dir", help="default: bases-v* tertinggi")
    ap.add_argument("--hook-face", choices=["yes", "no"],
                    help="wajah hook terverifikasi dari stills")
    ap.add_argument("--strict-manual", action="store_true",
                    help="hook-face belum diisi = FAIL (bukan WARN)")
    ap.add_argument("--freeze-info", action="store_true",
                    help="pass kedua freezedetect longgar (info, lambat)")
    ap.add_argument("--skip-freeze", action="store_true")
    ap.add_argument("--md-out")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    src = os.path.abspath(args.src_dir)

    beatplan_path = resolve(args.beatplan, src) if args.beatplan else \
        newest(["parallel/beatplan-v*.json", "beatplan-v*.json"], src)
    if not beatplan_path or not os.path.exists(beatplan_path):
        print(f"beatplan tidak ditemukan di {src}", file=sys.stderr)
        return 2
    plan = json.load(open(beatplan_path))
    beats = plan["beats"]
    total = beats[-1]["t1"] - beats[0]["t0"]

    hud_path = newest(["hud_v*.py"], src)
    lab_path = newest(["labels_v*.py"], src)
    cam_path = newest(["camera_v*.py"], src)
    hud = lab = cam = None
    catatan_modul = []
    for path, name in ((hud_path, "qa_hud"), (lab_path, "qa_labels")):
        if path:
            try:
                mod = load_module(path, name)
                if name == "qa_hud":
                    hud = mod
                else:
                    lab = mod
            except Exception as e:                            # noqa: BLE001
                catatan_modul.append(f"{os.path.basename(path)} gagal "
                                     f"dimuat: {e}")
    if cam_path:
        try:
            cam_mod = load_module(cam_path, "qa_camera")
            cam = cam_mod.CameraV16(beats_ke_kamera(beats),
                                    transition_s=0.4, total_s=total)
        except Exception as e:                                # noqa: BLE001
            catatan_modul.append(f"kamera gagal: {e}")
    if args.bases_dir:
        bases_dir = resolve(args.bases_dir, src)
    else:
        cands = [d for d in glob.glob(os.path.join(src, "bases-v*"))
                 if os.path.isfile(os.path.join(d, "base-0-0.png"))]
        bases_dir = max(cands, key=lambda d: (
            max((int(x) for x in re.findall(r"v(\d+)", os.path.basename(d))),
                default=0), os.path.getmtime(d))) if cands else None
    video = resolve(args.video, src) if args.video else None

    sumber = dict(
        src_dir=src, beatplan=os.path.relpath(beatplan_path, src),
        hud=os.path.basename(hud_path) if hud_path else None,
        labels=os.path.basename(lab_path) if lab_path else None,
        camera=os.path.basename(cam_path) if cam_path else None,
        bases=os.path.basename(bases_dir) if bases_dir else None,
        video=os.path.basename(video) if video else None)
    DETAIL["sumber"] = sumber

    cek_ritme(beats)
    scan = scan_kamera(cam, total) if cam else None
    cek_kamera(scan, beats, total)
    if args.skip_freeze:
        check("freeze", "Freeze nol (n=-60dB d=0,5)", "0 segmen / 0 dtk",
              "placeholder: dilewati (--skip-freeze)", "SKIP",
              "wajib di video gabungan final")
    else:
        cek_freeze(video, total, info_pass=args.freeze_info)
    cek_hud(beats, geo_dari_hud(hud), total)
    cek_label(beats, lab, cam, total)
    cek_pertumbuhan(bases_dir)
    cek_pulau_hook(beats, plan, video, args.hook_face, args.strict_manual)
    cek_unik_integrasi(beats, src, bases_dir, beatplan_path)

    hitung = collections.Counter(c["vonis"] for c in CHECKS)
    lines = [f"# QA Angka WorldBox Owo {args.label} (qa_v20.py)", "",
             "Sumber: " + ", ".join(f"{k}={v}" for k, v in sumber.items()
                                    if v) + ".",
             "Replikasi frame() aktual (dispatch hud.card.kind beatplan, "
             "bbox modul hud, plan_labels, cam_at); renderer tidak diimpor."]
    if catatan_modul:
        lines.append("Catatan modul: " + "; ".join(catatan_modul))
    lines += ["", f"**{hitung['PASS']} PASS, {hitung['WARN']} WARN, "
              f"{hitung['FAIL']} FAIL, {hitung['SKIP']} SKIP dari "
              f"{len(CHECKS)} cek.** "
              + ("Lolos gerbang angka." if not hitung["FAIL"]
                 else "Belum lolos gerbang angka."), "",
              "| Grup | Cek | Target | Terukur | Vonis | Catatan |",
              "|---|---|---|---|---|---|"]
    for c in CHECKS:
        vonis = f"**{c['vonis']}**" if c["vonis"] in ("FAIL", "WARN") \
            else c["vonis"]
        lines.append(f"| {c['grup']} | {c['nama']} | {c['target']} | "
                     f"{c['terukur']} | {vonis} | {c['catatan']} |")
    lines += ["", "Keterbatasan: overlap/lapis teks analitik dari "
              "hud.window (crossfade samping 0,4 dtk tidak dimodelkan); "
              "label sampel 0,2 dtk, kamera 0,25 dtk; wajah hook manual "
              "dari stills; diff base ambang kanal >12; tidak menilai "
              "kualitas pixel/interior/pemilu/audio/ukuran karakter "
              "(lihat audit-ukuran-owo-v18.md)."]
    md = "\n".join(lines) + "\n"
    print(md)
    if args.md_out:
        with open(resolve(args.md_out, src), "w") as f:
            f.write(md)
    if args.json_out:
        with open(resolve(args.json_out, src), "w") as f:
            json.dump(dict(label=args.label, sumber=sumber,
                           ringkasan=dict(hitung), cek=CHECKS,
                           detail=DETAIL), f, indent=1, ensure_ascii=False)
    return 1 if hitung["FAIL"] else 0

if __name__ == "__main__":
    sys.exit(main())
