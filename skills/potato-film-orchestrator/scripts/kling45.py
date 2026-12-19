"""Prepare a Kling 4.5 Preview web handoff offline. No uploads, API or account access."""
import argparse
from impact import compile_hits, place
from board_review import review, write_review
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image, ImageOps

ASPECTS = ("Auto","21:9","16:9","4:3","1:1","3:4","9:16")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def words(s):
    check(isinstance(s,str) and s.strip(), "Missing text")
    return s.strip()


def seconds(frame):
    return f"{frame/24:.3f}".rstrip("0").rstrip(".")


def reference(root, name):
    if name is None:
        return {"state":"missing"}
    p=(root/words(name)).resolve()
    check(p.is_relative_to(root.resolve()),"Keep reference images inside the project")
    if not p.is_file():
        return {"state":"missing","file":name}
    check(0<p.stat().st_size<=30_000_000,"Image must fit 30 MB")
    with Image.open(p) as image:
        check(not getattr(image,"is_animated",False),"Use a still reference")
        w,h=ImageOps.exif_transpose(image).size
        check(2*h<=5*w and 2*w<=5*h,"Image ratio must be between 2:5 and 5:2")
    return {"state":"present","file":name,"size":[w,h]}


def packet(data,root,final=False,multi=None):
    check(set(data)<={"mode","style","shots","aspect","first_frame","last_frame"},
          "Only Keyframes text, first frame, or first and last frame are supported")
    mode=data["mode"]
    check(mode in ("text","first"),"Use text or first")
    aspect=data.get("aspect","Auto")
    check(aspect in ASPECTS,"Unsupported aspect")
    refs={}
    if multi is not None:
        check(mode=="first" and "last_frame" not in data and "first_frame" not in data,
              "Use only the ordered multi-reference list for this workspace")
        check(multi["model"] in ("Kling 4.0","Kling 4.0 Flash") and multi["resolution"] in ("720p","1080p"),
              "Specify the actual baseline or comparison model and resolution")
        check(type(multi["verified_limit"]) is int and multi["files"],"Missing workspace capacity or images")
        refs={f"ref-{i}":{"file":words(f),"state":"pending_review"} for i,f in enumerate(multi["files"],1)}
    elif mode=="first":
        refs["First frame"]=reference(root,data.get("first_frame"))
        if "last_frame" in data:
            refs["Last frame"]=reference(root,data["last_frame"])
    else:
        check(not ({"first_frame","last_frame"} & data.keys()),"Text mode takes no frames")
    shots=data["shots"]
    check(isinstance(shots,list) and shots,"Missing shots")
    lines=[words(data["style"])]
    total=0
    ids=[]
    impacts=[]
    editorial=[]
    for i,s in enumerate(shots):
        name=words(s["shot"])
        check(re.fullmatch(r"[A-Za-z0-9_-]+",name) and name not in ids,"Invalid shot ID")
        ids.append(name)
        n=s["frames"]
        check(type(n) is int and n>0,"Use positive integer frames")
        opening=words(s["opening"])
        if i:
            check(s["join"] in ("continue","cut"),"Invalid join")
            if s["join"]=="continue":
                check(opening==words(shots[i-1]["ending"]),"Continuity mismatch")
            else:
                lines.append(words(s["transition"]))
        lines.append(f"第{i+1}鏡　"+words(s["camera"]))
        lines.append(("承接首幀，" if not i and refs else "")+opening)
        start=1
        timing=s.get("timing","free")
        check(timing in ("free","windows"),"Use free or windows")
        check(not (timing=="windows" and "performance" in s),"Choose free performance or timed beats")
        editorial.append(dict(shot=name,timing=timing,start_frame=total+1,beats=s["beats"]))
        for a,b,kind,action in s["beats"]:
            check(type(a) is int and type(b) is int and a==start and a<=b<=n,"Gap or overlap")
            check(kind in ("move","protected","hold"),"Unknown beat")
            action=words(action)
            if timing=="windows":
                lines.append(f"約 {seconds(total+a-1)}–{seconds(total+b)} 秒　"+action)
            elif "performance" not in s:
                lines.append(action)
            start=b+1
        check(start==n+1,"Incomplete shot")
        if "performance" in s:
            lines.append(words(s["performance"]))
        for hit in compile_hits(s):
            place(hit,total)
            impacts.append(hit)
        for frame,cue in s.get("sound",[]):
            check(type(frame) is int and 1<=frame<=n,"Sound outside shot")
            words(cue)
        lines.append(words(s["ending"]))
        total+=n
    check(total%24==0 and (multi is not None or 72<=total<=1080),"Use a 3–45 whole-second job. Regroup shots without retiming.")
    if "Last frame" in refs:
        lines.append("最後自然銜接指定尾幀的姿勢與構圖。")
    lines.append("保持手繪風格，不加字幕、旁白、對白或配樂。")
    settings=dict(model="Kling 4.5 Preview",mode="Keyframes",duration=total//24,
                  resolution="1080p" if final else "480p Draft",aspect=aspect,outputs=1,
                  frames=refs,shots=ids,status="missing_reference" if any(
                      r["state"]=="missing" for r in refs.values()) else "prepared_offline",
                  editorial=editorial,audio="external_mix",sound_cues=[s.get("sound",[]) for s in shots])
    if impacts:
        settings["impacts"]=impacts
    if multi is not None:
        settings.update(model=multi["model"],resolution=multi["resolution"],mode="multi-reference",
                        verified_limit=multi["verified_limit"])
    return settings,"\n".join(lines)+"\n"


def attach(video,folder,settings,mix=None):
    check(video.is_file(),"Missing downloaded clip")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
        "-show_entries","stream=width,height,duration","-of","json",str(video.resolve())]))
    check(meta.get("streams"),"Missing video stream")
    stream=meta["streams"][0]
    w,h=stream["width"],stream["height"]
    check(w>0 and h>0 and w%2==h%2==0,"Use even frame dimensions")
    check(abs(float(stream["duration"])-settings["duration"])<.5/24,
          "Clip duration mismatch. Keep original and check the edit before importing.")
    name="return"+video.suffix.lower()
    shutil.copyfile(video,folder/name)
    film=dict(fps=24,size=[w,h],assets={"take":dict(kind="clip",path=name)},
              shots=[dict(id=settings["shots"][0],clip="take",frames=settings["duration"]*24)])
    if mix:
        dest="mix"+mix.suffix.lower()
        shutil.copyfile(mix,folder/dest)
        film.update(audio="mix")
        film["assets"]["mix"]=dict(kind="audio",path=dest)
    settings["return_video"]=stream
    (folder/"film.json").write_text(json.dumps(film,indent=2),encoding="utf8")


def export(src,out,final=False,video=None,mix=None,board=None,receipt=None,multi=None):
    check(not out.exists(),"Choose a new version folder")
    check(not mix or video,"--mix requires --clip")
    data=json.loads(src.read_text(encoding="utf-8-sig"))
    check(not multi or (board and not final),"Multi-reference requires --board and its own resolution")
    settings,prompt=packet(data,src.parent,final,json.loads(multi.read_text(encoding="utf-8-sig")) if multi else None)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        job=Path(tmp)/"job"
        job.mkdir()
        check(not receipt or board,"--review requires --board")
        if board:
            report,template=review(data,src.parent,settings,prompt,
                json.loads(board.read_text(encoding="utf-8-sig")),
                json.loads(receipt.read_text(encoding="utf-8-sig")) if receipt else None)
            write_review(job,src.parent,report,template)
            settings["status"]=report["status"]
            settings["review_fingerprint"]=report["fingerprint"]
        else:
            settings["status"]="draft_only"
        if settings.get("impacts"):
            notes=[]
            for hit in settings["impacts"]:
                frame=hit["cues"][2]["timeline_frame"]
                notes.append(dict(id=hit["id"],shot=hit["shot"],frame=frame,
                    seconds=round((frame-1)/24,4),mix=hit["sound"],protected=True,
                    timing="planned_only"))
            (job/"mix-cues.json").write_text(json.dumps(notes,ensure_ascii=False,indent=2),encoding="utf8")
        if video:
            attach(video,job,settings,mix)
        (job/("prompt.txt" if settings["status"]=="reviewed_offline" else "draft.txt")).write_text(prompt,encoding="utf8")
        (job/"settings.json").write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding="utf8")
        job.rename(out)
    return settings


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--final",action="store_true",help="Prepare 1080p settings only")
    parser.add_argument("--clip",type=Path)
    parser.add_argument("--mix",type=Path)
    parser.add_argument("--board",type=Path)
    parser.add_argument("--review",type=Path)
    parser.add_argument("--multi",type=Path)
    args=parser.parse_args()
    print(export(args.source,args.out,args.final,args.clip,args.mix,args.board,args.review,args.multi)["status"])
