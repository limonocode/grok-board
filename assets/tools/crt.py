from PIL import Image, ImageDraw, ImageOps, ImageFilter, ImageFont, ImageEnhance
import numpy as np, math
BG=(9,20,8); DIM=(70,110,40); MID=(140,185,75); FG=(200,240,122); BRIGHT=(222,255,160)
import os
FONT=os.environ.get("CRT_FONT","IBMPlexMono-Bold.ttf")  # IBM Plex Mono, SIL OFL 1.1

def halftone(gray, cell=4, angle=15, gamma=1.0, invert=False):
    """returns float coverage 0..1 at 240"""
    g=np.asarray(gray,dtype=float)/255.0
    if invert: g=1-g
    g=g**gamma
    H,W=g.shape
    yy,xx=np.mgrid[0:H,0:W]
    a=math.radians(angle); c,s=math.cos(a),math.sin(a)
    u=xx*c+yy*s; v=-xx*s+yy*c
    fu=(u%cell)/cell-0.5; fv=(v%cell)/cell-0.5
    d=np.sqrt(fu**2+fv**2)
    # dot radius grows with darkness-ish: light => big dots
    r=np.sqrt(g)*0.72
    cov=np.clip((r-d)*cell*1.2+0.5,0,1)
    return cov

def colorize(cov):
    cov=cov[...,None]
    bg=np.array(BG); fg=np.array(FG)
    return (bg*(1-cov)+fg*cov).astype(np.uint8)

def scanlines(img, strength=0.22, period=2):
    a=np.asarray(img,dtype=float)
    for y in range(0,a.shape[0],period*2):
        a[y:y+period]*=(1-strength)
    return Image.fromarray(a.clip(0,255).astype(np.uint8))

def glow(img, radius=2, amount=0.35):
    b=img.filter(ImageFilter.GaussianBlur(radius))
    return Image.blend(img, Image.fromarray(np.clip(np.asarray(img,float)+np.asarray(b,float)*amount,0,255).astype(np.uint8)),0.5)

def circle_mask(img):
    m=Image.new("L",img.size,0); ImageDraw.Draw(m).ellipse((0,0,img.size[0]-1,img.size[1]-1),fill=255)
    out=Image.new("RGB",img.size,(0,0,0)); out.paste(img,(0,0),m); return out

def dashed_rect(d,box,color,dash=4,w=1):
    x0,y0,x1,y1=box
    for x in range(x0,x1,dash*2):
        d.line((x,y0,min(x+dash,x1),y0),fill=color,width=w); d.line((x,y1,min(x+dash,x1),y1),fill=color,width=w)
    for y in range(y0,y1,dash*2):
        d.line((x0,y,x0,min(y+dash,y1)),fill=color,width=w); d.line((x1,y,x1,min(y+dash,y1)),fill=color,width=w)

def prep(path, box=None, contrast=1.3, size=240):
    im=Image.open(path).convert("L")
    if box: im=im.crop(box)
    im=ImageOps.fit(im,(size,size),Image.LANCZOS)
    im=ImageOps.autocontrast(im,cutoff=1)
    im=ImageEnhance.Contrast(im).enhance(contrast)
    return im
