"""Swarm6 v14: penempatan irigasi/sawah + agen anti-tumpuk berwarna.

Drop-in untuk renderer v13 (tidak mengubah v13). Integrasi di v14:
1. Ganti blok sawah lama (980,665, 5x4 plot 84x50, hanya 5/20 lolos
   footprint karena jalan memotong grid + node V3 di dalam grid) dengan
   SAWAH_RECTS di bawah (20/20 lolos footprint v13: elev>0.09, sungai>=27,
   jalan>=13). SAWAH node -> (1226,430); ujung jalan v1-sawah -> gerbang
   barat (1012,430), sawah-v3 mulai gerbang timur (1436,430).
2. Ladang: (1150,430) lama tertimpa blok sawah baru -> pindah ke
   LADANG_IRIGASI (1180,540) persis selatan sawah; ladang SE lama
   (1280,930) tidak pernah lolos footprint -> (1230,680). (300,520) tetap.
3. Gambar urutan: terrain -> sungai -> sawah/ladang -> draw_irrigation()
   (kanan th>=3) -> hutan/rumah/gedung -> jalan. Tambahkan eksklusi
   saluran+ladang untuk pohon/bangunan: footprint_violations() v13 hanya
   menolak building/house di field; pohon ('tree') TIDAK ditolak di field.
   Tambahkan: if kind in ('tree','building','house') and overlap field ->
   'ladang/sawah'; dan rect berjarak <10 dari CANAL_DENSE -> 'saluran'.
4. Agen: make_agents_v14(ROAD_PTS, ROAD_CUM) menggantikan make_agents();
   agent_pos_v14(a,t,yf,ROAD_PTS,ROAD_CUM); draw_person_v14(d,X,Y,sc,a,t)
   menggantikan draw_person(...,ROLE_COL[role],...). Gambar agen urut Y
   (y-sort). Figuran panel (antre ekstra/konstruksi) pakai extra_agents()
   supaya ikut QA + palet bervariasi, jangan grid warna tunggal lagi.
Truk tidak disentuh: flip horizontal + 6 rute kanan tetap.
"""
import math, random

# ---------------- geografi sawah & irigasi ----------------
SAWAH_NODE = (1226, 430)
SAWAH_RECTS = [(1020 + i * 84, 330 + j * 52, 1096 + i * 84, 374 + j * 52)
               for j in range(4) for i in range(5)]          # 20 plot 76x44
LADANG_IRIGASI = (1180, 540, 1350, 620)
LADANG_LAIN = [(300, 520, 450, 600), (1230, 680, 1400, 760)]
# Bendungan/intake di sungai (titik RIVER_P terdekat (567,560), jarak 6.7)
INTAKE = (560, 560)
CANAL_MAIN = [INTAKE, (720, 520), (880, 470), (1012, 430)]   # 0 persilangan jalan
CANAL_HEADER = [(1012, 326), (1012, 534)]                    # tepi barat blok
# Lateral persis di celah pematang antar-baris (bukan memotong petak):
CANAL_LATERALS = [[(1012, y), (1436, y)] for y in (326, 378, 430, 482, 534)]
CANAL_BRANCH = [(1265, 534), (1265, 548)]                    # ke ladang selatan
CANAL_ALL = [CANAL_MAIN, CANAL_HEADER, CANAL_BRANCH] + CANAL_LATERALS
# Pintu air tiap petak: di lateral atas petak, x tengah petak
GATES = [((r[0] + r[2]) // 2, r[1] - 4) for r in SAWAH_RECTS]

def _dense(pts, step=4):
    out = []
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1])
        n = max(1, int(d / step))
        for j in range(n):
            out.append((pts[i][0] + (pts[i+1][0]-pts[i][0]) * j / n,
                        pts[i][1] + (pts[i+1][1]-pts[i][1]) * j / n))
    out.append(pts[-1]); return out

CANAL_DENSE = [p for line in CANAL_ALL for p in _dense(line)]

def draw_sawah_block(d, side, year, place_fn=None):
    """20 petak; kanan th>=3 berair dari pintu (strip biru di tepi atas tiap
    petak + hijau subur), kiri th>=3 kering. Bukan checker biru acak v13."""
    dry = side == 0 and year >= 3
    wet = side == 1 and year >= 3
    for idx, (x, y, x1, y1) in enumerate(SAWAH_RECTS):
        if place_fn and not place_fn('sawah', (x, y, x1, y1), side, year, 'field', search=0):
            continue
        i, j = idx % 5, idx // 5
        if dry: c = (196, 178, 105) if (i + j) % 2 else (172, 160, 92)
        elif wet: c = (104, 186, 86) if (i + j) % 2 else (84, 168, 74)
        else: c = (126, 196, 92) if (i + j) % 2 else (98, 176, 80)
        d.rectangle([x, y, x1, y1], fill=c, outline=(96, 140, 72), width=4)
        for b in range(3):
            d.rectangle([x+3, y+3+b*14, x1-3, y+16+b*14],
                        fill=tuple(min(255, int(v*(0.90+0.08*b))) for v in c))
        if wet:  # air masuk dari pintu di lateral atas -> strip genangan
            d.rectangle([x+4, y+4, x1-4, y+11], fill=(140, 205, 220))
            gx = (x + x1) // 2
            d.rectangle([gx-3, y-4, gx+3, y+5], fill=(90, 170, 215))
        sr = random.Random(i * 17 + j * 31 + side)
        for gy in range(y+14, y1-4, 7):
            for gx in range(x+7, x1-5, 7):
                px, py = gx + sr.uniform(-2, 2), gy + sr.uniform(-2, 2)
                d.rectangle([px-2, py-5, px, py], fill=(52, 128, 58))  # v23 petak
                d.rectangle([px+1, py-5, px+3, py], fill=(86, 168, 76))

def _canal_line(d, pts, w=7):
    # v23 kanal pixel keras: stempel kotak grid 5px, pita diskret
    # tanggul/air/kilau (v22 d.line joint='curve' mulus seperti sungai lama)
    from pixel_hard_v23 import stepped_line
    stepped_line(d, pts, (146, 128, 92), w + 5)    # tanggul tanah
    stepped_line(d, pts, (70, 150, 205), w)        # air
    stepped_line(d, pts, (150, 215, 240), max(2, w - 4))  # kilau inti

def draw_irrigation(d, side, year):
    """Bendungan di sungai -> saluran utama -> header barat -> lateral di
    pematang -> pintu tiap petak + cabang ladang. Kanan th>=3 saja."""
    if not (side == 1 and year >= 3):
        return
    _canal_line(d, CANAL_MAIN, 8)
    _canal_line(d, CANAL_HEADER, 7)
    for lat in CANAL_LATERALS:
        _canal_line(d, lat, 6)
    _canal_line(d, CANAL_BRANCH, 6)
    # alur ladang dari cabang: 3 parit sejajar masuk ladang selatan
    lx0, ly0, lx1, ly1 = LADANG_IRIGASI
    for fx in (1210, 1265, 1320):
        _canal_line(d, [(fx, ly0), (fx, ly1-6)], 4)
    d.line([(lx0+8, ly0+4), (lx1-8, ly0+4)], fill=(70, 150, 205), width=5)
    # pintu air: kotak beton kecil di tiap gate
    for gx, gy in GATES:
        d.rectangle([gx-5, gy-4, gx+5, gy+4], fill=(196, 198, 200), outline=(110, 112, 116))
        d.rectangle([gx-2, gy-2, gx+2, gy+2], fill=(70, 150, 205))
    # bendungan: weir beton melintang sungai + rumah pintu + genangan hulu
    x, y = INTAKE
    from pixel_hard_v23 import stepped_line as _sl, stepped_roof as _sr
    _sl(d, [(x-26, y+30), (x+30, y-34)], (178, 182, 188), 13)  # v23 bendungan tangga
    _sl(d, [(x-26, y+30), (x+30, y-34)], (214, 218, 222), 6)
    for k in range(-2, 3):  # pilar pintu
        px, py = x + k*11, y - k*12
        d.rectangle([px-3, py-8, px+3, py+8], fill=(120, 124, 132), outline=(80, 84, 92))
    d.rectangle([x+16, y-52, x+44, y-30], fill=(238, 232, 214), outline=(110, 90, 64), width=2)
    _sr(d, x+30, y-52, 17, 14, (180, 70, 55), row=4)  # v23 atap rumah pintu tangga
    d.rectangle([x+26, y-44, x+34, y-30], fill=(96, 62, 38))

def draw_irrigation_flow(d, X, Y, sc, t):
    """Overlay panel: kilau air mengalir bendungan->petak (anti-freeze)."""
    for line in CANAL_ALL:
        pts = _dense(line, 26)
        for k, (px, py) in enumerate(pts):
            ph = (t * 0.45 - k * 0.16) % 1.0
            if ph > 0.4:
                continue
            a = int(190 * math.sin(math.pi * ph / 0.4))
            r = max(2, 5 * sc)
            d.ellipse([X(px)-r, Y(py)-r*0.5, X(px)+r, Y(py)+r*0.5],
                      fill=(235, 250, 255, a))

# ---------------- palet agen: peran terbaca, individu bervariasi ----------------
SKIN = [(245,205,165),(232,188,148),(214,168,126),(192,144,104),(168,120,86),(140,98,70)]
HAIR = [(30,24,20),(52,38,28),(84,58,36),(120,88,52),(70,70,74),(150,150,152)]
PANTS = [(48,48,72),(70,58,46),(52,72,58),(96,74,52),(60,60,66),(110,96,78)]
# Keluarga warna per peran (hue peran dipertahankan, shade individu beda):
SHIRT = {
 'petani':    [(70,150,60),(92,168,72),(58,132,70),(120,170,80),(84,140,52),(66,156,96)],
 'pedagang':  [(230,140,50),(222,104,62),(238,170,66),(210,124,44),(232,152,96),(198,96,54)],
 'anak':      [(60,140,230),(84,168,238),(52,120,210),(110,180,240),(70,150,200),(96,132,232)],
 'pekerja':   [(240,200,60),(238,168,48),(226,214,84),(240,184,70),(214,190,60),(248,210,110)],
 'nelayan':   [(50,170,190),(62,188,200),(44,150,176),(80,196,186),(56,164,164),(72,178,214)],
 'warga':     [(200,90,90),(176,104,132),(150,120,190),(104,160,140),(214,150,96),(132,140,180),(188,120,84),(116,172,104)],
 'antre':     [(150,110,200),(138,126,186),(164,132,196),(128,110,172),(156,118,168),(142,138,200)],
 'konstruksi':[(255,130,30),(248,150,44),(240,116,36),(252,168,60)],
}
HAT = {'petani': 'caping', 'pekerja': 'helmet', 'konstruksi': 'helmet',
       'nelayan': 'bucket', 'anak': 'backpack', 'pedagang': 'basket'}

def _look(rng, role):
    return dict(skin=rng.choice(SKIN), hair=rng.choice(HAIR),
                shirt=rng.choice(SHIRT[role]), pants=rng.choice(PANTS),
                hair_style=rng.randrange(3),
                scale=0.72 if role == 'anak' else rng.uniform(0.92, 1.08))

# ---------------- agen: siklus jalan berfase rata + slot jangkar ----------------
# Siklus tertutup (road_idx, reverse): fase terstratifikasi + kecepatan sama
# per siklus => jarak antar-agen se-siklus konstan selamanya (anti-tumpuk
# struktural, bukan berharap random). Lane tegak lurus arah jalan.
CYCLES = {
 'besar':   ([(0,0),(1,0),(2,0),(3,0),(4,0),(5,1)], 5.0),    # town-v4-v1-sekolah-v2-v3
 'pabrik':  ([(6,0),(7,1),(5,1)], 0.0),                     # town-pabrik-v3
 'sawah':   ([(8,0),(8,1),(1,1),(12,0),(5,0),(9,1),(9,0),(5,1),(0,0),(1,0)], -5.0),  # v14 integrasi: semua ruas jalan, tanpa lompat melintasi sawah
 'pelabuhan':([(10,0),(10,1)], 5.0),                         # spur town-port (2 agen saja)
}
# peran -> siklus tujuan: anak lewat sekolah, petani ke sawah, pekerja ke
# pabrik, pedagang town/pasar, nelayan pelabuhan, warga siklus besar.
ROAD_PLAN = [('besar','warga',8),('besar','anak',6),('besar','pedagang',4),
             ('pabrik','pekerja',6),('sawah','petani',6),('sawah','pedagang',2),
             ('pelabuhan','nelayan',2),('besar','warga',4)]   # 38 pejalan/pulau
NODES = {'town':(1010,1075),'v1':(620,760),'v2':(905,545),'v3':(1400,860),
         'v4':(745,985),'school':(700,665),'market':(1010,1035),
         'factory':(1360,1010),'port':(1010,1165)}

def _cycle_pts(segs, road_pts):
    pts = []
    for ri, rev in segs:
        p = list(reversed(road_pts[ri])) if rev else list(road_pts[ri])
        pts.extend(p[1:] if pts else p)
    return pts

def _cum(pts):
    c = [0.0]
    for i in range(len(pts)-1):
        c.append(c[-1] + math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]))
    return c

def _pos_loop(pts, cum, dist, lane):
    total = cum[-1]; d = dist % total
    i = 0
    while i < len(cum)-2 and cum[i+1] < d:
        i += 1
    seg = (cum[i+1]-cum[i]) or 1; u = (d-cum[i])/seg
    x = pts[i][0] + (pts[i+1][0]-pts[i][0])*u
    y = pts[i][1] + (pts[i+1][1]-pts[i][1])*u
    dx, dy = pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]
    L = math.hypot(dx, dy) or 1
    return x - dy/L*lane, y + dx/L*lane   # lane tegak lurus, tetap di jalan

def make_agents_v14(road_pts, road_cum=None):
    """96 agen/pulau. Slot jangkar berjarak >=16, jitter <=3.5 (tidak bisa
    bertemu); pejalan terstratifikasi per siklus."""
    agents = []
    cyc = {name: (_cycle_pts(segs, road_pts), lane) for name, (segs, lane) in CYCLES.items()}
    cyc_cum = {name: _cum(pts) for name, (pts, _) in cyc.items()}
    for side in (0, 1):
        rng = random.Random(1400 + side)
        # pejalan: kumpulkan per siklus dulu agar fase rata per siklus
        by_cyc = {}
        for cname, role, n in ROAD_PLAN:
            by_cyc.setdefault(cname, []).extend([role]*n)
        for cname, roles in by_cyc.items():
            pts, lane = cyc[cname]; total = cyc_cum[cname][-1]; n = len(roles)
            for k, role in enumerate(roles):
                agents.append(dict(side=side, kind='road', role=role, cycle=cname,
                    pts=pts, cum=cyc_cum[cname], lane=lane,
                    off=total*(k+0.5)/n, speed={'besar':19.0,'pabrik':16.5,'sawah':21.5,'pelabuhan':15.0}[cname], ph=rng.uniform(0, 6.28),
                    **_look(rng, role)))
        def anchor(kind, role, cx, cy, amp=3.0):
            agents.append(dict(side=side, kind=kind, role=role, cx=cx, cy=cy,
                amp=amp, ph=rng.uniform(0, 6.28), speed=rng.uniform(0.5, 0.9),
                **_look(rng, role)))
        # petani: 16 slot, satu per petak (baris petak beda-beda), jalan di
        # pematang bawah petaknya, rentang x terbatas di dalam petak
        for k in range(16):
            r = SAWAH_RECTS[(k*5) % 20] if k < 20 else SAWAH_RECTS[k-20]
            r = SAWAH_RECTS[[0,6,12,18,3,9,15,1,7,13,19,4,10,16,2,8][k]]
            anchor('sawah', 'petani', (r[0]+r[2])/2, r[3]-8, amp=22)
        for k in range(8):    # pedagang per lapak pasar (lapak spacing 34)
            anchor('market', 'pedagang', NODES['market'][0]-119+k*34, NODES['market'][1]+64)
        for k in range(6):    # nelayan dermaga spacing 22
            anchor('pier', 'nelayan', NODES['port'][0]+78+k*22, NODES['port'][1]-30)
        for k in range(8):    # anak di halaman sekolah, grid 4x2 spacing 20x18
            anchor('school', 'anak', NODES['school'][0]+52+(k % 4)*20,
                   NODES['school'][1]+28+(k//4)*18)
        for k in range(8):    # pekerja gerbang pabrik 2 baris spacing 20
            anchor('factory', 'pekerja', NODES['factory'][0]-70+(k % 4)*20 + (k//4)*10,
                   NODES['factory'][1]+36+(k//4)*18)
        for k in range(10):   # antre: kiri serpentine di balai V1 spacing 18;
            # kanan pembeli pasar baris TERPISAH (y+38) dari pedagang (y+64)
            if side == 0:
                anchor('queue', 'antre', NODES['v1'][0]-112+(k % 5)*18,
                       NODES['v1'][1]+28+(k//5)*18, amp=1.2)
            else:
                anchor('queue', 'warga', NODES['market'][0]+[-150,-132,-114,-96,-78,62,80,98,116,134][k],
                       NODES['market'][1]+38, amp=2.5)
    return agents

def extra_agents(side, yf, road_pts=None):
    """Figuran panel v13 (antre ekstra kiri, konstruksi kanan) sebagai agen
    berslot+berpalet, supaya masuk QA. Konstruksi butuh titik front aspal:
    pemanggil mengisi cx,cy dari ROAD_PTS seperti panel() v13."""
    rng = random.Random(7700 + side)
    out = []
    if side == 0 and yf >= 1:
        for i in range(int(6 + yf*2.2)):
            out.append(dict(side=side, kind='queue', role='antre',
                cx=NODES['v1'][0]-112+(i % 9)*16, cy=NODES['v1'][1]+72+(i//9)*18,
                amp=1.2, ph=i*1.3, speed=0.5, **_look(rng, 'antre')))
    return out

def agent_pos_v14(a, t, yf):
    if a['kind'] == 'road':
        te = t if a['side'] == 1 else (t if t < 230.3 else 230.3 + 0.55*(t-230.3))
        return _pos_loop(a['pts'], a['cum'], a['off'] + te*a['speed'], a['lane'])
    if a['kind'] == 'sawah':   # menyusuri pematang petaknya sendiri
        return (a['cx'] + math.sin(t*0.35 + a['ph'])*a['amp'],
                a['cy'] + math.sin(t*0.9 + a['ph'])*1.5)
    return (a['cx'] + math.sin(t*a['speed'] + a['ph'])*a['amp'],
            a['cy'] + math.cos(t*a['speed']*0.8 + a['ph'])*2.0)

def draw_person_v14(d, x, y, scale, a, t):
    """Karakter pixel: kulit/rambut/baju/celana per individu, aksesori peran
    (caping petani, helm pekerja, topi nelayan, ransel anak, keranjang
    pedagang), lengan ayun, anak lebih kecil."""
    s = max(0.16, scale * a.get('scale', 1.0))
    bob = 1 if math.sin(t*7 + a['ph']) > 0 else 0
    x, y = int(round(x)), int(round(y))
    hw = max(1, int(round(3.4*s))); hh = max(2, int(round(5.5*s)))
    col, skin, hair, pants = a['shirt'], a['skin'], a['hair'], a['pants']
    d.ellipse([x-hw-1, y+8*s, x+hw+2, y+11*s], fill=(20, 50, 30, 90))
    sw = int(round(math.sin(t*7 + a['ph'])*2.6*s)); lw = max(1, int(round(1.7*s)))
    d.rectangle([x-lw+sw, y+3*s-bob, x+sw, y+9*s], fill=pants)
    d.rectangle([x-sw, y+3*s-bob, x+lw-sw, y+9*s], fill=tuple(max(0, c-24) for c in pants))
    # lengan (kulit + lengan baju) berayun berlawanan kaki
    for sgn in (-1, 1):
        ax = x + sgn*(hw+1) - sgn*sw//2
        d.line([x+sgn*hw, y-5*s-bob, ax, y+1*s-bob], fill=col, width=max(1, int(2*s)))
        d.ellipse([ax-1, y+1*s-bob-1, ax+1, y+1*s-bob+1], fill=skin)
    d.rectangle([x-hw, y-6*s-bob, x+hw, y+3*s-bob], fill=col,
                outline=tuple(max(0, c-60) for c in col))
    d.line([x, y-6*s-bob, x, y+3*s-bob], fill=tuple(max(0, c-42) for c in col), width=1)
    if HAT.get(a['role']) == 'backpack':
        d.rectangle([x+hw-1, y-5*s-bob, x+hw+3*s, y+1*s-bob], fill=(226, 84, 64),
                    outline=(150, 48, 36))
    if HAT.get(a['role']) == 'basket':
        d.rectangle([x+hw+1, y-1*s-bob, x+hw+6*s, y+4*s-bob], fill=(196, 156, 92),
                    outline=(140, 104, 56))
    d.rectangle([x-hw, y-12*s-bob, x+hw, y-6*s-bob], fill=skin, outline=(90, 60, 40))
    hat = HAT.get(a['role'])
    if hat == 'caping':
        d.polygon([(x-hw-4*s, y-10*s-bob), (x+hw+4*s, y-10*s-bob), (x, y-16*s-bob)],
                  fill=(222, 196, 120), outline=(170, 144, 80))
    elif hat == 'helmet':
        d.rectangle([x-hw-1, y-13*s-bob, x+hw+1, y-10*s-bob], fill=(250, 208, 48),
                    outline=(190, 150, 24))
    elif hat == 'bucket':
        d.rectangle([x-hw-2*s, y-11*s-bob, x+hw+2*s, y-9*s-bob], fill=(64, 110, 140))
        d.rectangle([x-hw, y-14*s-bob, x+hw, y-11*s-bob], fill=(80, 132, 166))
    elif a.get('hair_style') == 0:
        d.rectangle([x-hw, y-12*s-bob, x+hw, y-10*s-bob], fill=hair)
    elif a.get('hair_style') == 1:
        d.rectangle([x-hw, y-12*s-bob, x+hw, y-9*s-bob], fill=hair)
        d.rectangle([x-hw, y-9*s-bob, x-hw+2, y-5*s-bob], fill=hair)
    else:
        d.rectangle([x-hw, y-12*s-bob, x+hw, y-11*s-bob], fill=hair)
