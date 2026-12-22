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
OUT=os.path.join(ROOT,'v22-landscape')
sys.path.insert(0,OUT)
def _bases_lengkap(d):
    return all(os.path.isfile(os.path.join(d,f'base-{s}-{y}.png'))
               for s in (0,1) for y in range(11))
# bases-v20 dipakai hanya bila lengkap 22 file; parsial (swarm lain
# masih jalan) -> fallback bases-v19 utuh, jangan campur tahun.
BASE_NAME='bases-v22'
BASE=os.path.join(OUT,BASE_NAME); os.makedirs(BASE,exist_ok=True); os.makedirs(OUT+'/stills',exist_ok=True)
AUDIO=os.path.join(OUT,'audio-v22.wav')  # mux parent; renderer video-saja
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

LINES=open(f'{OUT}/narasi-polos.txt').read().strip().split('\n')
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
EXTRA=['SATU PULAU DUA UNIVERSE','KENALKAN OWO','PEMILU PERTAMA','BANSOS 75%','BANGUN JALAN 75%',
 'PESTA vs CANGKUL','TAHUN 1: KIRI MENANG','HARGA NAIK DIAM-DIAM','PASAR IBU OWO',
 'ANTREAN MAKIN PANJANG','ASPAL PERTAMA','PETANI KE KOTA','TITIK BALIK','JEMBATAN & IRIGASI',
 'KAS MENIPIS','BANJIR TAHUN 4','BANTUAN TIGA ARAH','DUA KEHIDUPAN','ANGKA PERIODE PERTAMA',
 'PEMILU KEDUA','ANGKUTAN & PASAR','DUA ANAK, DUA JALAN','RUMAH MEMBAIK','BERLARI DI LUMPUR',
 'BADAI TAHUN 8','SESUDAH BADAI','KAS KIRI MINUS','PASAR YANG HIDUP','OWO 17 TAHUN',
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
       'market':MARKET,'factory':FACTORY,'sawah':SAWAH,'sawahW':(1012,430),'sawahE':(1436,430),'port':PORT,'lake':(1360,660)}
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
def _ground(d,x,y,w,s=1.0,yard=(176,164,110)):
    """Object menyatu tanah: halaman tile diskret, fondasi, bayangan kontak
    pixel offset tenggara, setapak dari pintu ke selatan (ke jalan)."""
    # halaman: petak tile sejajar grid 5px, warna tanah tangga diskret
    gx,gy=int((x-w/2-10*s)//5*5),int((y-6*s)//5*5)
    d.rectangle([gx,gy,gx+w+20*s,gy+16*s],fill=yard+(255,))
    for _tx in range(int(gx),int(gx+w+20*s),10):
        d.line([_tx,gy,_tx,gy+16*s],fill=(150,138,92,255),width=1)
    # setapak pintu -> selatan
    d.rectangle([x-4*s,y,x+4*s,y+14*s],fill=(198,182,138,255))
    for _ty in range(int(y),int(y+14*s),5):
        d.line([x-4*s,_ty,x+4*s,_ty],fill=(168,152,110,255),width=1)
    # bayangan kontak keras (bukan blur)
    d.rectangle([x-w/2+4*s,y-2*s,x+w/2+9*s,y+4*s],fill=(26,64,36,120))
    # fondasi tile
    d.rectangle([x-w/2-2*s,y-4*s,x+w/2+2*s,y+1*s],fill=(148,140,128,255),outline=(104,98,88,255))

def tree(d,x,y,s,rng,shade=0):
    v=int(abs(x*7+y*13))%3
    d.rectangle([x-7*s,y+3*s,x+10*s,y+7*s],fill=(26,64,36,110))  # bayangan kontak pixel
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
    d.rectangle([x-7*s,y+3*s,x+10*s,y+7*s],fill=(26,64,36,110))
    d.rectangle([x-1.6*s,y-2*s,x+1.6*s,y+6*s],fill=(92,60,34))
    for hw,oy in [(8,-3),(6.5,-9),(5,-15),(3.2,-21)]:
        d.polygon([(x-(hw+1)*s,y+oy*s),(x+(hw+1)*s,y+oy*s),(x,y+(oy-7)*s)],fill=(16,52,30))
        d.polygon([(x-hw*s,y+oy*s),(x+hw*s,y+oy*s),(x,y+(oy-7)*s)],fill=(30,96,54))
        d.polygon([(x-hw*s,y+oy*s),(x,y+oy*s),(x,y+(oy-7)*s)],fill=(48,126,70))
def sign_building(d,x,y,w,h,roof,wall,label,win_n=4):
    _ground(d,x,y,w,1.0)
    d.rectangle([x-w/2,y-h,x+w/2,y],fill=wall,outline=(74,54,38),width=2)
    d.rectangle([x+w/2-9,y-h,x+w/2,y],fill=tuple(max(0,c-28) for c in wall))
    for k in range(1,5):
        d.line([x-w/2+2,y-h+k*h/5,x+w/2-2,y-h+k*h/5],fill=tuple(max(0,c-22) for c in wall),width=1)
    top=y-h
    d.polygon([(x-w/2-6,top),(x+w/2+6,top),(x,top-20)],fill=roof,outline=tuple(max(0,c-55) for c in roof))
    for k in range(1,5):
        yy=top-k*4; ww=(w/2+6)*(1-k*0.19)
        d.line([x-ww,yy,x+ww,yy],fill=tuple(max(0,c-42) for c in roof),width=2)
    for i in range(win_n):
        wx=x-w/2+10+i*(w-28)/max(1,win_n-1)
        if abs(wx-x)<16: continue
        d.rectangle([wx,y-h+14,wx+13,y-h+30],fill=(150,205,235),outline=(74,54,38),width=2)
        d.line([wx+6,y-h+14,wx+6,y-h+30],fill=(74,54,38),width=1)
    d.rectangle([x-8,y-26,x+8,y],fill=(96,62,38),outline=(64,40,24),width=2)
    d.rectangle([x-13,y-3,x+13,y+2],fill=(150,140,125),outline=(100,95,85))
    tw=d.textlength(label,font=font(13))
    d.rectangle([x-tw/2-6,y-h+2,x+tw/2+6,y-h+20],fill=(245,240,220),outline=(120,90,60))
    d.text((x,y-h+11),label,font=font(13),fill=(140,45,35),anchor='mm')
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
    d.polygon([(x-w/2-5*s,top),(x+w/2+5*s,top),(x,top-14*s)],fill=roof,outline=tuple(max(0,c-55) for c in roof))
    for k in range(1,4):  # baris genteng
        yy=top-k*3.4*s; ww=(w/2+5*s)*(1-k*0.24)
        d.line([x-ww,yy,x+ww,yy],fill=tuple(max(0,c-42) for c in roof),width=max(1,int(1.2*s)))
    d.line([x,top-14*s,x-w/2-5*s,top],fill=tuple(min(255,c+36) for c in roof),width=max(1,int(1.4*s)))
    d.rectangle([x+w/2-8*s,top-13*s,x+w/2-3*s,top-6*s],fill=(150,90,70),outline=(100,60,45))
    d.rectangle([x-3.5*s,y-11*s,x+3.5*s,y],fill=(96,62,38),outline=(64,40,24))
    d.ellipse([x+1*s,y-6*s,x+2.6*s,y-4.4*s],fill=(245,205,80))
    for wx in (x-w/2+4*s,x+w/2-10*s):
        d.rectangle([wx,y-15*s,wx+6*s,y-9*s],fill=(150,205,235),outline=(74,54,38))
        d.line([wx+3*s,y-15*s,wx+3*s,y-9*s],fill=(74,54,38),width=1)
        d.line([wx,y-12*s,wx+6*s,y-12*s],fill=(74,54,38),width=1)
def building(d,x,y,w,h,col,win=(255,232,150)):
    # gedung kota pixel: warna variasi, parapet, jendela grid nyala/mati, AC, bayangan
    _ground(d,x,y,w,1.0,yard=(158,158,150))
    d.rectangle([x-w/2,y-h,x+w/2,y],fill=col,outline=(52,52,66),width=2)
    d.rectangle([x-w/2,y-h,x-x if False else x-w/2+7,y],fill=tuple(max(0,c-24) for c in col))  # sisi bayangan
    d.rectangle([x-w/2-2,y-h-7,x+w/2+2,y-h],fill=(64,66,84),outline=(44,46,60))
    d.rectangle([x-8,y-h-13,x+6,y-h-7],fill=(120,126,140),outline=(70,74,90))  # kotak AC/atap
    rng=random.Random(int(x*3+y))
    for wy in range(int(y-h+11),int(y-9),15):
        for wx in range(int(x-w/2+7),int(x+w/2-9),14):
            c=win if rng.random()<0.72 else (92,116,140)
            d.rectangle([wx,wy,wx+8,wy+9],fill=c,outline=(70,74,88))
    d.rectangle([x-6,y-13,x+6,y],fill=(70,54,42),outline=(48,36,28))
def draw_base(side,year):
    """side 0=kiri bansos,1=kanan infrastruktur. year int 0..10"""
    rng=random.Random(1000)   # posisi sama, keadaan beda
    CUR_PLACE.clear()
    im=TERRAIN.copy().quantize(colors=48,method=Image.MEDIANCUT).convert('RGB')  # v22 palet terbatas, gradasi tangga
    d=ImageDraw.Draw(im,'RGBA')
    # sungai gradasi tepi: lebar pudar -> inti
    for i in range(len(RIVER_P)-1):
        u=i/(len(RIVER_P)-1); core=7+13*u
        for wd,col in [(core+13,(232,214,160,110)),(core+6,(120,196,210,160)),(core,(70,155,205,235)),(max(3,core*0.45),(44,120,190,255))]:
            d.line([RIVER_P[i],RIVER_P[i+1]],fill=col,width=int(wd))
            d.ellipse([RIVER_P[i][0]-wd/2,RIVER_P[i][1]-wd/2,RIVER_P[i][0]+wd/2,RIVER_P[i][1]+wd/2],fill=col)
    _rr=random.Random(31)
    for _ in range(45):  # kilau + riak sungai
        q=RIVER_P[_rr.randrange(len(RIVER_P))]; ox,oy=_rr.uniform(-6,6),_rr.uniform(-4,4)
        d.line([q[0]+ox-5,q[1]+oy,q[0]+ox+5,q[1]+oy],fill=(210,240,250,190),width=2)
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
                d.line([px,py,px-2,py-5],fill=(52,128,58),width=2); d.line([px,py,px+2,py-5],fill=(86,168,76),width=2)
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
            d.line([px,py,px,py-5],fill=(150,160,70),width=2); d.line([px,py,px+2,py-4],fill=(176,182,84),width=1)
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
    _mr=random.Random(5)
    def _profile(sign):
        pts=[(MTN[0]+sign*205,MTN[1]+158)]
        for k in range(1,14):
            u=k/13; pts.append((MTN[0]+sign*(205*(1-u)+_mr.uniform(-16,16)),MTN[1]+158-348*u+_mr.uniform(-7,7)))
        pts.append((MTN[0],MTN[1]-190)); return pts
    _L,_R=_profile(-1),_profile(1)
    d.polygon(_L+[(MTN[0]+26,MTN[1]+158)],fill=(150,144,132))
    d.polygon([(MTN[0],MTN[1]-190)]+_R[::-1]+[(MTN[0]+26,MTN[1]+158)],fill=(104,102,100))
    for k in range(9):
        yy=MTN[1]+130-k*36; ww=205*(MTN[1]+158-yy)/348
        for seg in range(6):
            x0=MTN[0]-ww+seg*(2*ww/6)+_mr.uniform(-8,8)
            d.line([x0,yy+_mr.uniform(-4,4),x0+2*ww/6-14,yy+_mr.uniform(-4,4)],fill=(86,84,82),width=3)
    for _ in range(26):
        u=_mr.uniform(0.25,0.9); yy=MTN[1]+158-348*u; ww=205*(1-u); xx=MTN[0]+_mr.uniform(-ww,ww)*0.85
        d.line([xx,yy,xx+_mr.choice((-1,1))*_mr.uniform(10,26),yy+_mr.uniform(16,34)],fill=(78,76,74),width=3)
    snow=[(MTN[0]-58,MTN[1]-92),(MTN[0]-34,MTN[1]-128),(MTN[0]-12,MTN[1]-112),(MTN[0],MTN[1]-190),(MTN[0]+20,MTN[1]-118),(MTN[0]+42,MTN[1]-132),(MTN[0]+60,MTN[1]-90),(MTN[0]+24,MTN[1]-104),(MTN[0]-6,MTN[1]-88),(MTN[0]-30,MTN[1]-102)]
    d.polygon(snow,fill=(246,248,250))
    d.line(_L,fill=(70,68,66),width=3); d.line(_R,fill=(58,56,56),width=3)
    for _ in range(60):
        a=_mr.uniform(0,6.28); rad=_mr.uniform(185,250)
        xx,yy=MTN[0]+math.cos(a)*rad,MTN[1]+128+math.sin(a)*52
        if 0<xx<IW and 0<yy<IH and LAND[int(yy),int(xx)]:
            r=_mr.uniform(4,11); d.ellipse([xx-r,yy-r*0.5,xx+r,yy+r*0.5],fill=(122,118,110))
    for _ in range(46):
        a=_mr.uniform(0,6.28); rad=_mr.uniform(150,215); xx,yy=MTN[0]+math.cos(a)*rad,MTN[1]+120+math.sin(a)*44
        if 0<xx<IW and 0<yy<IH and LAND[int(yy),int(xx)]: pine(d,xx,yy,_mr.uniform(0.8,1.3),_mr)
    # jalan: tanah semua; kanan aspal per ruas sesuai tahun; kiri rusak
    for idx,(a,b,bend,yr) in enumerate(ROADS):
        pts=ROAD_PTS[idx]
        d.line(pts,fill=(138,106,68),width=16,joint='curve')          # bahu tanah
        d.line(pts,fill=(202,170,114),width=12,joint='curve')         # jalan tanah
        for _q in pts[::2]: d.ellipse([_q[0]-2,_q[1]-2,_q[0]+2,_q[1]+2],fill=(176,144,92))  # kerikil
        if side==1:
            prog=clamp01(year-(yr-1)) if year>=yr-1 else 0
            if prog>0:
                n=max(2,int(len(pts)*prog))
                d.line(pts[:n],fill=(46,50,60),width=12,joint='curve')
                d.line(pts[:n],fill=(62,66,78),width=9,joint='curve')
                for _q in pts[:n:2]: d.rectangle([_q[0]-4,_q[1]-1,_q[0]+4,_q[1]+1],fill=(245,220,120))  # marka
                if prog<1:  # front konstruksi menyala
                    fx,fy=pts[n-1]
                    d.ellipse([fx-16,fy-16,fx+16,fy+16],fill=(255,190,60,120))
        else:
            if year>=4:  # lubang & lumpur makin banyak
                for _ in range(year*2):
                    p=pts[rng.randrange(len(pts))]
                    d.ellipse([p[0]-7,p[1]-4,p[0]+7,p[1]+4],fill=(110,84,54))
    # jembatan sungai (kanan kokoh th>=3, kiri kayu)
    bx,by=845,935  # v22 jembatan proporsional: panjang 68 ~ lebar sungai, lebar 14 = lebar jalan
    if side==1 and year>=3:
        d.rectangle([bx-34,by-7,bx+34,by+7],fill=(62,66,78),outline=(50,54,66),width=2)
        d.line([bx-34,by-7,bx+34,by-7],fill=(190,196,205),width=2)
        d.line([bx-34,by+7,bx+34,by+7],fill=(190,196,205),width=2)
        for k in range(-3,4): d.rectangle([bx+k*10-3,by-1,bx+k*10+3,by+1],fill=(245,220,120))
    else:
        d.rectangle([bx-32,by-6,bx+32,by+6],fill=(150,108,66),outline=(100,70,40),width=2)
        for k in range(-3,4): d.line([bx+k*9,by-6,bx+k*9,by+6],fill=(110,78,46),width=2)
    # desa: rumah tumbuh kanan, stagnan kiri
    roofR=[(196,84,60),(70,130,190),(60,160,110),(230,150,60)]
    for vi,(vx,vy) in enumerate([V1,V2,V3,V4]):
        base_n=14
        n=base_n+(year*2 if side==1 else (2 if year>=2 else 0))
        r2=random.Random(500+vi)
        for i in range(n):
            hs=r2.uniform(0.85,1.25)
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
    d.polygon([(SCHOOL_D[0]+40,SCHOOL_D[1]-92),(SCHOOL_D[0]+64,SCHOOL_D[1]-84),(SCHOOL_D[0]+40,SCHOOL_D[1]-76)],fill=(220,50,50))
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
        d.rectangle([x-14,y-16,x+14,y+8],fill=(240,232,210),outline=(120,100,80))
        d.polygon([(x-17,y-16),(x+17,y-16),(x,y-30)],fill=c)
    # pelabuhan: kompleks darat digeser sampai footprint valid (perahu di air = wajar)
    _r=place('pelabuhan',(PORT[0]-90,PORT[1]-95,PORT[0]+156,PORT[1]+46),side,year,'building')
    POX,POY=(_r[0]-(PORT[0]-90),_r[1]-(PORT[1]-95)) if _r else (0,0)
    PORT_D=(PORT[0]+POX,PORT[1]+POY)
    d.rectangle([PORT_D[0]-90,PORT_D[1]-8,PORT_D[0]+90,PORT_D[1]+46],fill=(150,140,125),outline=(100,95,85),width=2)
    for i in range(3+(year//2 if side==1 else 0)):
        x=PORT_D[0]-70+i*36; y=PORT_D[1]+18
        c=[(220,80,60),(60,130,200),(240,180,60),(70,180,120)][i%4]
        d.rectangle([x,y-12,x+30,y+2],fill=c,outline=(70,70,80))
    if side==1 and year>=5:
        d.line([PORT_D[0]+70,PORT_D[1]+40,PORT_D[0]+70,PORT_D[1]-95],fill=(240,170,40),width=8)
        d.line([PORT_D[0]+70,PORT_D[1]-95,PORT_D[0]+150,PORT_D[1]-95],fill=(240,170,40),width=7)
        d.line([PORT_D[0]+140,PORT_D[1]-95,PORT_D[0]+140,PORT_D[1]-55],fill=(90,90,90),width=3)
        d.rectangle([PORT_D[0]+124,PORT_D[1]-55,PORT_D[0]+156,PORT_D[1]-38],fill=(60,130,200))
    for bx2 in (-150,170):  # perahu nelayan
        x,y=PORT[0]+bx2,PORT[1]+78
        d.polygon([(x-30,y),(x+30,y),(x+18,y+14),(x-18,y+14)],fill=(160,90,55))
        d.line([x,y,x,y-34],fill=(90,70,50),width=3)
        d.polygon([(x,y-34),(x,y-4),(x+20,y-4)],fill=(245,242,230))
    # pabrik: kanan lahir th5 membesar; kiri bengkel kecil tutup th9
    fx,fy=FACTORY
    _fw=190; _r=place('pabrik/bengkel',(fx-95,fy-150,fx+95,fy),side,year,'building')
    if _r: fx,fy=_r[0]+95,_r[3]
    if side==1 and year>=5:
        s=min(0.95,0.55+ (year-5)*0.13)
        d.rectangle([fx-95*s,fy-58*s,fx+95*s,fy],fill=(188,196,208),outline=(90,100,120),width=3)
        d.polygon([(fx-95*s,fy-58*s),(fx-30*s,fy-92*s),(fx+30*s,fy-58*s),(fx+95*s,fy-92*s),(fx+95*s,fy-58*s)],fill=(90,120,165))
        for k in range(2):
            cx=fx+(40+k*38)*s
            d.rectangle([cx-9*s,fy-150*s,cx+9*s,fy-70*s],fill=(170,90,75),outline=(110,60,50),width=2)
        d.text((fx-40*s,fy-30*s),'PABRIK',font=font(int(20*s)+6),fill=(50,70,110),anchor='mm')
    else:
        d.rectangle([fx-55,fy-36,fx+55,fy],fill=(205,195,175),outline=(120,105,85),width=2)
        d.polygon([(fx-60,fy-36),(fx+60,fy-36),(fx,fy-58)],fill=(150,120,95))
        if side==0 and year>=9:
            d.line([fx-20,fy-26,fx+20,fy-4],fill=(200,50,40),width=5)
            d.line([fx+20,fy-26,fx-20,fy-4],fill=(200,50,40),width=5)
    # koperasi kanan th>=9 (tempat kerja Owo)
    if side==1 and year>=9:
        kx,ky=1180,940
        _r=place('koperasi',(kx-66,ky-70,kx+66,ky),side,year,'building')
        if _r: kx,ky=_r[0]+66,_r[3]
        sign_building(d,kx,ky,120,44,(60,160,100),(235,245,225),'KOPERASI',6)
    return im
def build_bases():
    for side in (0,1):
        for yr in range(11):
            p=f'{BASE}/base-{side}-{yr}.png'
            if not os.path.exists(p):
                draw_base(side,yr).save(p); print('base',side,yr,flush=True)
BASES={}
def load_bases():
    for side in (0,1):
        for yr in range(11):
            BASES[(side,yr)]=Image.open(f'{BASE}/base-{side}-{yr}.png').convert('RGB')
def island_at(side,yf):
    y0=min(10,int(math.floor(yf))); y1=min(10,y0+1); u=clamp01(yf-y0)
    if u<0.02: return BASES[(side,y0)]
    return Image.blend(BASES[(side,y0)],BASES[(side,y1)],clamp01((u-0.8)/0.2))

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
BEATPLAN_NAME='beatplan-v22.json' if os.path.isfile(os.path.join(OUT,'parallel','beatplan-v22.json')) else 'beatplan-v21.json'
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
import scene21 as _scene21
def side_frame(seg,u):
    if seg and seg.startswith('line'):
        return _scene21.draw_scene(int(seg[4:]),_CUR_T[0],u)
    return _scene21.draw_scene(29,_CUR_T[0],0.55)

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
    if side==1 and yf>=3: A14.draw_irrigation_flow(d,X,Y,sc,t)
    for i,(wx,wy) in enumerate(WAVE_PTS):
        ph=((t*0.22+i*0.37)%1.0)
        if ph>0.55: continue
        a=int(150*math.sin(math.pi*ph/0.55)); r=max(3,(16+ph*34)*sc)
        d.arc([X(wx)-r,Y(wy)-r*0.35,X(wx)+r,Y(wy)+r*0.35],15,165,fill=(235,248,255,a),width=2)
    if side==1 and yf>=5:
        s2=min(0.95,0.55+(min(10,yf)-5)*0.13)
        for k in range(2):
            chx=FACTORY[0]+(40+k*38)*s2; chy=FACTORY[1]-150*s2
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
        A14.draw_person_v14(d,X(_x),Y(_y),sc*1.02,a,t)
    # Owo tampil di peta semua tahun (penanda + label), posisi ikut cerita
    owo_pt=V1 if yf<5 else (TOWN if side==1 else V4)
    ox,oy=X(owo_pt[0]+54),Y(owo_pt[1]+34)
    if 10<ox<sw-10 and 60<oy<sh-8:
        r=max(7,13*sc); d.ellipse([ox-r,oy-r,ox+r,oy+r],outline=(255,214,64),width=3)
        draw_person(d,ox,oy+4,max(0.5,sc*1.5),(40,110,220),0,t)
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
    _single=_meta_mode=(BEAT_META[cam.get('beat_index',0)].get('mode') if cam.get('beat_index',0)<len(BEAT_META) else cam.get('mode'))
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
    _uni_side=None
    if _single in ('single_left','single_right','zoom-left','zoom-right') or cam.get('side_layers'):
        # beat samping: latar = satu universe (berganti per baris), ditutup adegan
        if _bi0==0: _uni_side=1
        elif _single in ('single_left','zoom-left'): _uni_side=0
        elif _single in ('single_right','zoom-right'): _uni_side=1
        else: _uni_side=line%2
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
    if not _hud.get('suppress_map_labels') and not _side_active and not _hook:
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
    elif _inwin and _layer in ('verdict','card'):
        _card=_hud.get('card') or {}; _kind=_card.get('kind')
        _prog=clamp01((t-_win[0])/max(0.1,(_win[1]-_win[0])*0.85))
        _center='none' if HUD.should_show('owo',_flags) else 'vs'
        if _kind=='kas': im=HUD.draw_kas_card(im,alpha=_alpha,progress=_prog)
        elif _kind=='choice': im=HUD.draw_choice_card(im,alpha=_alpha,progress=_prog,center=_center)
        else: im=HUD.draw_verdict_bar(im,_card.get('left',0),_card.get('right',0),_card.get('label',''),alpha=_alpha,progress=_prog,center=_center)
    elif _inwin and _layer=='toast':
        im=HUD.draw_toast(im,_hud.get('toast') or {},alpha=_alpha)
    elif _inwin and _layer=='strip':
        im=HUD.draw_strip_episodic(im,sat(0,yf),sat(1,yf),alpha=_alpha,year=(_hud.get('strip') or {}).get('year'))
    elif _hud.get('chip_allowed') and _inwin and not _side_active:
        im=HUD.draw_year_chip(im,LINE_YEAR[line],age=7+LINE_YEAR[line],alpha=0.92)
    # v22: inset foto/kartu pojok dihapus total
    if _hook:
        im=UNI.draw_split_banner(im)
    elif _side_active:
        pass  # adegan samping: papan judul adegan, tanpa banner universe
    else:
        im=UNI.draw_universe_label(im,_uni_side) if _uni_side is not None else UNI.draw_split_banner(im)
    # iris transisi antar-beat (cover_alpha swarm2): gelap sesaat di batas
    _iris=cam.get('iris') or {}
    if _iris.get('active'):
        _ca=_iris.get('cover_alpha',0)
        if _ca>0.01:
            ov=Image.new('RGBA',(W,H),(5,10,22,int(235*_ca)))
            im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
    # subtitle per kalimat, crossfade antar-baris di jeda
    for _ln,_a in ((line,1.0),) if not _hook else ():
        ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
        sents=sentences(LINES[_ln]); sb=SENT[_ln]; txt=sents[-1]
        for i,s_ in enumerate(sents):
            if t<sb[i+1]: txt=s_; break
        d.rectangle([0,H-64,W,H],fill=(5,10,22,int(225*_a)))
        wrapped=textwrap.wrap(txt,72)
        if len(wrapped)>2: wrapped=textwrap.wrap(txt,86)[:2]
        y=H-42 if len(wrapped)==1 else H-52
        for ln2 in wrapped:
            d.text((W/2,y),ln2,font=font(20),fill=(255,255,255,int(255*_a)),anchor='mm'); y+=27
        im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB')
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
