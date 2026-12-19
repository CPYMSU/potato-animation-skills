"""Queue already planned layers for one 24 fps reel. No GPU settings are changed."""
import argparse
import json
from pathlib import Path
import subprocess

import interpolate as ip


def check(ok, why):
    if not ok:
        raise ValueError(why)


def number(n):
    return type(n) is int and n >= 0


def span(a):
    return isinstance(a, list) and len(a) == 2 and all(map(number, a)) and a[0] <= a[1]


def preflight(src):
    """Reject the entire plan before launching any backend if a late entry is unsafe."""
    src = src.resolve()
    data = ip.read_json(src)
    check(isinstance(data, dict) and set(data) == {'fps', 'range', 'cuts', 'protected', 'layers'},
          'expected fps, range, cuts, protected and layers')
    check(type(data['fps']) is int and data['fps'] == 24 and span(data['range']), 'invalid timebase')
    first, last = data['range']
    cuts, protected = data['cuts'], data['protected']
    check(isinstance(cuts, list) and all(number(i) and first < i <= last for i in cuts)
          and cuts == sorted(set(cuts)), 'cuts need ordered, unique first frames')
    check(isinstance(protected, list) and all(span(r) and first <= r[0] <= r[1] <= last
          for r in protected), 'invalid absolute protected range')
    check(isinstance(data['layers'], list) and data['layers'], 'no layers')
    plans, names, occupied = [], set(), {}
    for k, item in enumerate(data['layers'], 1):
        where = f'layer {k}'
        check(isinstance(item, dict) and set(item) - {'foreground_only'} == {'plan', 'track', 'starts'},
              f'{where}: expected plan, track, starts and optional foreground_only')
        isolated = item.get('foreground_only', False)
        check(type(isolated) is bool, f'{where}: foreground_only must be a boolean')
        lane, placements, source = item['track'], item['starts'], item['plan']
        check(isinstance(lane, str) and lane.strip() and isinstance(source, str) and source,
              f'{where}: track and plan must be named')
        check(isinstance(placements, list) and placements and all(map(number, placements))
              and placements == sorted(set(placements)), f'{where}: invalid starts')
        name = Path(source)
        path = (src.parent/name).resolve()
        check(not name.is_absolute() and path.is_relative_to(src.parent) and path.is_file(),
              f'{where}: shot plan must be local to this project')
        preview, _, sources = ip.prepare(path, False)
        spec = preview['plan']
        # An isolated element has no scenery yet. Never waive an existing
        # plate lock or the stricter rules for mid_layer="foreground".
        ip.lockfile(path, spec, mandatory=not isolated)
        sid = spec['shot']
        check(sid not in names, f'{sid}: repeated shot, list placements in starts')
        names.add(sid)
        mids = [r['frame'] for r in preview['frames'] if r['kind'] == 'mid']
        for start in placements:
            stop = start+spec['frames']-1
            check(first <= start <= stop <= last, f'{sid}: placement outside reel')
            check(not any(start < n <= stop for n in cuts), f'{sid}: placement crosses a cut')
            slots = occupied.setdefault(lane, [])
            check(all(stop<a or b<start for a,b in slots), f'{sid}: overlapping placements on {lane}')
            slots.append((start,stop))
            for local in mids:
                tick = start+local-1
                check(not any(a <= tick+1 and b >= tick-1 for a,b in protected),
                      f'{sid}: protected frame {tick}')
        plans.append((path, sources, dict(shot=sid, plan=source, track=lane, starts=placements,
                      foreground_only=isolated, frames=spec['frames'], mid=mids,
                      sha256=preview['plan_sha256'])))
    return data, plans


def execute(src, out=None, exe=None, model=None, gpu=0):
    src = Path(src).resolve()
    origin = ip.digest(src)
    data, plans = preflight(src)
    jobs = sum(len(m['mid']) for _,_,m in plans)
    absolute = sorted({s+f-1 for _,_,m in plans for s in m['starts'] for f in m['mid']})
    index = dict(status='PLAN_ONLY', reel_sha256=origin, fps=24, range=data['range'],
                 cuts=data['cuts'], protected=data['protected'], planned_midpoints=jobs,
                 candidate_frames=absolute, layers=[r for _,_,r in plans])
    if out is None:
        return index
    out = Path(out)
    if jobs:
        check(exe is not None and Path(exe).is_file() and model is not None
              and Path(model).is_dir() and number(gpu), 'need approved RIFE, model and GPU')
        exe, model = Path(exe).resolve(), Path(model).resolve()
    check(not out.exists() and not out.is_symlink(), 'use a new output directory')
    out.mkdir(parents=True)
    # Distinct folders per shot. A failed run retains diagnosis but has no ready index.
    for number_, (path, sources, row) in enumerate(plans, 1):
        folder = out / f'{number_:04d}'
        baseline = folder/'original'
        candidate = folder/'candidate'
        check(ip.digest(path)==row['sha256'] and all(ip.digest(p)==h for p,h in sources.items()),
              'input changed after preflight')
        ip.run(path, baseline, baseline=True)
        ip.run(path, candidate, exe, model, gpu)
        comp = ip.compare(path, baseline, candidate)
        check(comp['mid']==row['mid'], 'midpoint mismatch')
        row.update(folder=folder.name, comparison=comp)
        recorded = ip.read_json(candidate/'report.json')
        row['candidate_midpoints'] = {str(v['frame']):v['sha256']
                                      for v in recorded['frames'] if v['kind']=='mid'}
    check(ip.digest(src)==origin, 'reel changed during render')
    for path, sources, row in plans:
        check(ip.digest(path)==row['sha256'] and all(ip.digest(p)==h for p,h in sources.items()),
              'input changed during render')
        folder = out/row['folder']
        check(ip.compare(path, folder/'original', folder/'candidate')==row['comparison'],
              'changed output')
    index['status']='HUMAN_REVIEW_PENDING'
    payload=json.dumps(index,ensure_ascii=False,indent=2)
    with (out/'reel.json').open('x',encoding='utf8') as f:
        f.write(payload+'\n')
    return index


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reel',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--model',type=Path)
    parser.add_argument('--gpu',type=int,default=0)
    args=parser.parse_args()
    try:
        info=execute(args.reel,args.out,args.exe,args.model,args.gpu)
    except (OSError,ValueError,subprocess.CalledProcessError) as err:
        parser.error(str(err))
    print(info['status'],len(info['layers']),'layers,',info['planned_midpoints'],
          'midpoints,',len(info['candidate_frames']),'timeline frames')


if __name__=='__main__':
    main()
