"""the furnished home as one shape for looking through, and its light copy; used by hd_tint.py and hd_spots.py"""
import bpy, json, numpy as np
from mathutils import bvhtree
def shape():
    """everything in the home as one shape, fast to look through"""
    sc = bpy.context.scene; X, Y, m = [], [], 0
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or not len(o.data.polygons): continue
        [setattr(q, 'levels', min(1, q.levels)) for q in o.modifiers if q.type == 'SUBSURF']
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or not len(o.data.polygons): continue
        a = o.evaluated_get(dg).data; a.calc_loop_triangles(); v = np.empty(len(a.vertices)*3); a.vertices.foreach_get('co', v); t = np.empty(len(a.loop_triangles)*3, 'i4'); a.loop_triangles.foreach_get('vertices', t); M = np.array(o.matrix_world); X.append(v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]); Y.append(t.reshape(-1, 3)+m); m += len(a.vertices)
    Y = np.concatenate(Y); print('triangles', len(Y), flush=True); return bvhtree.BVHTree.FromPolygons(np.concatenate(X).tolist(), Y.tolist(), all_triangles=True)
def copy(prox):
    J = json.load(open(prox+'.json')); n = J['n']; B = open(prox+'.bin', 'rb').read()[:n*8+J['t']*12]; lo, hi = np.array(J['lo']), np.array(J['hi']); return J, B, lo+(hi-lo)*np.frombuffer(B, '<u2', n*4).reshape(-1, 4)[:, :3]/65535, np.frombuffer(B, '<u4', offset=n*8).reshape(-1, 3)
