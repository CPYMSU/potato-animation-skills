"""blender -b --factory-startup --python-exit-code 1 -P previs.py -- film.json layout output.blend"""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cels import layout_spec

src,key,target=sys.argv[sys.argv.index("--")+1:]
out=Path(target).resolve()
if out.exists() or out.suffix != ".blend" or not bpy.app.background:
    raise ValueError("Use a new .blend path in background mode")
cfg=json.loads(Path(src).read_text(encoding="utf8"))
spec=layout_spec(cfg,key)
w,h=cfg["size"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.resolution_x=w
scene.render.resolution_y=h
scene.render.resolution_percentage=100
scene.render.fps=cfg["fps"]
bpy.ops.object.camera_add(location=(0,0,0))
cam=scene.camera=bpy.context.object
cam.data.sensor_fit="HORIZONTAL"
cam.data.sensor_width=36
cam.data.lens=spec["lens_mm"]
cam.data.shift_y=(spec["horizon"]-h/2)/w
cam.data.clip_end=100000
f=w*cam.data.lens/36
for obj in spec.get("blocks",[]):
    x,y=spec["anchors"][obj["foot"]]
    scale=1.6/(y-spec["horizon"])
    depth=f*scale
    xworld=(x-w/2)*scale
    height=obj["height"]*scale
    bpy.ops.mesh.primitive_cube_add(size=1,location=(xworld,-1.6+height/2,-depth))
    block=bpy.context.object
    block.name=obj["foot"]
    block.dimensions=(obj["width"]*scale,height,0.01)
    bpy.context.view_layer.update()
    foot=world_to_camera_view(scene,cam,Vector((xworld,-1.6,-depth)))
    if max(abs(foot.x*w-x),abs((1-foot.y)*h-y))>0.1:
        raise ValueError("Projected foot differs from layout")
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-1.61,-50))
bpy.context.object.dimensions=(150,.02,100)
bpy.context.object.name="Ground"
bpy.ops.wm.save_as_mainfile(filepath=str(out))
