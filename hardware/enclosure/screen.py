"""A made-up racing game for the screen in the pictures. python3 screen.py WIDTH HEIGHT OUT.png"""
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
def font(name,size):
    try: return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{name}.otf",size)
    except OSError: return ImageFont.load_default(size)
def draw(W,H,out):
    t=np.linspace(0,1,H)[:,None]; C=[(0,(18,20,58)),(.28,(74,42,120)),(.46,(222,92,110)),(.56,(255,170,104)),(1,(255,190,120))]
    g=np.stack([np.interp(t,[c[0] for c in C],[c[1][k] for c in C]) for k in range(3)],-1).repeat(W,1); im=Image.fromarray(g.astype('uint8'))
    SX,SY=int(W*.625),int(H*.456); glow=Image.new('RGB',(W,H)); d=ImageDraw.Draw(glow); d.ellipse((SX-190,SY-190,SX+190,SY+190),fill=(255,225,170)); s=glow.filter(ImageFilter.GaussianBlur(60))
    im=Image.fromarray(np.clip(np.asarray(im).astype(int)+np.asarray(s)*.7,0,255).astype('uint8')); d=ImageDraw.Draw(im); d.ellipse((SX-120,SY-120,SX+120,SY+120),fill=(255,238,205))
    hz=int(H*.614)
    def ridge(base,amp,col,seed,step):
        r=np.random.default_rng(seed); x=np.linspace(0,W,step+1); y=base-amp*np.abs(np.convolve(r.random(step+5),np.ones(5)/5,'valid')*2-.6); d.polygon([(0,H)]+list(zip(x,y))+[(W,H)],fill=col)
    ridge(hz-60,260,(120,58,118),1,34); ridge(hz-10,200,(70,38,96),7,26); ridge(hz+30,130,(34,26,66),3,40)
    hz=int(H*.614); d.rectangle((0,hz,W,H),fill=(22,20,44))
    for i in range(26):
        a=(i/26)**2.2; b=((i+.5)/26)**2.2; d.rectangle((0,hz+a*(H-hz),W,hz+b*(H-hz)),fill=(28,25,54))
    CX=W//2; vx=CX+130; road=lambda k,w:(vx+(CX-vx)*k+w*k)
    d.polygon([(vx-8,hz),(vx+8,hz),(CX+1100,H),(CX-1100,H)],fill=(44,44,64))
    for i in range(12):
        a,b=(i/12)**2.4,((i+.5)/12)**2.4; y0,y1=hz+a*(H-hz),hz+b*(H-hz)
        for side,ww in((-1,1100),(1,1100)):
            x=lambda k,e:vx+(CX-vx)*k+side*(ww-e)*k; d.polygon([(x(a,0),y0),(x(a,60),y0),(x(b,60),y1),(x(b,0),y1)],fill=(255,96,92) if i%2 else (240,236,230))
        d.polygon([(vx+(CX-vx)*a-14*a,y0),(vx+(CX-vx)*a+14*a,y0),(vx+(CX-vx)*b+14*b,y1),(vx+(CX-vx)*b-14*b,y1)],fill=(250,240,220))
    # car from behind
    cx,cy=CX+15,H-210; d.ellipse((cx-250,cy+88,cx+250,cy+150),fill=(16,14,30))
    d.polygon([(cx-150,cy-120),(cx+150,cy-120),(cx+205,cy-30),(cx-205,cy-30)],fill=(26,28,46)); d.polygon([(cx-128,cy-106),(cx+128,cy-106),(cx+160,cy-38),(cx-160,cy-38)],fill=(92,84,130))
    d.rounded_rectangle((cx-232,cy-40,cx+232,cy+88),34,fill=(28,190,190)); d.rounded_rectangle((cx-222,cy+36,cx+222,cy+104),20,fill=(18,22,36))
    for q in(-1,1): d.rounded_rectangle((cx+q*150-58,cy-8,cx+q*150+58,cy+18),12,fill=(255,70,80)); d.rounded_rectangle((cx+q*180-40,cy+70,cx+q*180+40,cy+132),14,fill=(10,10,18))
    d.rounded_rectangle((cx-250,cy-66,cx+250,cy-46),10,fill=(20,150,152))
    o=Image.new('RGBA',(W,H)); q=ImageDraw.Draw(o); q.rounded_rectangle((90,70,430,200),30,fill=(10,10,30,130)); q.text((125,92),"LAP 2/3",font=font('Bold',64),fill=(255,255,255,240))
    q.rounded_rectangle((W-450,70,W-90,200),30,fill=(10,10,30,130)); q.text((W-415,92),"1:24.08",font=font('Bold',64),fill=(255,255,255,240))
    q.ellipse((W-455,H-375,W-85,H-5),fill=(10,10,30,150)); q.arc((W-420,H-340,W-120,H-40),140,400,fill=(255,255,255,70),width=22); q.arc((W-420,H-340,W-120,H-40),140,330,fill=(40,220,215,255),width=22); q.text((W-342,H-235),"212",font=font('Bold',78),fill=(255,255,255,255))
    im.paste(o,(0,0),o); im.save(out)
if __name__=="__main__": draw(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
