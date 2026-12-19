"""A locked painting, procedural pollen in an allow mask, optional camera crop."""
import math
import cels
import random


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def bounded(value, low, high):
    return type(value) in (int, float) and low <= value <= high


def validate(shot, assets, width, height):
    deps = []
    if "motion" in shot:
        m = shot["motion"]
        require(isinstance(m, dict) and set(m) <= {"mask","seed","wind","density","opacity","gust"},
                "Unknown motion field")
        key = m.get("mask")
        require(key in assets and assets[key]["kind"] == "mask", "Motion needs an allow mask")
        deps.append(key)
        wind = m.get("wind", [20,-5])
        require(isinstance(wind, list) and len(wind)==2 and all(bounded(v,-500,500) for v in wind),
                "Invalid wind vector")
        for field, low, high in [("density",1,1000),("opacity",1,255),("seed",0,2**32-1)]:
            v = m.get(field, low)
            require(type(v) is int and low <= v <= high, field)
        require(bounded(m.get("gust",0),0,1), "Invalid gust")
    if "camera" in shot:
        cam = shot["camera"]
        require(isinstance(cam,dict) and set(cam)=={"from","to","reason"}
                and isinstance(cam["reason"],str) and cam["reason"].strip(), "Camera requires a purpose")
        for name in ("from","to"):
            box = cam[name]
            require(isinstance(box,list) and len(box)==4 and all(type(v) is int for v in box),
                    "Camera uses integer x,y,width,height")
            x,y,w,h = box
            require(0 <= x < x+w <= width and 0 <= y < y+h <= height and width*h == height*w,
                    "Camera crop beyond master or wrong aspect")
        require(shot["frames"] > 1, "Camera needs two or more frames")
    return deps


def render(shot, cfg, paths, pipe):
    from PIL import Image, ImageChops, ImageDraw
    with Image.open(paths[shot["master"]]) as src:
        base = src.convert("RGB")
    width,height = base.size
    cam = shot.get("camera")
    m = shot.get("motion")
    if m:
        with Image.open(paths[m["mask"]]) as src:
            mask = src.convert("L")
        rng = random.Random(m.get("seed",0))
        points = [(rng.random()*width, rng.random()*height, rng.random()*math.tau)
                  for _ in range(m.get("density",32))]
        dx,dy = m.get("wind",[20,-5])
        radius = max(1,round(height/800))
        light = Image.new("RGB",base.size,(255,238,179))
    compose = cels.prepare(shot,cfg,paths) if shot.get("cels") else None
    if not cam and not m and not compose:
        pixels = base.tobytes()
        for _ in range(shot["frames"]):
            pipe.write(pixels)
        return
    for i in range(shot["frames"]):
        frame = compose(base,i) if compose else base
        if m:
            t = i/cfg["fps"]
            travel = t + m.get("gust",0)*(1-math.cos(t))
            alpha = Image.new("L",base.size)
            draw = ImageDraw.Draw(alpha)
            for x,y,phase in points:
                u,v = (x+dx*travel)%width, (y+dy*travel)%height
                strength = round(m.get("opacity",80)*(.65+.35*math.sin(t*2+phase)))
                draw.ellipse((u-radius,v-radius,u+radius,v+radius),fill=strength)
            frame = Image.composite(light,frame,ImageChops.multiply(alpha,mask))
        if cam:
            t = i/(shot["frames"]-1)
            ease = t*t*(3-2*t)
            x,y,w,h = [a+(b-a)*ease for a,b in zip(cam["from"],cam["to"])]
            frame = frame.resize(base.size, Image.Resampling.BICUBIC,
                                 box=(x,y,min(width,x+w),min(height,y+h)))
        pipe.write(frame.tobytes())
