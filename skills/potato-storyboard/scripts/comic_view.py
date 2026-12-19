"""Offline panel reading copy. Keep stage directions out of the dialogue."""
from board_view import esc, still
from check_board import check, BoardError

CSS = """
*{box-sizing:border-box}html{background:#e8e3d9;color:#212123;font:17px/1.6 Georgia,serif}
body{margin:auto;max-width:1050px;padding:2vw}header{border-bottom:3px double;padding:.6rem 0}
small,label{font:14px/1.6 system-ui,sans-serif}h1{margin:.25em 0;font-size:clamp(24px,4vw,46px)}
main{padding-top:1rem;display:grid;gap:1.1rem .8rem;grid-template-columns:1fr 1fr}
figure{min-width:0;margin:0;break-inside:avoid}img{display:block;width:100%;height:auto}
figure.wide{grid-column:1/-1}figcaption{padding:4px 0;font:13px/1.6 system-ui,sans-serif}
.frame{border:2px solid #211f21;background:#fffcf5;overflow-wrap:anywhere}
blockquote{white-space:pre-line;overflow-wrap:anywhere;margin:.55em auto;padding:.5em 1.3em;background:white;
width:fit-content;max-width:96%;border-radius:1.55em;border:1px solid #393438}
blockquote b{font:600 .85em system-ui,sans-serif;margin-right:1em}
.draft{padding:1.3rem;min-height:7rem}.draft small{display:block;color:#895126}
#silent:checked~main blockquote,#silent:checked~main figcaption{display:none}
#silent{margin:.9rem .4rem 0 0}label,input{cursor:pointer}
@media(max-width:650px){main{display:block}figure{margin-bottom:1.4rem}body{padding:14px}}
@media print{html{background:white}label,input{display:none}main{display:block}figure{margin-bottom:1rem}}
"""


def comic(board, folder, require_images=False):
    check(board)
    panels = []
    for shot in board['shots']:
        beats = shot['beats']
        for beat in beats:
            panels.append((shot, beat, []))
        start, end = shot['frames']
        for line in sorted(board['lines'], key=lambda v: v['frames'][0]):
            first = line['frames'][0]
            if start <= first <= end:
                idx = max((n for n, b in enumerate(beats) if b['at'] <= first), default=0)
                panels[idx-len(beats)][2].append(line)
    missing = sum('image' not in beat for _, beat, _ in panels)
    if missing and require_images:
        raise BoardError(f'尚有 {missing} 格待畫')
    status = f'文字格稿 · {missing} 格待畫' if missing else '分鏡漫畫 · 圖片已附'
    title = esc(board['title'])
    out = ['<!doctype html><html lang="zh-Hant"><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">""",
           f'<title>{title}</title><style>{CSS}</style><body><header>',
           f'<small>{status}　·　待作者審看</small><h1>{title}</h1></header>',
           '<input id="silent" type="checkbox"><label for="silent">隱藏對白與格號</label><main>']
    for i, (shot, beat, lines) in enumerate(panels):
        visual = still(beat['image'], folder) if 'image' in beat else (
            '<div class="draft"><small>待畫</small>'+esc(beat['proof'])+'</div>')
        wide = 'wide' if i == 0 or (i+1 == len(panels) and i % 2) else ''
        out.append(f'<figure class="{wide}" id="p{i+1}"><div class="frame">{visual}</div>')
        for line in lines:
            name = board['cast'][line['speaker']]['name']
            out.append(f'<blockquote><b>{esc(name)}</b>{esc(line["words"])}</blockquote>')
        out.append(f'<figcaption>{i+1:02}　{esc(shot["id"])}　{esc(beat["id"])}　'
                   f'第 {beat["at"]} 格</figcaption></figure>')
    return ''.join(out) + '</main></body></html>'
