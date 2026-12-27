"""Render verified public repository activity. No private data, browser history or tokens.
Run without arguments to render a saved snapshot; --refresh fetches public commits.
"""
import argparse
import collections
import datetime as dt
import html
import json
import pathlib
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'tools/year-activity.json'
REPOS = ('Academia-X', 'Estudos', 'nike', 'Phyton-memes', 'portifolio',
         'Projetostrainer', 'Receitasprojeto', 'Starbucks', 'vibe-site-2026-12-27')
TZ = dt.timezone(dt.timedelta(hours=-4))
OWNER = 'WesleyGabryel'
COLORS = ('#21302b', '#395945', '#57985a', '#83c765', '#b5f46b')
def get_json(path, params=None):
    url = 'https://api.github.com/repos/' + OWNER + '/' + path
    if params:
        url += '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'Accept':'application/vnd.github+json',
          'User-Agent':'WesleyGabryel-public-activity'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def fetch():
    now = dt.datetime.now(TZ)
    start = now.date() - dt.timedelta(days=364)
    since = dt.datetime.combine(start, dt.time.min, TZ).astimezone(dt.timezone.utc)
    result = {}
    for name in REPOS:
        meta = get_json(name)
        if meta.get('private') or meta.get('visibility') != 'public':
            raise RuntimeError('Not a public repository: ' + name)
        days = collections.Counter()
        seen = set()
        for page in range(1, 101):
            batch = get_json(name + '/commits', {'sha':meta['default_branch'],
                'since':since.isoformat(), 'until':now.astimezone(dt.timezone.utc).isoformat(),
                'per_page':100, 'page':page})
            for obj in batch:
                if obj['sha'] in seen:
                    continue
                seen.add(obj['sha'])
                when = dt.datetime.fromisoformat(obj['commit']['committer']['date'].replace('Z','+00:00')).astimezone(TZ).date()
                if start <= when <= now.date():
                    days[when.isoformat()] += 1
            if len(batch) < 100:
                break
        else:
            raise RuntimeError('Incomplete pagination: ' + name)
        result[name] = dict(sorted(days.items()))
    return {'from':start.isoformat(), 'to':now.date().isoformat(),
            'timezone':'UTC-04:00', 'repos':result}

def validate(data):
    start, end = map(dt.date.fromisoformat,(data['from'],data['to']))
    assert (end-start).days == 364
    assert set(data['repos'])==set(REPOS)
    total=collections.Counter()
    for counts in data['repos'].values():
        for date,count in counts.items():
            assert start<=dt.date.fromisoformat(date)<=end and isinstance(count,int) and count>0
            total[date]+=count
    return start,end,total

def text(x,y,content,size=16,color='#e8f1e8',extra=''):
    return f'<text x="{x}" y="{y}" font-family="system-ui, sans-serif" font-size="{size}" fill="{color}" {extra}>{html.escape(str(content))}</text>'

def base(title,desc,height):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 {height}" role="img" aria-label="{html.escape(title)}">',
        f'<title>{html.escape(title)}</title><desc>{html.escape(desc)}</desc>',
        f'<rect x="1" y="1" width="918" height="{height-2}" rx="18" fill="#121c1e" stroke="#395044" stroke-width="2"/>']

def color(n):
    return COLORS[0 if n==0 else 1 if n<5 else 2 if n<15 else 3 if n<35 else 4]

def render(data):
    start,end,total=validate(data)
    # Calendar weeks start Sunday; retain blank padding on each end.
    origin=start-dt.timedelta(days=(start.weekday()+1)%7)
    last=(end-origin).days
    weeks=last//7+1
    days=[(origin+dt.timedelta(days=i),i//7,i%7) for i in range(last+1) if origin+dt.timedelta(days=i)>=start]
    n=sum(total.values()); active=len(total); stamp=f'{start:%d/%m/%Y} – {end:%d/%m/%Y} (UTC−04)'
    title=f'{n} commits · {active} dias ativos · {len(REPOS)} repositórios públicos'
    summary='Commits nas branches padrão dos nove projetos; não são contribuições pessoais. O README do perfil não entra na contagem.'
    dur=38
    step=15; x0=58; y0=96
    points=[]
    for row in range(7):
        for col in (range(weeks) if row%2==0 else range(weeks-1,-1,-1)):
            points.append((x0+step*col+6,y0+step*row+6))
    path='M '+' L '.join(f'{x} {y}' for x,y in points)
    order={p:i for i,p in enumerate(points)}
    snake=base('Snake de atividade | '+title,summary,258)
    snake.extend([text(28,34,'SNAKE DE ATIVIDADE',20,'#b5f46b','font-weight="700"'),text(28,60,title,15),text(890,34,'365 DIAS',13,'#92aaa0','text-anchor="end"')])
    for date,col,row in days:
        x=x0+step*col;y=y0+step*row;k=total[date.isoformat()]
        cell=f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{color(k)}"><title>{date}: {k} commits</title>'
        if k:
            t=order[(x+6,y+6)]/(len(points)-1)
            t=min(.994,max(.002,t))
            cell+=f'<animate attributeName="opacity" values="1;1;0.22;0.22" keyTimes="0;{t:.5f};{t+.004:.5f};1" dur="{dur}s" repeatCount="indefinite"/>'
        snake.append(cell+'</rect>')
    for row,lab in [(0,'D'),(2,'T'),(4,'Q'),(6,'S')]:
        snake.append(text(36,y0+row*step+11,lab,10,'#819a90'))
    months=set()
    for date,col,row in days:
        if date.month not in months and date.day<=7:
            months.add(date.month);snake.append(text(x0+col*step,86,date.strftime('%m/%y'),10,'#819a90'))
    for i in range(6,0,-1):
        snake.append(f'<circle cx="0" cy="0" r="{5-i*.35}" fill="#b5f46b" opacity="{1-i*.12}"><animateMotion path="{path}" dur="{dur}s" begin="-{(6-i)*.09:.2f}s" repeatCount="indefinite"/></circle>')
    snake.append(f'<g><circle r="7" fill="#d4ff9f" stroke="#193929" stroke-width="1"/><circle cx="2" cy="-2" r="1.3" fill="#193929"/><circle cx="2" cy="2" r="1.3" fill="#193929"/><animateMotion path="{path}" rotate="auto" dur="{dur}s" begin="-.65s" repeatCount="indefinite"/></g>')
    snake.extend([text(28,222,stamp,12,'#92aaa0'),text(28,243,'A cobrinha percorre o mapa real de commits dos projetos.',13,'#b5f46b'),'</svg>'])
    # Isometric extrusion: higher bars carry more commits, compressed height for readability.
    iso=base('Mapa isométrico | '+title,summary,330)
    iso.extend([text(28,34,'MAPA 3D · ATIVIDADE',20,'#b5f46b','font-weight="700"'),text(28,60,title,15)])
    def poly(pts,fill,stroke='#14211d'):
        return '<polygon points="'+ ' '.join(f'{x},{y}' for x,y in pts)+f'" fill="{fill}" stroke="{stroke}" stroke-width=".7"/>'
    # draw back rows first so tall bars overlap naturally
    for date,col,row in sorted(days,key=lambda q:(q[2],q[1])):
        k=total[date.isoformat()]
        x=55+col*14+row*8;y=175+row*8-col*.55
        h=3 if not k else 9+min(76,int(k**.7*4.3))
        top=[(x,y-h),(x+11,y-4-h),(x+19,y+1-h),(x+8,y+5-h)]
        side=[top[3],top[2],(x+19,y+1),(x+8,y+5)]
        front=[top[0],top[3],(x+8,y+5),(x,y)]
        iso.append(f'<g><title>{date}: {k} commits</title>'+poly(front,'#284631' if k else '#192721')+poly(side,'#447548' if k else '#20332a')+poly(top,color(k))+'</g>')
    iso.append(text(28,268,'Altura e cor representam volume por dia (escala visual comprimida).',13,'#92aaa0'))
    iso.append(text(28,292,stamp,12,'#92aaa0'))
    iso.append(text(28,313,'9 projetos · branches padrão · exclui commits automáticos do perfil',12,'#92aaa0'))
    iso.append('</svg>')
    for filename,parts in [('snake-atividade.svg',snake),('atividade-3d.svg',iso)]:
        result='\n'.join(parts)+'\n'
        ET.fromstring(result)
        (ROOT/'assets'/filename).write_text(result,encoding='utf-8')
    return n,active

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    data=fetch() if args.refresh else json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    n,active=render(data)
    if args.refresh:
        SNAPSHOT.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(f'{n} commits, {active} dias ativos; {len(REPOS)} projetos')
if __name__=='__main__':
    main()
