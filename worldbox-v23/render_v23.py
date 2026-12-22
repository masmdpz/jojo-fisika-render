# v22 PULAU YANG SAMA DUA UNIVERSE VERSI BANSOS WOWO VERSI INFRASTRUKTUR WIWI
"""WorldBox Owo v20 (dari render_v19.py; OUT v20-landscape,
bases-v20 bila lengkap fallback bases-v19, beatplan-v20 bila ada
fallback beatplan-v19, side search side3d-v20>v19>v19b>new,
audio audio-v19.wav). Basis v13: pixel detail mirip WorldBox (sprite per-pixel beroutline/shading, terrain bertekstur noise+buih pantai, TANPA downscale /3 posterize v12 dan tanpa vektor halus v11), truk flip horizontal, penempatan tervalidasi, kamera smooth. Dunia 360x270 tile/island (1800x1350px),
terrain gradasi, ukuran objek dibedakan, agen berperan di jalur valid,
truk multi-rute, kamera slide->pan->zoom->hold->zoomout kontinu,
ombak fade sedikit, badai tahun 8, popup berefek."""
import json, math, os, random, re, subprocess, sys, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W,H,FPS=960,540,24
IW,IH=1800,1350           # canvas dunia per pulau
GRID=(360,270)            # tile 5px -> skala 360 (mas minta 300-450)
ROOT=os.environ.get('V11_ROOT',os.path.expanduser('~/workspace/worldbox-owo'))
OUT=os.path.join(ROOT,'v23-landscape')  # v23 pixel keras
sys.path.insert(0,OUT)
def _bases_lengkap(d):
    return all(os.path.isfile(os.path.join(d,f'base-{s}-{y}.png'))
               for s in (0,1) for y in range(11))
# bases-v20 dipakai hanya bila lengkap 22 file; parsial (swarm lain
# masih jalan) -> fallback bases-v19 utuh, jangan campur tahun.
BASE_NAME='bases-v23'  # v23: gunung/bangunan/jalan/sungai pixel bertangga
BASE=os.path.join(OUT,BASE_NAME); os.makedirs(BASE,exist_ok=True); os.makedirs(OUT+'/stills',exist_ok=True)
AUDIO=os.path.join(OUT,'audio-v23.wav' if os.path.isfile(os.path.join(OUT,'audio-v23.wav')) else 'audio-v22.wav')  # mux parent; renderer video-saja
FONT=next((p for p in ['/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if os.path.exists(p)),'/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
FONT_R=FONT.replace('-Bold','-Regular')
_fc={}
def font(sz,bold=True):
    k=(sz,bold)
    if k not in _fc: _fc[k]=ImageFont.truetype(FONT if bold else FONT_R,sz)
    return _fc[k]
def clamp01(x): return max(0.0,min(1.0,x))
def ss(x): x=clamp01(x); return x*x*(3-2*x)
def sss(x): x=clamp01(x); return x*x*x*(x*(x*6-15)+10)  # smootherstep C2
def cos_ease(x): x=clamp01(x); return 0.5-0.5*math.cos(math.pi*x)
def lerp(a,b,u): return a+(b-a)*u
def ease_out_back(x):
    x=clamp01(x); c=1.70158; return 1+(c+1)*(x-1)**3+c*(x-1)**2

LINES=open(f'{OUT}/narasi-universe.txt').read().strip().split('\n')
_al=f'{OUT}/alignment-v16.json'
ALIGN=json.load(open(_al if os.path.exists(_al) else f'{ROOT}/v10-landscape/alignment.json'))
BOUNDS=ALIGN['line_bounds']; SENT=ALIGN['sentence_bounds']
import importlib as _il
def _mod_v20(nama_v20,nama_fallback):
    # modul v20 swarm lain bila sudah ada di OUT, selain itu fallback v19/v17/v14
    return _il.import_module(nama_v20 if os.path.isfile(os.path.join(OUT,nama_v20+'.py')) else nama_fallback)
_cam_mod=_mod_v20('camera_v20','camera_v17')
CameraV16=getattr(_cam_mod,'CameraV20',None) or _cam_mod.CameraV16
from side_pixel import pixel_grade
from pixel_hard_v23 import stepped_polygon, stepped_line, stepped_roof, hard_text, hard_palette, q as pq
import jalan_v23 as J23
import subtitle_v23 as SUB
import akhir_v23 as AKHIR
_SUB=SUB.load()
UMAP={r['line']:r for r in json.load(open(os.path.join(OUT,'universe_map_v23.json')))['baris']}
_ACC={0:(255,150,90),1:(100,220,150)}
def draw_side_universe_chip(im,universe,alpha=1.0):
    a=clamp01(alpha)
    if a<=0.02: return im
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov); y0,y1=64,98
    def _chip(cx,text,accent):
        f=font(19); tw=d.textlength(text,font=f); pw=tw+52
        d.rounded_rectangle([cx-pw/2,y0,cx+pw/2,y1],10,fill=(8,16,30,int(222*a)),outline=accent+(int(255*a),),width=2)
        d.ellipse([cx-pw/2+12,y0+11,cx-pw/2+24,y0+23],fill=accent+(int(255*a),))
        d.text((cx+13,(y0+y1)/2),text,font=f,fill=(255,255,255,int(255*a)),anchor='mm'); return pw
    if universe=='bansos': _chip(W/2,'VERSI BANSOS \u00b7 WOWO',_ACC[0])
    elif universe=='infrastruktur': _chip(W/2,'VERSI INFRASTRUKTUR \u00b7 WIWI',_ACC[1])
    elif universe in ('perbandingan','vonis'):
        pre='VONIS \u00b7 ' if universe=='vonis' else ''
        t0,t1=pre+'BANSOS \u00b7 WOWO','INFRASTRUKTUR \u00b7 WIWI'
        f=font(19); w0=d.textlength(t0,font=f)+52; w1=d.textlength(t1,font=f)+52
        _chip(W/2-(w0+w1+10)/2+w0/2,t0,_ACC[0]); _chip(W/2+(w0+w1+10)/2-w1/2,t1,_ACC[1])
    else: _chip(W/2,'PULAU YANG SAMA \u00b7 DUA VERSI',(255,210,80))
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
HUD=_mod_v20('hud_v20','hud_v19')
import universe_v22 as UNI
LAB=_mod_v20('labels_v20','labels_v19')
_ben=_mod_v20('bencana_v20','bencana_v14')
disaster_state,draw_flood_layer,draw_weather_layer,draw_aftermath_layer=(
    _ben.disaster_state,_ben.draw_flood_layer,_ben.draw_weather_layer,_ben.draw_aftermath_layer)
A14=_mod_v20('agents_irrigation_v20','agents_irrigation_v14')
TOTAL_S=BOUNDS[-1]  # alignment-v16 termasuk tail, 481,8 dtk
TOTAL_FRAMES=round(TOTAL_S*FPS)
LINE_YEAR=[0,0,0,0,0,0,1,1,1,2,2,2,3,3,3,4,4,5,5,5,6,6,7,7,8,8,9,9,10,10,10,10,10]
EXTRA=['SATU PULAU DUA UNIVERSE','KENALKAN OWO','DUA JANJI','BANSOS 75%','BANGUN JALAN 75%',
 'PESTA vs CANGKUL','TAHUN 1: BANSOS MENANG','HARGA NAIK DIAM-DIAM','PASAR IBU OWO',
 'ANTREAN MAKIN PANJANG','ASPAL PERTAMA','PETANI KE KOTA','TITIK BALIK','JEMBATAN & IRIGASI',
 'KAS MENIPIS','BANJIR TAHUN 4','BANTUAN TIGA ARAH','DUA KEHIDUPAN','ANGKA PERIODE PERTAMA',
 'BANDINGKAN LAGI','ANGKUTAN & PASAR','DUA ANAK, DUA JALAN','RUMAH MEMBAIK','BERLARI DI LUMPUR',
 'BADAI TAHUN 8','SESUDAH BADAI','KAS BANSOS MINUS','PASAR YANG HIDUP','OWO 17 TAHUN',
 'ANGKA AKHIR','SIAPA YANG MENANG?','PELAJARANNYA','PILIHANMU?']
SAT_L=[55,78,58,37,24,11,13,12,12,12,12]
SAT_R=[55,57,63,68,72,76,76,77,76,77,77]
def sat(side,yf):
    a=SAT_L if side==0 else SAT_R
    i=min(9,int(math.floor(yf))); return lerp(a[i],a[i+1],clamp01(yf-i))
def year_frac(t):
    """tahun sim kontinu dari timing baris"""
    li=line_at(t); y0=LINE_YEAR[li]
    y1=LINE_YEAR[min(32,li+1)]
    u=clamp01((t-BOUNDS[li])/(BOUNDS[li+1]-BOUNDS[li]))
    return lerp(y0,max(y0,y1),ss(u)*0.85)
def line_at(t):
    for i in range(33):
        if t<BOUNDS[i+1]: return i
    return 32

# ---------------- geografi (sama persis dua pulau di tahun 0) ----------------
MTN=(430,340); LAKE=(1430,600); TOWN=(1010,1075); PORT=(1010,1165)
V1=(620,760); V2=(905,545); V3=(1400,860); V4=(745,985)
SCHOOL=(700,665); MARKET=(1010,1035); FACTORY=(1360,1010); SAWAH=(1226,430)  # v14 swarm6: blok sawah valid
NODES={'town':TOWN,'v1':V1,'v2':V2,'v3':V3,'v4':V4,'school':SCHOOL,
       'market':MARKET,'factory':FACTORY,'sawah':SAWAH,'sawahW':(1012,430),'sawahE':(1436,430),'port':PORT,'lake':(1347,660)}
def curve(p,q,bend=60,n=24):
    mx,my=(p[0]+q[0])/2,(p[1]+q[1])/2
    dx,dy=q[0]-p[0],q[1]-p[1]; L=math.hypot(dx,dy) or 1
    cx,cy=mx-dy/L*bend,my+dx/L*bend
    return [( (1-u)**2*p[0]+2*(1-u)*u*cx+u*u*q[0],
              (1-u)**2*p[1]+2*(1-u)*u*cy+u*u*q[1]) for u in
            [i/n for i in range(n+1)]]
# ruas jalan: (dari,ke,bend,tahun aspal kanan selesai)
ROADS=[('town','v4',40,2),('v4','v1',-50,3),('v1','school',30,3),
       ('school','v2',-40,2),('v2','v3',70,4),('town','v3',-60,4),
       ('town','factory',30,6),('v3','factory',-40,7),('v1','sawahW',60,5),
       ('sawahE','v3',140,6),('town','port',10,5),('v2','lake',40,8),
       ('v4','town',-90,9),('town','market',0,2),('market','port',15,5),
       ('sawahW','sawah',0,5),('sawah','sawahE',0,6),('v2','sawahW',-30,5)]  # v22 jaringan penuh pasar/sawah/pelabuhan
ROAD_PTS=[curve(NODES[a],NODES[b],bend) for a,b,bend,_ in ROADS]
# v20 reroute ruas9 sawahE->v3 memutar timur sawah (qa-pixel-v20), agen/truk tidak lewat sawah
ROAD_PTS[9]=[(1436,430),(1474,448),(1486,492),(1468,532),(1412,552),(1368,551)]+[p for p in ROAD_PTS[9] if p[0]<1368]
ROAD_PTS[9]=ROAD_PTS[9]+[(1378,812),(1390,838),NODES['v3']]  # v22 ekor ruas nyambung ke desa v3
RIVER=[(500,430),(560,560),(640,660),(720,790),(820,900),(905,1010),(960,1140),(975,1260)]
def river_pts():
    pts=[]
    for i in range(len(RIVER)-1):
        for u in [j/16 for j in range(16)]:
            pts.append((lerp(RIVER[i][0],RIVER[i+1][0],u)+math.sin(u*9+i)*8,
                        lerp(RIVER[i][1],RIVER[i+1][1],u)))
    pts.append(RIVER[-1]); return pts
RIVER_P=river_pts()

_rng=np.random.RandomState(42)
def noise_field(w,h,scale,seed):
    r=np.random.RandomState(seed)
    small=r.rand(max(2,h//scale),max(2,w//scale)).astype(np.float32)
    im=Image.fromarray((small*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)
    return np.asarray(im).astype(np.float32)/255.0
def elevation():
    yy,xx=np.mgrid[0:IH,0:IW].astype(np.float32)
    cx,cy=IW*0.5,IH*0.52
    d=np.sqrt(((xx-cx)/(IW*0.46))**2+((yy-cy)/(IH*0.44))**2)
    e=1.32-d*1.38
    e+= (noise_field(IW,IH,90,1)-0.5)*0.36+(noise_field(IW,IH,28,2)-0.5)*0.13
    e+=0.95*np.exp(-(((xx-MTN[0])/260)**2+((yy-MTN[1])/230)**2))       # gunung
    e+=0.35*np.exp(-(((xx-1300)/330)**2+((yy-330)/240)**2))            # bukit hutan
    e-=0.55*np.exp(-(((xx-LAKE[0])/150)**2+((yy-LAKE[1])/105)**2))     # danau
    return e
ELEV=elevation()
LAND=ELEV>0.02
RAMP=[(-0.55,(16,58,110)),(-0.25,(24,92,150)),(-0.06,(52,140,180)),
      (0.02,(120,196,205)),(0.07,(238,220,165)),(0.13,(214,205,140)),
      (0.22,(150,196,105)),(0.38,(96,168,84)),(0.58,(56,128,66)),
      (0.82,(48,112,60)),(1.05,(92,116,74)),(1.28,(128,122,112)),
      (1.65,(240,242,245))]
def terrain_img():
    # warna DISKRET per sel 10px (2x2 tile): tile pixel ala WorldBox (swarm1 P0),
    # geometri ELEV tidak berubah -> placement tetap valid
    C=10; gh,gw=IH//C,IW//C
    ec=ELEV.reshape(gh,C,gw,C).mean(axis=(1,3))
    yy,xx=np.mgrid[0:gh,0:gw]
    dmt=np.hypot(xx*C+5-MTN[0],yy*C+5-MTN[1])
    ec=np.where(dmt>280,np.minimum(ec,0.95),ec)
    PAL=[(-0.38,(18,62,116)),(-0.18,(24,94,152)),(-0.05,(48,138,182)),
         (0.02,(116,194,204)),(0.085,(236,216,158)),
         (0.16,(168,204,112)),(0.34,(112,186,92)),(0.56,(74,158,78)),
         (0.85,(52,130,66)),(1.05,(70,124,70)),(1.28,(126,120,110)),
         (9,(240,242,245))]
    cell=np.zeros((gh,gw,3),np.float32); lo=-9
    for hi,col in PAL:
        cell[(ec>lo)&(ec<=hi)]=col; lo=hi
    var=np.random.RandomState(99).rand(gh,gw).astype(np.float32)
    pc=noise_field(IW,IH,34,11).reshape(gh,C,gw,C).mean(axis=(1,3))
    mc=noise_field(IW,IH,55,7).reshape(gh,C,gw,C).mean(axis=(1,3))
    cell*=(0.95+var*0.10)[...,None]
    cell[...,1]+=(mc-0.5)*22*(ec>0.09)
    forest=(ec>=0.5)&(ec<1.0)&(pc>0.60); cell[forest]*=(0.78,0.88,0.78)
    rocky=(ec>0.02)&(ec<=0.16)&(pc>0.80); cell[rocky]=(166,156,132)
    img=np.repeat(np.repeat(cell,C,0),C,1)
    e=ELEV; h=np.random.RandomState(7).rand(IH,IW).astype(np.float32)
    ch=np.repeat(np.repeat(var,C,0),C,1)
    grass=(e>0.09)&(e<0.85)
    img[grass&(h>0.985)]*=(0.60,0.78,0.58)
    img[grass&(h<0.012)]+=(34,38,4)
    sand=(e>0.02)&(e<=0.085); img[sand&(h>0.985)]-=(40,32,16)
    water=e<=0.02; img[water&(h>0.996)]+=(55,70,70)
    try:
        from scipy.ndimage import distance_transform_edt
        dland=distance_transform_edt(~LAND)
    except Exception:
        dland=np.where(water&(e>-0.03),0,99)
    foam=water&(dland<=7)&(ch>0.30)&(h>0.45)
    img[foam]=img[foam]*0.30+np.array((242,250,252))*0.70
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
TERRAIN=terrain_img()

# ---------------- validasi penempatan (v12) ----------------
def _dense(pts,step=8):
    out=[]
    for i in range(len(pts)-1):
        d=math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]); n=max(1,int(d/step))
        for j in range(n): out.append((lerp(pts[i][0],pts[i+1][0],j/n),lerp(pts[i][1],pts[i+1][1],j/n)))
    out.append(pts[-1]); return out
ROAD_DENSE=[p for pts in ROAD_PTS for p in _dense(pts)]
RIVER_DENSE=_dense(RIVER_P)
try:
    from scipy.ndimage import distance_transform_edt as _edt
    def _dist_field(pts):
        m=np.ones((IH,IW),bool)
        for x,y in pts:
            if 0<=int(y)<IH and 0<=int(x)<IW: m[int(y),int(x)]=False
        return _edt(m)
    DIST_ROAD=_dist_field(ROAD_DENSE); DIST_RIVER=_dist_field(RIVER_DENSE)
except Exception:
    DIST_ROAD=DIST_RIVER=None  # mesin render chunk tanpa scipy: bases sudah jadi
PLACEMENTS=[]   # semua (name,rect,side,year,kind) untuk QA
CUR_PLACE=[]    # base yang sedang digambar
def _rect_pt_dist(rect,px,py):
    x0,y0,x1,y1=rect; return math.hypot(max(x0-px,0,px-x1),max(y0-py,0,py-y1))
def _overlap(a,b,pad=0):
    return not (a[2]+pad<=b[0] or b[2]+pad<=a[0] or a[3]+pad<=b[1] or b[3]+pad<=a[1])
def footprint_violations(rect,kind='building'):
    v=[]; x0,y0,x1,y1=rect
    if x0<8 or y0<8 or x1>IW-8 or y1>IH-8: return ['batas-pulau']
    sl=(slice(int(y0),int(y1)+1),slice(int(x0),int(x1)+1))
    if ELEV[sl].min()<=0.09: v.append('air/pesisir')
    if DIST_RIVER is not None:
        if DIST_RIVER[sl].min()<27: v.append('sungai')
        if DIST_ROAD[sl].min()<(13 if kind=='field' else 16): v.append('jalan')
    else:
        if min(_rect_pt_dist(rect,*q) for q in RIVER_DENSE)<24: v.append('sungai')
        if min(_rect_pt_dist(rect,*q) for q in ROAD_DENSE)<(10 if kind=='field' else 13): v.append('jalan')
    if kind in ('tree','building','house'):
        if min(_rect_pt_dist(rect,*q) for q in A14.CANAL_DENSE)<10: v.append('saluran-irigasi')
    for name,r2,sd,yr,k2 in CUR_PLACE:
        if kind in ('tree','building','house') and k2=='field' and _overlap(rect,r2,2): v.append('ladang/sawah'); break
        if kind in('building','house') and k2 in('building','house') and _overlap(rect,r2,3):
            v.append('bangunan-lain'); break
    return v
def place(name,rect,side,year,kind='building',search=170):
    """Cari posisi valid terdekat (spiral deterministik); None bila tidak ada."""
    if not footprint_violations(rect,kind):
        PLACEMENTS.append((name,rect,side,year,kind)); CUR_PLACE.append((name,rect,side,year,kind)); return rect
    cands=[]
    for r in range(12,search+1,12):
        for k in range(16):
            a=k*math.pi/8; cands.append((r,math.cos(a)*r,math.sin(a)*r*0.75))
    for r,dx,dy in sorted(cands):
        r2=(rect[0]+dx,rect[1]+dy,rect[2]+dx,rect[3]+dy)
        if not footprint_violations(r2,kind):
            PLACEMENTS.append((name,r2,side,year,kind)); CUR_PLACE.append((name,r2,side,year,kind)); return r2
    return None

# ---------------- menggambar dunia per tahun ----------------
# v23 obj5 OBJECT TIDAK TEMPELAN: skala dunia tetap -- karakter 13px,
# pintu 13-15px di semua bangunan (dulu karakter 21px vs pintu rumah 11px).
PERSON_H=13.0
FACTORY_SITE=(1290,1005)  # hall di darat barat node; halaman selatan ketemu jalan town-factory
FACTORY_RECT=(FACTORY_SITE[0]-88,FACTORY_SITE[1]-118,FACTORY_SITE[0]+88,FACTORY_SITE[1]+40)
PATH_STATS=[]  # (kind,panjang,sampai_jalan) per _ground, untuk QA build_bases
def _nearest_road(x,y):
    return min(ROAD_DENSE,key=lambda q:(q[0]-x)**2+(q[1]-y)**2)
def _route_ok(pts,own,door):
    """Sampel rute tiap 6px: darat, jauh sungai, tidak motong sawah/ladang/
    bangunan lain, tidak menembus footprint sendiri. Return (ok, jarak
    valid dari pintu) -- jarak gagal akurat untuk awalan stub."""
    fields=[r2 for _n,r2,_sd,_yr,k2 in CUR_PLACE if k2=='field']
    blocks=[r2 for _n,r2,_sd,_yr,k2 in CUR_PLACE
            if k2 in ('building','house') and not (r2[0]<=door[0]<=r2[2] and r2[1]-4<=door[1]<=r2[3]+6)]
    total=0.0
    for i in range(len(pts)-1):
        aa,bb=pts[i],pts[i+1]; seg=math.hypot(bb[0]-aa[0],bb[1]-aa[1])
        n=max(1,int(seg//6))
        for j in range(n+1):
            u=j/n; px,py=lerp(aa[0],bb[0],u),lerp(aa[1],bb[1],u); dist=total+seg*u
            if not (4<px<IW-4 and 4<py<IH-4): return False,dist
            if ELEV[int(py),int(px)]<=0.09: return False,dist
            if DIST_RIVER is not None and DIST_RIVER[int(py),int(px)]<15: return False,dist
            if dist>10 and own[0]-2<px<own[2]+2 and own[1]-2<py<own[3]+2: return False,dist
            for r2 in fields:
                if r2[0]<px<r2[2] and r2[1]<py<r2[3]: return False,dist
            if dist>12:
                for r2 in blocks:
                    if r2[0]+2<px<r2[2]-2 and r2[1]+2<py<r2[3]-2: return False,dist
        total+=seg
    return True,total
def _draw_path(d,pts,s):
    """Setapak tanah pixel ramping: tepi gelap 6px, isi 4px, nat tiap 10px."""
    for i in range(len(pts)-1):
        aa,bb=pts[i],pts[i+1]
        d.line([aa,bb],fill=(122,104,72,255),width=max(3,int(6*s)))
        d.line([aa,bb],fill=(182,164,124,255),width=max(2,int(4*s)))
        seg=math.hypot(bb[0]-aa[0],bb[1]-aa[1]); n=int(seg//10)
        for j in range(1,n+1):
            u=j/(n+1); px,py=lerp(aa[0],bb[0],u),lerp(aa[1],bb[1],u)
            dx,dy=(bb[0]-aa[0])/(seg or 1),(bb[1]-aa[1])/(seg or 1)
            d.line([px-dy*2.6*s,py+dx*2.6*s,px+dy*2.6*s,py-dx*2.6*s],
                   fill=(146,128,92,255),width=1)
    ex,ey=pts[-1]  # bantalan ujung menimpa bahu jalan = menyambung
    d.rectangle([ex-5*s,ey-4*s,ex+5*s,ey+4*s],fill=(182,164,124,255),outline=(122,104,72,255))
def _ground(d,x,y,w,s=1.0,yard=(176,164,110),kind='house'):
    """Object menyatu tanah: (1) halaman/alas tile checker sejajar grid 5px
    bertepi tebal selatan-timur, (2) setapak dari pintu menyambung ke jalan
    terdekat (rute divalidasi darat/sungai/sawah), (3) bayangan kontak
    tegas bertangga offset tenggara, (4) fondasi batu. Urutan: alas ->
    setapak -> bayangan -> fondasi -> bangunan (digambar pemanggil)."""
    x0=int((x-w/2-10*s)//5*5); x1=int((x+w/2+10*s)//5*5)
    y0=int((y-5*s)//5*5); y1=int((y+14*s)//5*5)
    alt=tuple(max(0,int(c*0.90)) for c in yard)
    for ty in range(y0,y1,10):
        for tx in range(x0,x1,10):
            d.rectangle([tx,ty,min(tx+10,x1),min(ty+10,y1)],
                        fill=(yard if ((tx//10+ty//10)%2==0) else alt)+(255,))
    d.line([x0,y0,x1,y0],fill=tuple(min(255,c+26) for c in yard)+(255,),width=2)
    d.rectangle([x0,y1-3,x1,y1],fill=(104,94,66,255))       # tepi alas selatan
    d.rectangle([x1-3,y0,x1,y1],fill=(116,104,74,255))      # tepi alas timur
    # setapak pintu -> jalan: coba beberapa titik jalan terdekat yang
    # tersebar (jalan terdekat bisa di seberang sungai), rute L ortogonal
    door=(x,y+2*s); own=(x-w/2,y-34*s,x+w/2,y)
    near=sorted(ROAD_DENSE[::3],key=lambda q:(q[0]-x)**2+(q[1]-y)**2)
    qs=[]
    for q in near:
        if math.hypot(q[0]-x,q[1]-y)>270: break
        if all(math.hypot(q[0]-r[0],q[1]-r[1])>55 for r in qs): qs.append(q)
        if len(qs)>=10: break
    cands=[]
    for q in qs:
        cands += [[door,(x,q[1]),q],[door,(q[0],y+16*s),q]]
    for q in qs[:4]:  # detour koridor selatan / samping untuk rumah terkepung
        cands += [[door,(x,y+46*s),(q[0],y+46*s),q],
                  [door,(x-w/2-34*s,y+16*s),(x-w/2-34*s,q[1]),q],
                  [door,(x+w/2+34*s,y+16*s),(x+w/2+34*s,q[1]),q]]
    if not cands: cands=[[door,(x,y+20*s)]]  # jauh dari jalan: stub selatan
    best=None
    for pts in cands:
        ok,ln=_route_ok(pts,own,door)
        if ok and ln<=245 and (best is None or ln<best[1]): best=(pts,ln,True)
    if best is None:  # semua terhalang: stub awalan valid terpanjang (maks 90)
        for pts in cands:
            _ok,ln=_route_ok(pts,own,door)
            if best is None or ln>best[1]: best=(pts,min(ln,90.0),False)
        pts,ln,_=best; cut=[pts[0]]; acc=0.0
        for i in range(len(pts)-1):
            aa,bb=pts[i],pts[i+1]; seg=math.hypot(bb[0]-aa[0],bb[1]-aa[1])
            if acc+seg<=max(16.0,ln): cut.append(bb); acc+=seg
            else:
                u=max(0.0,(max(16.0,ln)-acc))/(seg or 1)
                cut.append((lerp(aa[0],bb[0],u),lerp(aa[1],bb[1],u))); break
        best=(cut,acc,False)
    _draw_path(d,best[0],s); PATH_STATS.append((kind,round(best[1]),best[2]))
    # bayangan kontak tegas (bukan blur): strip selatan + timur, bertangga
    d.rectangle([x-w/2+4*s,y+2*s,x+w/2+12*s,y+8*s],fill=(62,88,52,255))
    d.rectangle([x-w/2+8*s,y+8*s,x+w/2+12*s,y+11*s],fill=(86,110,66,255))
    d.rectangle([x+w/2+1*s,y-16*s,x+w/2+8*s,y+8*s],fill=(74,100,60,255))
    # fondasi batu berpetak
    d.rectangle([x-w/2-2*s,y-4*s,x+w/2+2*s,y+1*s],fill=(150,142,130,255),outline=(102,96,86,255))
    for tx in range(int(x-w/2),int(x+w/2),8):
        d.line([tx,y-4*s,tx,y+1*s],fill=(116,108,96,255),width=1)
def tree(d,x,y,s,rng,shade=0):
    v=int(abs(x*7+y*13))%3
    d.rectangle([x-6*s,y+3*s,x+12*s,y+8*s],fill=(52,104,58,255))  # bayangan kontak tegas
    d.rectangle([x-2*s,y+8*s,x+12*s,y+10*s],fill=(74,124,72,255))
    d.rectangle([x-5*s,y+4*s,x+5*s,y+7*s],fill=(120,104,70,255))  # tanah pangkal pohon
    d.rectangle([x-1.6*s,y-2*s,x+1.6*s,y+6*s],fill=(92,60,34))
    d.rectangle([x-1.6*s,y-2*s,x-0.4*s,y+6*s],fill=(122,84,48))
    dark=(18,58,32); mid=(34+shade,108+shade,50); lite=(82+shade,160+shade,72)
    rows=[(4.5,-19),(7,-16),(8.5,-12),(8,-8),(6,-4.5)] if v!=2 else [(3.5,-21),(6,-17),(7.5,-12),(7,-7),(5,-3.5)]
    for hw,oy in rows:
        d.rectangle([x-(hw+1.1)*s,y+(oy-2.6)*s,x+(hw+1.1)*s,y+(oy+2.6)*s],fill=dark)
    for hw,oy in rows:
        d.rectangle([x-hw*s,y+(oy-2.2)*s,x+hw*s,y+(oy+2.2)*s],fill=mid)
        d.rectangle([x-hw*s,y+(oy-2.2)*s,x-hw*0.15*s,y+(oy+0.6)*s],fill=lite)
        d.rectangle([x+hw*0.35*s,y+(oy+0.8)*s,x+hw*s,y+(oy+2.2)*s],fill=dark)
    for _ in range(7):
        px=x+rng.uniform(-6,6)*s; py=y+rng.uniform(-19,-5)*s; r=max(1.4,1.7*s)
        d.rectangle([px-r,py-r,px+r,py+r],fill=lite if rng.random()<0.55 else (dark if rng.random()<0.7 else (196,84,60)))
def pine(d,x,y,s,rng):
    d.rectangle([x-6*s,y+3*s,x+12*s,y+8*s],fill=(52,104,58,255))
    d.rectangle([x-2*s,y+8*s,x+12*s,y+10*s],fill=(74,124,72,255))
    d.rectangle([x-1.6*s,y-2*s,x+1.6*s,y+6*s],fill=(92,60,34))
    for hw,oy in [(8,-3),(6.5,-9),(5,-15),(3.2,-21)]:  # v23 segitiga bertangga
        stepped_polygon(d,[(x-(hw+1)*s,y+oy*s),(x+(hw+1)*s,y+oy*s),(x,y+(oy-7)*s)],(16,52,30),cell=3)
        stepped_polygon(d,[(x-hw*s,y+oy*s),(x+hw*s,y+oy*s),(x,y+(oy-7)*s)],(30,96,54),cell=3)
        stepped_polygon(d,[(x-hw*s,y+oy*s),(x,y+oy*s),(x,y+(oy-7)*s)],(48,126,70),cell=3)
def sign_building(d,x,y,w,h,roof,wall,label,win_n=4):
    _ground(d,x,y,w,1.0)
    d.rectangle([x-w/2,y-h,x+w/2,y],fill=wall,outline=(74,54,38),width=2)
    d.rectangle([x+w/2-9,y-h,x+w/2,y],fill=tuple(max(0,c-28) for c in wall))
    for k in range(1,5):
        d.line([x-w/2+2,y-h+k*h/5,x+w/2-2,y-h+k*h/5],fill=tuple(max(0,c-22) for c in wall),width=1)
    top=y-h
    for sx in range(int(x-w/2+10),int(x+w/2-4),10):  # v23 seam papan vertikal tile
        d.line([sx,top+2,sx,y-2],fill=tuple(max(0,c-16) for c in wall),width=1)
    stepped_roof(d,x,top,w/2+6,20,roof)  # v23 atap bertangga faset diskret
    for i in range(win_n):
        wx=x-w/2+10+i*(w-28)/max(1,win_n-1)
        if abs(wx-x)<16: continue
        d.rectangle([wx,y-h+14,wx+13,y-h+30],fill=(150,205,235),outline=(74,54,38),width=2)
        d.line([wx+6,y-h+14,wx+6,y-h+30],fill=(74,54,38),width=1)
    d.rectangle([x-7,y-15,x+7,y],fill=(96,62,38),outline=(64,40,24),width=2)  # pintu 15px
    d.line([x,y-15,x,y],fill=(64,40,24),width=2)
    d.ellipse([x-3,y-8,x-1,y-6],fill=(245,205,80)); d.ellipse([x+1,y-8,x+3,y-6],fill=(245,205,80))
    d.polygon([(x-12,y-17),(x+12,y-17),(x+9,y-21),(x-9,y-21)],fill=roof,outline=tuple(max(0,c-55) for c in roof))  # atap teras pintu
    d.rectangle([x-11,y-2,x+11,y+3],fill=(150,140,125),outline=(100,95,85))  # undakan
    tw=d.textlength(label,font=font(13))
    d.rectangle([x-tw/2-6,y-h+2,x+tw/2+6,y-h+20],fill=(245,240,220),outline=(120,90,60))
    hard_text(d._image,(x,y-h+11),label,font(13),(140,45,35))  # v23 huruf pixel tepi keras
def house(d,x,y,s,roof,wall=(238,228,205),lvl=1):
    # rumah pixel: bayangan, dinding papan, atap genteng berbaris, jendela salib, pintu, cerobong
    w,h=30*s,20*s
    _ground(d,x,y,w,s)
    d.rectangle([x-w/2,y-h,x+w/2,y],fill=wall,outline=(74,54,38),width=max(1,int(1.6*s)))
    for k in range(1,4):  # garis papan dinding
        d.line([x-w/2+2,y-h+k*h/4,x+w/2-2,y-h+k*h/4],fill=tuple(max(0,c-26) for c in wall),width=1)
    if lvl>=2:
        d.rectangle([x-w/2,y-h-13*s,x+w/2,y-h],fill=wall,outline=(74,54,38),width=1)
        d.rectangle([x-9*s,y-h-10*s,x-3*s,y-h-4*s],fill=(150,205,235),outline=(74,54,38))
        d.rectangle([x+3*s,y-h-10*s,x+9*s,y-h-4*s],fill=(255,232,150),outline=(74,54,38))
    top=y-h-(13*s if lvl>=2 else 0)
    stepped_roof(d,x,top,w/2+5*s,14*s,roof,row=max(3,int(4*s)))  # v23 atap bertangga
    d.rectangle([x+w/2-8*s,top-13*s,x+w/2-3*s,top-6*s],fill=(150,90,70),outline=(100,60,45))
    d.rectangle([x+w/2-4*s,y-h,x+w/2,y],fill=tuple(max(0,c-24) for c in wall))  # dinding timur teduh
    d.rectangle([x-4*s,y-14*s,x+4*s,y],fill=(96,62,38),outline=(64,40,24))  # pintu 14*s
    d.ellipse([x+1.2*s,y-7.6*s,x+2.8*s,y-6*s],fill=(245,205,80))
    d.polygon([(x-8*s,y-15*s),(x+8*s,y-15*s),(x+6*s,y-18.5*s),(x-6*s,y-18.5*s)],fill=roof,outline=tuple(max(0,c-55) for c in roof))  # teras pintu
    d.rectangle([x-7*s,y-1.5*s,x+7*s,y+2.5*s],fill=(150,140,125),outline=(100,95,85))
    for wx in (x-w/2+3.5*s,x+w/2-9.5*s):
        d.rectangle([wx,y-16*s,wx+6*s,y-10*s],fill=(150,205,235),outline=(74,54,38))
        d.line([wx+3*s,y-16*s,wx+3*s,y-10*s],fill=(74,54,38),width=1)
        d.line([wx,y-13*s,wx+6*s,y-13*s],fill=(74,54,38),width=1)
        d.rectangle([wx-1*s,y-10*s,wx+7*s,y-8.6*s],fill=(120,90,64))  # ambang jendela
def building(d,x,y,w,h,col,win=(255,232,150)):
    # gedung kota pixel: warna variasi, parapet, jendela grid nyala/mati, AC, bayangan
    _ground(d,x,y,w,1.0,yard=(158,158,150))
    d.rectangle([x-w/2,y-h,x+w/2,y],fill=col,outline=(52,52,66),width=2)
    for fy in range(int(y-h+15),int(y-4),15):  # v23 band lantai diskret anti blok beige polos
        d.rectangle([x-w/2+2,fy,x+w/2-2,fy+3],fill=tuple(max(0,c-18) for c in col))
    d.rectangle([x-w/2,y-h,x-w/2+7,y],fill=tuple(max(0,c-24) for c in col))  # sisi bayangan
    d.rectangle([x-w/2-2,y-h-7,x+w/2+2,y-h],fill=(64,66,84),outline=(44,46,60))
    d.rectangle([x-8,y-h-13,x+6,y-h-7],fill=(120,126,140),outline=(70,74,90))  # kotak AC/atap
    rng=random.Random(int(x*3+y))
    for wy in range(int(y-h+11),int(y-9),15):
        for wx in range(int(x-w/2+7),int(x+w/2-9),14):
            c=win if rng.random()<0.72 else (92,116,140)
            d.rectangle([wx,wy,wx+8,wy+9],fill=c,outline=(70,74,88))
    d.rectangle([x-6,y-14,x+6,y],fill=(70,54,42),outline=(48,36,28))  # pintu 14px
    d.line([x,y-14,x,y],fill=(48,36,28),width=1)
    d.polygon([(x-10,y-15),(x+10,y-15),(x+8,y-19),(x-8,y-19)],fill=(64,66,84),outline=(44,46,60))  # kanopi
    d.rectangle([x-9,y-2,x+9,y+3],fill=(150,148,140),outline=(104,102,96))

def draw_factory(d,side,year):
    """v23 obj5 PABRIK bukan placeholder: hall panel baja atap gergaji +
    skylight, 2 cerobong bata berban, jendela grid, pintu orang 15px,
    pintu muat shutter + dermaga + peti/barrel, truk parkir di halaman
    beton tile, pagar+gerbang, driveway ke jalan selatan, bayangan kontak.
    Sisi kiri / th<5: bengkel kecil detail (tutup th>=9 kiri)."""
    fx,fy=FACTORY_SITE
    if side==1 and year>=5:
        s=min(0.98,0.62+(year-5)*0.075); w,h=152*s,54*s
        # halaman beton tile + driveway selatan ke jalan
        gx0,gy0,gx1,gy1=fx-88*s,fy-4,fx+88*s,fy+38*s
        for ty in range(int(gy0),int(gy1),10):
            for tx in range(int(gx0),int(gx1),10):
                d.rectangle([tx,ty,min(tx+10,gx1),min(ty+10,gy1)],
                            fill=(168,168,160) if ((tx//10+ty//10)%2==0) else (152,152,146))
        d.rectangle([gx0,gy1-3,gx1,gy1],fill=(104,104,98))
        d.rectangle([fx+8*s,fy+30*s,fx+52*s,fy+52*s],fill=(96,98,106))  # driveway aspal
        for k in range(3): d.rectangle([fx+28*s,fy+(34+k*7)*s,fx+32*s,fy+(37+k*7)*s],fill=(245,220,120))
        _draw_path(d,[(fx-w/2+18*s,fy+2),(fx-w/2+18*s,fy+34*s),(fx+8*s,fy+40*s)],1.0)
        PATH_STATS.append(('pabrik',60,True))
        # bayangan kontak hall+cerobong
        d.rectangle([fx-w/2+6*s,fy+2,fx+w/2+16*s,fy+10*s],fill=(62,88,52,255))
        d.rectangle([fx+w/2+2*s,fy-h,fx+w/2+14*s,fy+10*s],fill=(104,110,100,255))
        # cerobong bata (di belakang hall) + ban + tutup + sisi teduh
        for cx in (fx+34*s,fx+62*s):
            d.rectangle([cx-8*s,fy-112*s,cx+8*s,fy-40*s],fill=(176,96,78),outline=(116,62,50),width=2)
            d.rectangle([cx+3*s,fy-112*s,cx+8*s,fy-40*s],fill=(146,76,62))
            for k in range(6):
                yy=fy-(52+k*11)*s; d.line([cx-8*s,yy,cx+8*s,yy],fill=(196,150,132),width=max(1,int(2*s)))
            d.rectangle([cx-10*s,fy-118*s,cx+10*s,fy-110*s],fill=(84,84,92),outline=(54,54,62),width=2)
            d.rectangle([cx-11*s,fy-46*s,cx+11*s,fy-38*s],fill=(140,140,134),outline=(100,100,96))
        # hall: panel baja, ban bata bawah, sisi timur teduh
        d.rectangle([fx-w/2,fy-h,fx+w/2,fy],fill=(196,204,214),outline=(88,98,116),width=2)
        for tx in range(int(fx-w/2)+10,int(fx+w/2)-4,12):
            d.line([tx,fy-h+2,tx,fy-12*s],fill=(168,178,192),width=1)
        d.rectangle([fx-w/2,fy-12*s,fx+w/2,fy],fill=(178,110,88),outline=(128,76,60))
        for tx in range(int(fx-w/2)+6,int(fx+w/2)-4,14):
            d.line([tx,fy-12*s,tx,fy],fill=(150,88,68),width=1)
        d.rectangle([fx+w/2-12*s,fy-h,fx+w/2,fy],fill=(164,174,188))
        # atap gergaji 3 gigi + skylight
        for k in range(3):
            ax=fx-w/2+k*w/3; bx=ax+w/3
            d.polygon([(ax,fy-h),(ax+10*s,fy-h-17*s),(bx,fy-h-17*s),(bx,fy-h)],fill=(92,122,166),outline=(62,88,128))
            d.polygon([(ax+12*s,fy-h-15*s),(bx-3*s,fy-h-15*s),(bx-3*s,fy-h-4*s),(ax+16*s,fy-h-4*s)],fill=(178,222,242))
            d.line([ax+10*s,fy-h-17*s,bx,fy-h-17*s],fill=(210,226,240),width=2)
        d.rectangle([fx-w/2-3*s,fy-h-3*s,fx+w/2+3*s,fy-h+2*s],fill=(74,86,104),outline=(52,62,80))
        # pipa + ventilasi atap
        d.rectangle([fx-w/2+14*s,fy-h-14*s,fx-w/2+22*s,fy-h-3*s],fill=(150,156,166),outline=(100,106,116))
        d.ellipse([fx-w/2+12*s,fy-h-19*s,fx-w/2+24*s,fy-h-13*s],fill=(120,128,140),outline=(84,90,102))
        # jendela grid 2 baris (baris bawah hindari pintu/dermaga)
        rng=random.Random(77)
        for row,wy in enumerate((fy-h+9*s,fy-h+27*s)):
            for i in range(9):
                wx=fx-w/2+8*s+i*16*s
                if row==0 and i<3: continue  # papan nama
                if row==1 and (i<2 or 4<=i<=6): continue
                c=(255,232,150) if rng.random()<0.7 else (140,190,220)
                d.rectangle([wx,wy,wx+11*s,wy+13*s],fill=c,outline=(88,98,116),width=2)
                d.line([wx+5.5*s,wy,wx+5.5*s,wy+13*s],fill=(88,98,116),width=1)
        # papan nama kecil di dinding (bukan teks raksasa placeholder)
        d.rectangle([fx-62*s,fy-h+2*s,fx-18*s,fy-h+16*s],fill=(245,240,220),outline=(90,100,120),width=2)
        d.text((fx-40*s,fy-h+9*s),'PABRIK',font=font(max(9,int(12*s))),fill=(50,70,110),anchor='mm')
        # pintu orang 15px + undakan + lampu
        px=fx-w/2+20*s
        d.rectangle([px-7*s,fy-15*s,px+7*s,fy],fill=(70,90,120),outline=(46,60,84),width=2)
        d.rectangle([px-2*s,fy-12*s,px+2*s,fy-8*s],fill=(196,230,248))
        d.rectangle([px-9*s,fy-2,px+9*s,fy+3],fill=(150,148,140),outline=(104,102,96))
        d.ellipse([px+8*s,fy-19*s,px+12*s,fy-15*s],fill=(255,232,150),outline=(150,120,60))
        # pintu muat shutter + dermaga + peti/barrel
        dx0,dx1=fx+6*s,fx+48*s
        d.rectangle([dx0,fy-26*s,dx1,fy-4*s],fill=(150,158,170),outline=(96,104,118),width=2)
        for k in range(6):
            yy=fy-(23-k*3.4)*s; d.line([dx0+2,yy,dx1-2,yy],fill=(116,124,138),width=max(1,int(1.6*s)))
        d.rectangle([dx0-4*s,fy-4*s,dx1+6*s,fy+3*s],fill=(140,138,130),outline=(100,98,92))
        for i,(ox,oy) in enumerate(((-16,0),(-16,-11),(-4,0))):
            d.rectangle([dx0+ox*s,fy+oy*s-11*s,dx0+(ox+11)*s,fy+oy*s],fill=(196,156,92),outline=(140,104,56),width=2)
            d.line([dx0+ox*s,fy+oy*s-11*s,dx0+(ox+11)*s,fy+oy*s],fill=(160,120,70),width=1)
        for i in range(3):
            bx=fx+w/2-(14-i*10)*s
            d.rectangle([bx,fy-11*s,bx+8*s,fy],fill=[(70,130,190),(220,90,60),(70,170,110)][i],outline=(60,60,70))
            d.line([bx,fy-6*s,bx+8*s,fy-6*s],fill=(60,60,70),width=1)
        # truk parkir di dermaga (menghadap timur, roda di bawah)
        tx,ty=fx+30*s,fy+24*s
        d.rectangle([tx-26*s,ty+6*s,tx+28*s,ty+10*s],fill=(92,96,88,255))
        d.rectangle([tx-26*s,ty-14*s,tx+8*s,ty+5*s],fill=(238,142,48),outline=(120,72,30),width=2)
        for k in range(1,4):
            gx=tx-26*s+k*8.5*s; d.line([gx,ty-13*s,gx,ty+4*s],fill=(196,110,36),width=1)
        d.rectangle([tx+8*s,ty-11*s,tx+27*s,ty+5*s],fill=(66,128,192),outline=(42,70,110),width=2)
        d.rectangle([tx+16*s,ty-9*s,tx+25*s,ty-2*s],fill=(196,230,248),outline=(42,70,110))
        for wx in (tx-18*s,tx+18*s):
            d.ellipse([wx-5*s,ty+1*s,wx+5*s,ty+11*s],fill=(26,26,32),outline=(90,92,100))
            d.ellipse([wx-1.6*s,ty+4.4*s,wx+1.6*s,ty+7.6*s],fill=(185,190,200))
        # pagar selatan + gerbang di driveway + lampu halaman
        for tx2 in range(int(gx0)+4,int(gx1)-2,16):
            if fx+4*s<tx2<fx+56*s: continue
            d.rectangle([tx2,gy1-12,tx2+3,gy1-2],fill=(110,114,122))
        d.line([gx0+4,gy1-10,fx+4*s,gy1-10],fill=(140,146,156),width=2)
        d.line([fx+56*s,gy1-10,gx1-4,gy1-10],fill=(140,146,156),width=2)
        for lx in (gx0+10*s,gx1-12*s):
            d.line([lx,fy+30*s,lx,fy+8*s],fill=(70,74,84),width=3)
            d.ellipse([lx-4,fy+2*s,lx+4,fy+10*s],fill=(255,232,150),outline=(150,120,60))
    else:
        w,h=108,40
        _ground(d,fx,fy,w,1.0,yard=(172,162,138),kind='bengkel')
        d.rectangle([fx-w/2,fy-h,fx+w/2,fy],fill=(208,198,178),outline=(120,105,85),width=2)
        d.rectangle([fx+w/2-10,fy-h,fx+w/2,fy],fill=(186,174,152))
        for tx in range(int(fx-w/2)+8,int(fx+w/2)-4,12):
            d.line([tx,fy-h+2,tx,fy-2],fill=(190,178,156),width=1)
        d.polygon([(fx-w/2-6,fy-h),(fx+w/2+6,fy-h),(fx+w/2-8,fy-h-16),(fx-w/2+10,fy-h-16)],
                  fill=(150,120,95),outline=(110,86,64))  # atap seng miring
        for k in range(6):
            xx=fx-w/2+8+k*17; d.line([xx,fy-h-1,xx+8,fy-h-15],fill=(126,98,74),width=2)
        d.rectangle([fx-30,fy-h+3,fx+30,fy-h+17],fill=(245,240,220),outline=(120,90,60))
        d.text((fx,fy-h+10),'BENGKEL',font=font(12),fill=(140,80,40),anchor='mm')
        # pintu shutter + pintu orang 15px + jendela
        d.rectangle([fx+8,fy-24,fx+42,fy],fill=(150,158,170),outline=(96,104,118),width=2)
        for k in range(6):
            yy=fy-21+k*3.6; d.line([fx+10,yy,fx+40,yy],fill=(116,124,138),width=1)
        d.rectangle([fx-42,fy-15,fx-30,fy],fill=(96,62,38),outline=(64,40,24),width=2)
        d.rectangle([fx-24,fy-17,fx-8,fy-6],fill=(150,205,235),outline=(74,54,38),width=2)
        d.line([fx-16,fy-17,fx-16,fy-6],fill=(74,54,38),width=1)
        for i in range(3):  # tumpukan ban + peti
            d.ellipse([fx-58,fy-8-i*7,fx-44,fy+1-i*7],fill=(36,36,42),outline=(90,92,100))
        d.rectangle([fx+46,fy-11,fx+58,fy],fill=(196,156,92),outline=(140,104,56),width=2)
        if side==0 and year>=9:  # tutup: papan TUTUP + rumput liar, bukan X raksasa
            d.rectangle([fx+11,fy-20,fx+39,fy-8],fill=(245,240,220),outline=(180,60,50),width=2)
            d.text((fx+25,fy-14),'TUTUP',font=font(9),fill=(190,50,40),anchor='mm')
            for k in range(14):
                xx=fx-52+k*8; d.line([xx,fy+8,xx-2,fy+1],fill=(70,150,70),width=2)
                d.line([xx,fy+8,xx+2,fy+2],fill=(96,176,84),width=2)

def draw_base(side,year):
    """side 0=kiri bansos,1=kanan infrastruktur. year int 0..10"""
    rng=random.Random(1000)   # posisi sama, keadaan beda
    CUR_PLACE.clear(); PATH_STATS.clear()
    CUR_PLACE.append(('pabrik/bengkel',FACTORY_RECT,side,year,'building'))  # v23 obj5 reserve tapak
    im=TERRAIN.copy().quantize(colors=48,method=Image.MEDIANCUT).convert('RGB')  # v22 palet terbatas, gradasi tangga
    d=ImageDraw.Draw(im,'RGBA')
    # v23 sungai pixel keras: pita diskret pasir/dangkal/inti/dalam, stempel
    # kotak pusat grid 5px, TANPA alpha gradasi tepi (v22 4 layer alpha mulus)
    _river_w=[20+15*(i/(len(RIVER_P)-1)) for i in range(len(RIVER_P))]  # lebar pasir 20->35
    for _band,_col,_dw in [(0,(232,214,160),0),(1,(120,196,210),-10),
                           (2,(70,155,205),-20),(3,(44,120,190),-30)]:
        for i in range(len(RIVER_P)-1):
            _wd=max(5,pq(_river_w[i])+_dw)
            stepped_line(d,[RIVER_P[i],RIVER_P[i+1]],_col,_wd)
    _rr=random.Random(31)
    for _ in range(45):  # kilau + riak sungai: petak kotak grid
        q=RIVER_P[_rr.randrange(len(RIVER_P))]; ox,oy=pq(_rr.uniform(-6,6)),pq(_rr.uniform(-4,4))
        d.rectangle([pq(q[0])+ox-5,pq(q[1])+oy-1,pq(q[0])+ox+4,pq(q[1])+oy+1],fill=(210,240,250))
    # sawah + ladang + irigasi v14 (swarm6): blok valid, bendungan->saluran
    # utama->header->lateral pematang->pintu tiap petak, bukan garis nyasar
    dry = side==0 and year>=3
    A14.draw_sawah_block(d,side,year,place_fn=place)
    for i in range(3):
        for j in range(3):
            x=330+i*80; y=880+j*54
            c=(188,170,100) if dry else (116,188,88)
            if not place('sawah2',(x,y,x+72,y+46),side,year,'field',search=0): continue
            d.rectangle([x,y,x+72,y+46],fill=c,outline=(96,140,72),width=4)
            _sr=random.Random(i*13+j*7)
            for k in range(18):
                px,py=x+6+_sr.uniform(0,60),y+6+_sr.uniform(0,34)
                d.rectangle([px-2,py-5,px,py],fill=(52,128,58)); d.rectangle([px+1,py-5,px+3,py],fill=(86,168,76))  # v23 petak
    for (x,y,w,h,c) in [(1180,540,170,80,(205,190,110)),(300,520,150,80,(190,200,105)),
                        (1230,680,170,80,(200,185,105))]:
        rct=place('ladang',(x,y,x+w,y+h),side,year,'field')
        if not rct: continue
        x,y=rct[0],rct[1]
        for sidx in range(3):
            sc=tuple(min(255,int(v*(0.92+0.09*sidx))) for v in c)
            d.rectangle([x+sidx*w//3,y,x+(sidx+1)*w//3,y+h],fill=sc)
        d.rectangle([x,y,x+w,y+h],outline=(150,140,80),width=2)
        for k in range(8,h-4,8): d.line([x+5,y+k,x+w-5,y+k],fill=(160,148,82),width=2)
        _lr=random.Random(int(x+y))
        for k in range(260):
            px,py=x+6+_lr.uniform(0,w-12),y+6+_lr.uniform(0,h-12)
            d.rectangle([px-1,py-5,px+1,py],fill=(150,160,70)); d.rectangle([px+2,py-4,px+3,py],fill=(176,182,84))  # v23 petak
    A14.draw_irrigation(d,side,year)
    # hutan: pohon ukuran bervariasi, kanan lestari, kiri menipis th>=6
    thin = 0.55 if (side==0 and year>=6) else 1.0
    for cx,cy,rx,ry,n in [(1300,330,300,190,150),(330,640,170,150,80),(620,300,200,120,70),
                           (1550,760,130,170,60)]:
        for _ in range(int(n*1.55*thin)):
            x=cx+rng.gauss(0,rx/2); y=cy+rng.gauss(0,ry/2)
            if 0<x<IW and 0<y<IH and LAND[int(y),int(x)] and ELEV[int(y),int(x)]<1.15:
                ts=rng.uniform(0.8,1.7)
                if place('pohon',(x-8*ts,y-18*ts,x+8*ts,y+6*ts),side,year,'tree',search=0):
                    tree(d,x,y,ts,rng,rng.randint(-12,18))
    # v23 gunung pixel keras: baris sel 5px, faset 10px palet diskret
    # kiri terang/kanan gelap + band ketinggian, salju bertangga, outline
    # sel tepi, strata/retak HANYA di dalam gunung (v22 garis strata bocor
    # keluar ke terrain + polygon/salju mulus)
    _mr=random.Random(5)
    _peak_y,_base_y=MTN[1]-190,MTN[1]+158
    _pal_l=[(168,160,146),(150,144,132),(138,132,120)]
    _pal_r=[(116,114,110),(104,102,100),(92,90,88)]
    for _y in range(_peak_y,_base_y,5):
        _u=(_y-_peak_y)/(_base_y-_peak_y)              # 0 puncak -> 1 kaki
        _hw=205*(_u**1.05)  # kerucut runcing, bukan kubah tumpul
        _band=int(_u*6)                                # band ketinggian diskret
        _jag=((_band*37)%5-2)*5                        # jagged per band, grid 5
        _xl=pq(MTN[0]-_hw+_jag); _xr=pq(MTN[0]+_hw-_jag)
        for _x in range(_xl,_xr,10):                   # faset 10px = sel terrain
            _side=0 if _x<MTN[0] else 1
            _pal=_pal_l if _side==0 else _pal_r
            _fi=((_x//10)*73856093 ^ (_y//5)*19349663)%3  # faset acak deterministik
            _col=_pal[_fi]
            # salju: garis salju bertangga per kolom faset
            _snow_y=MTN[1]-105-abs(_x-MTN[0])*0.9+((_x//10*29)%4)*5  # tudung salju kecil bertangga
            if _y<_snow_y:
                _col=(246,248,250) if _side==0 else (214,226,238)
            d.rectangle([_x,_y,min(_x+10,_xr)-1,_y+4],fill=_col)
        d.rectangle([_xl,_y,_xl+4,_y+4],fill=(70,68,66))       # outline tangga kiri
        d.rectangle([_xr-5,_y,_xr-1,_y+4],fill=(58,56,56))     # outline tangga kanan
    def _hw_at(yy): return 205*(((yy-_peak_y)/(_base_y-_peak_y))**1.05)
    for k in range(7):  # strata di bawah garis salju, di dalam faset saja
        yy=pq(MTN[1]+130-k*32); ww=_hw_at(yy)
        if yy<MTN[1]-60: continue
        for seg in range(6):
            x0=pq(MTN[0]-ww+seg*(2*ww/6)+_mr.uniform(-8,8))
            if MTN[0]-ww+15<x0<MTN[0]+ww-45:
                d.rectangle([x0,yy,x0+25,yy+2],fill=(86,84,82))
    for _ in range(22):  # retak tangga 5px, di bawah salju & di dalam profil
        yy=pq(_mr.uniform(MTN[1]-40,_base_y-40)); ww=_hw_at(yy)
        xx=pq(MTN[0]+_mr.uniform(-ww,ww)*0.72); _sgn=_mr.choice((-1,1))
        for _st in range(4):
            _cx,_cy=xx+_sgn*_st*5,yy+_st*5
            if abs(_cx-MTN[0])<_hw_at(_cy)-12:
                d.rectangle([_cx,_cy,_cx+4,_cy+4],fill=(78,76,74))
    for _y in range(_base_y,_base_y+15,5):  # rok kaki: sel batu/rumput menyatu terrain
        for _x in range(pq(MTN[0]-205),pq(MTN[0]+205),10):
            if ((_x//10)*73856093 ^ (_y//5)*19349663)%5<(_base_y+15-_y)//5:
                d.rectangle([_x,_y,_x+9,_y+4],fill=(122,118,110) if _x<MTN[0] else (104,102,100))
    for _ in range(60):  # batu kaki gunung: petak kotak, bukan ellipse mulus
        a=_mr.uniform(0,6.28); rad=_mr.uniform(185,250)
        xx,yy=pq(MTN[0]+math.cos(a)*rad),pq(MTN[1]+128+math.sin(a)*52)
        if 0<xx<IW and 0<yy<IH and LAND[int(yy),int(xx)]:
            r=int(_mr.uniform(4,11)); d.rectangle([xx-r,yy-r//2,xx+r,yy+r//2],fill=(122,118,110))
            d.rectangle([xx-r,yy-r//2,xx,yy],fill=(142,138,130))
    for _ in range(46):
        a=_mr.uniform(0,6.28); rad=_mr.uniform(150,215); xx,yy=MTN[0]+math.cos(a)*rad,MTN[1]+120+math.sin(a)*44
        if 0<xx<IW and 0<yy<IH and LAND[int(yy),int(xx)]: pine(d,xx,yy,_mr.uniform(0.8,1.3),_mr)
    # jalan: tanah semua; kanan aspal per ruas sesuai tahun; kiri rusak
    for idx,(a,b,bend,yr) in enumerate(ROADS):
        pts=ROAD_PTS[idx]
        stepped_line(d,pts,(138,106,68),16)          # v23 bahu tanah bertangga grid 5
        stepped_line(d,pts,(202,170,114),12)         # v23 jalan tanah bertangga
        for _q in pts[::2]: d.rectangle([pq(_q[0])-2,pq(_q[1])-2,pq(_q[0])+1,pq(_q[1])+1],fill=(176,144,92))  # kerikil petak
        if side==1:
            prog=clamp01(year-(yr-1)) if year>=yr-1 else 0
            if prog>0:
                n=max(2,int(len(pts)*prog))
                stepped_line(d,pts[:n],(46,50,60),12)   # v23 aspal bertangga
                stepped_line(d,pts[:n],(62,66,78),9)
                for _q in pts[:n:2]: d.rectangle([pq(_q[0])-4,pq(_q[1])-1,pq(_q[0])+3,pq(_q[1])+1],fill=(245,220,120))  # marka petak
                if prog<1:  # front konstruksi: cincin petak solid, bukan glow alpha
                    fx,fy=pq(pts[n-1][0]),pq(pts[n-1][1])
                    d.rectangle([fx-15,fy-15,fx+14,fy+14],outline=(255,190,60),width=5)
                    d.rectangle([fx-5,fy-5,fx+4,fy+4],fill=(255,190,60))
        else:
            if year>=4:  # lubang & lumpur makin banyak
                for _ in range(year*2):
                    p=pts[rng.randrange(len(pts))]
                    d.rectangle([pq(p[0])-7,pq(p[1])-4,pq(p[0])+6,pq(p[1])+3],fill=(110,84,54))  # lubang petak
    # desa: rumah tumbuh kanan, stagnan kiri
    roofR=[(196,84,60),(70,130,190),(60,160,110),(230,150,60)]
    for vi,(vx,vy) in enumerate([V1,V2,V3,V4]):
        base_n=14
        n=base_n+(year*2 if side==1 else (2 if year>=2 else 0))
        r2=random.Random(500+vi)
        for i in range(n):
            hs=r2.uniform(0.92,1.22)  # v23 obj5: pintu 14*s >= karakter 13px
            lvl=2 if (side==1 and year>=7 and i%4==0) else 1
            placed=None
            for _try in range(48):
                ang=r2.uniform(0,6.28); rad=34+(i%5)*27+r2.uniform(0,16)
                x=vx+math.cos(ang)*rad*1.3; y=vy+math.sin(ang)*rad*0.85
                hh=(46 if lvl>=2 else 34)*hs
                if place('rumah',(x-19*hs,y-hh,x+19*hs,y),side,year,'house',search=0):
                    placed=(x,y); break
            if not placed: continue
            x,y=placed
            roof=roofR[i%4] if (side==1 or year<4) else (150,120,95)
            if side==0 and year>=8 and i%3==0: roof=(104,96,88)  # atap rusak badai belum diperbaiki
            house(d,x,y,hs,roof,wall=[(238,228,205),(232,214,190),(226,222,208),(240,220,198),(220,208,186)][(i*2+vi)%5],lvl=lvl)
        # balai desa identik th0; jadi pos BANSOS kiri th>=1
        rct=place('balai',(vx-40,vy-74,vx+40,vy-18),side,year,'building')
        if rct:
            bx,by=rct[0]+40,rct[3]+18
            sign_building(d,bx,by-18,68,34,(180,70,55),(235,225,200),'BANSOS' if (side==0 and year>=1) else 'BALAI')
    # sekolah (digeser sampai footprint valid)
    _r=place('sekolah',(SCHOOL[0]-52,SCHOOL[1]-92,SCHOOL[0]+64,SCHOOL[1]+6),side,year,'building')
    SOX,SOY=(_r[0]-(SCHOOL[0]-52),_r[1]-(SCHOOL[1]-92)) if _r else (0,0)
    SCHOOL_D=(SCHOOL[0]+SOX,SCHOOL[1]+SOY)
    sign_building(d,SCHOOL_D[0],SCHOOL_D[1]+6,92,40,(70,120,190),(245,240,220),'SEKOLAH',6)
    d.line([SCHOOL_D[0]+40,SCHOOL_D[1]-60,SCHOOL_D[0]+40,SCHOOL_D[1]-92],fill=(80,80,80),width=3)
    stepped_polygon(d,[(SCHOOL_D[0]+40,SCHOOL_D[1]-92),(SCHOOL_D[0]+64,SCHOOL_D[1]-84),(SCHOOL_D[0]+40,SCHOOL_D[1]-76)],(220,50,50),cell=4)  # v23 bendera tangga
    # kota + pasar: kanan gedung naik, kiri datar
    r3=random.Random(900)
    nb=min(21,10+(year*2 if side==1 else 0))
    for i in range(nb):
        x=TOWN[0]-190+(i%7)*62+r3.uniform(-8,8); y=TOWN[1]-70+(i//7)*66
        hgt=(42+r3.uniform(0,14)) if year==0 else (min(108,(46+year*7+r3.uniform(0,26))) if side==1 else 42+r3.uniform(0,14))
        col=[(206,190,168),(188,196,210),(214,178,160),(196,208,188),(222,204,178)][i%5] if side==1 or year==0 else [(198,188,170),(190,182,166),(202,190,172)][i%3]
        rct=place('gedung-kota',(x-22,y-hgt-6,x+22,y),side,year,'building')
        if rct: building(d,rct[0]+22,rct[3],44,hgt,col)
    for i in range(8):  # lapak pasar
        x=MARKET[0]-120+i*34; y=MARKET[1]+52
        c=[(230,90,70),(245,180,60),(70,170,110),(80,140,220)][i%4] if side==1 or year<5 else (170,150,120)
        rct=place('lapak',(x-17,y-30,x+17,y+8),side,year,'building')
        if not rct: continue
        x,y=rct[0]+17,rct[3]-8
        _ground(d,x,y+8,30,0.8,yard=(186,172,130),kind='lapak')
        d.rectangle([x-14,y-16,x+14,y+8],fill=(240,232,210),outline=(120,100,80))
        stepped_roof(d,x,y-16,17,14,c,row=4)  # v23 atap lapak bertangga
    # pelabuhan: kompleks darat digeser sampai footprint valid (perahu di air = wajar)
    _r=place('pelabuhan',(PORT[0]-90,PORT[1]-95,PORT[0]+156,PORT[1]+46),side,year,'building')
    POX,POY=(_r[0]-(PORT[0]-90),_r[1]-(PORT[1]-95)) if _r else (0,0)
    PORT_D=(PORT[0]+POX,PORT[1]+POY)
    d.rectangle([PORT_D[0]-90,PORT_D[1]-8,PORT_D[0]+90,PORT_D[1]+46],fill=(150,140,125),outline=(100,95,85),width=2)
    for i in range(3+(year//2 if side==1 else 0)):
        x=PORT_D[0]-70+i*36; y=PORT_D[1]+18
        c=[(220,80,60),(60,130,200),(240,180,60),(70,180,120)][i%4]
        d.rectangle([x+2,y+2,x+34,y+6],fill=(92,96,88))  # v23 obj5 bayangan kontak kontainer
        d.rectangle([x,y-12,x+30,y+2],fill=c,outline=(70,70,80))
        for _rx in range(x+5,x+28,6): d.line([_rx,y-11,_rx,y+1],fill=tuple(max(0,v-42) for v in c),width=2)
        d.rectangle([x,y-12,x+30,y-9],fill=tuple(min(255,v+30) for v in c))
    if side==1 and year>=5:
        d.rectangle([PORT_D[0]+66,PORT_D[1]-95,PORT_D[0]+73,PORT_D[1]+40],fill=(240,170,40))  # v23 crane balok kotak
        d.rectangle([PORT_D[0]+66,PORT_D[1]-98,PORT_D[0]+150,PORT_D[1]-92],fill=(240,170,40))
        d.rectangle([PORT_D[0]+139,PORT_D[1]-92,PORT_D[0]+141,PORT_D[1]-55],fill=(90,90,90))
        d.rectangle([PORT_D[0]+124,PORT_D[1]-55,PORT_D[0]+156,PORT_D[1]-38],fill=(60,130,200))
    for bx2 in (-150,170):  # perahu nelayan
        x,y=PORT[0]+bx2,PORT[1]+78
        stepped_polygon(d,[(x-30,y),(x+30,y),(x+18,y+14),(x-18,y+14)],(160,90,55),cell=5)  # v23 lambung tangga
        d.rectangle([x-1,y-34,x+1,y],fill=(90,70,50))
        stepped_polygon(d,[(x,y-34),(x,y-4),(x+20,y-4)],(245,242,230),cell=4)  # layar tangga
    draw_factory(d,side,year)  # v23 obj5
    # koperasi kanan th>=9 (tempat kerja Owo)
    if side==1 and year>=9:
        kx,ky=1180,940
        _r=place('koperasi',(kx-66,ky-70,kx+66,ky),side,year,'building')
        if _r: kx,ky=_r[0]+66,_r[3]
        sign_building(d,kx,ky,120,44,(60,160,100),(235,245,225),'KOPERASI',6)
    J23.draw_pascabadai_base(d,side,year)  # v23 isolasi visual pasca-badai
    _lx,_ly=J23.NODES['lake']; d.ellipse([_lx-7,_ly-7,_lx+7,_ly+7],fill=(70,72,84),outline=(200,205,215),width=2)  # simpang-T danau
    J23.draw_bridges(d,side,year)  # v23 dek tersambung kedua ujung, di atas bantaran
    return hard_palette(im)  # v23 posterize selektif base langkah 16, geometri 1px utuh
def build_bases():
    for side in (0,1):
        for yr in range(11):
            p=f'{BASE}/base-{side}-{yr}.png'
            if not os.path.exists(p):
                draw_base(side,yr).save(p)
                _ok=sum(1 for _k,_l,r in PATH_STATS if r)
                print('base',side,yr,'setapak',_ok,'/',len(PATH_STATS),'sampai jalan',flush=True)
BASES={}
def load_bases():
    for side in (0,1):
        for yr in range(11):
            BASES[(side,yr)]=Image.open(f'{BASE}/base-{side}-{yr}.png').convert('RGB')
def island_at(side,yf):
    y0=min(10,int(math.floor(yf))); y1=min(10,y0+1); u=clamp01(yf-y0)
    # v23 tanpa gradasi nyampur: ganti tahun potong keras (v22 Image.blend
    # 20% akhir tahun = ghosting bangunan/jalan dua tahun tercampur)
    return BASES[(side,y1 if u>=0.9 else y0)]

# ---------------- agen berperan & kendaraan ----------------
def path_len(pts):
    return [0]+[sum(math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1])
                for i in range(k)) for k in range(1,len(pts))]
def pos_on(pts,cum,dist):
    total=cum[-1]
    d=dist%(2*total)
    if d>total: d=2*total-d
    i=0
    while i<len(cum)-2 and cum[i+1]<d: i+=1
    seg=(cum[i+1]-cum[i]) or 1; u=(d-cum[i])/seg
    return (lerp(pts[i][0],pts[i+1][0],u),lerp(pts[i][1],pts[i+1][1],u))
ROAD_CUM=[path_len(p) for p in ROAD_PTS]
ROLE_COL={'petani':(70,150,60),'pedagang':(230,140,50),'anak':(60,140,230),
          'pekerja':(240,200,60),'nelayan':(50,170,190),'warga':(200,90,90),
          'antre':(150,110,200),'konstruksi':(255,130,30)}
AGENTS=[]
def make_agents():
    rng=random.Random(7)
    # pejalan di ruas jalan (lane offset kecil tetap di jalan)
    for side in (0,1):
        for i in range(46):
            ri=rng.randrange(len(ROADS))
            role=['warga','pedagang','anak','pekerja'][i%4]
            AGENTS.append(dict(side=side,kind='road',road=ri,role=role,
                off=rng.uniform(0,ROAD_CUM[ri][-1]),speed=rng.uniform(14,26),
                lane=rng.uniform(-4,4),ph=rng.uniform(0,6.28)))
        for i in range(14):  # petani loop kecil di petak sawah
            AGENTS.append(dict(side=side,kind='sawah',role='petani',
                cx=1020+(i%5)*92,cy=690+(i//5)*58,ph=rng.uniform(0,6.28),
                speed=rng.uniform(0.25,0.45)))
        for i in range(8):   # pasar
            AGENTS.append(dict(side=side,kind='market',role='pedagang',
                cx=MARKET[0]-110+i*30,cy=MARKET[1]+64,ph=rng.uniform(0,6.28),speed=0.5))
        for i in range(6):   # nelayan dermaga
            AGENTS.append(dict(side=side,kind='pier',role='nelayan',
                cx=PORT[0]+12+i*18,cy=PORT[1]-30,ph=rng.uniform(0,6.28),speed=0.4))
        for i in range(10):  # antre bansos (kiri ramai, kanan sedikit di pasar/balai)
            v=[V1,V2,V3,V4][i%4]
            AGENTS.append(dict(side=side,kind='queue',role='antre',
                cx=v[0]-30+(i%5)*15,cy=v[1]-6+((i//5)%2)*16,ph=rng.uniform(0,6.28),speed=0.3))
        for i in range(8):   # pekerja pabrik/bengkel
            AGENTS.append(dict(side=side,kind='factory',role='pekerja',
                cx=FACTORY[0]-52+i*13,cy=FACTORY[1]+22,ph=rng.uniform(0,6.28),speed=0.45))
    return AGENTS
AGENTS=A14.make_agents_v14(ROAD_PTS,ROAD_CUM)
def agent_pos(a,t,yf):
    return A14.agent_pos_v14(a,t,yf)
def _agent_pos_old(a,t,yf):
    k=a['kind']
    if k=='road':
        te=t if not (a['side']==0) else (t if t<230.3 else 230.3+0.55*(t-230.3))
        x,y=pos_on(ROAD_PTS[a['road']],ROAD_CUM[a['road']],a['off']+te*a['speed'])
        return x+a['lane']*0.4,y+a['lane']
    if k=='sawah':
        return a['cx']+math.sin(t*a['speed']+a['ph'])*26, a['cy']+math.cos(t*a['speed']*0.7+a['ph'])*13
    if k=='queue':
        if a['side']==1:  # kanan: warga di pasar, bukan antre bansos
            return MARKET[0]-60+(a['cx']%120), MARKET[1]+64+math.sin(t*0.8+a['ph'])*2
        return a['cx'], a['cy']+math.sin(t*0.8+a['ph'])*1.6
    return a['cx']+math.sin(t*a['speed']+a['ph'])*9, a['cy']+math.cos(t*a['speed']+a['ph'])*3
# truk: kanan 6 rute berbeda, kiri 2 rute lambat
TRUCK_ROUTES_R=[0,5,4,3,6,8]     # town-v4, town-v3, v2-v3, school-v2, town-factory, v1-sawah
TRUCK_ROUTES_L=[0,12]
def truck_pos(side,i,t,yf):
    routes=TRUCK_ROUTES_R if side==1 else TRUCK_ROUTES_L
    ri=routes[i%len(routes)]
    sp=46 if side==1 else 20
    te=t if side==1 else (t if t<336.8 else 336.8+0.4*(t-336.8))
    x,y=pos_on(ROAD_PTS[ri],ROAD_CUM[ri],i*260+te*sp)
    x2,y2=pos_on(ROAD_PTS[ri],ROAD_CUM[ri],i*260+te*sp+6)
    return x,y,math.atan2(y2-y,x2-x),ri
def draw_person(d,x,y,scale,col,ph,t):
    """Karakter pixel kecil: rambut, kepala, badan berwarna, kaki melangkah, bayangan."""
    s=max(0.16,scale); bob=1 if math.sin(t*7+ph)>0 else 0
    x,y=int(round(x)),int(round(y))
    hw=max(1,int(round(3.2*s))); hh=max(2,int(round(5.5*s)))
    d.ellipse([x-hw-1,y+8*s,x+hw+2,y+11*s],fill=(20,50,30,90))
    d.rectangle([x-hw,y-12*s-bob,x+hw,y-6*s-bob],fill=(245,205,165),outline=(90,60,40))
    d.rectangle([x-hw,y-12*s-bob,x+hw,y-10*s-bob],fill=(52,38,28))       # rambut
    d.rectangle([x-hw,y-6*s-bob,x+hw,y+3*s-bob],fill=col,outline=tuple(max(0,c-60) for c in col))
    sw=int(round(math.sin(t*7+ph)*2.6*s)); lw=max(1,int(round(1.7*s)))
    d.rectangle([x-lw+sw,y+3*s-bob,x+sw,y+9*s],fill=(48,48,72))
    d.rectangle([x-sw,y+3*s-bob,x+lw-sw,y+9*s],fill=(48,48,72))
def draw_truck(d,x,y,ang,scale,col):
    """Truk pixel detail. Kiri = flip HORIZONTAL saja, roda selalu di bawah."""
    s=max(0.16,scale); f=1 if math.cos(ang)>=0 else -1
    x,y=int(round(x)),int(round(y))
    L=max(9,int(round(38*s))); Hh=max(5,int(round(17*s)))
    x0,x1=x-L//2,x-L//2+L; y1=y+max(2,int(round(6*s))); y0=y1-Hh
    d.ellipse([x0-1,y1+1,x1+2,y1+max(3,int(4*s))],fill=(20,40,30,90))
    cab_w=max(5,int(round(L*0.30)))
    if f>0: cargo=(x0,y0,x1-cab_w,y1); cab=(x1-cab_w,y0+2,x1,y1)
    else:   cargo=(x0+cab_w,y0,x1,y1); cab=(x0,y0+2,x0+cab_w,y1)
    d.rectangle(cargo,fill=col,outline=(42,42,54),width=max(1,int(1.4*s)))
    for k in range(1,4):  # garis bak
        gx=cargo[0]+(cargo[2]-cargo[0])*k/4
        d.line([gx,cargo[1]+1,gx,cargo[3]-1],fill=tuple(max(0,c-46) for c in col),width=1)
    d.rectangle([cargo[0],cargo[1],cargo[2],cargo[1]+max(2,int(3*s))],fill=tuple(min(255,c+34) for c in col))
    d.rectangle(cab,fill=(66,128,192),outline=(42,42,54),width=max(1,int(1.4*s)))
    wy0,wy1=y0+3,y0+max(5,Hh//2)
    if f>0: d.rectangle([x1-cab_w+2,wy0,x1-2,wy1],fill=(196,230,248),outline=(42,42,54))
    else:   d.rectangle([x0+2,wy0,x0+cab_w-2,wy1],fill=(196,230,248),outline=(42,42,54))
    wr=max(2,int(round(4*s)))
    for wx in (x0+wr+1,x1-wr-1):
        d.ellipse([wx-wr,y1-wr,wx+wr,y1+wr],fill=(26,26,32),outline=(90,92,100))
        d.ellipse([wx-1,y1-1,wx+1,y1+1],fill=(185,190,200))

# ---------------- koreografi kamera ----------------
# fokus: B=both,L,R,S=side-scene ; titik, lebar crop dunia (zoom)
# Shot plan v14 (swarm2): pusat kiri/kanan + divider + zoom beda tiap shot,
# framing_key unik 33/33. Segmen samping P0 swarm3 (10 segmen unik tersebar
# sampai akhir, bukan 5 frame lama mengelompok di awal).
_PLAN=json.load(open(f'{OUT}/parallel/shotplan-v14.json'))['shots']
_PLAN=json.load(open(f'{OUT}/parallel/shotplan-v14.json'))['shots']
ACTIVITY=[(_sh['activity_left'],_sh['activity_right']) for _sh in _PLAN]
# v16: beatplan kalimat swarm1 (80 beat) dipetakan ulang ke alignment-v16
# (jeda narasi dilegakan swarm6) via pemetaan linear per-baris bounds lama->baru.
_OLD_BOUNDS=json.load(open(f'{OUT}/alignment.json'))['line_bounds']
def _remap_t(t):
    for i in range(33):
        if t<=_OLD_BOUNDS[i+1] or i==32:
            u=(t-_OLD_BOUNDS[i])/max(1e-9,_OLD_BOUNDS[i+1]-_OLD_BOUNDS[i])
            return BOUNDS[i]+u*(BOUNDS[i+1]-BOUNDS[i])
    return BOUNDS[-1]
BEATPLAN_NAME='beatplan-v23.json'
_BEATS_RAW=json.load(open(f'{OUT}/parallel/{BEATPLAN_NAME}'))['beats']
BEATS=[]; BEAT_META=[]
for _b in _BEATS_RAW:
    _mode=_b['mode']; _foc=tuple(_b['focus']); _zw=_b['zoomW'] or 1500
    _dx=_b['divider_dx'] if _b['divider_dx'] is not None else 480
    if _mode=='side': _cm='side'; _zL=_zR=1500
    elif _mode=='single-left': _cm='single_left'; _zL=_zw; _zR=1500
    elif _mode=='single-right': _cm='single_right'; _zL=1500; _zR=_zw
    elif _mode=='zoom-left': _cm='split'; _zL=_zw; _zR=1500
    elif _mode=='zoom-right': _cm='split'; _zL=1500; _zR=_zw
    else: _cm='split'; _zL=_zR=_zw
    BEATS.append(dict(t0=_b['t0'],t1=_b['t1'],mode=_cm,dx=float(_dx),
                      cL=_foc,cR=_foc,zL=float(_zL),zR=float(_zR),
                      seg=_b['side_seg'],line=_b['line']-1))
    BEAT_META.append(_b)
BEATS[-1]['t1']=TOTAL_S
_CAM=CameraV16(BEATS,transition_s=0.4,total_s=TOTAL_S)
def cam_at(t):
    return _CAM.cam_at(t)  # hold DIAM persis, tanpa napas zoom/drift
SHOTS=[]
KEYS=[]
# side scenes three.js registry (frame lama, komposisi utuh)
SIDE_DIR=f'{OUT}/side3d/frames'
SIDE_DIR_V15=os.path.join(ROOT,'v15-landscape','side3d','frames')
_side_lists={}; _side_grade_cache={}
_CUR_T=[0.0]
import scenes33_v23 as _scene23
def side_frame(seg,u):
    if seg and seg.startswith('line'):
        return _scene23.draw_scene_v23(int(seg[4:]),_CUR_T[0],u)
    return _scene23.draw_scene_v23(29,_CUR_T[0],0.55)

# ---------------- render frame ----------------
CH=418; CY0=44
LABELS=[('GUNUNG',MTN),('HUTAN',(1300,300)),('DANAU',LAKE),('SAWAH',SAWAH),
 ('DESA OWO',V1),('PASAR',MARKET),('PELABUHAN',PORT),('KOTA',TOWN)]
WAVE_PTS=[(480,1285),(900,1320),(1350,1300),(1660,1080),(150,900),(1690,430),(240,240)]
_isl_cache={}
def island_cached(side,yf):
    k=(side,int(yf*36))
    if k not in _isl_cache:
        if len(_isl_cache)>6: _isl_cache.clear()
        _isl_cache[k]=island_at(side,yf)
    return _isl_cache[k]
def panel(side,cx,cy,zw,pw,t,yf,line,label_alpha=1.0):
    """Dunia pixel detail: base sprite per-pixel di-crop langsung ke panel
    (TANPA downscale /3 + posterize v12). Zoom jauh BOX (detail rata-rata
    tetap bertekstur), zoom dekat NEAREST (pixel tajam). Agen/truk digambar
    di resolusi panel. Label sesudahnya tetap tajam."""
    zw=min(zw, pw*IH/CH, IW); zh=zw*CH/max(40,pw)
    cx=max(zw/2,min(IW-zw/2,cx)); cy=max(zh/2,min(IH-zh/2,cy))
    isl=island_cached(side,yf)
    box=(cx-zw/2,cy-zh/2,cx+zw/2,cy+zh/2)
    scale=pw/zw
    im=isl.resize((max(40,pw),CH),Image.NEAREST,box=box)  # v22 tepi pixel keras
    d=ImageDraw.Draw(im,'RGBA'); sc=scale; sw,sh=pw,CH
    def X(x): return (x-cx)*sc+sw/2
    def Y(y): return (y-cy)*sc+sh/2
    dst=disaster_state(t,side,BOUNDS,SENT)   # swarm7: envelope kontinu fungsi t
    draw_flood_layer(d,dst,side,X,Y,sc)      # genangan di bawah agen
    J23.draw_bridges(d,side,int(yf),X,Y,sc)  # v23 dek di atas koridor bencana
    if side==1 and yf>=3: A14.draw_irrigation_flow(d,X,Y,sc,t)
    for i,(wx,wy) in enumerate(WAVE_PTS):
        ph=((t*0.22+i*0.37)%1.0)
        if ph>0.55: continue
        a=int(150*math.sin(math.pi*ph/0.55)); r=max(3,(16+ph*34)*sc)
        d.arc([X(wx)-r,Y(wy)-r*0.35,X(wx)+r,Y(wy)+r*0.35],15,165,fill=(235,248,255,a),width=2)
    if side==1 and yf>=5:
        s2=min(0.98,0.62+(min(10,yf)-5)*0.075)  # v23 obj5 ikut draw_factory
        for k in range(2):
            chx=FACTORY_SITE[0]+(34+k*28)*s2; chy=FACTORY_SITE[1]-118*s2
            for j in range(4):
                u=((t*0.35+j*0.25+k*0.4)%1.0)
                px,py=X(chx+u*36),Y(chy-u*95); r=max(2,(8+u*22)*sc)
                d.ellipse([px-r,py-r*0.7,px+r,py+r*0.7],fill=(240,242,245,int(115*(1-u))))
    ntr=6 if side==1 else 2
    if side==1 and yf<1: ntr=2
    for i in range(ntr):
        x,y,ang,ri=truck_pos(side,i,t,yf)
        draw_truck(d,X(x),Y(y),ang,sc*1.12,(238,142,48) if side==1 else (176,154,120))
    _act=ACTIVITY[line][side].lower()
    _draw=[]
    for a in AGENTS:
        if a['side']!=side: continue
        if a['kind']=='queue' and side==1 and yf>=5: continue
        if a['kind']=='factory' and side==1 and yf<5: continue
        x,y=agent_pos(a,t,yf)
        if -16<X(x)<sw+16 and -12<Y(y)<sh+12: _draw.append((y,a,x))
    for a in A14.extra_agents(side,yf):
        if 'antre' in _act or 'bansos' in _act or line in (3,9,17):
            _draw.append((a['cy'],a,a['cx']))
    if side==1:
        for idx,(a2,b2,bend,yr) in enumerate(ROADS):
            if yr-1<=yf<yr:
                pts=ROAD_PTS[idx]; pp=pts[min(len(pts)-1,int(len(pts)*(yf-(yr-1))))]
                _crng=random.Random(8800)
                for i in range(5):
                    _ca=dict(side=1,kind='konstruksi',role='konstruksi',
                             cx=pp[0]-24+i*12,cy=pp[1]+16+(i%2)*10,amp=2.0,
                             ph=i*2.1,speed=0.7,**A14._look(_crng,'konstruksi'))
                    _draw.append((_ca['cy'],_ca,_ca['cx']))
                d.rectangle([X(pp[0]+18),Y(pp[1]-6),X(pp[0]+52),Y(pp[1]+12)],fill=(250,180,40),outline=(90,70,20))
    for _yy,a,x in sorted(_draw,key=lambda z:z[0]):   # y-sort, warna per individu
        _x,_y=agent_pos(a,t,yf) if a['kind']!='konstruksi' else (a['cx'],a['cy'])
        A14.draw_person_v14(d,X(_x),Y(_y),sc*0.62,a,t)  # v23 obj5: tinggi 21*0.62=13px = pintu
    # Owo tampil di peta semua tahun (penanda + label), posisi ikut cerita
    owo_pt=V1 if yf<5 else (TOWN if side==1 else V4)
    ox,oy=X(owo_pt[0]+54),Y(owo_pt[1]+34)
    if 10<ox<sw-10 and 60<oy<sh-8:
        r=max(7,13*sc); d.ellipse([ox-r,oy-r,ox+r,oy+r],outline=(255,214,64),width=3)
        draw_person(d,ox,oy+4,sc*0.68,(40,110,220),0,t)  # v23 obj5: Owo 14px, tetap muat pintu
    draw_weather_layer(d,dst,t,sw,sh,X,Y,sc)   # awan/hujan/kilat bertahap
    draw_aftermath_layer(d,dst,side,t,X,Y,sc,font)
    return im
def rain(d,pw,t,n,ph=209,slant=5):
    rng=random.Random(int(t*9))
    for _ in range(n):
        x=rng.uniform(-10,pw); y=rng.uniform(0,ph)
        d.line([x,y,x-slant,y+9],fill=(190,220,250,150),width=1)
def face(d,cx,cy,r,val):
    col=(70,200,110) if val>=60 else (245,195,70) if val>=35 else (235,95,80)
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(255,214,150),outline=col,width=3)
    d.ellipse([cx-r*0.42,cy-r*0.3,cx-r*0.14,cy-r*0.02],fill=(50,40,30))
    d.ellipse([cx+r*0.14,cy-r*0.3,cx+r*0.42,cy-r*0.02],fill=(50,40,30))
    if val>=60: d.arc([cx-r*0.5,cy-r*0.05,cx+r*0.5,cy+r*0.72],15,165,fill=(50,40,30),width=3)
    elif val>=35: d.line([cx-r*0.4,cy+r*0.42,cx+r*0.4,cy+r*0.42],fill=(50,40,30),width=3)
    else: d.arc([cx-r*0.5,cy+r*0.18,cx+r*0.5,cy+r*0.95],195,345,fill=(50,40,30),width=3)
def strip(d,x,side,yf,label):
    val=sat(side,yf); wdt=252
    d.rounded_rectangle([x,86,x+wdt,140],12,fill=(6,14,28,205),
                        outline=(255,120,90) if side==0 else (90,200,140),width=2)
    face(d,x+30,113,19,val)
    d.text((x+58,100),label,font=font(13),fill=(200,220,245),anchor='lm')
    d.text((x+58,124),f'{val:.0f}% puas',font=font(19),fill='white',anchor='lm')
    d.rounded_rectangle([x+150,116,x+238,130],6,fill=(255,255,255,55))
    bw=max(8,88*val/100)
    d.rounded_rectangle([x+150,116,x+150+bw,130],6,
                        fill=(70,200,110) if val>=60 else (245,195,70) if val>=35 else (235,95,80))
def popup(im,t,line,t0=None):
    if line not in POPUPS: return im
    t0=(BOUNDS[line]+2.0) if t0 is None else t0; t1=min(BOUNDS[line+1]-0.8,t0+5.0)
    if not (t0<=t<=t1): return im
    title,sub,side=POPUPS[line]; title=('NAIK · ' if side==1 else 'TURUN · ')+title
    uin=ss((t-t0)/0.55); uout=ss((t1-t)/0.5); u=min(uin,uout)
    scale=0.82+0.18*ease_out_back((t-t0)/0.55)
    pw,ph=int(380*scale),int(86*scale)
    x=26 if side==0 else W-26-pw
    y=int(H-92-ph+(1-u)*46)
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    d.rounded_rectangle([x,y,x+pw,y+ph],16,fill=(10,20,38,int(232*u)),
                        outline=(255,150,90,int(255*u)) if side==0 else (100,220,150,int(255*u)),width=3)
    d.text((x+pw/2,y+ph*0.34),title,font=font(max(16,int(27*scale))),
           fill=(255,235,180,int(255*u)),anchor='mm')
    d.text((x+pw/2,y+ph*0.72),sub,font=font(max(12,int(17*scale)),False),
           fill=(225,238,252,int(255*u)),anchor='mm')
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
def card(im,t,line,t0=None):
    if line not in (18,29): return im
    t0=(BOUNDS[line]+1.2) if t0 is None else t0; u=ss((t-t0)/0.8)*ss((BOUNDS[line+1]-t)/0.7)
    cu=ss((t-t0-0.4)/3.2)  # count-up angka mengikuti kalimat vonis
    if u<=0: return im
    yr=5 if line==18 else 10
    rows=[('Kepuasan',f"{round(SAT_L[0]+(SAT_L[yr]-SAT_L[0])*cu)}%",f"{round(SAT_R[0]+(SAT_R[yr]-SAT_R[0])*cu)}%"),
          ('Inflasi','175' if yr==5 else '175','92'),
          ('Desa terhubung','0/4','4/4'),
          ('Kas','menipis' if yr==5 else 'MINUS','surplus' if yr==5 else 'hampir 2×')]
    scale=0.9+0.1*ease_out_back((t-t0)/0.8)
    cw,chh=int(560*scale),int(292*scale); x=(W-cw)//2; y=112
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    d.rounded_rectangle([x,y,x+cw,y+chh],20,fill=(8,17,34,int(238*u)),outline=(255,210,80,int(255*u)),width=3)
    d.text((W/2,y+34),f'ANGKA TAHUN {yr}',font=font(28),fill=(255,225,130,int(255*u)),anchor='mm')
    d.text((x+cw*0.56,y+72),'BANSOS',font=font(17),fill=(255,150,120,int(255*u)),anchor='mm')
    d.text((x+cw*0.84,y+72),'INFRASTRUKTUR',font=font(17),fill=(120,230,160,int(255*u)),anchor='mm')
    yy=y+104
    for _ri,(lab,a,b) in enumerate(rows):
        _ru=ss((t-t0-0.5-_ri*0.55)/0.6)
        if _ru<=0: yy+=44; continue
        d.text((x+34,yy),lab,font=font(19,False),fill=(220,233,248,int(255*u)),anchor='lm')
        d.text((x+cw*0.56,yy),a,font=font(23),fill=(255,255,255,int(255*u)),anchor='mm')
        d.text((x+cw*0.84,yy),b,font=font(23),fill=(255,255,255,int(255*u)),anchor='mm')
        yy+=44
    for k in range(14):  # partikel bergerak anti-freeze di kartu
        px=x+20+((k*97+t*36)%max(60,cw-40)); py=y+18+((k*61+t*22)%max(60,chh-36))
        d.ellipse([px-3,py-3,px+3,py+3],fill=(255,220,120,int(170*u)))
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
def sentences(line):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+',line) if s.strip()]
def _ambient(im,t):
    """Gerak hidup area-besar tiap frame: bayangan awan, burung, kilau.
    Anti-freeze hold/card tanpa menggerakkan kamera."""
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    for i in range(3):
        cx=((t*(14+i*5)+i*340)%1250)-150; cy=78+i*92+18*math.sin(t*0.7+i)
        d.ellipse([cx-95,cy-20,cx+95,cy+20],fill=(10,25,45,34))
    for i in range(7):
        bx=((t*(34+i*4)+i*173)%1080)-60; by=66+((i*53)%210)+9*math.sin(t*2.1+i*1.7)
        w=7+2*math.sin(t*9+i)
        d.line([bx-w,by,bx,by-4],fill=(20,35,55,190),width=3)
        d.line([bx,by-4,bx+w,by],fill=(20,35,55,190),width=3)
    for i in range(26):
        px=(i*137+t*(22+(i%5)*7))%W; py=58+((i*89)%386)
        a=int(90+80*math.sin(t*3+i*2.3))
        d.ellipse([px-2,py-2,px+2,py+2],fill=(255,244,190,max(0,a)))
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
def _bust(d,cx,cy,name,sub,col,flip,t):
    bob=int(3*math.sin(t*3.2+cx)); cy+=bob
    d.rounded_rectangle([cx-92,cy+58,cx+92,cy+112],14,fill=(8,16,30,225),outline=col,width=3)
    d.text((cx,cy+76),name,font=font(24),fill=(255,255,255),anchor='mm')
    d.text((cx,cy+99),sub,font=font(14),fill=col,anchor='mm')
    d.rectangle([cx-34,cy+18,cx+34,cy+62],fill=col,outline=(30,30,40),width=3)
    d.ellipse([cx-38,cy-58,cx+38,cy+22],fill=(245,205,165),outline=(30,30,40),width=3)
    d.rectangle([cx-38,cy-58,cx+38,cy-38],fill=(52,38,28))
    blink=1 if (t*0.8+cx)%3.4<0.12 else 0
    for ex in (-16,16):
        if blink: d.line([cx+ex-7,cy-14,cx+ex+7,cy-14],fill=(30,30,40),width=3)
        else: d.ellipse([cx+ex-5,cy-20,cx+ex+5,cy-8],fill=(30,30,40))
    d.line([cx-24,cy-28,cx-6,cy-28],fill=(30,30,40),width=4)
    d.line([cx+24,cy-28,cx+6,cy-28],fill=(30,30,40),width=4)
    d.arc([cx-16,cy-6,cx+16,cy+14],15,165,fill=(30,30,40),width=3)  # senyum hadap depan
    d.rectangle([cx-10,cy+14,cx+10,cy+24],fill=(245,205,165))  # leher
    d.polygon([(cx-16,cy+20),(cx+16,cy+20),(cx,cy+38)],fill=(255,255,255))  # kerah V depan
    _ox=cx-flip*58; _oy=cy+52+int(4*math.sin(t*3.1+cx))
    d.line([cx-flip*30,cy+38,_ox,_oy],fill=(30,30,40),width=7)
    d.ellipse([_ox-8,_oy-8,_ox+8,_oy+8],fill=(245,205,165),outline=(30,30,40),width=2)
    hx=cx+flip*72; hy=cy+28+int(5*math.sin(t*4+cx))
    d.line([cx+flip*30,cy+38,hx,hy],fill=(30,30,40),width=7)
    d.ellipse([hx-8,hy-8,hx+8,hy+8],fill=(245,205,165),outline=(30,30,40),width=2)
def _hook_faces(im,t):
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    _bust(d,128,318,'WOWO','BANSOS TIAP BULAN!',(255,150,90),1,t)
    _bust(d,832,318,'WIWI','JALAN + IRIGASI!',(100,220,150),-1,t)
    r=30+int(3*math.sin(t*5))
    d.ellipse([W/2-r,292-r,W/2+r,292+r],fill=(255,210,80),outline=(90,70,20),width=3)
    d.text((W/2,292),'VS',font=font(24),fill=(90,70,20),anchor='mm')
    return Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
_anchor_cache=None
def frame(t):
    _CUR_T[0]=t

    line=line_at(t); yf=year_frac(t); cam=cam_at(t)
    dx=int(max(0,min(W,cam['dx'])))
    im=Image.new('RGB',(W,H),(10,20,38))
    la=cam.get('label_alpha',(1,1))
    _single=_meta_mode=str(BEAT_META[cam.get('beat_index',0)].get('mode') if cam.get('beat_index',0)<len(BEAT_META) else cam.get('mode')).replace('-','_')
    # v22 KONSEP: 1 pulau, 2 universe. Beat peta satu versi = pulau sama
    # full-frame versi itu (transisi wipe dari versi lain di awal beat);
    # split/card = perbandingan dua universe berlabel, bukan 2 pulau.
    _bi0=cam.get('beat_index',0); _bm=BEAT_META[_bi0] if _bi0<len(BEAT_META) else {}
    _bu=clamp01((t-_bm.get('t0',t))/0.7) if _bm else 1.0
    def _sea_bg():
        bg=Image.new('RGB',(W,H),(10,20,38)); dd=ImageDraw.Draw(bg)
        for _yy in range(CY0,CY0+CH):
            _c=(18+int(22*(_yy-CY0)/CH),72+int(50*(_yy-CY0)/CH),128+int(55*(_yy-CY0)/CH))
            dd.line([(0,_yy),(W,_yy)],fill=_c)
        return bg
    def _one_universe(sd,cx,cy,zw):
        bg=_sea_bg()
        if zw>=1700:  # pulau utuh fit-contain
            _pw=647; bg.paste(panel(sd,900,675,1800,_pw,t,yf,line,la[sd]),((W-_pw)//2,CY0))
        else:          # zoom satu versi full-frame
            bg.paste(panel(sd,cx,cy,zw,W,t,yf,line,la[sd]),(0,CY0))
        return bg
    _uni_side=None; _bg=UMAP[line+1]['bg_side']
    if _single in ('single_left','single_right','zoom-left','zoom-right') or (cam.get('side_layers') and _bg is not None):
        # beat samping: latar = satu universe (berganti per baris), ditutup adegan
        if _bi0==0: _uni_side=1
        elif _single in ('single_left','zoom-left'): _uni_side=0
        elif _single in ('single_right','zoom-right'): _uni_side=1
        else: _uni_side=_bg
        _cx,_cy,_zw=(_bm.get('focus',[900,675])[0],_bm.get('focus',[900,675])[1],_bm.get('zoomW') or 1200) if _single in ('zoom-left','zoom-right') else ((cam['cL'][0],cam['cL'][1],cam['zL']) if _uni_side==0 else (cam['cR'][0],cam['cR'][1],cam['zR']))
        if _bi0==0 or _single not in ('single_left','single_right','zoom-left','zoom-right'): _cx,_cy,_zw=900,675,1800
        im=_one_universe(_uni_side,_cx,_cy,_zw)
        if _bu<1 and _single in ('single_left','single_right','zoom-left','zoom-right'):
            im=UNI.universe_transition(_one_universe(1-_uni_side,_cx,_cy,_zw),im,_bu,mode='crack')
    else:
        # perbandingan dua universe pulau yang sama (split berlabel versi)
        dx=W//2
        im.paste(panel(0,900,675,1800,dx,t,yf,line,la[0]),(0,CY0))
        im.paste(panel(1,900,675,1800,W-dx,t,yf,line,la[1]),(dx,CY0))
    # adegan samping v14: layer crossfade di jeda, match-move scale, TANPA
    # crop Ken Burns/partikel penutup; frame utuh, idx monoton (swarm3+4)
    # v15 swarm5: komposit ternormalisasi S->S (bocor pixel u(1-u) maks 25%
    # di blend berurutan v14 -> 0): campur layer samping dulu, blend ke
    # pixel sekali dengan total alpha.
    _layers=[L for L in cam.get('side_layers',[]) if L[1]>0.01]
    if _layers:
        _tot=sum(clamp01(L[1]) for L in _layers); _acc=None; _w=0.0
        for seg,alpha,u,scale,ox,oy in _layers:
            sf=side_frame(seg,u)
            if scale>1.001:
                cw,ch=int(W/scale),int(H/scale)
                x0=int((W-cw)*ox); y0=int((H-ch)*oy)
                sf=sf.crop((x0,y0,x0+cw,y0+ch)).resize((W,H),Image.BILINEAR)
            a=clamp01(alpha)
            _acc=sf if _acc is None else Image.blend(_acc,sf,a/max(1e-6,_w+a)); _w+=a
        im=Image.blend(im,_acc,clamp01(_tot))
    im=_ambient(im,t)
    im=pixel_grade(im)  # v22 pixel WorldBox: sel keras+palet tangga, HUD sesudahnya tajam
    # ---- HUD+label v18: jadwal hud{} beatplan, panel band atas, maks2 lapis ----
    _bi=cam.get('beat_index',0); _meta=BEAT_META[_bi] if _bi<len(BEAT_META) else {}
    _hook=_bi==0; _hud=_meta.get('hud') or {}; _layer=_hud.get('layer')
    _win=_hud.get('window'); _inwin=bool(_win and _win[0]<=t<=_win[1])
    _alpha=HUD.toast_alpha(t,_win[0],_win[1]) if _inwin else 0.0
    _fl=_meta.get('face_layer') or ''
    _owo=False  # v22: inset foto/kartu pojok dihapus (koreksi mas)
    _side_active=any(a>0.01 for _seg,a,*_r in cam.get('side_layers',[]))
    _flags=dict(hook=_hook,verdict=(_layer in ('verdict','card') and _inwin),
                toast=(_layer=='toast' and _inwin),strip=(_layer=='strip' and _inwin),
                owo=_owo,pill=True,subtitle=True)
    # label peta anti-tabrakan (maks6 global), mati saat suppress/side/hook
    if not _hud.get('suppress_map_labels') and not _side_active and not _hook and _bi not in AKHIR.AKHIR_BEATS:
        _anchor=('kiri' if _fl.endswith('kiri') else 'kanan') if _owo else None
        _toast_side=(_hud.get('toast') or {}).get('side') if _layer=='toast' else None
        _hud_rects=LAB.hud_rects_frame(hook=_hook,card=None,toast_side=_toast_side,
            strip=_layer=='strip',chip=True,owo_anchor=_anchor)
        _foc=_meta.get('focus_label')
        if _uni_side is not None:
            _zw2=1800 if _single in ('single_left','single_right') else (cam['zL'] if _uni_side==0 else cam['zR'])
            _panels=[dict(side=_uni_side,x0=(W-647)//2 if _zw2>=1700 else 0,pw=647 if _zw2>=1700 else W,cx=900 if _zw2>=1700 else (cam['cL'][0] if _uni_side==0 else cam['cR'][0]),cy=675 if _zw2>=1700 else (cam['cL'][1] if _uni_side==0 else cam['cR'][1]),zw=_zw2,focus_label=_foc,is_focus=True)]
        else:
            _panels=[dict(side=0,x0=0,pw=W//2,cx=900,cy=675,zw=1800,focus_label=_foc,is_focus=True),
                     dict(side=1,x0=W//2,pw=W//2,cx=900,cy=675,zw=1800,focus_label=_foc,is_focus=True)]
        _owo_pts={}
        for _p in _panels:
            _pt=V1 if yf<5 else (TOWN if _p['side']==1 else V4)
            _owo_pts[_p['side']]=(_pt[0]+54,_pt[1]+34)
        im=LAB.draw_labels(im,LAB.plan_labels(_panels,mode=cam.get('mode'),hud_rects=_hud_rects,owo_points=_owo_pts))
    d=ImageDraw.Draw(im,'RGBA'); da=cam.get('divider_alpha',1.0)
    if _uni_side is None and not _side_active and da>0.02:
        d.rectangle([dx-2,CY0,dx+2,CY0+CH],fill=(255,255,255,int(220*da)))
        d.ellipse([dx-14,272,dx+14,298],fill=(255,210,80,int(255*da)),outline=(90,70,20),width=2)
    if HUD.should_show('hook',_flags):
        im=HUD.draw_hook_title(im,alpha=1.0,progress=clamp01(t/0.6)); im=_hook_faces(im,t)
    elif _inwin and _layer in ('verdict','card') and _bi not in AKHIR.AKHIR_BEATS:
        _card=_hud.get('card') or {}; _kind=_card.get('kind')
        _prog=clamp01((t-_win[0])/max(0.1,(_win[1]-_win[0])*0.85))
        _center='none' if HUD.should_show('owo',_flags) else 'vs'
        if _kind=='kas': im=HUD.draw_kas_card(im,alpha=_alpha,progress=_prog)
        elif _kind=='choice': im=HUD.draw_choice_card(im,alpha=_alpha,progress=_prog,center=_center)
        else: im=HUD.draw_verdict_bar(im,_card.get('left',0),_card.get('right',0),_card.get('label',''),alpha=_alpha,progress=_prog,center=_center)
    elif _inwin and _layer=='toast' and _bi not in AKHIR.AKHIR_BEATS and not _side_active:
        im=HUD.draw_toast(im,_hud.get('toast') or {},alpha=_alpha)
    elif _inwin and _layer=='strip' and _bi not in AKHIR.AKHIR_BEATS:
        im=HUD.draw_strip_episodic(im,sat(0,yf),sat(1,yf),alpha=_alpha,year=(_hud.get('strip') or {}).get('year'))
    elif _hud.get('chip_allowed') and _inwin and not _side_active and _bi not in AKHIR.AKHIR_BEATS:
        im=HUD.draw_year_chip(im,LINE_YEAR[line],age=7+LINE_YEAR[line],alpha=0.92)
    # v22: inset foto/kartu pojok dihapus total
    _akhir=AKHIR.AKHIR_BEATS.get(_bi)
    if _akhir:
        _prog=clamp01((t-_bm.get('t0',t))/max(0.1,(_bm.get('t1',t+1)-_bm.get('t0',t))*0.85))
        im=AKHIR.apply_akhir(im,t,_akhir,alpha=1.0,progress=_prog)
    elif _hook:
        im=UNI.draw_split_banner(im)
    elif _side_active:
        pass  # penanda universe sudah digambar scenes33_v23 (chip benar arah)
    else:
        im=UNI.draw_universe_label(im,_uni_side) if _uni_side is not None else UNI.draw_split_banner(im)
    # iris transisi antar-beat (cover_alpha swarm2): gelap sesaat di batas
    _iris=cam.get('iris') or {}
    if _iris.get('active'):
        _ca=_iris.get('cover_alpha',0)
        if _ca>0.01:
            ov=Image.new('RGBA',(W,H),(5,10,22,int(235*_ca)))
            im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
    if not _hook: im=SUB.draw_subtitle(im,t,_SUB)
    d=ImageDraw.Draw(im,'RGBA')
    tx0,tx1,ty=60,W-60,H-68
    d.rounded_rectangle([tx0,ty-3,tx1,ty+3],3,fill=(255,255,255,70))
    d.rounded_rectangle([tx0,ty-3,tx0+max(8,(tx1-tx0)*min(1,t/TOTAL_S)),ty+3],3,fill=(255,210,80,255))
    for k in range(11):
        x=tx0+(tx1-tx0)*k/10
        d.ellipse([x-4,ty-4,x+4,ty+4],fill=(255,255,255,200))
    return im

def render_chunk(f0,f1,out):
    load_bases()
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264',
         '-preset','medium','-crf','19','-pix_fmt','yuv420p',out]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for f in range(f0,f1):
        p.stdin.write(frame(f/FPS).tobytes())
        if f%480==0: print(out,f-f0,'/',f1-f0,flush=True)
    p.stdin.close(); p.wait()
    print('chunk done',out,f1-f0,'frames rc',p.returncode,flush=True)
def qa_agents():
    load_bases(); tot=water=offroad=0; routes=set()
    # jarak ke ruas jalan (sampel titik ruas)
    road_pts=[p for pts in ROAD_PTS for p in pts]
    for ti in range(0,int(TOTAL_S),2):
        yf=year_frac(ti)
        for a in AGENTS:
            if a['kind']=='queue' and a['side']==1 and yf>=5: continue
            if a['kind']=='factory' and a['side']==1 and yf<5: continue
            x,y=agent_pos(a,ti,yf); tot+=1
            if not (0<x<IW and 0<y<IH) or not LAND[int(y),int(x)]: water+=1; continue
            if a['kind']=='road' and DIST_ROAD is not None and DIST_ROAD[int(y),int(x)]>16:
                offroad+=1
        for side in (0,1):
            for i in range(6 if side==1 else 2):
                routes.add((side,truck_pos(side,i,ti,yf)[3]))
    print(json.dumps(dict(samples=tot,di_air=water,pejalan_di_luar_jalan=offroad,
        rute_truk=sorted([list(r) for r in routes]),
        grid=GRID,canvas=[IW,IH],frames=TOTAL_FRAMES,total_s=round(TOTAL_S,2))))
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'stills'
    if mode=='bases': build_bases()
    elif mode=='qa': qa_agents()
    elif mode=='qa-place':
        for side in (0,1):
            for yr in range(11): draw_base(side,yr)
        bad=0; by={}
        # validasi ulang independen: cek tiap placement thd air/sungai/jalan
        for name,rect,side,yr,kind in PLACEMENTS:
            x0,y0,x1,y1=rect; vs=[]
            if any(ELEV[yy,xx]<=0.09 for yy in range(max(0,int(y0)),min(IH,int(y1)+1),5)
                   for xx in range(max(0,int(x0)),min(IW,int(x1)+1),5)): vs.append('air')
            if min(_rect_pt_dist(rect,*q) for q in RIVER_DENSE)<24: vs.append('sungai')
            if min(_rect_pt_dist(rect,*q) for q in ROAD_DENSE)<(10 if kind=='field' else 13): vs.append('jalan')
            if vs: bad+=1; by[name]=by.get(name,0)+1
        print(json.dumps(dict(placements=len(PLACEMENTS),melanggar=bad,per_objek=by)))
    elif mode=='qa-cam':
        prev=None; mx={'dx':0,'c':0,'z':0,'side':0}
        for f in range(TOTAL_FRAMES):
            c=cam_at(f/FPS)
            if prev:
                mx['dx']=max(mx['dx'],abs(c['dx']-prev['dx']))
                mx['c']=max(mx['c'],math.hypot(c['cL'][0]-prev['cL'][0],c['cL'][1]-prev['cL'][1]),
                            math.hypot(c['cR'][0]-prev['cR'][0],c['cR'][1]-prev['cR'][1]))
                mx['z']=max(mx['z'],abs(math.log(c['zL']/prev['zL'])),abs(math.log(c['zR']/prev['zR'])))
                mx['side']=max(mx['side'],abs(c['side']-prev['side']))
            prev=c
        print(json.dumps(dict(delta_maks_per_frame={k:round(v,4) for k,v in mx.items()},
            frames=TOTAL_FRAMES,total_s=round(TOTAL_S,2))))
    elif mode=='chunk':
        render_chunk(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
    elif mode=='info':
        print(json.dumps(dict(out=OUT,bases=BASE_NAME,beatplan=BEATPLAN_NAME,
            audio=AUDIO,audio_ada=os.path.isfile(AUDIO),
            hud=HUD.__name__,labels=LAB.__name__,camera=_cam_mod.__name__,
            frames=TOTAL_FRAMES,total_s=round(TOTAL_S,2),beats=len(BEATS),
            side_segs=sorted({b['seg'] for b in BEATS if b.get('seg')}))))
    elif mode=='stills':
        load_bases()
        times=[float(x) for x in sys.argv[2:]] or [2,20,32,44,56,70,84,95,110,126,140,152,165,181,195,209,224,238,256,271,286,302,317,331,347,361,375,390,405,421,438,453,467]
        for i,t in enumerate(times):
            _nm=f'still-t{t:g}.png' if len(sys.argv)>2 else f'shot-{i+1:02d}-t{t:g}.png'
            frame(t).save(f'{OUT}/stills/{_nm}')
            print('still',_nm,t,flush=True)
    elif mode=='shotlist':
        for i in range(33):
            foc,ptL,ptR,zL,zR,dxv,seg=SHOTS[i]
            print(f"{i+1:02d} {BOUNDS[i]:6.1f}-{BOUNDS[i+1]:6.1f}s th{LINE_YEAR[i]} {EXTRA[i]} "
                  f"fokus={foc} L={ptL}@{zL} R={ptR}@{zR} dx={dxv} side={seg} popup={POPUPS.get(i,('','',''))[0]}")
        print('keys:',len(KEYS))
        for t,st,lab in KEYS[::4]: print(f'  key {t:7.2f} dx={st["dx"]:.0f} zL={st["zL"]:.0f} zR={st["zR"]:.0f} {lab}')
