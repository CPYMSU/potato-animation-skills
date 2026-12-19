"""Compile declared impact beats into camera, action and editorial cues."""
PHASES=("load","release","contact","recoil","result")
LABELS=("蓄力","出擊","命中","反作用","後果")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def compile_hits(shot):
    if "impacts" not in shot:
        return []
    hits=shot["impacts"]
    require(isinstance(hits,list) and hits,"Missing impact events")
    require(sum(h.get("level")=="peak" for h in hits)==1,"Choose one main impact per shot")
    compiled=[]
    previous=0
    for h in hits:
        require(h["level"] in ("accent","peak"),"Use accent or peak")
        for field in ("id","stakes","source","target","direction","camera","sound"):
            require(isinstance(h.get(field),str) and h[field].strip(),f"Impact needs {field}")
        require(h["id"] not in {e["id"] for e in compiled},"Duplicate impact ID")
        require(h["source"].strip()!=h["target"].strip(),"Separate source and target")
        cues=[]
        for field,label in zip(PHASES,LABELS):
            pair=h.get(field)
            require(isinstance(pair,list) and len(pair)==2,"Missing impact phase "+field)
            t,action=pair
            require(type(t) is int and previous<t<=shot["frames"],"Impact phases must progress within shot")
            require(isinstance(action,str) and action.strip(),"Empty impact phase")
            require(action.strip() not in [c["text"] for c in cues],"Repeated impact description")
            previous=t
            index=next(i for i,(a,b,*_) in enumerate(shot["beats"]) if a<=t<=b)
            if field=="contact":
                require(shot["beats"][index][2]=="protected","Protect the contact beat")
            cues.append(dict(phase=field,label=label,frame=t,text=action.strip(),beat=index))
        require(cues[0]["beat"]<cues[2]["beat"]<cues[4]["beat"],
                "Draw distinct anticipation, contact and consequence panels")
        require(cues[2]["frame"]-cues[1]["frame"] < cues[1]["frame"]-cues[0]["frame"]
                or bool(str(h.get("timing_reason","")).strip()),"Explain a slow release or shorten the strike")
        compiled.append(dict(id=h["id"],level=h["level"],shot=shot["shot"],stakes=h["stakes"],
                             source=h["source"],target=h["target"],direction=h["direction"],
                             camera=h["camera"],sound=h["sound"],cues=cues))
    return compiled


def place(hit,offset):
    for cue in hit["cues"]:
        cue["timeline_frame"]=offset+cue["frame"]
