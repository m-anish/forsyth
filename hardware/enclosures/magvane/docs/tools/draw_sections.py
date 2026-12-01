"""Draw the slices from sections.py as PNGs (top.png -> magvane-carrier-top.png, side.png -> magvane-section-yz.png)."""
import json,sys
from PIL import Image, ImageDraw, ImageFont
d=json.load(open(sys.argv[1])); outdir=sys.argv[2]
col={"mv_body":(150,150,150),"mv_carrier_2p5":(70,110,200),"breakout":(40,150,60),"tmag5273":(0,0,0),
     "jst_header":(235,235,225),"jst_plug":(250,200,90),"mv_mag_cap":(240,140,40),"magnet":(210,40,40),
     "mv_lid":(170,170,170),"shaft_head":(110,110,120),"mv_shim":(200,200,200),"mv_vane_rotor":(90,170,170),"mv_spacer":(200,200,200),"tpu_mv_lid_gasket":(60,60,60)}
FILES={"top":"magvane-carrier-top.png","side":"magvane-section-yz.png"}
order=["mv_body","mv_lid","tpu_mv_lid_gasket","mv_carrier_2p5","breakout","jst_header","jst_plug","tmag5273","mv_shim","shaft_head","mv_mag_cap","magnet","mv_spacer","mv_vane_rotor"]
try: font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",22)
except Exception: font=None
def render(view,name,ax,rng,S=14):
    (x0,x1),(y0,y1)=rng
    W,H=int((x1-x0)*S),int((y1-y0)*S)
    im=Image.new("RGB",(W,H),"white"); dr=ImageDraw.Draw(im)
    tr=lambda p:((p[ax[0]]-x0)*S,(y1-p[ax[1]])*S)
    for n in order:
        for w in d[view].get(n,[]):
            if len(w)>2: dr.polygon([tr(p) for p in w],fill=col.get(n,(180,180,180)),outline=(30,30,30))
    # mm grid tick every 5
    for g in range(int(x0)//5*5,int(x1)+1,5):
        X=(g-x0)*S; dr.line([(X,H-8),(X,H)],fill=(0,0,0))
    dr.line([((0-x0)*S,0),((0-x0)*S,H)],fill=(200,0,0))  # axis
    im.save(f"{outdir}/{FILES[name]}")
render("top","top",(0,1),((-36,36),(-36,36)))
render("side","side",(1,2),((-34,34),(-1,40)),S=16)
