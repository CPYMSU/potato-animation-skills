"""Offline film planner and parallel compositor. No service calls."""
import argparse
import cinematic
import cels
import hashlib
import html
import json
import math
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from uuid import uuid4

VERSION = 1


def check(condition, message):
    if not condition:
        raise ValueError(message)


def positive(n):
    check(type(n) is int and n > 0, f"Expected positive integer: {n}")
    return n


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def fingerprint(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def write(path, data):
    tmp = path.with_name(uuid4().hex + ".tmp")
    tmp.write_text(data, encoding="utf8")
    tmp.replace(path)


def probe(file, stream):
    cmd = ["ffprobe", "-v", "error", "-select_streams", stream,
           "-show_entries", "stream=codec_type,width,height,nb_frames,avg_frame_rate",
           "-of", "json", str(file)]
    rows = json.loads(subprocess.check_output(cmd))["streams"]
    check(rows, f"Missing {stream} in {file}")
    return rows[0]


def plan(file, out):
    config = json.loads(file.read_text(encoding="utf8"))
    fps = positive(config["fps"])
    width, height = map(positive, config["size"])
    check(not (width % 2 or height % 2), "Use even sizes")
    assets = config["assets"]
    paths, hashes, art, missing, costs = {}, {}, {}, [], []
    seen = set()
    tiles, sizes, drawings = {}, {}, {}
    derived = []
    for name, a in assets.items():
        kind = a["kind"]
        check(kind in ("master", "mask", "cel", "plate", "sheet", "scene", "clip", "audio"), name)
        p = (file.parent / a["path"]).resolve()
        check(p.is_relative_to(file.parent.resolve()) and not p.is_relative_to(out.resolve()), str(p))
        check(p not in seen, "Reuse one ID per input path")
        seen.add(p)
        paths[name] = p
        if kind in ("sheet", "scene"):
            cells = positive(a["cols"]) * positive(a["rows"])
            if kind == "scene":
                check(type(a.get("inset", 0)) is int and a.get("inset", 0) >= 0, name)
                check(("holds" in a) != ("hold" in a), "Specify hold or holds")
                if "hold" in a:
                    positive(a["hold"])
                else:
                    check(isinstance(a["holds"], list) and len(a["holds"]) == cells, name)
            holds = a.get("holds", [1] * cells)
            check(0 < len(holds) <= cells and all(positive(x) for x in holds), name)
        if not p.is_file() or not p.stat().st_size:
            missing.append(dict(id=name, owner=a.get("owner", kind), path=a["path"]))
            cost = a.get("cost")
            check(cost is None or (math.isfinite(cost) and cost >= 0), name)
            costs.append(cost)
            continue
        key = hashes[name] = fingerprint(p)
        if kind in ("master", "mask", "cel", "plate", "sheet", "scene"):
            from PIL import Image
            with Image.open(p) as im:
                if kind == "cel":
                    sizes[name] = im.size
                    if "swatch" in a:
                        check(im.mode=="L" and im.getextrema()[0]==0, "Use a grayscale coverage mask with clear background")
                    else:
                        check(im.mode=="RGBA" and im.getextrema()[3][0]==0, "Cel requires a transparent background")
                elif kind in ("plate","master","mask"):
                    check(im.size == (width, height), name)
                    if kind == "mask":
                        check(im.mode in ("L","1"), "Use a grayscale mask")
                        continue
                else:
                    check(im.width % a["cols"] == im.height % a["rows"] == 0, name)
                    if kind == "scene":
                        border = a.get("inset", 0)
                        w = positive(im.width // a["cols"] - 2 * border)
                        h = positive(im.height // a["rows"] - 2 * border)
                        tiles[name] = dict(source=[w,h], upscale=min(width/w,height/h) > 1,
                                           padding=w*height != h*width)
            if a.get("derived_sha256") == key:
                derived.append(name)
            else:
                art.setdefault(key, []).append(name)
    audio = config.get("audio")
    if audio is not None:
        check(assets[audio]["kind"] == "audio", "Expected audio")
    jobs, start, ids = [], 0, set()
    for s in config["shots"]:
        check(set(s) <= {"id","frames","plate","clip","scene","layers","note","master","motion","camera","layout","palette","cels"}, "Unknown shot field")
        name = s["id"]
        check(re.fullmatch(r"[A-Za-z0-9_-]+", name) and name not in ids, name)
        ids.add(name)
        count = positive(s["frames"])
        modes = set(s) & {"clip", "plate", "scene", "master"}
        check(len(modes) == 1, name)
        kind = modes.pop()
        check(assets[s[kind]]["kind"] == kind, name)
        if kind == "scene":
            check("layers" not in s, "Scene is already composed")
            check(sum(timing(assets[s[kind]])) == count, f"{name}: incorrect scene duration")
        deps = [s[kind]]
        if "layout" in s or "cels" in s or "palette" in s or "layout" in assets[s[kind]]:
            check(kind=="master" and s.get("layout") and assets[s[kind]].get("layout")==s["layout"],
                  "Master and shot require the same layout ID")
            check(re.fullmatch(r"[A-Za-z0-9_-]+",s["layout"]), "Invalid layout ID")
            used, resolved = cels.compile_tracks(config,s,sizes)
            deps.extend(used)
            drawings[name]=resolved
        if kind == "master":
            check("layers" not in s, "Do not reassemble the master")
            deps.extend(cinematic.validate(s, assets, width, height))
        else:
            check(not ({"motion","camera"} & set(s)), "Motion and camera need master")

        check(kind == "plate" or not s.get("layers"), "Locked clips cannot have layers")
        for layer in s.get("layers", []):
            check(set(layer) <= {"asset","start","end","xy","to","loop"}
                  and isinstance(layer.get("loop",False),bool), "Unknown layer setting")
            ref = layer["asset"]
            check(assets[ref]["kind"] == "sheet", ref)
            deps.append(ref)
            for field in ("xy", "to"):
                xy = layer.get(field, [0, 0])
                check(len(xy) == 2 and all(type(x) is int for x in xy), field)
            check(type(layer.get("start", 0)) is int and type(layer.get("end", count)) is int
                  and 0 <= layer.get("start", 0) < layer.get("end", count) <= count, name)
        refs = {k: [hashes.get(k), {f: assets[k][f] for f in ("cols", "rows", "holds", "hold", "inset")
                                   if f in assets[k]}] for k in deps}
        if name in drawings:
            refs = [refs, drawings[name]]
        key = digest([VERSION, fps, width, height, {k:v for k,v in s.items() if k != "id"}, refs])
        target = out / (key + ".mp4")
        state = "blocked" if set(deps) - hashes.keys() else "ready"
        if state == "ready" and target.is_file() and target.stat().st_size:
            state = "cached"
        jobs.append(dict(id=name, start=start, end=start+count, deps=list(refs), key=key, state=state))
        start += count
    check(jobs, "Empty timeline")
    reviews = config.get("art_reviews", {})
    pending = [k for k in art if reviews.get(k) != "pass"]
    routes = {}
    for shot in config["shots"]:
        if "master" in shot:
            mode = "A" + ("+B" if "motion" in shot else "") + ("+C" if "camera" in shot else "")
        elif "clip" in shot:
            mode = "preserved clip or D"
        else:
            mode = "opt-in grid" if "scene" in shot else "legacy layers"
        routes[shot["id"]] = mode + ("+D(cels)" if shot.get("cels") else "")
    report = dict(derived=derived, registered=drawings, routes=routes, scene_tiles=tiles, pending_art=pending, fps=fps, frames=start, seconds=start/fps, missing=missing, originals=art,
                  known_cost=sum(x for x in costs if x is not None), unpriced=costs.count(None),
                  cache_bytes=sum(p.stat().st_size for p in out.glob("*.mp4")),
                  shots=jobs, audio=audio, status="planned")
    return config, paths, report


def board(out, r):
    write(out / "plan.json", json.dumps(r, ensure_ascii=False, indent=2))
    rows = [f'<li>{x["id"]} [{x["start"]}, {x["end"]}) {x["state"]}</li>' for x in r["shots"]]
    summary = {k:v for k,v in r.items() if k not in ("shots", "originals","pending_art","registered")}
    summary["pending_art"] = [r["originals"][k] for k in r["pending_art"]]
    write(out / "index.html", '<meta charset="utf-8"><h1>Film</h1><pre>' +
          html.escape(json.dumps(summary, ensure_ascii=False, indent=2)) + '</pre><ol>' +
          ''.join(rows) + '</ol>')


def timing(asset):
    if "holds" in asset:
        return asset["holds"]
    return [asset["hold"]] * (asset["cols"] * asset["rows"])


def scene_frames(asset, path, size, pipe):
    from PIL import Image, ImageOps
    cols, border = asset["cols"], asset.get("inset", 0)
    with Image.open(path) as source:
        w, h = source.width // cols, source.height // asset["rows"]
        for i, duration in enumerate(timing(asset)):
            x, y = i % cols * w, i // cols * h
            tile = source.crop((x+border, y+border, x+w-border, y+h-border))
            data = ImageOps.pad(tile.convert("RGB"), tuple(size), color="black").tobytes()
            for _ in range(duration):
                pipe.write(data)


def frames(s, cfg, paths, pipe):
    if "master" in s:
        return cinematic.render(s, cfg, paths, pipe)
    if "scene" in s:
        key = s["scene"]
        return scene_frames(cfg["assets"][key], paths[key], cfg["size"], pipe)

    from PIL import Image
    def load(name):
        with Image.open(paths[name]) as im:
            return im.convert("RGBA")
    plate = load(s["plate"])
    sheets = {k:load(k) for k in {l["asset"] for l in s.get("layers", [])}}
    for i in range(s["frames"]):
        frame = plate.copy()
        for layer in s.get("layers", []):
            begin, end = layer.get("start", 0), layer.get("end", s["frames"])
            if not begin <= i < end:
                continue
            k = layer["asset"]
            a, im = cfg["assets"][k], sheets[k]
            cols, rows = a["cols"], a["rows"]
            w, h = im.width // cols, im.height // rows
            holds = a.get("holds", [1] * (cols * rows))
            t = i - begin
            phase = t % sum(holds) if layer.get("loop", False) else min(t, sum(holds)-1)
            for n, duration in enumerate(holds):
                if phase < duration:
                    break
                phase -= duration
            x, y = n % cols * w, n // cols * h
            origin = layer.get("xy", [0, 0])
            pos = tuple(round(u+(v-u)*t/max(1,end-begin-1))
                        for u,v in zip(origin, layer.get("to", origin)))
            frame.alpha_composite(im.crop((x,y,x+w,y+h)), pos)
        pipe.write(frame.convert("RGB").tobytes())


FF = ["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1"]


def render(s, job, cfg, paths, out):
    fps = str(cfg["fps"])
    size = "x".join(map(str, cfg["size"]))
    dest = out / (job["key"] + ".mp4")
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder) / "part.mp4"
        enc = ["-an", "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p",
               "-bf", "0", "-video_track_timescale", str(int(fps)*1000), str(tmp)]
        if "clip" in s:
            size = size.replace("x", ":")
            subprocess.run(FF + ["-threads","1","-i",str(paths[s["clip"]]),"-vf",
                f"fps={fps},scale={size}:force_original_aspect_ratio=decrease,pad={size}:(ow-iw)/2:(oh-ih)/2,setsar=1",
                "-frames:v", str(s["frames"])] + enc, check=True)
        else:
            cmd = FF + ["-f","rawvideo","-pix_fmt","rgb24","-s",size,"-r",fps,"-i","pipe:0"] + enc
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                frames(s, cfg, paths, proc.stdin)
                proc.stdin.close()
            check(proc.returncode == 0, "Encode failed")
        check(int(probe(tmp, "v:0")["nb_frames"]) == s["frames"], "Short clip " + s["id"])
        tmp.replace(dest)


def build(file, out, workers=2):
    check(1 <= positive(workers) <= 32, "Use 1–32 workers")
    cfg, paths, r = plan(file, out)
    out.mkdir(parents=True, exist_ok=True)
    board(out, r)
    todo = {j["key"]:(s,j) for s,j in zip(cfg["shots"],r["shots"]) if j["state"] == "ready"}
    groups = {}
    for j in r["shots"]:
        groups.setdefault(j["key"], []).append(j)
    last = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(render,s,j,cfg,paths,out):k for k,(s,j) in todo.items()}
        for f in as_completed(futures):
            try:
                f.result()
                state = "built"
            except Exception as e:
                state = "failed"
                r.setdefault("errors", {})[futures[f]] = str(e)
            for j in groups[futures[f]]:
                j["state"] = state
            if time.monotonic() - last >= 3:
                board(out, r)
                last = time.monotonic()
    if r["missing"] or r.get("errors"):
        r["status"] = "incomplete"
        board(out, r)
        raise ValueError("Incomplete. See plan.json")
    audio = r["audio"]
    mix = fingerprint(paths[audio]) if audio is not None else None
    result = out / ("film-" + digest([[j["key"] for j in r["shots"]], mix]) + ".mp4")
    if result.is_file() and result.stat().st_size:
        r.update(status="awaiting_human_review", output=result.name)
        board(out, r)
        return result
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder) / "film.mp4"
        listing = out / (uuid4().hex + ".txt")
        try:
            write(listing, "".join(f"file '{j['key']}.mp4'\n" for j in r["shots"]))
            cmd = FF + ["-f","concat","-safe","1","-i",str(listing)]
            if audio is not None:
                cmd += ["-i",str(paths[audio]),"-map","0:v:0","-map","1:a:0","-af","apad",
                        "-t",str(r["seconds"]),"-c:a","aac"]
            subprocess.run(cmd + ["-c:v","copy","-bsf:v","setts=pts=N*1000:dts=N*1000:duration=1000","-video_track_timescale",str(r["fps"]*1000),"-movflags","+faststart",str(tmp)], check=True)
            check(int(probe(tmp,"v:0")["nb_frames"]) == r["frames"], "Frame count mismatch")
            if audio is not None:
                probe(tmp,"a:0")
            tmp.replace(result)
        finally:
            listing.unlink(missing_ok=True)
    r.update(status="awaiting_human_review", output=result.name)
    board(out, r)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["plan","build","locate"])
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--seconds", type=float)
    args = parser.parse_args()
    if args.mode == "build":
        print(build(args.manifest, args.out, args.jobs))
    else:
        cfg, _, report = plan(args.manifest, args.out)
        if args.mode == "plan":
            args.out.mkdir(parents=True, exist_ok=True)
            for key in {s["layout"] for s in cfg["shots"] if "layout" in s}:
                write(args.out / f"layout-{key}.svg", cels.guide(cfg,key))
            board(args.out, report)
            print(args.out / "index.html")
        else:
            if args.seconds is None or not 0 <= args.seconds < report["seconds"]:
                parser.error("Specify --seconds within the film")
            frame = math.floor(args.seconds * report["fps"] + 1e-8)
            print(next(j for j in report["shots"] if j["start"] <= frame < j["end"]))
