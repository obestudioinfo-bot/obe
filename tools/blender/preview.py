"""Contact sheet of the modelled pieces. usage: preview.py out.png name ..."""
import bpy, sys, pickle, os, math, numpy as np
from mathutils import Vector
ROOT = os.path.abspath(__file__+'/../../..'); out, *names = sys.argv[1:]
C = dict(up=(.62,.53,.43), cush0=(.13,.14,.07), cush1=(.36,.17,.06), cush2=(.6,.5,.38), wood=(.17,.08,.04), metal=(.02,.02,.02), dark=(.02,.02,.02), lin=(.8,.77,.72), duvet=(.78,.74,.67), throw=(.13,.14,.07), leaf=(.05,.13,.03), stem=(.12,.1,.04), pot=(.5,.46,.4), soil=(.03,.02,.01), dry=(.6,.45,.28), wax=(.8,.75,.65), glow=(1,.6,.2), paper=(.7,.65,.6), towel=(.8,.76,.7), cer=(.85,.85,.83), cane=(.4,.25,.1))
def build(name, x, y, lod='hi'):
    for m, (p, n, u, i) in pickle.load(open(f'{ROOT}/.cache/props/{name}.pkl', 'rb'))[lod].items():
        me = bpy.data.meshes.new(m); v = np.c_[p[:, 0]+x, -p[:, 2]+y, p[:, 1]]; me.from_pydata(v.tolist(), [], i.reshape(-1, 3).tolist()); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update(); me.validate(); o = bpy.data.objects.new(m, me); bpy.context.collection.objects.link(o)
        k = bpy.data.materials.get(m) or bpy.data.materials.new(m); k.use_nodes = True; b = k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*C.get(m, (.5,.5,.5)), 1); b.inputs['Roughness'].default_value = .3 if m in ('cer', 'metal') else .85; me.materials.append(k)
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); n = len(names); cols = 4 if n > 4 else n; rows = -(-n//cols)
    for i, a in enumerate(names): a, _, l = a.partition('@'); build(a, (i % cols-(cols-1)/2)*2.3, -(i//cols)*2.6, l or 'hi')
    bpy.ops.mesh.primitive_plane_add(size=60); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 16; s.cycles.use_denoising = True; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .8, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    l = bpy.data.lights.new('l', 'AREA'); l.energy = 900; l.size = 4; lo = bpy.data.objects.new('l', l); lo.location = (-4, -5, 6); bpy.context.collection.objects.link(lo); lo.rotation_euler = (Vector((0, -1, 0))-lo.location).to_track_quat('-Z', 'Y').to_euler()
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co); s.camera = co; t = Vector((0, -(rows-1)*1.3, .35)); co.location = t+Vector((0, -7.5-rows*1.2, 4.4+rows*.9)); co.rotation_euler = (t-co.location).to_track_quat('-Z', 'Y').to_euler(); c.lens = 36/(cols*2.3+.2)*(co.location-t).length*1.05; s.render.resolution_x = 1600; s.render.resolution_y = int(1600*min(1, rows*.24+.12)); s.render.filepath = out; bpy.ops.render.render(write_still=True)
