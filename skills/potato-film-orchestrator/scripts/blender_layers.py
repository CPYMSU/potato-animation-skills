"""Import the fixed-shot raster decomposition as editable VSE strips."""
import json
import sys
from pathlib import Path
import bpy

source,target=sys.argv[sys.argv.index("--")+1:]
source=Path(source).resolve()
target=Path(target).resolve()
if not bpy.app.background or target.exists() or target.suffix!=".blend":
    raise ValueError("Use background mode and a new .blend output path")
cfg=json.loads(source.read_text(encoding="utf8"))
shot,=cfg["shots"]
tracks=shot["cels"]
if shot["master"]!="base" or "camera" in shot or "motion" in shot or any(t["anchor"]!="origin" for t in tracks):
    raise ValueError("Use decompose.py output only")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.resolution_x,scene.render.resolution_y=cfg["size"]
scene.render.resolution_percentage=100
scene.render.fps=cfg["fps"]
scene.frame_start=1
scene.frame_end=shot["frames"]
scene.view_settings.view_transform="Standard"
editor=scene.sequence_editor_create()
strips=editor.strips if hasattr(editor,"strips") else editor.sequences

def layer(key,channel,start,count):
    asset=cfg["assets"][key]
    p=(source.parent/asset["path"]).resolve()
    if not p.is_relative_to(source.parent) or not p.is_file() or asset.get("peg",[0,0])!=[0,0]:
        raise ValueError(key)
    strip=strips.new_image(key,str(p),channel,start)
    strip.directory=bpy.path.relpath(str(p.parent)+"/",start=str(target.parent))
    strip.frame_final_duration=count
    strip.blend_type="ALPHA_OVER" if channel>=2 else "REPLACE"

layer("base",1,1,scene.frame_end)
for channel,track in enumerate(tracks,2):
    start=1
    for e in track["exposures"]:
        if e["asset"] is not None:
            layer(e["asset"],channel,start,e["hold"])
        start+=e["hold"]
    if start!=scene.frame_end+1:
        raise ValueError("Bad duration")
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(target))
