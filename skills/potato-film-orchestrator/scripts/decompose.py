"""Fixed-shot reverse compositing of original key drawings. No video decoding."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import warnings

import numpy as np
from PIL import Image


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, size=None, mask=False):
    with Image.open(path) as im:
        require(size is None or im.size == size, f"Wrong dimensions: {path}")
        if mask:
            require(im.mode in ("1","L"), f"Use a grayscale mask: {path}")
            return np.array(im.convert("L")) >= 128
        require(im.convert("RGBA").getextrema()[3] == (255,255), "Use opaque drawings")
        return np.array(im.convert("RGB"))


def offset(ref, src, area, radius):
    # Sample the stable region only. Penalise large corrections and clip outliers.
    y,x = np.nonzero(area)
    step = max(1,len(x)//8000)
    y,x = y[::step],x[::step]
    require(len(x)>0,"No registration samples")
    target = ref[y,x].astype(np.int16)
    scores = []
    for dy in range(-radius,radius+1):
        for dx in range(-radius,radius+1):
            diff = np.abs(src[y+dy,x+dx]-target)
            scores.append((float(np.minimum(diff,32).mean())+.04*(abs(dx)+abs(dy)),dx,dy))
    score,dx,dy = min(scores)
    return dx,dy,round(score,3)


def align(a,dx,dy):
    result = np.roll(a,(-dy,-dx),axis=(0,1))
    h,w = a.shape[:2]
    valid = np.zeros((h,w),bool)
    valid[max(0,-dy):min(h,h-dy),max(0,-dx):min(w,w-dx)] = True
    return result,valid


def estimate(stack, visible, tolerance):
    # Bound the floating-point workspace by processing horizontal bands.
    n,h,w,_ = stack.shape
    plate = np.zeros_like(stack[0])
    support = np.zeros((h,w),np.float32)
    band = max(1,500000//(n*w))
    for y in range(0,h,band):
        row = slice(y,y+band)
        samples = stack[:,row].astype(np.float32)
        samples[~visible[:,row]] = np.nan
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            center = np.nanmedian(samples,axis=0)
        errors = np.nan_to_num(np.max(np.abs(samples-center),axis=3),nan=1000)
        best = np.argmin(errors,axis=0)
        # Pick a real observed colour rather than blending incompatible drawings.
        plate[row] = np.take_along_axis(stack[:,row],best[None,:,:,None],axis=0)[0]
        support[row] = (errors<=tolerance).mean(axis=0)
    return plate,support


def save_mask(path, mask):
    Image.fromarray((mask.astype(float)*255).round().astype(np.uint8)).save(path)


def write_project(src,out):
    cfg = json.loads(src.read_text(encoding="utf8"))
    root = src.resolve().parent
    def path(name):
        p = (root/name).resolve()
        require(p.is_relative_to(root), "Keep inputs inside project")
        return p
    files = cfg["drawings"]
    require(3<=len(files)<=96, "Use 3–96 distinct key drawings of one shot")
    require(len(set(path(f) for f in files))==len(files),"Use holds for duplicates")
    first = read(path(files[0]))
    h,w = first.shape[:2]
    size=(w,h)
    require(w%2==0 and h%2==0,"Even dimensions required")
    n=len(files)
    fps=cfg.get("fps",24)
    holds=cfg.get("holds",[2]*n)
    require(len(holds)==n and all(type(v) is int and v>0 for v in [fps,*holds]),"Invalid timing")
    radius=cfg.get("radius",0)
    threshold=cfg.get("threshold",18)
    require(type(radius) is int and 0<=radius<=min(16,(min(w,h)-1)//2),"Invalid search radius")
    require(type(threshold) is int and 0<=threshold<=255,"Invalid threshold")
    def mask(key,default):
        return read(path(cfg[key]),size,True) if key in cfg else np.full((h,w),default,bool)
    area=mask("register",True)
    protect=mask("protect",False)
    allowed=mask("allow",True) & ~protect
    if radius:
        area[:radius]=area[-radius:]=False
        area[:,:radius]=area[:,-radius:]=False
    masks=cfg.get("foreground",[None]*n)
    require(len(masks)==n,"Need one foreground mask or null per drawing")
    groups=cfg.get("groups",{})
    require(isinstance(groups,dict) and len(groups)<=20 and
            all(len(items)==n for items in groups.values()), "Each group needs one mask or null per drawing")
    def group_masks(i,dx,dy):
        for items in groups.values():
            if items[i] is None:
                yield np.zeros((h,w),bool)
            else:
                yield align(read(path(items[i]),size,True),dx,dy)[0] & valid[i]
    stack=np.empty((n,h,w,3),np.uint8)
    valid=np.empty((n,h,w),bool)
    fg=np.zeros_like(valid)
    offsets=[]
    for i,file in enumerate(files):
        a=first if i==0 else read(path(file),size)
        dx,dy,score=offset(first,a,area,radius) if i and radius else (0,0,0)
        stack[i],valid[i]=align(a,dx,dy)
        if masks[i] is not None:
            fg[i]=align(read(path(masks[i]),size,True),dx,dy)[0] & valid[i]
        for region in group_masks(i,dx,dy):
            fg[i] |= region
        offsets.append(dict(sample=[dx,dy],score=score,at_limit=bool(radius and max(abs(dx),abs(dy))==radius)))
    visible=valid & ~fg
    plate,support=estimate(stack,visible,threshold)
    unseen=~visible.any(axis=0)
    plate[unseen]=first[unseen]  # preview placeholder only
    plate[protect]=first[protect]
    if "clean" in cfg:
        plate=read(path(cfg["clean"]),size)
    unresolved=unseen if "clean" not in cfg else np.zeros_like(unseen)
    Image.fromarray(plate).save(out/"base.png")
    save_mask(out/"unknown.png",unseen)
    save_mask(out/"support.png",support)
    save_mask(out/"uncertain.png",(support<=.5)|unseen)
    changes=np.zeros((h,w),np.uint16)
    assets={"base":dict(kind="master",layout="locked",path="base.png")}
    timelines=[[] for _ in range(len(groups)+1)]
    fraction=[]
    for i,a in enumerate(stack):
        diff=np.abs(a.astype(np.int16)-plate).max(axis=2)
        active=((diff>threshold)|fg[i]|unresolved) & valid[i] & allowed
        changes+=active
        fraction.append(round(float(active.mean()),5))
        def store_layer(index, region):
            key=None
            if region.any():
                require(not region.all(),"Entire canvas changed. Split cuts or supply a stable region.")
                key=f"layer{index:02d}_{i:03d}"
                rgba=np.zeros((h,w,4),np.uint8)
                rgba[region,:3]=a[region]
                rgba[region,3]=255
                Image.fromarray(rgba).save(out/(key+".png"))
                assets[key]=dict(kind="cel",path=key+".png",peg=[0,0],layout="locked",
                                 design="source",version="extract-1")
            timelines[index].append(dict(asset=key,hold=holds[i]))
        for index,region in enumerate(group_masks(i,*offsets[i]["sample"]),1):
            store_layer(index,active & region)
            active &= ~region
        store_layer(0,active)
    save_mask(out/"frequency.png",changes/n)
    for asset in assets.values():
        asset["derived_sha256"]=hashlib.sha256((out/asset["path"]).read_bytes()).hexdigest()
    film=dict(fps=fps,size=size,assets=assets,
              layouts={"locked":dict(horizon=h//2,lens_mm=50,anchors={"origin":[0,0]})},
              designs={"source":dict(version="extract-1",references=["base.png"],
                         rules=["Derived differences only. Do not treat as an approved character design."])},
              shots=[dict(id="recovered",frames=sum(holds),master="base",layout="locked",
                          cels=[dict(design="source",anchor="origin",exposures=seq) for seq in timelines])])
    report=dict(status="draft",channels=["residual",*groups],threshold=threshold,offsets=offsets,changed_fraction=fraction,
                observed_unknown_pixels=int(unseen.sum()),unresolved_pixels=int(unresolved.sum()),
                low_support_fraction=float((support<=.5).mean()),clean_supplied="clean" in cfg,
                warning="Unmasked stationary subjects may remain in base. Layers are binary differences, not semantic mattes.")
    for name,obj in [("film",film),("report",report)]:
        (out/(name+".json")).write_text(json.dumps(obj,indent=2),encoding="utf8")
    return report


def run(src,dest):
    require(not dest.exists(),"Use a fresh output directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        stage=Path(work)/"draft"
        stage.mkdir()
        report=write_project(src,stage)
        stage.rename(dest)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    run(args.source,args.out)
    print(args.out/"film.json")
