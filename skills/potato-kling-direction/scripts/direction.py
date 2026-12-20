"""Format an offline directing draft. Never submits jobs or changes timing files."""
import argparse
import json
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def words(value):
    check(isinstance(value, str) and value.strip(), 'missing text')
    return value.strip()


def number(value):
    check(type(value) is int and value > 0, 'expected positive frame number')
    return value


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def match(plan, shot, locks):
    name, n = shot['shot'], shot['frames']
    check((plan['shot'], plan['fps'], plan['frames']) == (name, 24, n), 'timeline mismatch')
    protected = set()
    for a, b in plan['protected']:
        check(number(a) <= number(b) <= n, 'invalid protected span')
        protected.update(range(a, b+1))
    check(locks <= protected, f'{name}: unprotected frames {sorted(locks - protected)}')
    keys = plan['keys']
    check(keys and keys[0][0] == 1 and keys[-1][0] == n and keys[-1][2] == 'end', 'bad endpoints')
    for (a, _, mode), (b, _, _) in zip(keys, keys[1:]):
        check(number(a) < number(b) and mode in ('mid', 'hold'), 'bad key order or mode')
        if mode == 'mid':
            check(b == a+2 and protected.isdisjoint(range(a, b+1)), f'{name}: unsafe mid at {a}')


def draft(data, plans=None):
    mode = data['mode']
    check(mode in ('text', 'first'), 'use text or first')
    shots = data['shots']
    check(isinstance(shots, list) and shots, 'empty shot list')
    ids = [words(s['shot']) for s in shots]
    check(len(set(ids)) == len(ids), 'duplicate shot')
    if plans is not None:
        check(set(plans) == set(ids), 'provide one timing plan per shot')
    lines = [words(data['style'])]
    total = 0
    for i, shot in enumerate(shots):
        n = number(shot['frames'])
        start = words(shot['opening'])
        if i:
            check(shot['join'] in ('continue', 'cut'), 'unknown join')
            if shot['join'] == 'continue':
                check(start == words(shots[i-1]['ending']), 'continuity mismatch')
            else:
                lines.append(words(shot['transition']))
        lines.append(f'第{i+1}鏡（{n/24:.3f} 秒）　' + words(shot['camera']))
        lines.append(('承接首幀，' if mode == 'first' and not i else '') + start)
        next_frame, locks = 1, set()
        for a, b, kind, action in shot['beats']:
            check(number(a) == next_frame and a <= number(b) <= n, 'gap or overlap')
            check(kind in ('move', 'protected', 'hold'), 'unknown beat')
            if kind in ('protected', 'hold'):
                locks.update(range(a, b+1))
            lines.append(f'第{a}–{b}格　' + words(action))
            next_frame = b+1
        check(next_frame == n+1, 'incomplete shot')
        for frame, cue in shot['sound']:
            check(number(frame) <= n, 'sound outside shot')
            lines.append(f'第{frame}格聲音　' + words(cue))
        lines.append(words(shot['ending']))
        if plans is not None:
            match(plans[ids[i]], shot, locks)
        total += n
    return f'24 fps，總長 {total/24:.3f} 秒。\n' + '\n'.join(lines)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('script', type=Path)
    cli.add_argument('--timeline', type=Path, action='append')
    cli.add_argument('--out', type=Path)
    args = cli.parse_args()
    plans = None
    if args.timeline:
        plans = {}
        for path in args.timeline:
            plan = load(path)
            check(plan['shot'] not in plans, 'duplicate timeline')
            plans[plan['shot']] = plan
    result = '內部格表，勿貼入 Kling。使用 05 單鏡提示。\n' + draft(load(args.script), plans)
    if args.out:
        with args.out.open('x', encoding='utf-8') as out:
            print(result, file=out)
    else:
        print(result)
