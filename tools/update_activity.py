"""Render verified activity across public, non-fork owned repositories.
Run without arguments to render a saved snapshot; --refresh fetches public commits.
"""
import argparse
import collections
import datetime as dt
import html
import json
import os
import pathlib
import urllib.parse
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'tools/year-activity.json'
TZ = dt.timezone(dt.timedelta(hours=-4))
OWNER = 'WesleyGabryel'
COLORS = ('#21302b', '#395945', '#57985a', '#83c765', '#b5f46b')

def get_json(path, params=None, empty_ok=False):
    url = 'https://api.github.com/' + path
    if params:
        url += '?' + urllib.parse.urlencode(params)
    headers = {'Accept': 'application/vnd.github+json',
               'User-Agent': 'WesleyGabryel-public-activity',
               'X-GitHub-Api-Version': '2022-11-28'}
    # The workflow token is restricted to its own repository; other requests
    # use public endpoints and never request or reveal private repository data.
    token = os.environ.get('GH_TOKEN')
    if token and path.startswith(f'repos/{OWNER}/{OWNER}/'):
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if empty_ok and error.code == 409:
            return []
        raise

def paginate(path, params=None, empty_ok=False):
    for page in range(1, 101):
        batch = get_json(path, {**(params or {}), 'per_page':100, 'page':page},
                         empty_ok=empty_ok)
        if not isinstance(batch, list):
            raise RuntimeError('Unexpected API response for ' + path)
        yield from batch
        if len(batch) < 100:
            return
    raise RuntimeError('Incomplete pagination: ' + path)

def is_profile_automation(obj):
    login = (obj.get('author') or {}).get('login', '')
    message = obj['commit']['message']
    return login.endswith('[bot]') or message.startswith((
        'chore(profile): atualizar mapa de atividade real',
        'chore(profile): atualizar atividade',
    ))

def fetch():
    now = dt.datetime.now(TZ)
    start = now.date() - dt.timedelta(days=364)
    prior = json.loads(SNAPSHOT.read_text(encoding='utf-8')) if SNAPSHOT.exists() else {}
    repos = [r for r in paginate(f'users/{OWNER}/repos', {'type':'owner'})
             if not r['private'] and not r['fork']
             and r['owner']['login'].lower() == OWNER.lower()]
    if not repos:
        raise RuntimeError('No public repositories returned; keeping previous snapshot')
    result, all_time, versions = {}, {}, {}
    for repo in sorted(repos, key=lambda r:r['name'].lower()):
        name = repo['name']
        profile = name.lower() == OWNER.lower()
        branch = repo['default_branch']
        fingerprint = [branch, repo['pushed_at']]
        # Unchanged projects reuse verified counts; the profile is re-read to
        # avoid including its own automation commits or creating a commit loop.
        if (not profile and repo['pushed_at'] and prior.get('versions', {}).get(name) == fingerprint
                and name in prior.get('all_time', {}) and prior.get('to', '') <= now.date().isoformat()):
            result[name] = {day:n for day,n in prior['repos'][name].items()
                            if start.isoformat() <= day <= now.date().isoformat()}
            all_time[name] = prior['all_time'][name]
            versions[name] = fingerprint
            continue
        days = collections.Counter()
        seen = set()
        count = 0
        path = f'repos/{OWNER}/{urllib.parse.quote(name, safe="")}/commits'
        for obj in paginate(path, {'sha':branch}, empty_ok=True):
            if obj['sha'] in seen:
                continue
            seen.add(obj['sha'])
            if profile and is_profile_automation(obj):
                continue
            count += 1
            when = dt.datetime.fromisoformat(obj['commit']['committer']['date'].replace('Z','+00:00')).astimezone(TZ).date()
            if start <= when <= now.date():
                days[when.isoformat()] += 1
        result[name] = dict(sorted(days.items()))
        all_time[name] = count
        if not profile:
            versions[name] = fingerprint
    return {'from':start.isoformat(), 'to':now.date().isoformat(),
            'timezone':'UTC-04:00', 'repos':result, 'all_time':all_time,
            'versions':versions}

def validate(data):
    start, end = map(dt.date.fromisoformat,(data['from'],data['to']))
    assert (end-start).days == 364
    assert data['repos'] and set(data['repos']) == set(data['all_time'])
    total = collections.Counter()
    for name, counts in data['repos'].items():
        assert isinstance(data['all_time'][name],int) and data['all_time'][name] >= sum(counts.values())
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
    title=f"{n} commits · {active} dias ativos · {len(data['repos'])} repositórios públicos"
    summary='Commits nas branches padrão dos repositórios públicos próprios; exclui automação do perfil.'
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
    iso.append(text(28,313,f"{len(data['repos'])} repositórios · branches padrão · exclui automação do perfil",12,'#92aaa0'))
    iso.append('</svg>')
    for filename,parts in [('snake-atividade.svg',snake),('atividade-3d.svg',iso)]:
        result='\n'.join(parts)+'\n'
        ET.fromstring(result)
        (ROOT/'assets'/filename).write_text(result,encoding='utf-8')
    render_radar(data, total)
    return n,active

def render_radar(data, daily):
    total = sum(data['all_time'].values())
    end = dt.date.fromisoformat(data['to'])
    recent = sum(n for day,n in daily.items() if dt.date.fromisoformat(day) >= end-dt.timedelta(days=6))
    desc = 'Total histórico de commits das branches padrão dos repositórios públicos próprios, sem automação do perfil.'
    parts = base(f'Radar de atividade | {total} commits', desc, 258)
    parts.extend([
        text(28,34,'RADAR DE ATIVIDADE',20,'#b5f46b','font-weight="700"'),
        text(28,62,'COMMITS · HISTÓRICO TOTAL',12,'#92aaa0','font-weight="600"'),
        text(28,132,str(total),58,'#b5f46b','font-weight="800"'),
        text(30,161,f"{len(data['repos'])} repositórios públicos",18),
        text(30,188,f"{recent} commits nos últimos 7 dias",15,'#92aaa0'),
        text(28,233,f"Dados verificados até {end:%d/%m/%Y} · UTC−04",13,'#92aaa0'),
        '<g transform="translate(730 122)">',
        '<circle r="100" fill="#182b25" stroke="#395945" stroke-width="2"/>',
        '<circle r="75" fill="none" stroke="#395945"/>',
        '<circle r="50" fill="none" stroke="#395945"/>',
        '<circle r="25" fill="none" stroke="#395945"/>',
        '<path d="M-100 0H100M0 -100V100" stroke="#395945"/>',
        '<path d="M0 0 L0 -99 A99 99 0 0 1 70 -70 Z" fill="#83c765" opacity=".22"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="5s" repeatCount="indefinite"/></path>',
        '<path d="M0 0 L0 -99" stroke="#b5f46b" stroke-width="2"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="5s" repeatCount="indefinite"/></path>',
        '<circle r="5" fill="#b5f46b"/>',
    ])
    for i, (name,count) in enumerate(sorted(data['all_time'].items(),key=lambda item:(-item[1],item[0].lower()))[:6]):
        import math
        angle=i*2*math.pi/6 + .35
        radius=23+min(68,count**.5*5)
        x,y=round(radius*math.cos(angle),1),round(radius*math.sin(angle),1)
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#b5f46b"><title>{html.escape(name)}: {count} commits</title><animate attributeName="opacity" values="1;.4;1" dur="2s" begin="{i*.2}s" repeatCount="indefinite"/></circle>')
    parts.extend(['</g>', '</svg>'])
    svg='\n'.join(parts)+'\n'
    ET.fromstring(svg)
    (ROOT/'assets'/'activity-radar.svg').write_text(svg,encoding='utf-8')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    data=fetch() if args.refresh else json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    n,active=render(data)
    if args.refresh:
        SNAPSHOT.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(f"{sum(data['all_time'].values())} commits históricos; {n} nos últimos 365 dias; {active} dias ativos; {len(data['repos'])} repositórios")
if __name__=='__main__':
    main()
