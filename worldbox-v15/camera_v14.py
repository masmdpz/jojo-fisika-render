#!/usr/bin/env python3
"""Kamera WorldBox Owo v14 — transisi smooth tanpa jedat (swarm 4).

Drop-in pengganti blok kamera v13 (SHOTS/shot_state/cam_at/_blend_cam/
side_frame-u) di render_v13.py. Antarmuka sengaja sama: cam_at(t) -> dict
dx,cL,cR,zL,zR,side,seg, DITAMBAH field baru untuk renderer v14:

  side_layers : [(seg, alpha, u, scale, ox, oy), ...]  # 0..2 layer, u monoton
  text_from/text_to/text_mix : crossfade pill+subtitle di jeda (bukan cut)
  label_alpha : (aL, aR) 0..1 kontinu dari zw (bukan gate biner zw<1050)
  divider_alpha : 0..1 kontinu (bukan hilang di side>=0.6)
  popup_t0    : waktu popup/card baris aktif boleh mulai (kamera sudah settle)
  jeda        : True saat di jeda yang disengaja (kecepatan ~drift saja)
  phase       : 'hold'|'zoom_out+slide+pan'|'jeda'|'zoom_in'

Perbaikan inti vs v13 (lihat ../swarm4-transisi.md untuk angka diagnosis):
1. Drift hold = fungsi t absolut yang SAMA di hold dan blend. v13: hold
   sin((t-BOUNDS[i])*0.11), blend sin(t*0.11) -> lompat s.d. 30,8 px layar
   di 64 batas transisi. Di sini diskontinuitas posisi = 0 by construction.
2. Jeda digeser menstraddle batas narasi: pan tiba di bound-0,35, jeda
   bound-0,35..+0,55 (pill/subtitle/side crossfade di sini, kamera nyaris
   diam), zoom-in bound+0,30..+post. v13: semua fase puncak di sekitar
   batas, teks ganti seketika di tengah gerak maksimum, jeda tidak ada.
3. Durasi transisi adaptif jarak (slide/pan/log-zoom) memakai slack baris
   sebelumnya, hold murni >=1,4 dtk dijaga. v13: TRANS tetap 7,6 dtk untuk
   pan 18..737 dunia -> puncak pan/slide/zoom jauh di atas nyaman.
4. Zoom dua tahap log: za -> z_transit (zoom out) -> zb (zoom in), jeda di
   antaranya. Tanpa bump sin dan tanpa plateau cap: cap diterapkan sebagai
   soft-min C-infinity, target shot di-cap 0,96x cap sejak awal.
5. Center di-soft-clamp (bukan clamp keras di panel()) -> tidak ada kink
   turunan saat clamp lepas/masuk.
6. Side-scene: u dikunci jendela seg pemiliknya, monoton maju melewati
   batas baris (v13: u jatuh 1,0->0,06 pada alpha=1, replay mundur 1,8 dtk);
   S->S crossfade dua layer; match-move scale 1,14->1,0 (masuk) /
   1,0->1,14 (keluar) berorigin titik shot, searah zoom peta.
7. Semua gate biner jadi alpha kontinu: label, divider, (resampling panel
   ditetapkan BOX selalu oleh renderer — lihat catatan integrasi).
"""
import math

W, H, FPS = 960, 540, 24
IW, IH, CH = 1800, 1350, 418

# --- parameter terukur (target puncak kecepatan per frame @24fps) ---
MIN_HOLD = 1.4        # dtk hold murni minimum antar transisi
JEDA_PRE, JEDA_POST = 0.35, 0.55   # jeda: bound-0,35 .. bound+0,55
PEAK_DX = 6.2         # px/frame puncak slide (v13 maks 9,05)
PEAK_PAN_SCR = 4.6    # px layar/frame puncak pan (v13 p99 5,98, maks jump 30,8)
PEAK_LZ = 0.0105      # log-zoom/frame puncak (v13 maks 0,0202)
PRE_MIN, PRE_MAX = 3.8, 6.4
POST_MIN, POST_MAX = 2.6, 5.4  # post panjang hanya bila dlz besar & baris muat
SSS_PEAK = 1.875      # maks turunan smootherstep


def clamp01(x): return max(0.0, min(1.0, x))
def sss(x):
    x = clamp01(x); return x*x*x*(x*(x*6-15)+10)      # smootherstep C2
def lerp(a, b, u): return a+(b-a)*u
def phase(t, t0, t1): return sss((t-t0)/max(1e-9, t1-t0))

def soft_min(x, cap, tau=18.0):
    """min(x,cap) mulus C-inf: tidak ada plateau/kink seperti min() v13."""
    d = (x-cap)/tau
    if d > 40: return cap
    if d < -40: return x
    return cap - tau*math.log1p(math.exp(-d)) if d > 0 else x - tau*math.log1p(math.exp(d))

def soft_clamp(x, lo, hi, tau=12.0):
    return -soft_min(-soft_min(x, hi, tau), -lo, tau)

def drift(t):
    """SATU-SATUNYA drift, fungsi t absolut, dipakai hold+blend+establishing."""
    return (math.sin(t*0.16)*26.0, math.cos(t*0.13)*16.0)  # v14 integrasi: drift lebih terasa, anti-freeze shot lebar


class CameraV14:
    def __init__(self, bounds, shots):
        """bounds: BOUNDS alignment (34). shots: SHOTS v13 [(foc,(x,y),zw,seg)]."""
        self.bounds, self.shots = bounds, shots
        self.states = [self._shot_state(i) for i in range(len(shots))]
        self.sched = self._schedule()   # per transisi i=1..32: dict pre/post/fase

    # ---------- state shot feasible sejak awal (tanpa clamp keras) ----------
    def _cap(self, pw): return pw*IH/CH*0.99
    def _shot_state(self, i):
        # v14 extended: (foc, ptL, ptR, zL, zR, dx, seg) dari shotplan swarm2
        foc, ptL, ptR, zL, zR, dx, seg = self.shots[i]
        zL = min(zL, self._cap(dx)*0.96, IW*0.96)
        zR = min(zR, self._cap(W-dx)*0.96, IW*0.96)
        def feas(pt, z, pw):
            zh = z*CH/max(40.0, pw)
            return (soft_clamp(pt[0], z/2, IW-z/2), soft_clamp(pt[1], zh/2, IH-zh/2))
        return dict(dx=dx, cL=feas(ptL, zL, dx), cR=feas(ptR, zR, W-dx), zL=zL, zR=zR,
                    side=1.0 if seg else 0.0, seg=seg, pt=ptL)

    # ---------- jadwal adaptif: durasi dari jarak, slack baris tetangga ----------
    def _schedule(self):
        sched, post_prev = {}, 0.0
        for i in range(1, len(self.shots)):
            a, b = self.states[i-1], self.states[i]
            ddx = abs(b['dx']-a['dx'])
            pan_scr = max(
                math.hypot(b[k][0]-a[k][0], b[k][1]-a[k][1]) *
                ((a['dx'] if s == 0 else W-a['dx'])/(a['zL'] if s == 0 else a['zR']))
                for s, k in ((0, 'cL'), (1, 'cR')))
            # dlz tahap NYATA (za->transit, transit->zb), bukan cuma za->zb:
            # transit 1,12x maks membuat tahap zoom-in lebih jauh dari dlz total
            dlz_out = dlz_in = 0.0
            for zk, pwa, pwb in (('zL', a['dx'], b['dx']), ('zR', W-a['dx'], W-b['dx'])):
                zt = min(max(a[zk], b[zk])*(1.12 if max(a[zk],b[zk])/min(a[zk],b[zk]) < 1.35 else 1.02), self._cap(min(pwa,pwb))*0.94)
                dlz_out = max(dlz_out, abs(math.log(zt/a[zk])))
                dlz_in = max(dlz_in, abs(math.log(zt/b[zk])))
            dlz = max(dlz_out, dlz_in)
            # durasi fase agar puncak <= target: dur = SSS_PEAK*jarak/(FPS*puncak)
            need_slide = SSS_PEAK*ddx/(FPS*PEAK_DX) if ddx else 0
            need_pan = SSS_PEAK*pan_scr/(FPS*PEAK_PAN_SCR) if pan_scr else 0
            # fase pre tumpang-tindih: slide mulai 6% pre, pan 14% pre,
            # keduanya selesai menjelang jeda -> pre dari kebutuhan terpanjang
            need_zout = SSS_PEAK*dlz_out/(FPS*PEAK_LZ)
            pre = max(PRE_MIN, need_slide/0.88, need_pan/0.80, need_zout+0.55)
            avail = (self.bounds[i]-self.bounds[i-1]) - post_prev - MIN_HOLD
            pre = min(pre, PRE_MAX, max(PRE_MIN, avail))
            post = max(POST_MIN, SSS_PEAK*dlz_in/(FPS*PEAK_LZ)+0.30)
            cap_post = min(POST_MAX, 0.45*(self.bounds[i+1]-self.bounds[i]))
            if i < len(self.shots)-1:  # sisakan ruang pre berikut + hold minimum
                cap_post = min(cap_post, (self.bounds[i+2]-self.bounds[i+1])
                               - PRE_MIN - MIN_HOLD)
            post = min(post, max(2.2, cap_post))
            post = max(2.2, post)
            sched[i] = dict(pre=round(pre, 3), post=round(post, 3),
                            ddx=ddx, pan_scr=round(pan_scr), dlz=round(dlz, 3))
            post_prev = post
        return sched

    def line_at(self, t):
        for i in range(len(self.shots)):
            if t < self.bounds[i+1]: return i
        return len(self.shots)-1

    def popup_t0(self, line):
        """Popup/card hanya sesudah zoom-in settle (v13: BOUNDS+2 di tengah zoom,
        3 baris di atas side-scene alpha~1)."""
        if line == 0: return self.bounds[0]+6.2
        return self.bounds[line]+self.sched[line]['post']+0.15

    # ---------- side-scene: u monoton per seg pemilik ----------
    def _side_u(self, owner_line, t):
        # v15: beat samping 70% awal baris, lalu kembali ke peta pixel
        # (18 tempat semua tampil, porsi animasi ~39% bukan 52,5%)
        b0,b1=self.bounds[owner_line],self.bounds[owner_line+1]
        t0, t1 = b0-0.35, b0+0.70*(b1-b0)+1.0
        return lerp(0.04, 0.96, clamp01((t-t0)/(t1-t0)))   # maju terus, tak replay
    def _side_env(self, owner_line, t):
        b0,b1=self.bounds[owner_line],self.bounds[owner_line+1]
        out0=b0+0.70*(b1-b0)
        return 1.0-sss((t-out0)/1.8)

    def _side_layers(self, i_from, i_to, t, fade_u):
        """fade_u: 0=penuh shot asal, 1=penuh shot tujuan (jendela jeda)."""
        layers = []
        for line, alpha in ((i_from, 1.0-fade_u), (i_to, fade_u)):
            seg = self.shots[line][6]
            if not seg or alpha <= 0.001: continue
            if layers and layers[-1][0] == seg: continue
            entering = (line == i_to)
            scale = lerp(1.14, 1.0, fade_u) if entering else lerp(1.0, 1.14, fade_u)
            pt = self.shots[line][1]
            layers.append((seg, clamp01(alpha*self._side_env(line,t)), self._side_u(line, t), scale,
                           min(0.8, max(0.2, pt[0]/IW)), min(0.8, max(0.2, pt[1]/IH))))
        return layers

    # ---------- cam_at ----------
    def cam_at(self, t):
        i = self.line_at(t)
        # transisi masuk ke shot i / keluar ke shot i+1
        for tr in (i, i+1):
            if 1 <= tr < len(self.shots):
                s = self.sched[tr]; bnd = self.bounds[tr]
                if bnd-s['pre'] <= t <= bnd+s['post']:
                    return self._blend(tr, t)
        return self._hold(i, t)

    def _decorate(self, st, t, line, phase_name, layers=None, text=None):
        dr = drift(t)
        st = dict(st)
        st['cL'] = (st['cL'][0]+dr[0], st['cL'][1]+dr[1])
        st['cR'] = (st['cR'][0]+dr[0], st['cR'][1]+dr[1])
        # soft-cap zoom + soft-clamp center terhadap panel saat ini (mulus)
        for zk, ck, pw in (('zL', 'cL', st['dx']), ('zR', 'cR', W-st['dx'])):
            st[zk] = soft_min(st[zk], self._cap(pw))
            zh = st[zk]*CH/max(40.0, pw)
            st[ck] = (soft_clamp(st[ck][0], st[zk]/2, IW-st[zk]/2),
                      soft_clamp(st[ck][1], zh/2, IH-zh/2))
        if layers is None:
            seg = self.shots[line][6]
            layers = self._side_layers(line, line, t, 1.0) if seg else []
        st['side_layers'] = layers
        st['side'] = max([a for _, a, *_ in layers], default=0.0)
        st['seg'] = max(layers, key=lambda L: L[1])[0] if layers else None
        st['label_alpha'] = tuple(clamp01((1180-st[k])/260) for k in ('zL', 'zR'))
        st['divider_alpha'] = 1.0-sss((st['side']-0.15)/0.7)
        st['popup_t0'] = self.popup_t0(line)
        st['phase'] = phase_name
        st['jeda'] = phase_name == 'jeda'
        st['text_from'], st['text_to'], st['text_mix'] = text or (line, line, 1.0)
        return st

    def _hold(self, i, t):
        st = dict(self.states[i])
        if i == 0 and t < 6.0:   # establishing: zoom log sss, drift sama
            u = sss(t/6.0)
            z = math.exp(lerp(math.log(1180), math.log(st['zL']), u))
            st['zL'] = st['zR'] = z
        return self._decorate(st, t, i, 'hold')

    def _blend(self, tr, t):
        a, b = self.states[tr-1], self.states[tr]
        s = self.sched[tr]; bnd = self.bounds[tr]
        pre, post = s['pre'], s['post']
        # jendela fase (detik absolut); urutan mulai: zoom-out -> slide -> pan
        # -> jeda (menstraddle batas) -> zoom-in; tumpang-tindih 40-70%
        w_zoomout = (bnd-pre, bnd-JEDA_PRE-0.20)
        w_slide = (bnd-pre*0.94, bnd-JEDA_PRE-0.30)
        w_pan = (bnd-pre*0.86, bnd-JEDA_PRE)
        w_side = (bnd-0.35, bnd+1.45)  # 1,8 dtk, puncak alpha 0,043/frame
        w_zoomin = (bnd+0.30, bnd+post)
        u_slide, u_pan = phase(t, *w_slide), phase(t, *w_pan)
        u_side = phase(t, *w_side)
        def zoom(za, zb, pwa, pwb):
            pw_mid = lerp(pwa, pwb, 0.5)
            zt = min(max(za, zb)*(1.12 if max(za,zb)/min(za,zb) < 1.35 else 1.02), self._cap(min(pwa,pwb))*0.94)
            if t <= bnd+0.30:   # tahap 1: zoom out ke transit, lalu jeda
                return math.exp(lerp(math.log(za), math.log(zt), phase(t, *w_zoomout)))
            return math.exp(lerp(math.log(zt), math.log(zb), phase(t, *w_zoomin)))
        st = dict(
            dx=lerp(a['dx'], b['dx'], u_slide),
            cL=(lerp(a['cL'][0], b['cL'][0], u_pan), lerp(a['cL'][1], b['cL'][1], u_pan)),
            cR=(lerp(a['cR'][0], b['cR'][0], u_pan), lerp(a['cR'][1], b['cR'][1], u_pan)),
            zL=zoom(a['zL'], b['zL'], a['dx'], b['dx']),
            zR=zoom(a['zR'], b['zR'], W-a['dx'], W-b['dx']))
        if t < bnd-JEDA_PRE: name = 'zoom_out+slide+pan'
        elif t <= bnd+JEDA_POST: name = 'jeda'
        else: name = 'zoom_in'
        layers = self._side_layers(tr-1, tr, t, u_side)
        text = (tr-1, tr, phase(t, bnd-0.05, bnd+0.45))
        line = tr if t >= bnd else tr-1
        return self._decorate(st, t, line, name, layers, text)


def composite_split(im_left, im_right, dx_float):
    """Tempel dua panel dengan pemisah subpixel (pengganti dx=int() v13).
    Panel dirender selebar ceil/floor; kolom tepi di-blend alpha=frac.
    Renderer: render panel kiri lebar ceil(dx), kanan W-floor(dx), skala
    dihitung dari lebar float agar isi tidak melangkah saat int berubah."""
    from PIL import Image
    dx = max(0.0, min(float(W), dx_float))
    base = Image.new('RGB', (W, im_left.height))
    base.paste(im_left.crop((0, 0, int(math.ceil(dx)), im_left.height)), (0, 0))
    x0 = int(math.floor(dx))
    base.paste(im_right.crop((0, 0, W-x0, im_right.height)), (x0, 0))
    frac = dx-x0
    if 0 < x0 < W and frac > 0.001:   # 1 kolom blend = gerak subpixel terbaca
        col_l = im_left.crop((x0, 0, x0+1, im_left.height))
        col_r = im_right.crop((0, 0, 1, im_right.height))
        base.paste(Image.blend(col_r, col_l, frac), (x0, 0))
    return base
