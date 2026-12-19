"""Choose one mask backend per fixed shot and hand off to the existing compositor."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from decompose import read, require, run, save_mask

REV = "384a52e891bb92951f0bc384f4948bcab01c92b2"
REPO = "https://github.com/lllyasviel/ToonDecompose.git"
VENDOR = Path(__file__).resolve().parents[1]/"vendor"/"toondecompose"
CLASSES = set("person bird cat dog horse sheep cow elephant bear zebra giraffe".split())


def cuda():
    import torch
    require(torch.cuda.is_available(), "CUDA unavailable. Use a CUDA PyTorch build and check the driver.")
    device = torch.cuda.get_device_properties(0)
    (torch.ones(2,device="cuda") + 1).sum().item()
    return dict(device=device.name, capability=list(torch.cuda.get_device_capability(0)),
                torch=str(torch.__version__), cuda=torch.version.cuda)


def raft_weight(cache):
    """Git validates the blob through the upstream commit tree. Never check out demo assets."""
    cache.mkdir(parents=True,exist_ok=True)
    gitdir=cache/"toon.git"
    if not gitdir.exists():
        subprocess.run(["git","init","--bare",str(gitdir)],check=True)
    git=["git","--git-dir",str(gitdir)]
    ref=REV+":raft/models/raft-sintel.pth"
    if subprocess.run(git+["cat-file","-e",ref],stderr=subprocess.DEVNULL).returncode:
        subprocess.run(git+["fetch","--depth=1","--no-tags","--filter=blob:limit=32m",REPO,REV],check=True)
    # Resolve only the pinned object, even if another ref is present.
    model=cache/("raft-"+REV+".pth")
    blob=subprocess.check_output(git+["rev-parse",ref]).strip()
    if model.is_file() and subprocess.check_output(git+["hash-object",str(model)]).strip()==blob:
        return model
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        part=Path(tmp)/"weights"
        with part.open("wb") as f:
            subprocess.run(git+["cat-file","blob",ref],stdout=f,check=True)
        require(part.stat().st_size>1000000 and
                subprocess.check_output(git+["hash-object",str(part)]).strip()==blob,
                "Missing or invalid RAFT checkpoint")
        part.replace(model)
    return model


def box(mask):
    yy,xx=np.nonzero(mask)
    return (int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1))


def overlap(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0]))
    h=max(0,min(a[3],b[3])-max(a[1],b[1]))
    return w*h/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-w*h)


def associate(detections,count):
    """Match nearby same-category instances by box overlap. Do not invent missing pixels."""
    previous={}
    for i,items in enumerate(detections):
        taken=set()
        for name,mask,confidence in sorted(items,key=lambda d:-d[2]):
            if not mask.any():
                continue
            b=box(mask)
            candidates=[(overlap(last,b),key) for key,(cls,last,t) in previous.items()
                        if name==cls and i-t<=2 and key not in taken]
            score,key=max(candidates,default=(0,None))
            if score<.15:
                key=f"{name}_{len(previous)+1:02d}"
            require(len(previous)<20 or key in previous,
                    "Too many tracks. Shorten the shot or raise the score threshold.")
            taken.add(key)
            previous[key]=(name,b,i)
            yield i,key,mask,round(float(confidence),4)
    require(i+1==count,"Frame count mismatch")


def semantic(paths,score):
    import torch
    from torchvision.models.detection import (maskrcnn_resnet50_fpn_v2,
                                              MaskRCNN_ResNet50_FPN_V2_Weights)
    weights=MaskRCNN_ResNet50_FPN_V2_Weights.COCO_V1
    model=maskrcnn_resnet50_fpn_v2(weights=weights,box_score_thresh=score).eval().to("cuda")
    transform=weights.transforms()
    for path in paths:
        with Image.open(path) as img, torch.inference_mode():
            pred=model([transform(img.convert("RGB")).to("cuda")])[0]
            items=[]
            for j,(label,prob) in enumerate(zip(pred["labels"].tolist(),pred["scores"].tolist())):
                name=weights.meta["categories"][label]
                if name in CLASSES and prob>=score:
                    items.append((name,(pred["masks"][j,0]>=.5).cpu().numpy(),prob))
            del pred
        yield items


def toon(paths,size,job,components,full,cache):
    checkpoint=raft_weight(cache)
    data=job/"data"/"shot"
    data.mkdir(parents=True)
    model=job/"raft"/"models"/"raft-sintel.pth"
    model.parent.mkdir(parents=True)
    shutil.copyfile(checkpoint,model)
    for i,p in enumerate(paths):
        with Image.open(p) as img:
            img.convert("RGB").save(data/f"{i:04d}.png")
    env=dict(os.environ,POTATO_COMPONENTS=str(components),PYTHONDONTWRITEBYTECODE="1")
    for stage in ([0,1,2,4,5,6] if full else [0,1]):
        script,=VENDOR.glob(f"step_{stage}_*.py")
        with (job/f"stage-{stage}.log").open("wb") as log:
            result=subprocess.run([sys.executable,"-u",str(script)],cwd=job,env=env,
                                  stdout=log,stderr=subprocess.STDOUT)
        require(result.returncode==0,f"ToonDecompose failed. See {log.name}")
    work=job/"workers"/"shot"
    labels=np.load(work/"label.npy",mmap_mode="r",allow_pickle=False)
    yield from components_from_labels(labels,len(paths),components,size,work/"vis" if full else None)


def components_from_labels(labels,count,components,size,vis=None):
    require(labels.ndim==4 and labels.shape[0]==count and labels.shape[-1]==components,
            "Unexpected ToonDecompose labels")
    for i,frame in enumerate(labels):
        require(np.isfinite(frame).all(),"Invalid label values")
        ids=frame.argmax(axis=-1)
        for j in range(1,components):
            if vis is None:
                img=Image.fromarray((ids==j).astype(np.uint8)*255)
            else:
                with Image.open(vis/f"{i}.obj.{j}.png") as rgba:
                    img=rgba.getchannel("A")
            mask=np.array(img.resize(size,Image.Resampling.NEAREST))>=128
            if mask.any():
                yield i,f"motion_{j:02d}",mask,None


def inputs(source):
    cfg=json.loads(source.read_text(encoding="utf8"))
    require(not cfg.get("groups") and not cfg.get("foreground"),
            "Existing masks found. Use decompose.py directly.")
    root=source.resolve().parent
    paths=[(root/p).resolve() for p in cfg["drawings"]]
    require(3<=len(paths)<=96 and len(set(paths))==len(paths) and all(p.is_relative_to(root) for p in paths),
            "Provide 3–96 distinct drawings in the project")
    shape=read(paths[0]).shape
    size=(shape[1],shape[0])
    require(not any(v%2 for v in size),"Use even dimensions")
    for p in paths[1:]:
        read(p,size)
    return cfg,paths,size


def emit(source,dest,results,backend,info):
    cfg,paths,size=inputs(source)
    group={}
    hits=[[] for _ in paths]
    dest.mkdir(parents=True,exist_ok=True)
    for i,name,mask,confidence in results:
        require(mask.shape==size[::-1] and not mask.all(),"Invalid full-frame or wrong-sized mask")
        filename=f"{name}_{i:03d}.png"
        save_mask(dest/filename,mask)
        group.setdefault(name,[None]*len(paths))[i]=filename
        hits[i].append(dict(track=name,score=confidence))
    report=dict(backend=backend,environment=info,hits=hits,
                missing=[i for i,h in enumerate(hits) if not h],status="candidate")
    (dest/"detection.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    require(group,"No masks detected. See detection.json. No other model was launched.")
    for key,values in [("drawings",cfg["drawings"])]+[(k,[cfg[k]]) for k in
                                                      ("register","clean","protect","allow") if k in cfg]:
        local=[]
        for i,value in enumerate(values):
            path=(source.resolve().parent/value).resolve()
            require(path.is_relative_to(source.resolve().parent),"Input outside project")
            filename=f"{key}_{i:03d}"+path.suffix
            shutil.copyfile(path,dest/filename)
            local.append(filename)
        cfg[key]=local if key=="drawings" else local[0]
    cfg["groups"]=group
    manifest=dest/"reverse.json"
    manifest.write_text(json.dumps(cfg,indent=2),encoding="utf8")
    run(manifest,dest/"layers")
    return dest/"layers"/"film.json"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--mode",choices=["semantic","toon","toon-full"],default="semantic")
    parser.add_argument("--score",type=float,default=.5)
    parser.add_argument("--components",type=int,default=2)
    parser.add_argument("--cache",type=Path,default=Path.home()/".cache"/"potato-animation")
    args=parser.parse_args()
    require(0<args.score<=1 and 2<=args.components<=12,"Invalid score or component count")
    _,paths,size=inputs(args.source)
    require(not args.out.exists(),"Use a fresh job directory")
    info=cuda()
    args.out.mkdir(parents=True)
    if args.mode=="semantic":
        results=associate(semantic(paths,args.score),len(paths))
        info.update(weights="MaskRCNN_ResNet50_FPN_V2_Weights.COCO_V1",threshold=args.score)
    else:
        info.update(revision=REV,components=args.components)
        results=toon(paths,size,args.out.resolve()/"toon",args.components,args.mode=="toon-full",
                     args.cache.resolve())
    print(emit(args.source,args.out,results,args.mode,info))


if __name__=="__main__":
    main()
