import sys; sys.path.insert(0,'tools')
from crt import *
S=240
def eye_cov(dilate=1.0, cell=4):
    g=prep('src/H-src-eye.jpg',contrast=1.25)
    if dilate!=1.0:
        a=np.asarray(g,float)
        yy,xx=np.mgrid[0:S,0:S]
        cx,cy=512/1024*S, 535/1024*S  # pupil center approx
        # scale coordinates around pupil
        
        dx=xx-cx; dy=yy-cy; r=np.sqrt(dx*dx+dy*dy)
        R=S*0.16
        k=np.where(r<R, 1/dilate + (1-1/dilate)*(r/R), 1.0)
        sx=cx+dx*k; sy=cy+dy*k
        sx=np.clip(sx,0,S-1.001); sy=np.clip(sy,0,S-1.001)
        x0=sx.astype(int); y0=sy.astype(int); fx=sx-x0; fy=sy-y0
        a=(a[y0,x0]*(1-fx)*(1-fy)+a[y0,x0+1]*fx*(1-fy)+a[y0+1,x0]*(1-fx)*fy+a[y0+1,x0+1]*fx*fy)
        g=Image.fromarray(a.astype(np.uint8))
        dd=ImageDraw.Draw(g); rp=S*0.075*dilate
        dd.ellipse((cx-rp,cy-rp,cx+rp,cy+rp),fill=8)
    return halftone(g,cell=cell), g

def base_from_cov(cov):
    return Image.fromarray(colorize(cov))

def finish(img,name):
    img=scanlines(img); img=glow(img); img=circle_mask(img)
    img.save(name+'.png')
    img.convert('RGB').save(name+'.jpg',quality=92)

def dotted_ring(d,r,color,n=60,dot=2):
    for i in range(n):
        a=2*math.pi*i/n
        x=120+r*math.cos(a); y=120+r*math.sin(a)
        d.ellipse((x-dot/2,y-dot/2,x+dot/2,y+dot/2),fill=color)

def text(img,xy,s,size=16,color=BRIGHT):
    d=ImageDraw.Draw(img); f=ImageFont.truetype(FONT,size)
    bb=d.textbbox(xy,s,font=f)
    d.rectangle((bb[0]-4,bb[1]-3,bb[2]+4,bb[3]+3),fill=BG)
    d.text(xy,s,font=f,fill=color)

# H1
cov,g=eye_cov()
img=base_from_cov(cov); d=ImageDraw.Draw(img)
text(img,(62,196),"> WATCH_",18)
finish(img,"H1-crt-eye")

# H2 listening: dilated pupil + ring
cov,g=eye_cov(dilate=3.0)
img=base_from_cov(cov); d=ImageDraw.Draw(img)
dotted_ring(d,112,FG,n=72,dot=3)
# listening arc bars
text(img,(66,196),"> LISTEN",18)
finish(img,"H2-crt-listen")

# H3 speaking: eye on top, audio wave raster below, "> ..."
g=prep('src/H-src-eye.jpg',box=(0,120,1024,880),contrast=1.25)
top=Image.fromarray(colorize(halftone(g,cell=4)))
img=Image.new("RGB",(S,S),BG)
img.paste(top.crop((0,20,S,150)),(0,0))
d=ImageDraw.Draw(img)
d.rectangle((0,150,S,157),fill=FG)  # solid lime divider
# audio wave drawn as halftone bars
wave=Image.new("L",(S,60),0); wd=ImageDraw.Draw(wave)
import random; random.seed(3)
for i,x in enumerate(range(30,212,6)):
    h=int(4+24*abs(math.sin(i*0.7))*(0.5+0.5*random.random())+6*math.sin(i*0.25)**2)
    wd.rectangle((x,30-h,x+3,30+h),fill=255)
wc=halftone(wave,cell=3,angle=0)
img.paste(Image.fromarray(colorize(wc)),(0,160))
d=ImageDraw.Draw(img)
text(img,(62,214),"> SPEAK ...",15)
finish(img,"H3-crt-speak")

# H4 face
g=prep('src/H-src-face.jpg',box=(150,60,880,790),contrast=1.2)
img=base_from_cov(halftone(g,cell=4))
d=ImageDraw.Draw(img)
text(img,(70,204),"> ACID_",16)
finish(img,"H4-crt-face")
