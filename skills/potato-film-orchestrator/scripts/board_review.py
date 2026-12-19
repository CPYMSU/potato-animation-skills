"""Offline evidence review. Human-readable declarations are not image recognition."""
import hashlib
import html
import json
from pathlib import Path
from PIL import Image, ImageOps


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def review(data,root,settings,prompt,board,receipt=None):
    root=Path(root).resolve()
    receipt=receipt or {}
    issues=[]
    cells=[]
    files={}
    def require(ok,message):
        if not ok:
            issues.append(message)
    def evidence(path):
        if not isinstance(path,str) or not path:
            return None
        if path in files:
            return files[path]
        p=(root/path).resolve()
        if not p.is_relative_to(root) or not p.is_file():
            issues.append(f"缺圖或不在專案內 {path}")
            files[path]=None
            return None
        try:
            with Image.open(p) as im:
                if getattr(im,"is_animated",False):
                    raise ValueError("expected still")
                ImageOps.exif_transpose(im).load()
            files[path]=hashlib.sha256(p.read_bytes()).hexdigest()
        except (OSError,ValueError):
            issues.append(f"無法讀取單幅原畫 {path}")
            files[path]=None
        return files[path]

    beats=[(s["shot"],a,b,k,action) for s in data["shots"] for a,b,k,action in s["beats"]]
    panels=board["panels"]
    require(len(panels)==len(beats),"每個動作節拍須對應一張分鏡，停頓合併為一拍")
    state=board["opening"].copy()
    previous=board.get("previous")
    if board.get("segment",1)>1:
        require(bool(previous),"續段須綁定上一段實際畫面")
    if previous:
        prior=evidence(previous.get("frame"))
        require(prior and prior==previous.get("sha256"),"前段實際畫面缺失或內容已換")
        require(bool(previous.get("source")) and bool(previous.get("timecode")),"缺少前段片名或時間碼")
        if previous.get("join")=="continue":
            require(previous.get("state")==state,"連續段開場狀態與上段不符")
            require(prior and prior==evidence(next(iter(settings["frames"].values()),{}).get("file")),"續動必須使用前段實際接點圖")
        else:
            require(previous.get("join")=="cut" and bool(previous.get("bridge")),"切換空間需可見或可聽的接點")
            require(bool(previous.get("carry")),"切鏡須標明繼承項目")
            for key in previous.get("carry",[]):
                require(key in state and state[key]==previous.get("state",{}).get(key),f"跨切點不符 {key}")
    for key,val in board.get("locks",{}).items():
        require(state.get(key)==val,f"開場設定不符 {key}")
    known=set()
    seen={}
    observed=receipt.get("checks",{})
    expected={}
    for i,(p,beat) in enumerate(zip(panels,beats)):
        ident=p["id"]
        name,a,b,kind,action=beat
        require(bool(ident) and ident not in known,"分鏡 ID 重複或空白")
        require(p.get("beat")==[name,a,b],f"{ident} 格段或鏡號不符")
        require(bool(str(p.get("meaning","")).strip()) and bool(str(p.get("visible","")).strip()),
                f"{ident} 缺少觀眾所得與可見證據")
        require(set(p.get("requires",[]))<=known,f"{ident} 原因尚未出現")
        known.add(ident)
        require(not (set(p["cast"]) & set(board.get("forbidden",[]))),f"{ident} 禁止角色提前出場")
        for key,val in p.get("before",{}).items():
            require(state.get(key)==val,f"{ident} 前置狀態不符 {key}")
        change=p.get("after",{})
        require(any(state.get(k)!=v for k,v in change.items()) or
                (kind=="hold" and p.get("pause_reason")),f"{ident} 未推進資訊或情緒")
        state.update(change)
        for key,val in board.get("locks",{}).items():
            require(state.get(key)==val,f"{ident} 固定設定漂移 {key}")
        path=p.get("image")
        sha=evidence(path)
        require(bool(sha),f"{ident} 缺少專屬原畫")
        if sha:
            require(sha not in seen or (kind=="hold" and p.get("pause_reason")),
                    f"{ident} 重複使用其他動作圖 {seen.get(sha)}")
            seen[sha]=ident
        cells.append(dict(id=ident,path=path,sha256=sha,action=action,meaning=p.get("meaning"),
                          visible=p.get("visible"),cast=p["cast"]))
        expected[ident]=dict(matches_action=False,cast_and_props_correct=False,observation="")
        item=observed.get(ident,{})
        require(item.get("matches_action") is True and item.get("cast_and_props_correct") is True
                and bool(str(item.get("observation","")).strip()),f"{ident} 待對照實圖")
    for key,val in board["ending"].items():
        require(state.get(key)==val,f"落幅缺少結果 {key}")
    slots={}
    for slot,ref in settings["frames"].items():
        sha=evidence(ref.get("file"))
        slots[slot]=sha
        if settings.get("mode")=="multi-reference":
            require(bool(sha and sha in seen),f"{slot} 未對應已審分鏡")
            continue
        idx=0 if slot=="First frame" else -1
        require(bool(sha and cells and sha==cells[idx]["sha256"]),f"{slot} 與指定端點分鏡不符")
    require(bool(slots),"劇情製作需提供首幀。純文字只能作草稿")
    if settings.get("mode")=="multi-reference":
        require(settings["model"] in ("Kling 4.0","Kling 4.0 Flash"),"請核實多圖工作區型號")
        require(len(slots)<=settings["verified_limit"] and settings["verified_limit"]>0,
                "未核實工作區圖片容量或已超限")
        supplied=[v for v in slots.values() if v]
        require(len(set(supplied))==len(supplied),"送件圖重複")
        actual=set(supplied)
        order=[c["sha256"] for c in cells if c["sha256"] in actual]
        require(list(dict.fromkeys(order))==supplied,"送件順序與動作順序不同")
        for panel in panels:
            if panel.get("must_send",True):
                require(files.get(panel["image"]) in actual,f"{panel['id']} 漏送關鍵動作圖")
    elif board.get("needs_intermediate") or any(
            p.get("must_send",False) and files.get(p["image"]) not in slots.values() for p in panels):
        issues.append("本段需要中間動作圖作模型輸入，4.5 首尾模式不適用。改用相容工作區或按因果切段")
    impact_checks={}
    for hit in settings.get("impacts",[]):
        key=hit["shot"]+"/"+hit["id"]
        shot_cards=[c for c,p in zip(cells,panels) if p["beat"][0]==hit["shot"]]
        for cue in hit["cues"]:
            if cue["beat"]>=len(shot_cards):
                issues.append(key+" 缺少動作卡")
                continue
            cell=shot_cards[cue["beat"]]
            cell.setdefault("impact",[]).append(cue["label"]+" "+cue["text"])
        impact_checks[key]={"contact_readable":False,"force_and_reaction":False,
                            "result_visible":False,"evidence":""}
        actual=receipt.get("impact_checks",{}).get(key,{})
        require(all(actual.get(k) is True for k in ("contact_readable","force_and_reaction","result_visible"))
                and isinstance(actual.get("evidence"),str) and actual["evidence"].strip(),
                key+" 待確認接觸、力的傳遞及結果")
    token=digest([board,settings,prompt,files])
    require(receipt.get("fingerprint")==token,"尚未核對這一版送件內容")
    require(receipt.get("silent_read") is True and receipt.get("payload_checked") is True,
            "待確認靜音可讀性與實際送件清單")
    template=dict(fingerprint=token,checks=expected,silent_read=False,payload_checked=False)
    if impact_checks:
        template["impact_checks"]=impact_checks
    return dict(status="blocked" if issues else "reviewed_offline",issues=issues,panels=cells,
                upload_slots=slots,previous=previous,images=files,fingerprint=token),template


def write_review(folder,root,report,template):
    for file,content in [("preflight.json",report),("review-template.json",template)]:
        (folder/file).write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding="utf8")
    page=['<meta charset="utf-8"><title>無聲連讀</title><style>body{background:#16191f;color:white;font:18px sans-serif}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:12px}img{width:100%}article{background:#242833;padding:8px}p{color:#f4c678}</style><main>']
    previous=report.get("previous")
    if previous and report["images"].get(previous.get("frame")):
        url=(Path(root)/previous["frame"]).resolve().as_uri()
        page.append('<article>上段實際接點<img src="'+html.escape(url)+'"></article>')
    for cell in report["panels"]:
        page.append("<article>"+html.escape(cell["id"]))
        if cell["sha256"]:
            url=(Path(root)/cell["path"]).resolve().as_uri()
            page.append('<img src="'+html.escape(url)+'">')
        else:
            page.append("<p>待畫</p>")
        slots=[key for key,value in report["upload_slots"].items() if value and value==cell["sha256"]]
        page.append("<details><summary>核對動作與意義</summary>"+html.escape("、".join(slots) or "內部圖")+"<br>"+html.escape(
            " ／ ".join(str(v) for v in [cell["action"],cell["visible"],cell["meaning"],*cell.get("impact",[])]))+"</details></article>")
    page.append("</main>")
    (folder/"board.html").write_text("".join(page),encoding="utf8")
