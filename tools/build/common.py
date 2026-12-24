import json, os, numpy as np
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PLAN = json.load(open(ROOT+'/data/plan.json')); BAL = json.load(open(ROOT+'/data/balcony.json'))
FH, SLAB, PODIUM = 2.95, .2, 9.6            # storey height, slab, podium deck level (= 3rd floor)
FIRST, LAST = 3, 18; NF = LAST-FIRST+1; ROOF = PODIUM+NF*FH
VARIANT = {3: 'podium', 8: 'refuge', 13: 'refuge', 18: 'top'}
def clean(g, t=.04):
    """remove hatch stair-steps and hairlines"""
    g = g.buffer(t, join_style=2).buffer(-2*t, join_style=2).buffer(t, join_style=2).simplify(.02)
    return unary_union([p for p in getattr(g, 'geoms', [g]) if p.area > .02])
G = lambda R: unary_union([Polygon(r['o'], r['h']).buffer(0) for r in R])
class Floor:
    def __init__(s, name):
        d = s.d = PLAN[name]; s.name = name; W = G(d['walls']); s.win = d['windows']
        slab = G(d['slab'])
        if name == 'podium':     # drop the landscape kerbs drawn on the wall layer
            keep = box(1.0,-40,19,40).union(box(-19,-39,19,-19.2)).union(box(-19,26.2,19,40)).union(box(.0,-13,3,12))
            W = unary_union([p for p in W.geoms if p.within(keep)]); slab = unary_union([slab.intersection(keep), box(.5,-13,8,12)])
            s.win = [w for w in s.win if keep.contains(Point(w[0], w[1]))]
        s.walls = W = W.simplify(.012); s.slab = clean(slab); s.winp = unary_union([box(*w) for w in s.win])
        s.rooms = [(u, r['t'], G(r['p'])) for u in d['units'] for r in u['rooms']]
        s.doors = d['doors'] if name != 'podium' else [o for o in d['doors'] if keep.contains(Point(*o['h']))]
        s.gaps = [LineString([o['h'], o['e']]).buffer(.1, cap_style=3) for o in s.doors]
        s.units = unary_union([r[2] for r in s.rooms])
        B = box(-22,-42,22,42); free = B.difference(unary_union([W.buffer(.005), s.winp.buffer(.03, join_style=2), s.units, *s.gaps]))
        s.out = unary_union([p for p in free.geoms if p.distance(B.exterior) < .1]).simplify(.01)
