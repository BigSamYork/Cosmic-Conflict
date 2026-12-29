"""Rebuild the two Sol inserts in Blender 5.3 using a moving, single-piece trunk."""
import sys
from pathlib import Path
import json
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from trunk_motion import COUNTS, FPS, surface, quads


def build(old,folder):
    bpy.ops.wm.open_mainfile(filepath=str(old))
    sc=bpy.context.scene
    assert {'Ivory','Ivory.001','Trunk','Heavy brow'} <= set(sc.objects.keys())
    material=sc.objects['Trunk'].data.materials[0]
    groove=sc.objects['Bead.027'].data.materials[0]
    old_parts=[sc.objects[k] for k in ['Trunk','Globe.031']+[f'Bead.{i:03d}' for i in range(19,40)]]
    assert all(abs(o.location.x)<.32 and abs(o.location.y)<.53 for o in old_parts)
    for ob in old_parts:bpy.data.objects.remove(ob,do_unlink=True)
    mesh=bpy.data.meshes.new('Continuous folds')
    mesh.from_pydata(surface('C1',0).reshape(-1,3).tolist(),[],quads())
    mesh.materials.append(material);mesh.materials.append(groove)
    for f in mesh.polygons:
        f.use_smooth=True
        row=f.index//32
        f.material_index=int(row>=99 or (row>=9 and row<95 and row%5==2))
    ob=bpy.data.objects.new('Sol | muscular trunk',mesh);sc.collection.objects.link(ob)
    ob.shape_key_add(name='Neutral')
    start=1
    bounds=[]
    sc.render.fps=FPS
    sc.frame_start=1;sc.frame_end=sum(COUNTS.values())
    for shot,count in COUNTS.items():
        sc.timeline_markers.new(shot+' | '+('Memory' if shot=='C1' else 'Tuesday'),frame=start)
        for j in range(count):
            points=surface(shot,j/FPS)
            key=ob.shape_key_add(name=f'{shot}-{j:03}',from_mix=False)
            key.data.foreach_set('co',points.astype('f4').ravel())
            for k,value in [(-1,0.),(0,1.),(1,0.)]:
                key.value=value
                key.keyframe_insert(data_path='value',frame=start+j+k)
            for p in points[::6,::8].reshape(-1,3):
                uv=world_to_camera_view(sc,sc.camera,Vector(p))
                bounds.append((uv.x,uv.y))
        start+=count
    lo,hi=np.min(bounds,axis=0),np.max(bounds,axis=0)
    print('Normalised bounds:',lo,hi,flush=True)
    assert lo[0]>.20 and hi[0]<.80 and lo[1]>0
    r=sc.render
    r.resolution_percentage=100
    r.use_persistent_data=True
    r.use_border=True;r.use_crop_to_border=True
    r.border_min_x=.25;r.border_max_x=.75
    r.border_min_y=0.;r.border_max_y=.75
    r.image_settings.compression=18
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    r.threads_mode='FIXED';r.threads=3
    r.filepath='//frames/sol_'
    sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Sol_motion.blend'),compress=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    folder=Path(args[0]).resolve(); folder.mkdir(parents=True,exist_ok=True)
    frames=folder/'frames';frames.mkdir(exist_ok=True)
    if args[1]=='build':
        build(Path(args[2]).resolve(),folder)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(folder/'Sol_motion.blend'))
    sc=bpy.context.scene
    bones=[sc.objects['Ivory'],sc.objects['Ivory.001']]
    bind=[o.matrix_world.copy() for o in bones]
    for j in ([1,36,139] if args[1]=='build' else range(int(args[1]),int(args[2])+1)):
        dst=frames/f'sol_{j:04d}.png'
        if dst.exists() and dst.stat().st_size>4000:continue
        sc.frame_set(j)
        assert all(o.matrix_world==base for o,base in zip(bones,bind))
        sc.render.filepath=str(dst)
        now=time.monotonic()
        bpy.ops.render.render(write_still=True)
        print('POSE',j,'seconds',round(time.monotonic()-now,2),'bytes',dst.stat().st_size,flush=True)
