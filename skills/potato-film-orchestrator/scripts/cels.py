"""Shared layout, registered drawings and exposure tracks. No inference."""
from bisect import bisect_right
from html import escape
import re


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def point(p, size):
    return (isinstance(p, list) and len(p) == 2 and
            all(type(v) is int and 0 <= v < limit for v, limit in zip(p, size)))


def layout_spec(cfg, name):
    spec = cfg["layouts"][name]
    w,h = cfg["size"]
    check(type(spec["horizon"]) is int and 0 <= spec["horizon"] < h, "Invalid horizon")
    check(type(spec["lens_mm"]) in (int,float) and 1 <= spec["lens_mm"] <= 500, "Invalid lens")
    check(isinstance(spec["anchors"],dict) and all(point(p,(w,h)) for p in spec["anchors"].values()),
          "Anchor outside frame")
    for obj in spec.get("blocks",[]):
        x,y = spec["anchors"][obj["foot"]]
        check(y > spec["horizon"] and type(obj["height"]) is int and 0 < obj["height"] <= y
              and type(obj["width"]) is int and 0 < obj["width"] <= w, "Invalid proxy")
    return spec


def guide(cfg, name):
    spec = layout_spec(cfg, name)
    w,h = cfg["size"]
    y = spec["horizon"]
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<path d="M0 {y} H{w}" stroke="#2288ae"/>']
    for i in range(9):
        lines.append(f'<path d="M{w/2} {y} L{w*i/8} {h}" stroke="#dedede"/>')
    for o in spec.get("blocks",[]):
        x,y = spec["anchors"][o["foot"]]
        lines.append(f'<rect x="{x-o["width"]/2}" y="{y-o["height"]}" width="{o["width"]}" '
                     f'height="{o["height"]}" fill="#5e8297" fill-opacity=".35"/>')
    for label,(x,y) in spec["anchors"].items():
        lines.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#c93935"/>'
                     f'<text x="{x+5}" y="{y-4}" font-size="14">{escape(label)}</text>')
    return "\n".join(lines+["</svg>"])


def compile_tracks(cfg, shot, sizes):
    """Return only referenced dependencies and resolved drawing placements."""
    name = shot["layout"]
    spec = layout_spec(cfg,name)
    deps, tracks, locks = [], [], {}
    for track in shot.get("cels",[]):
        check(set(track)=={"design","anchor","exposures"}, "Invalid cel track")
        design = track["design"]
        lock = cfg["designs"][design]
        check(isinstance(lock.get("version"),str) and lock["version"].strip()
              and lock.get("references") and lock.get("rules"), "Incomplete design lock")
        locks[design] = lock
        check(track["anchor"] in spec["anchors"], "Missing track anchor")
        end = 0
        entries = []
        for e in track["exposures"]:
            check(set(e) <= {"asset","hold","anchor"} and type(e["hold"]) is int and e["hold"]>0,
                  "Invalid exposure")
            end += e["hold"]
            key = e["asset"]
            anchor = e.get("anchor",track["anchor"])
            x,y = spec["anchors"][anchor]
            entry = dict(end=end, asset=key)
            if key is not None:
                a = cfg["assets"][key]
                check(a["kind"]=="cel" and a["design"]==design and a["version"]==lock["version"]
                      and a["layout"]==name, "Drawing does not match layout or design version")
                px,py = a["peg"]
                check(point(a["peg"],sizes.get(key,cfg["size"])), "Invalid drawing peg")
                left,top = x-px,y-py
                if key in sizes:
                    w,h = sizes[key]
                    check(0 <= left <= cfg["size"][0]-w and 0 <= top <= cfg["size"][1]-h,
                          "Drawing outside canvas")
                entry["xy"]=[left,top]
                if "swatch" in a:
                    color = cfg["palettes"][shot["palette"]][a["swatch"]]
                    check(isinstance(color,str) and re.fullmatch("#[0-9a-fA-F]{6}",color), "Invalid RGB")
                    entry["color"]=color
                deps.append(key)
            entries.append(entry)
        check(end==shot["frames"], "Exposure total must match shot duration")
        tracks.append(entries)
    return deps, dict(layout=spec, designs=locks, tracks=tracks)


def prepare(shot,cfg,paths):
    from PIL import Image
    _,data = compile_tracks(cfg,shot,{})
    bank = {}
    state = []
    for entries in data["tracks"]:
        state.append(([e["end"] for e in entries],entries))
        for e in entries:
            key = e["asset"]
            if key is None or key in bank:
                continue
            with Image.open(paths[key]) as im:
                if "color" in e:
                    tile = Image.new("RGBA",im.size,e["color"])
                    tile.putalpha(im.convert("L"))
                else:
                    tile = im.convert("RGBA")
            bank[key]=tile

    def compose(base,i):
        result = base.copy()
        for ends,entries in state:
            e = entries[bisect_right(ends,i)]
            if e["asset"] is not None:
                tile = bank[e["asset"]]
                result.paste(tile,e["xy"],tile.getchannel("A"))
        return result
    return compose
