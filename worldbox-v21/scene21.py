"""Adegan samping v21: subjek+aksi+akibat per baris narasi.
Lokasi pixel (locations.py, jalan tepi-ke-tepi), karakter besar
(actions.py+expressions.py 12 mood), prop khusus per baris."""
import math
from PIL import Image, ImageDraw, ImageFont
import locations, actions
from scenes33 import SCENES

FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def F(sz):
    try: return ImageFont.truetype(FONT,sz)
    except Exception: return ImageFont.load_default()

SKIN=(255,205,160); HAIR=(42,32,26)
# line: (location, sign, [(x,h,mood,action,shirt,flip,prop)], special)
CFG={
1:("persimpangan","UANG SAMA • 10 TAHUN",[(300,205,"awe","point_promise",(230,170,40),False,None),(660,205,"awe","point_promise",(40,140,200),True,None)],"timbangan"),
2:("rumah_kayu","OWO 7 TAHUN",[(390,165,"happy","walk_carry",(60,150,230),False,None),(590,215,"calm","pack_veg",(200,90,140),True,None)],""),
3:("balai","WOWO: BANTUAN | WIWI: JALAN+JEMBATAN",[(300,215,"proud","point_promise",(230,170,40),False,"bag"),(660,215,"focus","point_promise",(40,140,200),True,None)],"maket"),
4:("pos_bansos","75% BANSOS • SEMBAKO TIAP BULAN",[(280,210,"proud","load_crate",(230,170,40),False,None),(520,200,"laugh","walk_carry",(200,90,140),False,None),(740,195,"celebrate","celebrate",(80,180,90),True,None)],"uap"),
5:("halte_jalan","TIDAK ADA SEMBAKO • MENUNGGU",[(330,205,"tired","wait_sad",(150,150,160),False,None),(620,210,"focus","dig",(230,120,40),True,None)],"galian"),
6:("pos_bansos","PESTA BANSOS vs CANGKUL",[(250,200,"laugh","queue",(200,90,140),False,None),(470,175,"happy","walk_carry",(60,150,230),False,None),(730,205,"question","dig",(230,120,40),True,None)],""),
7:("halte_jalan","78% vs 57%",[(280,175,"happy","walk_carry",(60,150,230),False,None),(680,175,"sad","walk_carry",(90,110,140),True,None)],"becek"),
8:("pasar","CABAI ↑ MINYAK ↑ ONGKOS ↑",[(360,215,"shock","count_money",(200,90,140),False,None),(650,205,"worried","sell_market",(80,180,90),True,None)],"harga"),
9:("pasar","UANG SEMINGGU HABIS 4 HARI",[(380,215,"worried","count_money",(200,90,140),False,None),(640,175,"sad","wait_sad",(60,150,230),True,None)],"es"),
10:("pos_bansos","ANTRE MAKIN PANJANG • SALAH SASARAN",[(220,200,"tired","queue",(150,150,160),False,None),(430,185,"question","queue",(60,150,230),False,None),(650,200,"worried","queue",(200,90,140),False,None),(830,205,"proud","queue",(230,170,40),True,None)],"lumpurkarung"),
11:("ladang_truk","ASPAL! TRUK SAYUR TIAP PAGI • HARGA TURUN",[(300,205,"proud","pack_veg",(80,180,90),False,None),(560,200,"happy","load_crate",(60,150,230),False,None)],"truk"),
12:("ladang_truk","PANEN SENDIRI KE KOTA",[(300,210,"proud","load_crate",(80,180,90),False,None),(540,205,"happy","walk_carry",(200,90,140),False,None),(800,200,"sad","wait_sad",(90,90,90),True,None)],"truk_kantong"),
13:("pasar","37% vs 3 DESA TERHUBUNG",[(300,205,"shock","count_money",(200,90,140),False,None),(660,205,"proud","sell_market",(80,180,90),True,None)],"grafik"),
14:("jembatan","UTANG → JEMBATAN+IRIGASI • PANEN 2x",[(300,200,"proud","pack_veg",(80,180,90),False,None),(620,195,"happy","walk_carry",(60,150,230),True,None)],"truk_jembatan"),
15:("balai_protes","KAS MENIPIS • RAKYAT MARAH",[(300,210,"angry","protest",(200,60,50),False,None),(540,205,"angry","protest",(230,120,40),False,None),(790,210,"worried","count_money",(230,170,40),True,None)],"kas"),
16:("balai_protes","BANJIR • BANTUAN TERLAMBAT • PROTES",[(300,205,"angry","protest",(200,60,50),False,None),(560,200,"worried","walk_carry",(200,90,140),False,None),(800,175,"sad","wait_sad",(60,150,230),True,None)],"banjir"),
17:("halte_jalan","BANTUAN 3 ARAH • 3 HARI PULIH",[(300,200,"proud","load_crate",(40,140,200),False,None),(580,175,"happy","study",(60,150,230),False,None),(810,175,"sad","study",(90,110,140),True,None)],"truk3"),
18:("halte_jalan","ANGKUTAN KE SEKOLAH • HARGA ADIL",[(250,185,"sad","queue",(90,110,140),False,None),(520,185,"happy","walk_carry",(60,150,230),False,None),(780,210,"proud","sell_market",(200,90,140),True,None)],"van"),
19:("pasar","11% vs 76% • KAS SURPLUS",[(300,205,"sad","wait_sad",(150,150,160),False,None),(660,205,"celebrate","celebrate",(80,180,90),True,None)],"grafik"),
20:("balai","PEMILU: PILIH BUKTI",[(280,210,"proud","point_promise",(230,170,40),False,None),(520,205,"focus","coblos",(200,90,140),False,None),(760,210,"proud","point_promise",(40,140,200),True,None)],"kotak_suara"),
21:("pasar","ANGKUTAN↑ PASAR RAMAI SEKOLAH KOTA vs ANTRE",[(220,185,"happy","walk_carry",(60,150,230),False,None),(470,205,"proud","sell_market",(80,180,90),False,None),(720,205,"tired","queue",(150,150,160),True,None)],"van2"),
22:("warung","DAGANGAN TERLAMBAT vs KEMAS SAYUR+ BELAJAR",[(280,195,"worried","wait_sad",(90,110,140),False,None),(560,200,"happy","pack_veg",(200,90,140),False,None),(800,180,"focus","study",(60,150,230),True,None)],""),
23:("warung","RUMAH MEMBAIK • WARUNG TEPI JALAN",[(330,210,"proud","repair_roof",(230,120,40),False,None),(640,205,"happy","sell_market",(200,90,140),True,None)],""),
24:("ladang_truk","BERLARI DI LUMPUR",[(420,215,"tired","run_mud",(200,60,50),False,None),(720,205,"worried","run_mud",(150,150,160),True,None)],"lumpur"),
25:("pelabuhan_badai","BADAI • TRUK TIBA LEWAT DARAT",[(320,205,"proud","load_crate",(40,140,200),False,None),(700,205,"angry","protest",(200,60,50),True,None)],"truk_badai"),
26:("pelabuhan_badai","SURPLUS PERBAIKI vs KAS NYARIS KOSONG",[(330,210,"proud","repair_roof",(230,120,40),False,None),(700,205,"sad","count_money",(150,150,160),True,None)],"kas"),
27:("pos_bansos","KAS MINUS • BANTUAN TIDAK PASTI",[(300,205,"worried","queue",(200,90,140),False,None),(540,200,"worried","queue",(150,150,160),False,None),(790,175,"sad","wait_sad",(60,150,230),True,None)],"jam"),
28:("pasar","PASAR HIDUP • UANG BERPUTAR",[(280,205,"proud","sell_market",(80,180,90),False,None),(540,200,"happy","count_money",(200,90,140),False,None),(790,205,"happy","load_crate",(60,150,230),True,None)],"koin"),
29:("koperasi","OWO 17: CARI KERJA vs KOPERASI",[(280,210,"tired","walk_carry",(90,110,140),False,None),(660,210,"proud","pack_veg",(60,150,230),True,None)],""),
30:("persimpangan","12% KAS MINUS vs 77%",[(300,205,"sad","wait_sad",(150,150,160),False,None),(660,205,"proud","celebrate",(80,180,90),True,None)],"grafik"),
31:("pasar","IKAN vs JALAN KE PASAR IKAN",[(320,210,"sad","wait_sad",(60,150,230),False,None),(660,205,"proud","sell_market",(40,140,200),True,None)],"ikan"),
32:("persimpangan","MAKAN → BERDIRI → BERJALAN SENDIRI",[(480,215,"proud","eat_stand_walk",(60,150,230),False,None)],"tahap32"),
33:("persimpangan","PILIH MANA? TULIS DI KOMENTAR",[(480,215,"question","point_promise",(60,150,230),False,None),(250,200,"proud","point_promise",(230,170,40),False,"bag"),(730,200,"focus","point_promise",(40,140,200),True,None)],""),
}
GY=452
_bg_cache={}

def _sign(d,text):
    if not text: return
    f=F(25); w=d.textlength(text,font=f)+36
    x=(960-w)/2
    d.rounded_rectangle([x,14,x+w,58],10,fill=(255,250,235),outline=(70,50,30),width=3)
    d.text((480,36),text,font=f,fill=(50,40,30),anchor="mm")

def _truck(d,x,y,col,label,flip=False):
    s=-1 if flip else 1
    d.rectangle([x-95,y-78,x+25,y-18],fill=(245,245,240),outline=(60,60,60),width=3)
    d.polygon([(x+25,y-18),(x+25,y-62),(x+62,y-62),(x+92,y-34),(x+92,y-18)],fill=col,outline=(60,60,60))
    d.rectangle([x+34,y-56,x+60,y-38],fill=(170,220,245))
    for wx in (x-62,x+58):
        d.ellipse([wx-17,y-20,wx+17,y+14],fill=(35,35,40)); d.ellipse([wx-7,y-10,wx+7,y+4],fill=(200,200,200))
    d.text((x-35,y-48),label,font=F(19),fill=(60,90,60),anchor="mm")
    for i in range(3):
        d.ellipse([x-88+i*36,y-96,x-58+i*36,y-74],fill=(90,190,80),outline=(50,120,45))

def _van(d,x,y,label="ANGKUTAN"):
    d.rounded_rectangle([x-85,y-72,x+85,y-14],14,fill=(250,200,60),outline=(90,70,20),width=3)
    for i in range(4): d.rectangle([x-70+i*38,y-62,x-42+i*38,y-40],fill=(170,220,245))
    for wx in (x-52,x+52):
        d.ellipse([wx-16,y-18,wx+16,y+14],fill=(35,35,40)); d.ellipse([wx-6,y-8,wx+6,y+4],fill=(200,200,200))
    d.text((x,y-26),label,font=F(17),fill=(90,60,10),anchor="mm")

def _special(d,kind,t,u):
    ph=(t*0.6)%1
    if kind=="timbangan":
        d.line([(480,150),(480,300)],fill=(90,70,40),width=8); d.line([(300,180),(660,180)],fill=(90,70,40),width=7)
        for cx,lab in ((300,"BANSOS"),(660,"JALAN")):
            d.line([(cx,180),(cx-42,238)],fill=(90,70,40),width=3); d.line([(cx,180),(cx+42,238)],fill=(90,70,40),width=3)
            d.arc([cx-48,218,cx+48,268],0,180,fill=(160,120,60),width=9)
            d.ellipse([cx-26,196,cx+26,240],fill=(240,205,90),outline=(150,110,30),width=3)
            d.text((cx,218),"$",font=F(26),fill=(120,85,20),anchor="mm"); d.text((cx,282),lab,font=F(19),fill=(60,45,25),anchor="mm")
    elif kind in ("truk","truk_kantong","truk_jembatan","truk3","truk_badai"):
        x=-60+ (u*1.15%1.15)*1020
        _truck(d,x,432 if kind=="truk_jembatan" else 486,(50,150,90),"SAYUR")
        if kind=="truk_kantong":
            d.ellipse([545,392,585,432],fill=(240,205,90),outline=(150,110,30),width=3); d.text((565,412),"$",font=F(24),fill=(120,85,20),anchor="mm")
            d.text((800,300),"TENGKULAK\nDITOLAK ✕",font=F(20),fill=(200,50,40),anchor="mm")
    elif kind in ("van","van2"):
        x=-40+(u*1.2%1.2)*1040; _van(d,x,486)
        if kind=="van2": _van(d,x-330,486,"SEKOLAH")
    elif kind=="harga":
        for i,(lab,p) in enumerate((("CABAI","10→25"),("MINYAK","15→32"),("ONGKOS","5→15"))):
            x=120+i*90; y=120+int(18*math.sin(t*2+i))
            d.rounded_rectangle([x,y,x+82,y+62],8,fill=(255,245,220),outline=(200,60,40),width=3)
            d.text((x+41,y+18),lab,font=F(17),fill=(160,40,30),anchor="mm"); d.text((x+41,y+44),p,font=F(19),fill=(200,40,30),anchor="mm")
        d.polygon([(700,486),(790,486),(770,462),(720,462)],fill=(70,60,55))
        d.text((745,440),"JALAN RUSAK",font=F(18),fill=(160,40,30),anchor="mm")
    elif kind=="es":
        s=1-0.55*u; w,h=90*s,110*s
        d.polygon([(760-w/2,300),(760+w/2,300),(760+w/3,300-h),(760-w/3,300-h)],fill=(185,230,250),outline=(90,160,200))
        d.ellipse([715,296,805,318],fill=(150,210,245))
        d.text((760,340),"NILAI MENYUSUT",font=F(19),fill=(40,100,160),anchor="mm")
    elif kind=="lumpur" or kind=="lumpurkarung":
        d.rectangle([0,466,960,540],fill=(112,82,52))
        for i in range(26):
            x=(i*83+int(t*40))%980-10; y=462+(i*29)%58
            d.ellipse([x,y,x+52,y+16],fill=(88,62,38))
        if kind=="lumpur":
            for i,lab in enumerate(("ONGKOS","HARGA","WAKTU")):
                x=250+i*230; y=150+int(14*math.sin(t*3+i*2))
                d.ellipse([x-52,y-26,x+52,y+26],fill=(240,205,90),outline=(150,110,30),width=3)
                d.text((x,y),lab,font=F(18),fill=(120,85,20),anchor="mm")
    elif kind=="becek":
        for x in (600,700,800): d.ellipse([x,458,x+110,482],fill=(120,95,60))
    elif kind=="banjir":
        d.rectangle([0,428,960,540],fill=(70,150,205))
        for i in range(18):
            x=(i*97+int(t*55))%980-10; d.arc([x,440+(i%4)*22,x+64,462+(i%4)*22],180,360,fill=(210,240,255),width=4)
    elif kind=="grafik":
        for x,h,col,lab in ((180,60,(220,80,60),"KIRI ↓"),(720,150,(70,190,90),"KANAN ↑")):
            d.rectangle([x,330-h,x+70,330],fill=col); d.text((x+35,352),lab,font=F(19),fill=(50,45,40),anchor="mm")
    elif kind=="kas":
        d.rectangle([740,300,860,390],fill=(150,110,60),outline=(90,65,35),width=4)
        d.text((800,330),"KAS",font=F(26),fill=(255,245,220),anchor="mm")
        d.ellipse([772,352,828,382],fill=(240,205,90))
    elif kind=="koin":
        for i in range(10):
            a=t*1.6+i*0.63; x=480+250*math.cos(a); y=210+62*math.sin(a)
            d.ellipse([x-17,y-17,x+17,y+17],fill=(240,205,90),outline=(150,110,30),width=2); d.text((x,y),"$",font=F(19),fill=(120,85,20),anchor="mm")
    elif kind=="jam":
        d.ellipse([760,96,872,208],fill=(255,250,235),outline=(80,60,40),width=5)
        a=t*2.2; d.line([(816,152),(816+38*math.sin(a),152-38*math.cos(a))],fill=(60,50,40),width=5)
        d.text((816,232),"TERLAMBAT?",font=F(19),fill=(200,60,40),anchor="mm")
    elif kind=="ikan":
        d.polygon([(250,250),(360,205),(360,295)],fill=(90,180,220)); d.ellipse([170,205,300,295],fill=(120,205,240))
        d.ellipse([205,232,222,249],fill=(30,40,50)); d.text((265,325),"IKAN SAJA",font=F(20),fill=(40,100,160),anchor="mm")
    elif kind=="maket":
        d.rectangle([590,300,850,318],fill=(70,70,78))
        for x in range(610,840,44): d.rectangle([x,306,x+24,312],fill=(250,215,90))
        d.arc([640,238,800,330],180,360,fill=(200,70,50),width=8)
        d.text((720,350),"JEMBATAN+IRIGASI",font=F(18),fill=(50,90,60),anchor="mm")
    elif kind=="uap":
        for i in range(5):
            x=560+i*36; y=250-int((t*36+i*23)%90)
            d.ellipse([x,y,x+30,y+42],fill=(255,255,255))
        d.text((630,360),"DAPUR MENGEPUL",font=F(19),fill=(150,80,40),anchor="mm")
    elif kind=="galian":
        d.polygon([(520,486),(900,486),(860,452),(560,452)],fill=(150,115,75))
        for i in range(8): d.ellipse([560+i*42,458+(i%3)*9,592+i*42,476+(i%3)*9],fill=(115,85,52))
    elif kind=="kotak_suara":
        d.rectangle([470,352,570,452],fill=(245,245,240),outline=(90,90,90),width=4)
        d.rectangle([470,352,570,378],fill=(210,50,45)); d.rectangle([500,344,540,360],fill=(255,255,255),outline=(120,120,120))
    elif kind=="tahap32":
        for i,lab in enumerate(("1 MAKAN","2 BERDIRI","3 BERJALAN")):
            x=180+i*300; col=(240,205,90) if int(u*3)==i else (230,230,225)
            d.rounded_rectangle([x-92,96,x+92,142],12,fill=col,outline=(90,70,40),width=3)
            d.text((x,119),lab,font=F(21),fill=(70,55,30),anchor="mm")
            if i<2: d.text((x+150,119),"→",font=F(34),fill=(70,55,30),anchor="mm")

def draw_scene(line,t,u=0.5):
    loc,sign,actors,special=CFG[line]
    key=(loc,int(t*3))
    if key not in _bg_cache:
        if len(_bg_cache)>40: _bg_cache.clear()
        _b=Image.new("RGB",(960,540)); locations.draw_location(_b,loc,t=t,phase=u); _bg_cache[key]=_b
    im=_bg_cache[key].copy()
    d=ImageDraw.Draw(im,"RGBA")
    # special behind actors for some, front for vehicles handled after
    if special not in ("truk","truk_kantong","truk_jembatan","truk3","truk_badai","van","van2","lumpur","banjir"):
        _special(d,special,t,u)
    if special in ("lumpur","banjir"): _special(d,special,t,u)
    for i,(x,h,mood,action,shirt,flip,prop) in enumerate(actors):
        xx=x
        if action in ("walk_carry","run_mud","eat_stand_walk"):
            xx=x+int(46*math.sin(t*1.1+i*2.1))
        phase=(t*0.55+i*0.23)%1
        if line==32: phase=(u*1.0)%1
        actions.draw_character(d,xx,GY,h,mood,action,phase,shirt,(45,60,110),SKIN,HAIR,flip=flip,prop=prop)
    if special in ("truk","truk_kantong","truk_jembatan","truk3","truk_badai","van","van2"):
        _special(d,special,t,u)
    _sign(d,sign)
    return im

if __name__=="__main__":
    import os
    os.makedirs("stills",exist_ok=True)
    thumbs=[]
    for line in range(1,34):
        im=draw_scene(line,line*1.7,0.55); im.save(f"stills/scene{line:02d}.png")
        thumbs.append((line,im.resize((320,180))))
    sheet=Image.new("RGB",(4*320,9*204),(25,28,34)); d=ImageDraw.Draw(sheet)
    for i,(line,th) in enumerate(thumbs):
        x,y=(i%4)*320,(i//4)*204; sheet.paste(th,(x,y+24)); d.text((x+8,y+4),f"L{line} {CFG[line][0]}",font=F(16),fill=(255,255,255))
    sheet.save("stills/contact-scenes33-v21.png"); print("ok",sheet.size)
