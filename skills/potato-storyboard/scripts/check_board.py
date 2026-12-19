"""Check a structured shot list. The author decides whether the pictures work."""
import argparse
import json
import math
from pathlib import Path


class BoardError(ValueError):
    """A broken link from the script to planned or drawn evidence."""


def require(test, where, message):
    if not test:
        raise BoardError(f"{where} · {message}")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, keys, where):
    require(isinstance(obj, dict), where, "需要物件")
    for key in keys.split():
        require(text(obj.get(key)), where, f"缺少文字 {key}")


def rows(obj, key, where):
    items = obj.get(key)
    require(isinstance(items, list), where, f"{key} 需為陣列")
    return items


def index(items, where):
    result = {}
    for item in items:
        fields(item, 'id', where)
        name = item['id']
        require(name not in result, where, f"重複 ID {name}")
        result[name] = item
    return result


def span(values, where):
    require(isinstance(values, list) and len(values) == 2
            and all(type(n) is int for n in values) and 0 <= values[0] <= values[1],
            where, "首尾格都要是非負整數，含尾格")
    return values


def state_map(obj, key, where):
    state = obj.get(key)
    require(isinstance(state, dict) and all(text(k) and text(v) for k, v in state.items()),
            where, f"{key} 需為文字狀態表")
    return state


def matches(state, desired, where):
    for key, expected in desired.items():
        require(state.get(key) == expected, where,
                f"{key} 須為 {expected}，目前為 {state.get(key, '未建立')}")


def point(pt, where):
    require(isinstance(pt, list) and len(pt) == 2 and
            all(type(n) in (int, float) and 0 <= n <= 100 for n in pt),
            where, "平面圖座標須為 0 到 100 的兩個數值")
    return pt


def direction(p, q, where):
    dx, dy = q[0]-p[0], q[1]-p[1]
    length = math.hypot(dx, dy)
    require(length > 1e-6, where, "起點與方向點重合")
    return dx/length, dy/length


def dot(u, v):
    return u[0]*v[0]+u[1]*v[1]


def inspect_plan(plan, where, cast, seen):
    """Check authored positions, never infer a pose from pixels."""
    fields(plan, 'landmark', where)
    lens = point(plan.get('camera'), where)
    aim = direction(lens, point(plan.get('aim'), where), where)
    if 'half_angle' in plan:
        angle = plan['half_angle']
        require(type(angle) in (float, int) and 0 < angle < 90, where, '視角要用 0 到 90 度之間的半角')
    if 'axis' in plan:
        axis = plan['axis']
        require(isinstance(axis, list) and len(axis) == 2, where, '人物軸需要兩點')
        direction(point(axis[0], where), point(axis[1], where), where)
    people = plan.get('people')
    require(isinstance(people, dict) and people, where, "缺少人物站位")
    for who, person in people.items():
        require(who in cast, where, f"人物 {who} 無角色卡")
        fields(person, 'view', f'{where}/{who}')
        point(person.get('at'), where)
    for who in seen:
        require(who in people, where, f"畫內人物 {who} 缺少平面圖站位")
    for who, p in people.items():
        tag = f'{where}/{who}'
        front = direction(p['at'], point(p.get('toward'), tag), tag)
        view = p['view']
        require(view in ('back', 'front', 'side', 'part', 'off'), tag, '未知視角')
        require((who in seen) == (view != 'off'), tag, "平面圖和畫內名單不同")
        if 'gaze' in p:
            direction(p['at'], point(p['gaze'], tag), tag)
        if view != 'off':
            sight = direction(lens, p['at'], tag)
            require(dot(sight, aim) > 0, tag, '被攝者位於鏡頭後方')
            if 'half_angle' in plan and view != 'part':
                limit = math.cos(math.radians(plan['half_angle']))
                require(dot(sight, aim) >= limit-1e-8, tag, '人物落在指定取景角外')
        if view in ('front', 'back', 'side'):
            value = dot(sight, front)
            actual = 'back' if value > .5 else 'front' if value < -.5 else 'side'
            require(view == actual, tag, f'機位看到 {actual}，要求 {view}')
        for key in ('faces', 'looks'):
            if key not in p:
                continue
            target = p[key]
            require(text(target) and target in people, tag, f'{key} 找不到對象')
            vector = front if key == 'faces' else direction(
                p['at'], point(p.get('gaze'), tag), tag)
            delta = direction(p['at'], people[target]['at'], tag)
            require(dot(vector, delta) >= (0.7 if key == 'faces' else 0.9),
                    tag, f'{key} 未對準 {target}')


def check(board):
    fields(board, 'title', 'board')
    fps = board.get('fps')
    require(type(fps) in (int, float) and 0 < fps <= 240, 'board', '無效 fps')
    first, last = span(board.get('range'), 'board')
    sources = state_map(board, 'sources', 'board')
    state = dict(state_map(board, 'initial', 'board'))
    goal = state_map(board, 'end_state', 'board')
    require(goal, 'board', '提供至少一項跨鏡交接條件')
    cast = board.get('cast')
    require(isinstance(cast, dict), 'board', '需要角色表')
    for who, card in cast.items():
        require(text(who), 'board', '角色代號不可空白')
        fields(card, 'name visual', who)
    events = index(rows(board, 'events', 'board'), 'events')
    shots = index(rows(board, 'shots', 'board'), 'shots')
    require(events and shots, 'board', '分鏡和原文要求不可為空')
    assigned, cursor, previous = [], first, first
    for sid, shot in shots.items():
        a, b = span(shot.get('frames'), sid)
        require(cursor == a and b <= last, sid, f'請從第 {cursor} 格連續接拍')
        cursor = b+1
        fields(shot, 'camera first last sound', sid)
        beats = rows(shot, 'beats', sid)
        require(beats, sid, '空鏡也要寫出要看見或聽見的變化')
        for beat in beats:
            fields(beat, 'id proof', sid)
            eid = beat['id']
            tag = f"{sid}/{eid}"
            require(eid in events and eid not in assigned, tag, '未知事件或重演')
            event = events[eid]
            fields(event, 'source intent', eid)
            require(event['source'] in sources, tag, '找不到原文')
            at = beat.get('at')
            require(type(at) is int and a <= at <= b and at >= previous,
                    tag, '動作未落在當鏡格段或發生倒序')
            previous = at
            assigned.append(eid)
            need = state_map(event, 'need', eid)
            change = state_map(event, 'then', eid)
            matches(state, need, tag)
            state.update(change)
            required = rows(event, 'see', eid)
            seen = rows(beat, 'visible', tag)
            require(all(text(i) and i in cast for i in required+seen), tag, '畫內人物缺少角色卡')
            require(len(set(required)) == len(required) and len(set(seen)) == len(seen),
                    tag, '同一人物重複填入')
            require(set(required) <= set(seen), tag, '必要人物未同框')
            require(beat.get('mode') in ('protected', 'hold', 'mid', 'end'), tag, '缺少動作保護類別')
            for key in ('protect', 'plan'):
                require(type(event.get(key, False)) is bool, tag, f'{key} 須為布林值')
            if event.get('protect'):
                require(beat['mode'] == 'protected', tag, '接觸或關鍵姿勢須保護')
            if 'image' in beat:
                require(text(beat['image']), tag, '畫格路徑不可空白')
            if 'plan' in beat or event.get('plan') or 'require_pose' in event:
                plan = beat.get('plan')
                inspect_plan(plan, tag, cast, seen)
                locked = event.get('require_pose', {})
                require(isinstance(locked, dict), tag, 'require_pose 需要人物表')
                for who, demand in locked.items():
                    require(who in plan['people'] and isinstance(demand, dict)
                            and demand and set(demand) <= {'view', 'faces', 'looks'},
                            tag, f'{who} 缺少必要的朝向或視線要求')
                    matches(plan['people'][who], demand, f'{tag}/{who}')
    require(cursor == last+1, 'board', '片尾格不符')
    require(assigned == list(events), 'board', '原文必要事件缺漏或順序改變')
    matches(state, goal, '交接')
    lines = index(rows(board, 'lines', 'board'), 'lines')
    for lid, line in lines.items():
        fields(line, 'speaker listener source words direction mix', lid)
        require(line['source'] in sources, lid, '台詞找不到來源')
        who = line['speaker']
        require(who in cast, lid, '缺少發聲者')
        fields(cast[who], 'language voice', who)
        a, b = span(line.get('frames'), lid)
        require(first <= a <= b <= last, lid, '台詞超過交付區間')
    return state


def unique_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, 'JSON', f'重複欄位 {key}')
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--comic", type=Path, help="Write a new panel reading copy")
    parser.add_argument("--require-images", action="store_true", help="Require an image on every comic beat")
    output.add_argument("--html", type=Path, help="Write a new offline author copy")
    parser.add_argument('--next', type=Path, action='append', default=[], help='Append chapter in playback order')
    parser.add_argument('--review', type=Path, help='Review JSON (default: <board>.audit.json)')
    parser.add_argument('--template', type=Path, help='Create a new draft review with current shot versions')
    parser.add_argument('--production', action='store_true', help='Require complete shot and cut review')
    args = parser.parse_args()
    if args.template and (args.production or args.review):
        parser.error('template is draft only')
    if args.next and (args.comic or args.html):
        parser.error('export comic/html per board before checking the complete path')
    if args.require_images and not args.comic:
        parser.error('--require-images needs --comic')
    try:
        data = json.loads(args.board.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        from shot_review import run, template
        check(data)
        boards = [data]
        for path in args.next:
            chapter = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
            check(chapter)
            boards.append(chapter)
        sidecar = args.review or args.board.with_suffix('.audit.json')
        if args.template:
            with args.template.open('x', encoding='utf-8') as out:
                json.dump(template(boards), out, ensure_ascii=False, indent=2)
                out.write('\n')
        if not args.template and (args.review or sidecar.exists()):
            review = json.loads(sidecar.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
            blocked = run(boards, review)
            if blocked and args.production:
                parser.error('PRODUCTION_BLOCKED: resolve shot review issues before production')
            print('DRAFT_ONLY' if blocked else 'SHOT_REVIEW_CHECKED')
        elif args.production:
            parser.error('PRODUCTION_BLOCKED: missing review, use --template first')
        else:
            print('DRAFT_ONLY: no completed shot review checked')
        if args.comic:
            from comic_view import comic
            result = comic(data, args.board.parent, args.require_images)
            with args.comic.open("x", encoding="utf-8") as out:
                out.write(result)
        if args.html:
            from board_view import page
            result = page(data, args.board.parent)
            with args.html.open("x", encoding="utf-8") as out:
                out.write(result)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    a, b = data["range"]
    print(f"{len(data['shots'])} shots, {len(data['events'])} beats, "
          f"{len(data['lines'])} lines, {b-a+1} frames. HUMAN_REVIEW_PENDING")


if __name__ == "__main__":
    main()
