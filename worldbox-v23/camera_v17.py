#!/usr/bin/env python3
"""Kamera WorldBox Owo v16 — hold DIAM + cut/iris singkat antar-beat (swarm2).

Pengganti camera_v14.CameraV14 untuk beatplan kalimat (target audit v15 vs
Cecill: transisi v15 55,3% runtime + kamera tidak pernah diam = rasa jedat;
v16: transisi cut/iris 0,3-0,5 dtk, total <=18% runtime, hold diam persis).

Prinsip anti-jedat v16 (kebalikan v14/v15):
  * Di dalam beat pose kamera KONSTAN persis: dx/cL/cR/zL/zR tidak berubah
    satu bit pun. TIDAK ada drift, TIDAK ada napas zoom, TIDAK ada pan/slide/
    zoom interpolasi. Anti-freeze datang dari isi frame (agen, truk, ombak,
    animasi samping), bukan dari kamera.
  * Perpindahan pose = CUT seketika di batas beat (t = t0 beat masuk),
    dibungkus jendela transisi 0,4 dtk yang menstraddle batas
    [batas-0,2, batas+0,2]. Di jendela itu renderer boleh menggambar iris/
    crossfade memakai field transition_alpha/iris/cam_from/cam_to (lihat
    bawah); pose tunggal cam_at sendiri tetap pose lama sebelum batas dan
    pose baru sesudah batas — tidak pernah nilai tengah hasil interpolasi.
  * side_layers crossfade HANYA di jendela transisi. Selama beat side,
    alpha = 1,0 penuh dan scale = 1,0 konstan (tanpa match-move).
  * text_from/text_to/text_mix crossfade hanya di jendela transisi;
    label_alpha/divider_alpha konstan selama hold.

=====================================================================
FORMAT BEATPLAN YANG DITERIMA (untuk koordinator / swarm1)
=====================================================================
CameraV16(beats, transition_s=0.4, total_s=None)
  beats: list beat terurut waktu, menutup [0, total] tanpa tumpang tindih
         (celah kecil ditoleransi: pose beat sebelumnya ditahan).
  Tiap beat = dict (disarankan) ATAU tuple/list posisional
         (t0, t1, mode, dx, cL, cR, zL, zR, seg).

  Field dict:
    t0, t1 : float detik, t1 > t0. Beat berikutnya t0 == t1 sebelumnya
             (kontigu). Satuan beat = kalimat/shot, target median <=7 dtk.
    mode   : 'split'        dua pulau, dx bebas (default 480)
             'single_left'  pulau kiri penuh/fokus: dx dipaksa >=840
                            (dx diberikan dipakai bila >=840, selain itu 960)
             'single_right' pulau kanan penuh/fokus: dx dipaksa <=120
                            (dx diberikan dipakai bila <=120, selain itu 0)
             'side'         adegan samping penuh layar; seg wajib ada.
                            dx/cL/cR/zL/zR = pose peta di belakangnya
                            (dipakai sesudah crossfade keluar).
             Alias diterima: 'both'/'map'->split, 'single-L'/'L'->single_left,
             'single-R'/'R'->single_right, 'side_scene'->side.
             Bila mode kosong: ditebak dari seg/dx (seg->side,
             dx>=840->single_left, dx<=120->single_right, selain itu split).
    dx     : float 0..960, posisi divider px layar (default 480).
    cL, cR : (x, y) pusat crop dunia kiri/kanan, koordinat canvas pulau
             1800x1350 (default (900, 675)). Di-soft-clamp SEKALI saat init
             agar crop muat; sesudah itu konstan.
    zL, zR : float lebar crop dunia (zoom; kecil = dekat, default 1500).
             Di-cap SEKALI saat init: z <= panel_w*IH/CH dan <= IW
             (panel tak terlihat dx=0/960 tidak di-cap).
    seg    : str nama segmen samping atau None (wajib untuk mode 'side',
             harus None untuk mode peta).
    line   : opsional int indeks baris narasi untuk text_from/text_to
             (default: indeks beat). Renderer v15 memakai ini untuk pill +
             subtitle; bila beat = kalimat, isi line = baris pemiliknya.
    popup_t0    : opsional float; default t0 + transition_s/2 + 0,05
                  (popup hanya muncul sesudah transisi selesai).
    transition  : opsional 'iris'|'crossfade'|'cut' untuk transisi MASUK
                  ke beat ini (default 'iris'; 'cut' = renderer abaikan
                  iris, pose berganti seketika di batas).
    iris_center : opsional (ox, oy) fraksi 0..1 pusat iris (default
                  (0.5, 0.5), atau titik fokus seg bila ada di beat).

  Contoh beat:
    dict(t0=0.0, t1=6.4, mode='single_left', dx=960,
         cL=(900,675), cR=(900,675), zL=1750, zR=1750, seg=None, line=0)
    dict(t0=6.4, t1=12.9, mode='split', dx=480,
         cL=(700,700), cR=(1010,1000), zL=1100, zR=900, seg=None, line=0)
    dict(t0=12.9, t1=19.5, mode='side', dx=480,
         cL=(700,700), cR=(1010,1000), zL=1100, zR=900,
         seg='v16-rumah-owo', line=1)

=====================================================================
INTERFACE cam_at(t) -> dict (kompatibel render_v15.py)
=====================================================================
Sama seperti v14: dx, cL, cR, zL, zR, side, seg, side_layers
[(seg, alpha, u, scale, ox, oy)], text_from, text_to, text_mix,
label_alpha (aL, aR), divider_alpha, popup_t0, phase, jeda.
phase v16 hanya 'hold' | 'transition'; jeda selalu False (tidak ada jeda
kamera lagi — diam adalah keadaan normal, bukan fase khusus).

Field baru v16:
  beat_index, mode        : beat aktif (sesudah batas = beat masuk).
  in_transition           : bool, True hanya di jendela 0,4 dtk antar-beat.
  transition_u            : 0..1 mentah di jendela, None saat hold.
  transition_alpha        : bobot blend beat MASUK, smootherstep(u);
                            0 saat hold. Hanya bermakna bila in_transition:
                            renderer crossfade = blend(frame_from,
                            frame_to, transition_alpha). Sesudah jendela,
                            pose cam_at sudah pose masuk penuh.
  transition_kind         : 'iris'|'crossfade'|'cut'|None.
  iris                    : dict(active, u, radius_frac, radius_px,
                            cover_alpha, center=(ox,oy),
                            from_beat, to_beat)
                            - radius_frac = smootherstep(u): lingkaran
                              reveal beat masuk membesar 0->1 (renderer
                              dua-frame: gambar frame_from penuh, tempel
                              frame_to di dalam lingkaran radius_px).
                            - cover_alpha = sin(pi*u): 0 di tepi, 1 tepat
                              di batas (renderer satu-frame: gelapkan/
                              iris-out frame semasa sebesar cover_alpha;
                              pergantian pose di batas tertutup penuh).
                            Pilih SATU cara; jangan keduanya.
  cam_from, cam_to        : pose dict (dx,cL,cR,zL,zR,side_layers,seg,mode)
                            beat keluar/masuk selama transisi, else None.
                            Untuk renderer dua-frame iris/crossfade.

Catatan integrasi renderer: HAPUS napas zoom v15
  f = 1.0 + 0.05*sin(t*0.24); st['zL'] *= f; st['zR'] *= f
dan jangan tambah drift apa pun di atas cam_at, kalau tidak jaminan
delta=0 saat hold gugur.
"""
import math
from bisect import bisect_right

W, H, FPS = 960, 540, 24
IW, IH, CH = 1800, 1350, 418
TRANSITION_S = 0.4          # target audit: 0,3-0,5 dtk
_MODE_ALIAS = {'both': 'split', 'map': 'split', 'split': 'split',
               'single-l': 'single_left', 'l': 'single_left',
               'single_left': 'single_left', 'single': 'single_left',
               'single-r': 'single_right', 'r': 'single_right',
               'single_right': 'single_right',
               'side': 'side', 'side_scene': 'side', 's': 'side'}


def clamp01(x):
    return max(0.0, min(1.0, x))


def sss(x):
    x = clamp01(x)
    return x * x * x * (x * (x * 6 - 15) + 10)   # smootherstep C2


def lerp(a, b, u):
    return a + (b - a) * u


def _soft_min(x, cap, tau=18.0):
    d = (x - cap) / tau
    if d > 40:
        return cap
    if d < -40:
        return x
    return cap - tau * math.log1p(math.exp(-d)) if d > 0 else \
        x - tau * math.log1p(math.exp(d))


def _soft_clamp(x, lo, hi, tau=12.0):
    if hi < lo:
        return (lo + hi) / 2.0
    return -_soft_min(-_soft_min(x, hi, tau), -lo, tau)


class CameraV16:
    def __init__(self, beats, transition_s=TRANSITION_S, total_s=None):
        if not beats:
            raise ValueError('beatplan kosong')
        if not (0.3 <= transition_s <= 0.5):
            raise ValueError('transition_s harus 0,3-0,5 dtk (target audit), '
                             'dapat %r' % (transition_s,))
        self.transition_s = float(transition_s)
        self.beats = [self._normalize(i, b) for i, b in enumerate(beats)]
        self.beats.sort(key=lambda b: b['t0'])
        for i, b in enumerate(self.beats):
            b['index'] = i
            if b['t1'] <= b['t0']:
                raise ValueError('beat %d t1<=t0' % i)
            if i and b['t0'] < self.beats[i - 1]['t1'] - 1e-6:
                raise ValueError('beat %d tumpang tindih beat sebelumnya' % i)
        self.total_s = float(total_s) if total_s else self.beats[-1]['t1']
        self._starts = [b['t0'] for b in self.beats]
        self._side_spans = self._merged_side_spans()
        self.transitions = self._plan_transitions()   # per batas i=1..n-1

    # ---------- normalisasi beat: pose feasible SEKALI, lalu konstan ----
    def _normalize(self, i, b):
        if not isinstance(b, dict):
            keys = ('t0', 't1', 'mode', 'dx', 'cL', 'cR', 'zL', 'zR', 'seg')
            b = dict(zip(keys, b))
        seg = b.get('seg')
        dx = float(b.get('dx', 480))
        mode = b.get('mode')
        if mode:
            mode = _MODE_ALIAS.get(str(mode).strip().lower())
            if mode is None:
                raise ValueError('beat %d mode tak dikenal: %r' % (i, b.get('mode')))
        elif seg:
            mode = 'side'
        elif dx >= 840:
            mode = 'single_left'
        elif dx <= 120:
            mode = 'single_right'
        else:
            mode = 'split'
        if mode == 'side' and not seg:
            raise ValueError('beat %d mode side tanpa seg' % i)
        if mode != 'side' and seg:
            raise ValueError('beat %d mode %s tapi seg=%r; pakai mode side'
                             % (i, mode, seg))
        if mode == 'single_left':
            dx = dx if dx >= 840 else float(W)
        elif mode == 'single_right':
            dx = dx if dx <= 120 else 0.0
        dx = max(0.0, min(float(W), dx))
        pose = {}
        for side_i, (ck, zk, pw) in enumerate(
                (('cL', 'zL', dx), ('cR', 'zR', W - dx))):
            z = float(b.get(zk, 1500))
            c = tuple(float(v) for v in b.get(ck, (IW / 2, IH / 2)))
            if pw >= 40:      # panel terlihat: cap+clamp statis ala v14
                z = min(z, pw * IH / CH * 0.99, IW * 0.96)
                zh = z * CH / pw
                c = (_soft_clamp(c[0], z / 2, IW - z / 2),
                     _soft_clamp(c[1], zh / 2, IH - zh / 2))
            pose[ck], pose[zk] = c, z
        return dict(t0=float(b['t0']), t1=float(b['t1']), mode=mode, dx=dx,
                    seg=seg, line=int(b.get('line', i)),
                    popup_t0=b.get('popup_t0'),
                    transition=b.get('transition', 'iris'),
                    iris_center=tuple(b.get('iris_center', (0.5, 0.5))),
                    **pose)

    def _merged_side_spans(self):
        """Seg sama di beat berurutan = satu rentang u (tanpa replay/reset)."""
        spans = {}
        i = 0
        while i < len(self.beats):
            seg = self.beats[i]['seg']
            if not seg:
                i += 1
                continue
            j = i
            while j + 1 < len(self.beats) and self.beats[j + 1]['seg'] == seg:
                j += 1
            for k in range(i, j + 1):
                spans[k] = (self.beats[i]['t0'], self.beats[j]['t1'])
            i = j + 1
        return spans

    @staticmethod
    def _pose_key(b):
        return (b['mode'], b['dx'], b['cL'], b['cR'], b['zL'], b['zR'], b['seg'])

    def _plan_transitions(self):
        """Jendela per batas beat. Dilewati bila pose+seg identik (tidak ada
        yang perlu di-cut; teks tetap berganti seketika di batas)."""
        out = {}
        for i in range(1, len(self.beats)):
            a, b = self.beats[i - 1], self.beats[i]
            if self._pose_key(a) == self._pose_key(b):
                continue
            # beat sangat pendek: jendela menyusut agar hold tetap ada
            dur = min(self.transition_s,
                      0.8 * min(a['t1'] - a['t0'], b['t1'] - b['t0']))
            bound = b['t0']
            out[i] = dict(bound=bound, t_start=bound - dur / 2,
                          t_end=bound + dur / 2, dur=dur,
                          kind=b['transition'] or 'iris')
        return out

    # ---------- pencarian beat / transisi ----------
    def beat_at(self, t):
        i = bisect_right(self._starts, t) - 1
        return max(0, min(len(self.beats) - 1, i))

    def _transition_at(self, t):
        i = self.beat_at(t)
        for cand in (i, i + 1):       # jendela menstraddle batas cand
            tr = self.transitions.get(cand)
            if tr and tr['t_start'] <= t < tr['t_end']:
                return cand, tr
        return None, None

    def _side_u(self, beat_idx, t):
        t0, t1 = self._side_spans[beat_idx]
        return lerp(0.02, 0.98, clamp01((t - t0) / max(1e-9, t1 - t0)))

    def _pose(self, b, t):
        layers = [(b['seg'], 1.0, self._side_u(b['index'], t), 1.0, 0.5, 0.5)] \
            if b['seg'] else []
        return dict(dx=b['dx'], cL=b['cL'], cR=b['cR'], zL=b['zL'],
                    zR=b['zR'], seg=b['seg'], mode=b['mode'],
                    side_layers=layers)

    # ---------- cam_at ----------
    def cam_at(self, t):
        t = float(t)
        i = self.beat_at(t)
        beat = self.beats[i]
        tr_i, tr = self._transition_at(t)
        pose = self._pose(beat, t)          # konstan selama beat, titik.
        st = dict(pose)
        st['beat_index'] = i
        st['popup_t0'] = beat['popup_t0'] if beat['popup_t0'] is not None \
            else beat['t0'] + self.transition_s / 2 + 0.05
        if tr is None:
            st.update(phase='hold', jeda=False, in_transition=False,
                      transition_u=None, transition_alpha=0.0,
                      transition_kind=None, cam_from=None, cam_to=None,
                      text_from=beat['line'], text_to=beat['line'],
                      text_mix=1.0,
                      iris=dict(active=False, u=None, radius_frac=0.0,
                                radius_px=0.0, cover_alpha=0.0,
                                center=beat['iris_center'],
                                from_beat=None, to_beat=None))
        else:
            a, b = self.beats[tr_i - 1], self.beats[tr_i]
            u = clamp01((t - tr['t_start']) / tr['dur'])
            alpha = sss(u)
            # side_layers crossfade HANYA di jendela ini; di luar alpha penuh
            layers = []
            if a['seg'] and a['seg'] == b['seg']:
                layers = [(a['seg'], 1.0, self._side_u(tr_i, t), 1.0, 0.5, 0.5)]
            else:
                if a['seg'] and alpha < 0.999:
                    layers.append((a['seg'], 1.0 - alpha,
                                   self._side_u(tr_i - 1, t), 1.0, 0.5, 0.5))
                if b['seg'] and alpha > 0.001:
                    layers.append((b['seg'], alpha,
                                   self._side_u(tr_i, t), 1.0, 0.5, 0.5))
            st['side_layers'] = layers
            st['seg'] = max(layers, key=lambda L: L[1])[0] if layers else None
            center = b['iris_center']
            st.update(phase='transition', jeda=False, in_transition=True,
                      transition_u=u, transition_alpha=alpha,
                      transition_kind=tr['kind'],
                      cam_from=self._pose(a, t), cam_to=self._pose(b, t),
                      text_from=a['line'], text_to=b['line'],
                      text_mix=alpha,
                      iris=dict(active=True, u=u, radius_frac=alpha,
                                radius_px=alpha * math.hypot(W, H) / 2 * 1.05,
                                cover_alpha=math.sin(math.pi * u),
                                center=center,
                                from_beat=tr_i - 1, to_beat=tr_i))
        st['side'] = max([L[1] for L in st['side_layers']], default=0.0)
        st['label_alpha'] = tuple(clamp01((1180 - st[k]) / 260)
                                  for k in ('zL', 'zR'))
        st['divider_alpha'] = (1.0 - clamp01(
            sum(L[1] for L in st['side_layers']))) \
            if 30 < st['dx'] < W - 30 else 0.0
        return st

    # ---------- metrik ----------
    def metrics(self, fps=FPS):
        """% transisi/hold (analitik dari jendela) + delta kamera per frame
        tersampel. Delta di luar jendela transisi wajib tepat 0."""
        total = self.total_s
        # union jendela (jaga-jaga tumpang tindih beat pendek)
        wins = sorted((tr['t_start'], tr['t_end'])
                      for tr in self.transitions.values())
        trans_s, cur = 0.0, None
        for s, e in wins:
            s, e = max(0.0, s), min(total, e)
            if cur is None or s > cur[1]:
                if cur:
                    trans_s += cur[1] - cur[0]
                cur = [s, e]
            else:
                cur[1] = max(cur[1], e)
        if cur:
            trans_s += cur[1] - cur[0]
        durs = sorted(b['t1'] - b['t0'] for b in self.beats)
        n = len(durs)
        modes = {}
        for b in self.beats:
            modes[b['mode']] = modes.get(b['mode'], 0) + 1
        side_s = sum(b['t1'] - b['t0'] for b in self.beats if b['seg'])
        # delta tersampel per frame
        max_out = max_in = max_side_step = 0.0
        prev = prev_t = None
        frames = int(round(total * fps))
        for f in range(frames + 1):
            t = f / fps
            c = self.cam_at(t)
            if prev is not None:
                d = max(abs(c['dx'] - prev['dx']),
                        math.hypot(c['cL'][0] - prev['cL'][0],
                                   c['cL'][1] - prev['cL'][1]),
                        math.hypot(c['cR'][0] - prev['cR'][0],
                                   c['cR'][1] - prev['cR'][1]),
                        abs(math.log(c['zL'] / prev['zL'])) * 1000,
                        abs(math.log(c['zR'] / prev['zR'])) * 1000)
                # pasangan frame di luar transisi = kedua ujung hold dan
                # intervalnya tidak menyeberangi batas beat
                both_hold = not c['in_transition'] and not prev['in_transition']
                same_beat = c['beat_index'] == prev['beat_index']
                if both_hold and same_beat:
                    max_out = max(max_out, d)
                else:
                    max_in = max(max_in, d)
                max_side_step = max(max_side_step,
                                    abs(c['side'] - prev['side']))
            prev, prev_t = c, t
        return dict(
            beats=n, total_s=round(total, 3),
            beat_median_s=round(durs[n // 2] if n % 2 else
                                (durs[n // 2 - 1] + durs[n // 2]) / 2, 3),
            beat_min_s=round(durs[0], 3), beat_max_s=round(durs[-1], 3),
            modes=modes,
            side_pct=round(100 * side_s / total, 2),
            transitions=len(self.transitions),
            transition_each_s=self.transition_s,
            transition_total_s=round(trans_s, 3),
            transition_pct=round(100 * trans_s / total, 3),
            hold_pct=round(100 * (1 - trans_s / total), 3),
            max_cam_delta_outside_transition=max_out,
            max_cam_delta_inside_transition=round(max_in, 3),
            max_side_alpha_step_per_frame=round(max_side_step, 4),
            fps=fps, frames_sampled=frames + 1,
            checks=dict(
                transition_pct_le_18=100 * trans_s / total <= 18.0,
                transition_each_0p3_0p5=0.3 <= self.transition_s <= 0.5,
                delta_outside_is_zero=max_out == 0.0,
                hold_is_majority=trans_s / total < 0.5))


# ---------------------------------------------------------------------------
def dummy_beatplan(n_beats=72, total_s=481.8, seed=16):
    """Beatplan dummy deterministik untuk uji: 72 beat / 481,8 dtk,
    campuran split/single/side mirip target v16 (side ~25%, single >=3)."""
    import random
    rng = random.Random(seed)
    weights = [rng.uniform(0.55, 1.6) for _ in range(n_beats)]
    scale = total_s / sum(weights)
    beats, t = [], 0.0
    centers = [(700, 700), (1010, 1000), (900, 675), (620, 760),
               (1400, 860), (1010, 1075), (745, 985), (905, 545)]
    for i in range(n_beats):
        dur = weights[i] * scale if i < n_beats - 1 else total_s - t
        # pola mode: side tiap ~4 beat, single di hook/establishing/vonis
        if i in (0, 1, n_beats - 2, n_beats - 1):
            mode = 'single_left' if i % 2 == 0 else 'single_right'
        elif i % 4 == 3:
            mode = 'side'
        elif i % 11 == 5:
            mode = 'single_right' if i % 22 == 5 else 'single_left'
        else:
            mode = 'split'
        cL = centers[i % len(centers)]
        cR = centers[(i * 3 + 1) % len(centers)]
        beats.append(dict(
            t0=round(t, 6), t1=round(t + dur, 6), mode=mode,
            dx={'split': 480, 'side': 480, 'single_left': 960,
                'single_right': 0}[mode],
            cL=cL, cR=cR,
            zL=850 + (i * 137) % 800, zR=800 + (i * 211) % 850,
            seg='dummy-side-%02d' % i if mode == 'side' else None,
            line=i // 2))
        t += dur
    beats[-1]['t1'] = total_s
    return beats


if __name__ == '__main__':
    import json
    cam = CameraV16(dummy_beatplan())
    m = cam.metrics()
    print(json.dumps(m, indent=2))
    # invarian keras: pose identik di semua titik hold satu beat
    for b in cam.beats:
        mid = (b['t0'] + b['t1']) / 2
        a, c = cam.cam_at(b['t0'] + 0.21), cam.cam_at(mid)
        assert (a['dx'], a['cL'], a['cR'], a['zL'], a['zR']) == \
               (c['dx'], c['cL'], c['cR'], c['zL'], c['zR']), b['index']
        if b['seg']:
            assert c['side'] == 1.0 and c['side_layers'][0][1] == 1.0
            assert c['side_layers'][0][3] == 1.0     # scale konstan
        if b['mode'] == 'single_left':
            assert c['dx'] >= 840
        if b['mode'] == 'single_right':
            assert c['dx'] <= 120
    assert m['max_cam_delta_outside_transition'] == 0.0
    assert m['transition_pct'] <= 18.0
    print('OK: hold diam persis, delta luar transisi = 0, '
          'transisi %.3f%% runtime' % m['transition_pct'])
