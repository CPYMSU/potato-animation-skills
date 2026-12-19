"""Render a checked shot list into one offline, script-free author copy."""
import base64
import html
import math
from pathlib import Path

from check_board import BoardError, check


def esc(s):
    return html.escape(str(s), quote=True)


def still(name, folder):
    """Embed only an explicit local PNG or JPEG below the board directory."""
    if not isinstance(name, str) or not name.strip() or '\\' in name or ':' in name:
        raise BoardError("畫格請填同目錄以下的相對路徑，使用 /")
    root = folder.resolve()
    child = Path(name)
    if child.is_absolute() or '..' in child.parts:
        raise BoardError("不能引用目錄外的畫格")
    file = (root / child).resolve()
    if (not file.is_relative_to(root) or not file.is_file()
            or file.suffix.lower() not in ('.png', '.jpg', '.jpeg')
            or file.stat().st_size > 12 * 1024 * 1024):
        raise BoardError("請提供專案內 12 MiB 以內的 PNG 或 JPEG 預覽")
    data = file.read_bytes()
    if data.startswith(b'\x89PNG\r\n\x1a\n') and file.suffix.lower() == '.png':
        mime = 'image/png'
    elif data.startswith(b'\xff\xd8\xff') and file.suffix.lower() in ('.jpg', '.jpeg'):
        mime = 'image/jpeg'
    else:
        raise BoardError("畫格內容與格式不符")
    return '<img alt="對應畫格" src="data:%s;base64,%s">' % (
        mime, base64.b64encode(data).decode('ascii'))


def extend(a, b, d):
    x, y = b[0] - a[0], b[1] - a[1]
    n = math.hypot(x, y)
    if not n:
        raise BoardError('箭頭起點與方向重合')
    return a[0]+d*x/n, a[1]+d*y/n


def diagram(plan, cast, seq):
    """Number the markers. Full names stay in the reflowable HTML legend."""
    camera, aim = plan['camera'], plan['aim']
    people = plan['people']
    x, y = extend(camera, aim, 1)
    dx, dy = x-camera[0], y-camera[1]
    angle = math.radians(plan.get('half_angle', 36))
    width = math.tan(angle)*160
    tip = extend(camera, aim, 160)
    left = (tip[0]+dy*width, tip[1]-dx*width)
    right = (tip[0]-dy*width, tip[1]+dx*width)
    ident = 'v'+str(seq)
    points = lambda a: ' '.join(f'{x:.3f},{y:.3f}' for x,y in a)
    def arrow(a, b, color, dashed=False):
        extra = ' stroke-dasharray="2.5 2"' if dashed else ''
        return (f'<polyline points="{points([a,b])}" fill="none" stroke="{color}" '
                f'stroke-width=".8"{extra} marker-end="url(#{ident}-arr)"/>')
    graphic = [
        '<svg role="img" aria-label="俯視機位與角色方向圖" viewBox="-9 -9 118 118">',
        f'<defs><clipPath id="{ident}"><rect width="100" height="100" rx="3"/></clipPath>',
        f'<marker id="{ident}-arr" markerWidth="4" markerHeight="4" refX="3" refY="2" '
        'orient="auto"><path d="M0 0L4 2L0 4Z" fill="#fbfbf4"/></marker></defs>',
        '<rect width="100" height="100" rx="3" fill="#122639"/>',
        f'<polygon points="{points([camera,left,right])}" clip-path="url(#{ident})" fill="#25485b"/>',
        arrow(camera, aim, '#93deff')]
    notes = []
    views = dict(front='正面', back='背面', side='側面', part='局部', off='畫外')
    if 'axis' in plan:
        graphic.append(f'<polyline points="{points(plan["axis"])}" stroke="#ffdc8a" '
                       'stroke-dasharray="1 2" stroke-width=".6" fill="none"/>')
    for number, (actor, person) in enumerate(people.items(), 1):
        origin = person['at']
        facing = extend(origin, person['toward'], 12)
        if 'gaze' in person:
            gaze = extend(origin, person['gaze'], 17)
            graphic.append(arrow(origin, gaze, '#fb9dba', True))
        graphic.extend([arrow(origin, facing, '#ffe190'), dot(origin, number, '#ffe190')])
        aim_text = []
        for field, label in (('faces', '面對'), ('looks', '望向')):
            if field in person:
                aim_text.append(label+cast[person[field]]['name'])
        description = ' · '.join([cast[actor]['name'], views[person['view']], *aim_text])
        notes.append(f'<li>{esc(description)}</li>')
    graphic.append(dot(camera, 'C', '#93deff'))
    graphic.append('</svg>')
    angle_info = '取景角為示意' if 'half_angle' not in plan else '水平取景角約 '+str(plan['half_angle']*2)+'°'
    return ('<figure>'+''.join(graphic)+'<figcaption>'+esc(plan['landmark'])+
            '<br>C 機位 · 藍色取景 · 實線朝向 · 虛線視線 · '+angle_info+
            '</figcaption><ol>'+''.join(notes)+'</ol></figure>')


def dot(point, label, color):
    return (f'<g transform="translate({point[0]} {point[1]})"><circle r="3.5" fill="{color}"/>'
            f'<text font-size="4.3" font-weight="700" text-anchor="middle" y="1.4" '
            f'fill="#101d31">{label}</text></g>')


STYLE = """
*{box-sizing:border-box}body{max-width:1040px;margin:0 auto;padding:1.4rem;background:#f6f2e8;
color:#1e3342;font:16px/1.65 system-ui,sans-serif;overflow-wrap:anywhere}
a{color:#174f63;text-underline-offset:.2em}nav{display:flex;flex-wrap:wrap;gap:1em}
article{border-top:2px solid #265c6a;margin:2rem 0;padding-top:.5rem}
aside,section{border-left:4px solid #da9d54;padding:.1rem 1rem;margin:1rem 0;background:#fffdf8}
aside{border-color:#2c746e}small,figcaption{color:#41576a}h1,h2,h3{line-height:1.35}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:1rem}
svg,img{display:block;width:100%;max-width:100%}svg{max-width:400px;background:#122639;border-radius:.8rem}
figure{margin:0}figcaption{margin-top:.6rem}small{font-size:.9em}
@media(max-width:520px){body{padding:.8rem}section,aside{padding:.1rem .7rem}}
@media print{body{background:white}article{break-before:page}figure,aside{break-inside:avoid}nav{display:none}}
"""


def page(board, folder):
    check(board)
    cast = board['cast']
    title = esc(board['title'])
    events = {e['id']:e for e in board['events']}
    tags = []
    for j, shot in enumerate(board['shots']):
        tags.append(f'<a href="#s{j}">{esc(shot["id"])}</a>')
    parts = ['<!doctype html><html lang="zh-Hant"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">""",
             f'<title>{title}</title><style>{STYLE}</style><body><header>',
             f'<small>{board["fps"]} fps　·　待作者審看</small><h1>{title}</h1><nav>',
             ''.join(tags), '</nav></header>']
    counter = 0
    for j, shot in enumerate(board['shots']):
        a,b = shot['frames']
        parts.append(f'<article id="s{j}"><h2>{esc(shot["id"])}　{a}–{b}</h2>'
                     f'<p>{esc(shot["camera"])}</p><p>{esc(shot["first"])} → {esc(shot["last"])}</p>'
                     f'<p>聽見　{esc(shot["sound"])}</p>')
        for beat in shot['beats']:
            counter += 1
            event = events[beat['id']]
            src = event['source']
            parts.append(f'<section id="f{beat["at"]}-{counter}"><h3>第 {beat["at"]} 格　'
                         f'{esc(event["intent"])}</h3><p>{esc(beat["proof"])}</p><div class="grid">')
            if 'image' in beat:
                parts.append('<figure>'+still(beat['image'],folder)+'<figcaption>第 '+
                             str(beat['at'])+' 格</figcaption></figure>')
            if 'plan' in beat:
                parts.append(diagram(beat['plan'],cast,counter))
            parts.append(f'</div><p><small>{esc(src)}　{esc(board["sources"][src])}　'
                         f'／　{esc(beat["mode"])}</small></p></section>')
        for line in board['lines']:
            lo,hi = line['frames']
            if hi<a or lo>b:
                continue
            actor = cast[line['speaker']]
            parts.append(f'<aside><h3>{esc(line["id"])}　{lo}–{hi}　{esc(actor["name"])} → '
                         f'{esc(line["listener"])}</h3><p>{esc(line["words"])}</p>'
                         f'<p>{esc(actor["language"])}　{esc(actor["voice"])}</p>'
                         f'<p>表演　{esc(line["direction"])}</p><p>混音　{esc(line["mix"])}</p></aside>')
        parts.append('</article>')
    parts.append('<h2>留給下一鏡</h2><ul>')
    for k,v in board['end_state'].items():
        parts.append(f'<li>{esc(k)}　{esc(v)}</li>')
    parts.append('</ul></body></html>')
    return ''.join(parts)
