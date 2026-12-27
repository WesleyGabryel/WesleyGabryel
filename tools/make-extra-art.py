"""Original animated programming comics and a snapshot from public repo activity.
Run from any directory with Pillow installed; data in activity-snapshot.json.
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math, json, datetime, os
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
FONT_DIR=Path(os.getenv('PROFILE_FONT_DIR','/usr/share/fonts/truetype/artifacts/space-grotesk'))
MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
G=(181,244,107); WHITE=(232,241,232); MUT=(150,170,160); BG=(11,17,20); PANEL=(18,28,30); LINE=(51,71,60)
AMBER=(250,199,114); RED=(242,121,115)
def font(n,bold=False,mono=False):
    p=MONO if mono else FONT_DIR/('SpaceGrotesk_700Bold.ttf' if bold else 'SpaceGrotesk_400Regular.ttf')
    try:return ImageFont.truetype(str(p),n)
    except OSError:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',n)
def text(d,xy,s,n=18,c=WHITE,bold=False,mono=False,anchor=None):
    d.text(xy,str(s),font=font(n,bold,mono),fill=c,anchor=anchor)
def rect(d,xy,c,edge=None,r=12,w=1):
    d.rounded_rectangle(xy,radius=r,fill=c,outline=edge,width=w)
def frame(w,h):
    im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im);rect(d,(1,1,w-2,h-2),PANEL,(57,79,65),18,2);return im,d
def save(frames,name,duration=100,last_hold=0):
    w,h=frames[0].size
    montage=Image.new('RGB',(w,h*len(frames)))
    for i,m in enumerate(frames):montage.paste(m,(0,i*h))
    pal=montage.quantize(colors=112,method=Image.Quantize.MEDIANCUT)
    frames=[m.quantize(palette=pal,dither=Image.Dither.NONE) for m in frames]
    times=[duration]*len(frames);times[-1]+=last_hold
    frames[0].save(ASSETS/name,save_all=True,append_images=frames[1:],duration=times,loop=0,optimize=True,disposal=1)
def robot(d,x,y,mood='neutral',t=0,scale=1):
    # Original geometric character; same style as previous README.
    def p(a,b,c,e):return (int(x+a*scale),int(y+b*scale),int(x+c*scale),int(y+e*scale))
    d.ellipse(p(7,72,86,80),fill=(12,22,16))
    rect(d,p(0,5,91,70),(66,119,78),(122,181,98),int(9*scale),max(1,int(scale)))
    rect(d,p(8,14,83,55),(12,21,20),None,int(7*scale))
    d.line((int(x+45*scale),int(y+5*scale),int(x+45*scale),int(y-9*scale)),fill=(97,163,100),width=max(1,int(3*scale)))
    d.ellipse(p(40,-17,50,-7),fill=G)
    if mood=='shock':
        for e in [23,58]:d.ellipse(p(e,24,e+12,39),fill=AMBER)
        d.ellipse(p(39,42,51,49),fill=AMBER)
    elif mood=='happy':
        for e in [20,56]:d.arc(p(e,22,e+16,40),180,360,fill=G,width=max(2,int(3*scale)))
        d.arc(p(32,30,60,48),0,180,fill=G,width=max(2,int(3*scale)))
    else:
        for e in [23,58]:rect(d,p(e,26,e+10,28 if t%17>14 else 38),G,None,2)
        d.line((int(x+39*scale),int(y+45*scale),int(x+54*scale),int(y+45*scale)),fill=G,width=2)
def terminal(d,xy,title):
    x1,y1,x2,y2=xy;rect(d,xy,(9,15,18),LINE,12,1)
    d.line((x1,y1+34,x2,y1+34),fill=LINE)
    for i,c in enumerate([RED,AMBER,G]):
        d.ellipse((x1+13+i*13,y1+13,x1+20+i*13,y1+20),fill=c)
    text(d,((x1+x2)//2,y1+18),title,14,MUT,mono=True,anchor='mm')
# Bug that disappears when somebody comes to watch.
frames=[]
for i in range(48):
    w,h=920,248;im,d=frame(w,h)
    text(d,(25,23),'O BUG TÍMIDO',20,G,bold=True)
    text(d,(25,54),'Depois de 2 horas tentando corrigir:',24,WHITE,bold=True)
    phase=i//16
    terminal(d,(25,96,570,222),'console.js')
    if phase==0:
        text(d,(42,145),'ERROR: tudo quebrou',23,RED,mono=True)
        text(d,(42,177),'ERROR: socorro',19,AMBER,mono=True)
        robot(d,699,131,'shock',i,1.05)
        text(d,(745,222),'EU',15,MUT,bold=True,anchor='mm')
    elif phase==1:
        text(d,(42,145),'chamando alguém pra ver...',19,AMBER,mono=True)
        robot(d,658,136,'neutral',i,.87);robot(d,785,136,'neutral',i,.87)
        text(d,(756,222),'EU + TESTEMUNHA',14,MUT,bold=True,anchor='mm')
    else:
        text(d,(42,145),'✓ tudo funcionando',23,G,mono=True)
        text(d,(42,177),'0 erros encontrados',19,MUT,mono=True)
        robot(d,658,136,'shock',i,.87);robot(d,785,136,'neutral',i,.87)
        text(d,(756,222),'????????',17,AMBER,bold=True,anchor='mm')
    frames.append(im)
save(frames,'bug-timido.gif',110,800)
frames[39].save(ASSETS/'bug-preview.png')
# Satisfying green build animation.
frames=[]
for i in range(54):
    im,d=frame(920,248)
    text(d,(25,22),'QUANDO FUNCIONA DE PRIMEIRA',20,G,bold=True)
    terminal(d,(25,64,548,221),'build.log')
    phase=min(3,i//9)
    log=[('npm run build',WHITE),('checking files...',MUT),('compiling...',AMBER),('BUILD SUCCESS!',G)]
    for k in range(phase+1):
        text(d,(42,105+k*26),'> '+log[k][0],19,log[k][1],mono=True)
    x=709;y=113-(round(14*abs(math.sin((i-27)*.5))) if phase==3 else 0)
    robot(d,x,y,'happy' if phase==3 else 'neutral',i,1.12)
    if phase==3:
        for k in range(12):
            angle=2*math.pi*k/12+(i-27)*.04
            rad=62+7*math.sin((i-27)*.5+k)
            px=760+rad*math.cos(angle);py=139+rad*.62*math.sin(angle)
            d.rectangle((px-2,py-2,px+2,py+2),fill=[G,AMBER,(114,188,160)][k%3])
    text(d,(761,222),'EU ME ACHANDO O GÊNIO' if phase==3 else 'EU SEGURANDO A RESPIRAÇÃO',14,G if phase==3 else MUT,bold=True,anchor='mm')
    frames.append(im)
save(frames,'build-success.gif',95,800)
frames[40].save(ASSETS/'build-preview.png')
# Git workflow joke with animated branch lines.
frames=[]
for i in range(44):
    im,d=frame(920,242)
    text(d,(25,24),'MEU PLANO: UM COMMIT RÁPIDO',20,G,bold=True)
    text(d,(25,56),'O Git: tenho outros planos.',26,WHITE,bold=True)
    terminal(d,(25,98,457,218),'git')
    text(d,(43,144),'$ git push',20,LIGHT if 'LIGHT' in globals() else WHITE,mono=True)
    if i<15:text(d,(43,177),'Enviando alterações...',18,MUT,mono=True)
    else:text(d,(43,177),'CONFLICT. CONFLICT.',20,RED,mono=True)
    x=490;y=151
    pts=[(x, y),(x+70,y),(x+140,y),(x+210,y),(x+280,y),(x+360,y)]
    d.line(pts,fill=(70,103,80),width=4)
    for j,(a,b) in enumerate(pts):
        d.ellipse((a-6,b-6,a+6,b+6),fill=G if j<=2 else (75,109,81))
    if i>=15:
        ext=pts[2];branches=[(ext[0]+55,ext[1]-49),(ext[0]+120,ext[1]-49),(ext[0]+190,ext[1])]
        end=min(3,(i-15)//4+1)
        d.line([ext]+branches[:end],fill=AMBER,width=4)
        for a,b in branches[:end]:d.ellipse((a-5,b-5,a+5,b+5),fill=AMBER)
        if end==3:
            d.line((pts[5][0]-11,y-11,pts[5][0]+11,y+11),fill=RED,width=5)
            d.line((pts[5][0]-11,y+11,pts[5][0]+11,y-11),fill=RED,width=5)
    text(d,(490,211),'main',14,G,mono=True)
    if i>=15:text(d,(750,211),'essa branch aí...',15,AMBER,mono=True)
    frames.append(im)
save(frames,'git-conflict.gif',110,900)
frames[34].save(ASSETS/'git-preview.png')
# Calendar bars sourced only from the JSON snapshot of actual default-branch commits.
data=json.loads((ROOT/'tools/activity-snapshot.json').read_text())
start=datetime.date.fromisoformat(data['from']);end=datetime.date.fromisoformat(data['to'])
days=[(start+datetime.timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
vals=[sum(p['days'].get(day,0) for p in data['projects']) for day in days]
total=sum(vals);active=sum(v>0 for v in vals)
cap=max(10,math.ceil(max(vals)/10)*10)
frames=[]
for i in range(38):
    im,d=frame(920,326)
    text(d,(28,22),'RADAR DE ATIVIDADE',20,G,bold=True)
    text(d,(29,56),str(total),53,G,bold=True)
    text(d,(29,119),'commits',19,WHITE,bold=True)
    text(d,(29,151),f'{active} dias com commits',18,MUT)
    text(d,(29,180),'4 projetos públicos',18,MUT)
    d.line((29,215,222,215),fill=LINE)
    text(d,(29,235),'14–27 dez. 2026',17,WHITE,mono=True)
    text(d,(29,265),'Recorte verificado',15,MUT)
    x1=273;y1=58;x2=887;y2=251
    text(d,(x1,22),'Commits por dia · branches principais',17,MUT)
    for q in range(0,cap+1,10):
        yy=y2-(y2-y1)*q/cap
        d.line((x1,yy,x2,yy),fill=(38,56,49),width=1)
        text(d,(x1-8,yy),str(q),11,MUT,mono=True,anchor='rm')
    step=(x2-x1)/len(days)
    for j,v in enumerate(vals):
        bx=x1+6+j*step;progress=max(0,min(1,(i-j*.5)/15))
        height=(y2-y1)*v/cap*(1-(1-progress)**3)
        c=G if j==len(vals)-1 else (102,183,105)
        if v:
            rect(d,(bx,y2-height,bx+step-12,y2),c,None,4)
            if progress>.99:text(d,(bx+(step-12)/2,y2-height-10),v,14,WHITE,bold=True,anchor='mm')
        else:d.line((bx,y2-1,bx+step-12,y2-1),fill=(62,90,71),width=2)
        text(d,(bx+(step-12)/2,y2+15),days[j][-2:],12,MUT,mono=True,anchor='mm')
    text(d,(x1,298),'Fonte: histórico público dos quatro repositórios destacados (UTC−04).',14,MUT)
    frames.append(im)
save(frames,'activity-radar.gif',85,2200)
frames[-1].save(ASSETS/'activity-preview.png')
