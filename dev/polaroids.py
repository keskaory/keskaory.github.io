"""The thirteen Polaroids, made to look like real ones: a cheap flash, a plastic lens, old film, handled cards, my writing.

    ~/.venvs/blender/bin/python polaroids.py      from dev/ref/polaroids (the clean photos, not published) to dev/room/cards and assets/polaroids
room.py puts them on the wall, in this order.
"""
import sys, zlib; from pathlib import Path; HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE/"room"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from notes import write, W, H
REF=HERE/"ref/polaroids"
NAMES="japan-alley pool volleyball nara-deer friends-night train family snow nara-street oakland school peace-signs night-walk".split()
DIM={'family':.36,'train':.68,'pool':.85}  # already bright: the flash would wipe out the faces
X,Y,P=80,84,1120
def up(a,s): return np.stack([np.asarray(Image.fromarray(a[...,k].astype("f4")).resize((s,s),Image.BICUBIC)) for k in range(a.shape[-1])],-1)
def blur(a,r):  # separable, on small arrays
    n=int(r*3)+1; w=np.exp(-.5*(np.arange(-n,n+1)/r)**2); w/=w.sum()
    for ax in (0,1):
        p=np.pad(a,[(n,n) if d==ax else (0,0) for d in range(3)],mode="edge"); L=a.shape[ax]; a=sum(v*np.take(p,np.arange(L)+i,axis=ax) for i,v in enumerate(w))
    return a
# how each pack came out: shadows, highlights, and how much colour is left
PACKS=[((.15,.20,.21),(.97,.93,.78),.72),((.20,.17,.19),(.98,.90,.80),.66),((.13,.19,.17),(.93,.95,.80),.62),((.19,.18,.24),(.96,.92,.86),.58)]
def film(name,k):  # k: 1 gentle, 2 rough
    r=np.random.default_rng(zlib.crc32(name.encode())); N=560
    im=Image.open(REF/f"{name}.jpg").convert("RGB"); w,h=im.size
    z=1.05+.02*k; im=im.rotate(r.normal(0,.7*k),Image.BICUBIC); c=min(w,h)/z; ox,oy=r.normal(0,.008*k,2)*c; im=im.crop((int((w-c)/2+ox),int((h-c)/2+oy),int((w+c)/2+ox),int((h+c)/2+oy))).resize((N,N),Image.LANCZOS)
    a=np.asarray(im).astype("f4")/255; mono=np.abs(a-a.mean(-1,keepdims=True)).mean()<.012; a=a**2.2
    yy,xx=np.mgrid[0:N,0:N]/(N-1)*2-1; r2=xx**2+yy**2
    e=np.clip(r2*.5,0,1)[...,None]; a=blur(a,1.0+.45*k)*(1-e)+blur(a,2.2+.9*k)*e          # one plastic lens
    a=a+blur(np.clip(a-.45,0,None),9)*np.array([.55,.30,.16])*(.5+.35*k)                    # bright things bleed, red first
    cx,cy=r.uniform(-.25,.25),r.uniform(-.3,.1); fl=np.exp(-((xx-cx)**2+(yy-cy)**2)/(1.9-.35*k)); a*=(.62+.12*(2-k)+(.62+.22*k)*fl)[...,None]*(1+r.normal(.0,.09*k))*DIM.get(name,1) # flash in the middle, gone at the sides; exposure a guess
    t=1-np.exp(-a*(1.75+.25*k)); t=np.clip(t/(1-np.exp(-(1.75+.25*k))),0,1)**(1/2.0); t=np.clip(t,0,1); t=t*.65+(t*t*(3-2*t))*.35  # few tones: lights go first, darks close up
    lo,hi,sat=PACKS[zlib.crc32(name.encode()[::-1])%4]; lo,hi=np.array(lo),np.array(hi)
    if mono: lo,hi,sat=np.array([.17,.155,.145]),np.array([.94,.91,.84]),0
    y=(t@[.3,.59,.11])[...,None]; t=y+(t-y)*(sat+.12*(2-k))*np.array([1,.86,.8]); t=lo+np.clip(t,0,1)*(hi-lo)
    slow=up(r.normal(size=(5,5,3)),N); mid=up(r.normal(size=(14,14,1)),N); t+=slow[...,:1]*np.array([.014,.002,-.012])*k+slow[...,1:2]*.012*k+mid*.007*k      # the paste never spreads evenly
    bands=np.interp(np.arange(N),np.linspace(0,N,30),r.normal(size=30))[None,:,None]; t+=bands*.006*k                             # the rollers, top to bottom
    def pale(d,amt): return np.clip(1-d/amt,0,1)
    wob=up(r.normal(size=(12,12,1)),N)[...,0]*.05
    side=[xx+1,1-xx][r.integers(2)]; t+=(pale(side+wob,.10+.07*k)**1.6)[...,None]*np.array([.24,.13,.05])*(.35+.35*k)*(r.random()<.6)               # light got in along one edge
    if k==2 and name in ('volleyball','snow','night-walk'):
        q=pale(1-yy+wob*1.2+np.abs(xx-r.choice([-1,1]))*.55,.34)[...,None]; q=np.clip(q*2.2,0,1); t=t*(1-q)+np.array([.74,.69,.58])*q   # the paste ran out before the corner
    m=Image.new("L",(N,N)); d=ImageDraw.Draw(m)
    for _ in range(int(r.integers(5,11)*k*k)): u,v=r.uniform(0,N,2); s=abs(r.normal(0,.9))+.5; d.ellipse((u-s,v-s,u+s,v+s),fill=int(r.uniform(90,230)))      # dust, specks
    for _ in range(2*k):  # hair-thin scuffs on the plastic
        u,v=r.uniform(0,N,2); g=r.uniform(0,6.28); L=r.uniform(20,110); d.line((u,v,u+np.cos(g)*L,v+np.sin(g)*L),fill=int(r.uniform(30,80)))
    m=np.asarray(m.filter(ImageFilter.GaussianBlur(.5))).astype("f4")[...,None]/255; t=t*(1-m*.6)+.88*m*.6
    g=blur(r.normal(size=(N,N,3))*[1,.8,1.1]*.5+r.normal(size=(N,N,1)),.9); t+=g/g.std()*(.012+.006*k)*(1.25-y)                  # soft grain, mostly in the darks
    return np.clip(t,0,1)
def card(name,k):
    r=np.random.default_rng(zlib.crc32(name.encode())+7); base=np.array([.925,.907,.862])*(1+r.normal(0,.012*k))*(1+r.normal(0,.007*k)*np.array([.3,-.1,-1.6])); yel=up(r.normal(size=(5,5,1)),256)
    c=np.empty((H,W,3),"f4"); s=np.asarray(Image.fromarray(yel[...,0]).resize((W,H),Image.BICUBIC))[...,None]; c[:]=base; c+=s*np.array([.010,.014,.026])*k
    yy,xx=np.mgrid[0:H,0:W]; edge=np.minimum.reduce([xx,W-1-xx,yy,H-1-yy]).astype("f4")
    rough=np.asarray(Image.fromarray(r.normal(size=(H//40,W//40)).astype("f4")).resize((W,H),Image.BICUBIC)); c-=(np.exp(-np.clip(edge,0,None)/5)*np.clip(.55+rough*.45,0,1.3))[...,None]*np.array([.15,.17,.20])*(.6+.3*k)+np.exp(-edge/60)[...,None]*np.array([.010,.016,.028])*k # handled edges
    fine=np.asarray(Image.fromarray(r.normal(size=(H//2,W//2)).astype("f4")).resize((W,H),Image.BICUBIC)); c+=fine[...,None]*.007
    m=Image.new("L",(W,H)); d=ImageDraw.Draw(m)
    for _ in range(3*k): u,v=r.uniform(0,W),r.uniform(1220,H); q=r.uniform(16,60); d.ellipse((u-q,v-q*.5,u+q,v+q*.5),fill=int(r.uniform(20,60)))
    c-=np.asarray(m.filter(ImageFilter.GaussianBlur(16))).astype("f4")[...,None]/255*np.array([.35,.42,.5])
    m=Image.new("L",(W,H)); d=ImageDraw.Draw(m)
    for _ in range(4*k*k): u,v=r.uniform(0,W),r.choice([r.uniform(0,70),r.uniform(1220,H)]); s=r.uniform(1,3.4); d.ellipse((u-s,v-s,u+s,v+s),fill=int(r.uniform(60,170)))
    if k==2 and r.random()<.35: # one corner has been bent
        q=r.uniform(70,130); s=r.integers(2); p=[(0 if s else W,H-q*1.1),((q if s else W-q),H)]; d.line(p,fill=120,width=3)
    c-=np.asarray(m.filter(ImageFilter.GaussianBlur(1.2))).astype("f4")[...,None]/255*np.array([.42,.46,.5])
    return np.clip(c,0,1)
def develop(name,i,k):
    c=card(name,k); r=np.random.default_rng(i); f=np.asarray(Image.fromarray((film(name,k)*255).astype("u1")).resize((P,P),Image.BICUBIC)).astype("f4")/255
    m=Image.new("L",(W,H)); ImageDraw.Draw(m).rounded_rectangle((X,Y,X+P-1,Y+P-1),9,fill=255); m=np.asarray(m.filter(ImageFilter.GaussianBlur(1.6))).astype("f4")[...,None]/255
    full=np.zeros_like(c); full[Y:Y+P,X:X+P]=f; ring=np.asarray(Image.fromarray((m[...,0]*255).astype("u1")).filter(ImageFilter.GaussianBlur(5))).astype("f4")[...,None]/255
    c=c*(1-ring*.10*(1-m)); return write(c*(1-m)+np.where(m>0,full,c)*m,i)
if __name__=="__main__":
    out=HERE/"room/cards"; out.mkdir(exist_ok=True)
    for i,name in enumerate(NAMES):
        c=Image.fromarray((develop(name,i,2).clip(0,1)*255).astype("u1")); c.save(out/f"{i:02}.jpg",quality=92)
        c.resize((640,768),Image.LANCZOS).save(HERE.parent/f"assets/polaroids/{name}.jpg",quality=86)
