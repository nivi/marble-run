"""Bake the hand-designed courses into the small indexed frames used by both clients."""
import base64
import json
import math
import random
import sys
import zlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"source"))
from engine import Course, COURSES

OUT=ROOT/"web"/"art"
OUT.mkdir(exist_ok=True)
def mix(a,b,t):
    return tuple(int(x+(y-x)*t) for x,y in zip(a,b))

def plate(c):
    img=Image.new("RGB",(720,488))
    d=ImageDraw.Draw(img)
    for y in range(488):
        d.line((0,y,720,y),fill=mix((22,21,35),(15,16,25),y/488))
    for k in range(-1100,1100,52):
        for sign in [-1,1]:
            d.line((k,0,k+sign*976,488), fill=(33,31,47))
    rng=random.Random(15)
    for i in range(90):
        x=rng.randrange(720);y=rng.randrange(488)
        d.point((x,y),fill=(88,77,111))
    for i,j in [(0.09,0.45),(.25,.84),(.86,.23),(.91,.69),(.5,.12),(.5,.86)]:
        x=int(i*720);y=int(j*488)
        d.line((x-3,y,x+3,y),fill="#514862");d.line((x,y-3,x,y+3),fill="#514862")
    def point(x,y,depth=0):
        u,v=c.project(x,y)
        return (round(u),round(v+c.scale*depth))
    def surface(coords,color,outline=None):
        d.polygon([point(*v) for v in coords],fill=color,outline=outline)
    purple=[(160,138,217),(132,159,215),(139,177,166),(172,157,223),(219,161,130),(175,155,199)][c.index]
    # Paint in depth order, etching a seam and ribs on each exposed face.
    for x,y in sorted(c.tiles,key=lambda p:(sum(p),p[0])):
        verts=[(x,y),(x+1,y),(x+1,y+1),(x,y+1)]
        for dx,dy,a,b,light in [(1,0,verts[1],verts[2],False),(0,1,verts[3],verts[2],True)]:
            if (x+dx,y+dy) in c.tiles:continue
            z=0.75+c.height(x+.5,y+.5)*.48
            base=(87,66,137) if light else (65,49,105)
            surface([(*a,0),(*b,0),(*b,z),(*a,z)],mix(base,(36,32,59),.26*((x+y)%2)), "#372b4f")
            for v,col in [(.06,"#b399de"),(.18,"#584475"),(.23,"#786193"),(z-.17,"#4d3e63"),(z-.10,"#69537f")]:
                d.line([point(*a,v),point(*b,v)],fill=col,width=1)
            for t in [.14,.83]:
                u=a[0]+(b[0]-a[0])*t;v=a[1]+(b[1]-a[1])*t
                d.line([point(u,v,.34),point(u,v,z-.25)],fill="#554269")
        for i in range(2):
            for j in range(2):
                a=x+i/2;b=y+j/2
                tone=mix(purple,(249,242,255),.23) if (i+j)%2==0 else purple
                surface([(a,b),(a+.5,b),(a+.5,b+.5),(a,b+.5)],tone)
        d.line([point(*v) for v in verts+[verts[0]]],fill=mix(purple,(74,55,105),.32))
        for edge,neighbor in [(verts[:2],(x,y-1)),(verts[1:3],(x+1,y)),(verts[2:],(x,y+1)),([verts[3],verts[0]],(x-1,y))]:
            if neighbor not in c.tiles:
                d.line([point(*v) for v in edge],fill="#e5d9fc",width=2)
    # Painted chevrons follow each ramp. The flag and finish line share the goal tile.
    for a,b in zip(c.points,c.points[1:]):
        dx=int(b[0]!=a[0]);dy=1-dx
        cx=(a[0]+b[0])/2;cy=(a[1]+b[1])/2
        for off in [-.58,0,.58]:
            shape=[(-.30,-.49),(.03,-.49),(.35,0),(.03,.49),(-.30,.49),(.02,0)]
            vv=[(cx+(u+off)*dx-v*dy,cy+(u+off)*dy+v*dx) for u,v in shape]
            surface(vv,"#68558e")
    x,y,_=c.points[-1]
    for i in range(6):
        for j in range(4):
            a=x-1.5+i*.5;b=y-1+j*.5
            surface([(a,b),(a+.5,b),(a+.5,b+.5),(a,b+.5)],"#e8e4f0" if (i+j)%2 else "#363143")
    # Tiny signal pylons frame the starting gate and the finishing flag.
    for x,y,_ in [c.points[0],c.points[-1]]:
        sx,sy=point(x-.9,y-.9)
        pole=int(c.scale*.95)
        d.line((sx,sy,sx,sy-pole),fill="#252234",width=3)
        d.line((sx-1,sy,sx-1,sy-pole),fill="#f6ebff")
        d.polygon([(sx+1,sy-pole),(sx+pole*.67,sy-pole-1),(sx+pole*.45,sy-pole*.67),(sx+1,sy-pole*.61)],fill="#ff9a5a")
    # Survey labels stay outside the driving surface.
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",11)
    for label,point_index,dirn in [("START",0,-1),("FINISH",-1,1)]:
        gx,gy=c.project(*c.points[point_index][:2])
        x=gx+dirn*c.scale*2.6; y=gy-17
        end=x+dirn*26
        if not 48<end<672: continue
        d.line([(x,y),(end,y-17),(end+dirn*16,y-17)],fill="#87799d")
        tx=end+dirn*20-(d.textlength(label,font=font) if dirn<0 else 0)
        d.text((tx,y-24),label,font=font,fill="#c6b5db")
    return img

def sprite(kind):
    img=Image.new("RGBA",(52,52));d=ImageDraw.Draw(img)
    d.ellipse((6,38,47,50),fill=(21,16,42,97)); d.ellipse((12,38,45,47),fill=(30,22,47,115))
    if kind=="gem":
        pts=[(25,8),(38,20),(25,39),(12,20)]
        d.polygon(pts,fill="#fa984b",outline="#6e422e")
        d.polygon([(25,10),(25,22),(14,20)],fill="#ffe39c")
        d.polygon([(25,22),(36,20),(25,37)],fill="#ce5c27")
        d.line((14,20,25,22,36,20),fill="#ffd39a")
    else:
        for y in range(42):
            for x in range(52):
                u=(x-25)/19;v=(y-21)/19
                if u*u+v*v>=1:continue
                z=math.sqrt(1-u*u-v*v)
                light=max(0,-.48*u-.67*v+.55*z)
                band=max(0,1-abs(v+u*.47-.42*z)*3.9)
                glint=max(0,-.46*u-.59*v+.66*z)**42
                low,hi=((57,40,90),(224,214,255)) if kind=="ball" else ((40,22,34),(207,90,49))
                col=mix(low,hi,light**1.7)
                col=mix(col,(109,76,221) if kind=="ball" else (247,159,55),band*.82)
                col=mix(col,(255,252,252),min(1,glint*1.6))
                img.putpixel((x,y),(*col,255))
    return img

def compressed(raw):
    return base64.b64encode(zlib.compress(raw,9)).decode()

images=[]; sprites={}
for i in range(len(COURSES)):
    im=plate(Course(i)).quantize(colors=96)
    im.save(OUT/f"course-{i+1}.png",optimize=True)
    # Runs of single palette indices compress well; BGRA expands in native zlib.
    images.append(compressed(im.convert("RGBA").tobytes("raw","BGRA")))
for k in ("ball","gem","guard"):
    im=sprite(k); im.save(OUT/f"{k}.png")
    sprites[k]=compressed(im.tobytes("raw","BGRA"))
(ROOT/"source"/"assets.py").write_text("PLATES = "+repr(images)+"\nSPRITES = "+repr(sprites)+"\n")
(OUT/"courses.json").write_text(json.dumps([dict(rank=r,title=t,description=d,limit=l) for r,t,d,l,_,_ in COURSES]))
