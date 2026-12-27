"""Generate original animated banner and programming meme (requires Pillow)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math, os

ROOT = Path(__file__).resolve().parents[1] / "assets"
ROOT.mkdir(exist_ok=True)
FONT_DIR = Path(os.getenv("PROFILE_FONT_DIR", "/usr/share/fonts/truetype/artifacts/space-grotesk"))
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def font(sz, bold=False, mono=False):
    path = MONO if mono else FONT_DIR / ("SpaceGrotesk_700Bold.ttf" if bold else "SpaceGrotesk_400Regular.ttf")
    try: return ImageFont.truetype(str(path), sz)
    except OSError: return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", sz)

GREEN = (181,244,107)
LIGHT = (232,241,232)
MUTED = (146,163,155)
BG = (11,17,20)
PANEL = (18,28,30)
LINE = (51,71,60)
def box(d, xy, fill, outline=None, rad=14, width=1):
    d.rounded_rectangle(xy,radius=rad,fill=fill,outline=outline,width=width)
def txt(d, xy, text, sz, col=LIGHT, bold=False, mono=False, anchor=None):
    d.text(xy,text,font=font(sz,bold,mono),fill=col,anchor=anchor)
def base(w,h):
    im=Image.new("RGB",(w,h),BG)
    d=ImageDraw.Draw(im)
    box(d,(1,1,w-2,h-2),PANEL,(57,79,65),20,2)
    return im,d
def save_gif(frames,path,duration=90):
    # Stable palette from all the frames to keep colors consistent.
    strip=Image.new("RGB",(frames[0].width,frames[0].height*len(frames)))
    for i,frame in enumerate(frames): strip.paste(frame,(0,i*frame.height))
    palette=strip.quantize(colors=112,method=Image.Quantize.MEDIANCUT)
    out=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    out[0].save(path,save_all=True,append_images=out[1:],duration=duration,loop=0,optimize=True,disposal=1)

# A terminal-inspired hero with three short, looping developer log messages.
W,H=920,326
frames=[]
messages=["Construindo projetos reais","Aprendendo uma linha por vez","Transformando ideias em código"]
for step in range(78):
    im,d=base(W,H)
    # Quiet orbital linework, only on the illustration side.
    for x in range(556,901,24):
        for y in range(48,302,24):
            d.ellipse((x,y,x+1,y+1),fill=(62,85,72))
    for radius in [106,132]:
        d.arc((733-radius,165-radius,733+radius,165+radius),190,330,fill=(48,75,58),width=1)
        d.arc((733-radius,165-radius,733+radius,165+radius),10,150,fill=(48,75,58),width=1)
    # Top line and real heading, readable even in the first frame.
    txt(d,(32,27),"~/wesleygabryel",17,GREEN,mono=True)
    d.line((32,57,517,57),fill=LINE,width=1)
    txt(d,(30,72),"WESLEY",64,bold=True)
    txt(d,(30,138),"GABRYEL",64,GREEN,bold=True)
    txt(d,(35,215),"DEV FRONT-END EM EVOLUÇÃO",18,LIGHT,bold=True)
    txt(d,(35,245),"Ariquemes / RO  ·  Brasil",17,MUTED)
    cyc=step//26; t=step%26
    text=messages[cyc]
    shown=text[:min(len(text),max(1,t*2))]
    txt(d,(35,284),"> "+shown+"_" if t%8<5 else "> "+shown,15,GREEN,mono=True)
    # Terminal shell.
    box(d,(565,80,883,263),(8,14,17),(88,122,92),16,2)
    d.line((565,118,883,118),fill=(52,74,60),width=1)
    for i,c in enumerate([(237,115,113),(238,195,107),GREEN]):
        d.ellipse((582+i*16,95,590+i*16,103),fill=c)
    txt(d,(716,101),"dev.log",14,MUTED,mono=True,anchor="mm")
    logs=[(" $ git status",LIGHT),(" > foco: construir",GREEN),(" > aprender: sempre",GREEN),(" > diversão: ON",MUTED)]
    for i,(line,c) in enumerate(logs):txt(d,(584,133+i*26),line,17,c,mono=True)
    # Green pulses moving along a data trace outside the terminal.
    nodes=[(582,286),(640,286),(694,286),(748,286),(806,286),(865,286)]
    d.line(nodes,fill=(73,106,78),width=2)
    for i,(x,y) in enumerate(nodes):
        c=GREEN if i==((step//4)%len(nodes)) else (62,100,70)
        d.ellipse((x-4,y-4,x+4,y+4),fill=c)
    frames.append(im)
save_gif(frames,ROOT/"dev-hero.gif",95)
frames[17].save(ROOT/"hero-preview.png")

# Original two-panel programming joke; pixel bot is drawn from geometry.
frames=[]
for i in range(40):
    im,d=base(920,244)
    box(d,(15,15,450,229),(11,18,22),(45,65,55),14)
    box(d,(470,15,904,229),(11,18,22),(45,65,55),14)
    txt(d,(34,29),"EU, ÀS 23:59",17,GREEN,bold=True)
    txt(d,(489,29),"O CSS, ÀS 00:01",17,GREEN,bold=True)
    txt(d,(34,64),"“Só vou mexer",26,LIGHT,bold=True)
    txt(d,(34,96),"mais um pixel.”",26,LIGHT,bold=True)
    # Pixel-style original robot face, blinking normally.
    x,y=102,142
    box(d,(x,y,x+78,y+59),(58,100,70),None,8)
    box(d,(x+7,y+9,x+71,y+44),(13,23,20),None,5)
    blink=i%20 in [18,19]
    for eye in (x+21,x+50):
        box(d,(eye,y+21,eye+8,y+23 if blink else y+31),GREEN,None,2)
    d.line((x+36,y+35,x+47,y+35),fill=GREEN,width=2)
    d.line((x+39,y,x+39,y-10),fill=(76,126,89),width=3)
    d.ellipse((x+35,y-15,x+43,y-7),fill=GREEN)
    box(d,(213,155,408,202),(16,27,29),(65,91,73),8)
    txt(d,(228,168),"margin: 1px;",21,GREEN,mono=True)
    # The second panel's visual bug: a deliberately wandering displaced layout.
    base_x=490; shift=round(34*math.sin(i*math.pi/10)); shift2=round(15*math.cos(i*math.pi/10))
    box(d,(base_x,65,884,204),(14,24,26),(65,91,73),10)
    box(d,(base_x+15,80,base_x+102,188),(29,47,38),None,5)
    for j in range(3):
        box(d,(base_x+27,91+20*j,base_x+90,98+20*j),(68,94,70),None,2)
    box(d,(base_x+115,80,867,117),(37,58,43),None,6)
    box(d,(base_x+115+shift,130+shift2,base_x+217+shift,181+shift2),(157,214,93),None,6)
    box(d,(base_x+229-shift//2,130-shift2,base_x+377-shift//2,181-shift2),(91,118,78),None,6)
    txt(d,(886,214),"layout.exe parou de cooperar",12,MUTED,mono=True,anchor="ra")
    frames.append(im)
save_gif(frames,ROOT/"css-meme.gif",100)
frames[13].save(ROOT/"meme-preview.png")
