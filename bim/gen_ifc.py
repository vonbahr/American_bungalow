#!/usr/bin/env python3
"""American Bungalow -> IFC4 (SPF) generator. Zero dependencies.
Geometry extracted from github.com/vonbahr/American_bungalow app.js.
Parametric roof pitch and fixed eave height (5.7/6.0/6.6).
Usage: python3 gen_ifc.py [pitch_deg] [out.ifc] [eave_height_m]"""
import sys, math, json

PITCH = float(sys.argv[1]) if len(sys.argv) > 1 else 22.0
OUT = sys.argv[2] if len(sys.argv) > 2 else "american_bungalow.ifc"
EAVE = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0  # fast takfotshojd: 5.7 / 6.0 / 6.6

B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
def guid(n):
    s = ""
    for _ in range(22):
        s = B64[n & 0x3F] + s
        n >>= 6
    return s

class E:
    def __init__(self):
        self.lines, self.n, self.g = [], 0, 0
    def add(self, et, *args):
        self.n += 1
        out = []
        for a in args:
            if isinstance(a, list):
                out.append("(" + ",".join(self.f(x) for x in a) + ")")
            else:
                out.append(self.f(a))
        self.lines.append(f"#{self.n}={et}({','.join(out)});")
        return f"#{self.n}"
    def f(self, a):
        if isinstance(a, bool): return ".T." if a else ".F."
        if isinstance(a, float): return str(int(a)) if a == int(a) else f"{a:.6f}"
        if isinstance(a, str): return a if a.startswith(".") or a.startswith("#") or a.startswith("$") else f"'{a}'"
        return str(a)
    def ng(self):
        self.g += 1
        return guid(self.g * 991 + 424242)
    def save(self, path):
        hdr = ["ISO-10303-21;", "HEADER;",
               "FILE_DESCRIPTION(('ViewDefinition [ReferenceView_V1.2]'),'2;1');",
               f"FILE_NAME('{path}','2026-12-03',('V. Carlsen'),('vonbahr'),'bungalow_bim','bungalow_bim','');",
               "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
        open(path, "w").write("\n".join(hdr + self.lines + ["ENDSEC;", "END-ISO-10303-21;"]))

e = E()
def pt(x, y, z=0.0): return e.add("IFCCARTESIANPOINT", [x, y, z])
def d3(x, y, z): return e.add("IFCDIRECTION", [x, y, z])
def place(o, ax=None, rd=None):
    a = [o] + ([ax] if ax else []) + ([rd] if rd else [])
    return e.add("IFCAXIS2PLACEMENT3D", *a)
def lp(parent, p): return e.add("IFCLOCALPLACEMENT", parent, p)

# ---------- header ----------
person = e.add("IFCPERSON", "$", "Carlsen", "$", "$", "$", "$", "$")
org = e.add("IFCORGANIZATION", "$", "vonbahr", "$", "$")
porg = e.add("IFCPERSONANDORGANIZATION", person, org, "$")
app = e.add("IFCAPPLICATION", org, "1.0", "bungalow_bim", "BUNG1")
oh = e.add("IFCOWNERHISTORY", porg, app, "$", "$", "$", "$", 1)
ua = e.add("IFCUNITASSIGNMENT", [
    e.add("IFCSIUNIT", "*", ".LENGTHUNIT.", "$", ".METRE."),
    e.add("IFCSIUNIT", "*", ".AREAUNIT.", "$", ".SQUAREMETRE."),
    e.add("IFCSIUNIT", "*", ".VOLUMEUNIT.", "$", ".CUBICMETRE."),
    e.add("IFCSIUNIT", "*", ".PLANEANGLEUNIT.", "$", ".RADIAN.")])
world = place(pt(0, 0, 0), d3(0, 0, 1), d3(1, 0, 0))
ctx = e.add("IFCGEOMETRICREPRESENTATIONCONTEXT", "$", "Model", 3, world, 0.00001, d3(0, 0, 1))
body = e.add("IFCGEOMETRICREPRESENTATIONSUBCONTEXT", "Body", "Model", "*", "*", ".", ".", "$", ctx, "*", "$")

project = e.add("IFCPROJECT", e.ng(), oh, "American Bungalow", "8x8 bungalow IFC4 parametric roof", "$", "$", ua, [ctx])
lp_site = lp("$", place(pt(0, 0, 0), d3(0, 0, 1), d3(1, 0, 0)))
site = e.add("IFCSITE", e.ng(), oh, "Site", "$", "$", lp_site, "$", "Tomt", ".ELEMENT.", "*", "*", 0.0, "$", "$")
lp_bld = lp(lp_site, place(pt(0, 0, 0), d3(0, 0, 1), d3(1, 0, 0)))
bldg = e.add("IFCBUILDING", e.ng(), oh, "Bungalow", "$", "$", lp_bld, "$", "American Bungalow", ".ELEMENT.", 0.0, 0.0, "$")
lp_g = lp(lp_bld, place(pt(0, 0, 0), d3(0, 0, 1), d3(1, 0, 0)))
lp_u = lp(lp_bld, place(pt(0, 0, 3.0), d3(0, 0, 1), d3(1, 0, 0)))
st_g = e.add("IFCBUILDINGSTOREY", e.ng(), oh, "Entreplan", "$", "$", lp_g, "$", "Ground floor", ".ELEMENT.", 0.0)
st_u = e.add("IFCBUILDINGSTOREY", e.ng(), oh, "Ovre plan", "$", "$", lp_u, "$", "Upper floor", ".ELEMENT.", 3.0)
e.add("IFCRELAGGREGATES", e.ng(), oh, "P-S", "$", project, [site])
e.add("IFCRELAGGREGATES", e.ng(), oh, "S-B", "$", site, [bldg])
e.add("IFCRELAGGREGATES", e.ng(), oh, "B-St", "$", bldg, [st_g, st_u])

# ---------- geometry helpers ----------
def poly(pts):
    cps = [pt(x, y) for x, y in pts]
    pl = e.add("IFCPOLYLINE", cps + [cps[0]])
    return e.add("IFCARBITRARYCLOSEDPROFILEDEF", ".AREA.", pl)

def solid(profile, pos, depth):
    return e.add("IFCEXTRUDEDAREASOLID", profile, pos, d3(0, 0, 1), depth)

def slab_at(name, parent, pts, depth, zbase, ptype):
    s = solid(poly(pts), place(pt(0, 0, 0), d3(0, 0, 1)), depth)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(parent, place(pt(0, 0, zbase), d3(0, 0, 1), d3(1, 0, 0)))
    return e.add("IFCSLAB", e.ng(), oh, name, "$", "$", elp, pds, "$", ptype)

def wall(name, parent, origin, profile_pts, depth, axis, refdir):
    s = solid(poly(profile_pts), place(pt(0, 0, 0), d3(0, 0, 1)), depth)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(parent, place(origin, axis, refdir))
    return e.add("IFCWALL", e.ng(), oh, name, "$", "$", elp, pds, "$", ".SOLIDWALL.")

def roof_plane(name, origin, axis, refdir, pts, depth):
    s = solid(poly(pts), place(pt(0, 0, 0), d3(0, 0, 1)), depth)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(lp_u, place(origin, axis, refdir))
    return e.add("IFCSLAB", e.ng(), oh, name, "$", "$", elp, pds, "$", ".ROOF.")

def window(name, parent, origin, axis, refdir, u0, v0, u1, v1, depth, flip=False):
    pts = [(u0, -v0), (u1, -v0), (u1, -v1), (u0, -v1)] if flip else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    h, w = round(v1 - v0, 3), round(u1 - u0, 3)
    s = solid(poly(pts), place(pt(0, 0, 0), d3(0, 0, 1)), depth)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(parent, place(origin, axis, refdir))
    return e.add("IFCWINDOW", e.ng(), oh, name, "$", "$", elp, pds, "$", h, w, ".WINDOW.", ".SINGLE_PANEL.")

def space(name, parent, x, y, w_, h_, zbase):
    s = solid(poly([(x, y), (x + w_, y), (x + w_, y + h_), (x, y + h_)]), place(pt(0, 0, 0), d3(0, 0, 1)), 2.75)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(parent, place(pt(0, 0, zbase), d3(0, 0, 1), d3(1, 0, 0)))
    return e.add("IFCSPACE", e.ng(), oh, name, "$", "$", elp, pds, name, ".ELEMENT.", 0.0, ".NOTDEFINED.")

def core_walls(parent, zbase, tag):
    h = 2.8
    els = []
    els.append(wall(f"Karnvag y=3 {tag}", parent, pt(2.75, 2.94, zbase),
                    [(0, 0), (2.5, 0), (2.5, h), (0, h)], 0.12, d3(0, 1, 0), d3(1, 0, 0)))
    els.append(wall(f"Karnvag x=2.75 {tag}", parent, pt(2.69, 3, zbase),
                    [(0, 0), (5, 0), (5, h), (0, h)], 0.12, d3(1, 0, 0), d3(0, 1, 0)))
    els.append(wall(f"Karnvag x=5.25 {tag}", parent, pt(5.19, 3, zbase),
                    [(0, 0), (5, 0), (5, h), (0, h)], 0.12, d3(1, 0, 0), d3(0, 1, 0)))
    els.append(wall(f"Badrumsvag x=5.5 {tag}", parent, pt(5.44, 0, zbase),
                    [(0, 0), (3, 0), (3, h), (0, h)], 0.12, d3(1, 0, 0), d3(0, 1, 0)))
    return els

p = math.radians(PITCH)
tp = math.tan(p)
zr = EAVE + 4 * tp
ze = EAVE - 0.5 * tp
L = 4.5 / math.cos(p)
T = 0.3

ground_elems, upper_elems, spaces_g, spaces_u = [], [], [], []

# ---------- slabs ----------
ground_elems.append(slab_at("Platta pa mark", lp_g, [(-0.1, -0.1), (8.1, -0.1), (8.1, 8.1), (-0.1, 8.1)], 0.25, -0.25, ".BASESLAB."))
ground_elems.append(slab_at("Mellanbjalklag", lp_g, [(0, 0), (8, 0), (8, 8), (0, 8)], 0.2, 2.8, ".FLOOR."))

# ---------- exterior walls ----------
gable_pts = [(0, 0), (8, 0), (8, -EAVE), (4, -zr), (0, -EAVE)]
ground_elems.append(wall("Gavelval vag (baksida)", lp_g, pt(0, 0, 0), gable_pts, T, d3(0, 1, 0), d3(1, 0, 0)))
ground_elems.append(wall("Gavelval vag (framsida)", lp_g, pt(0, 7.7, 0), gable_pts, T, d3(0, 1, 0), d3(1, 0, 0)))
side_pts = [(0, 0), (8, 0), (8, EAVE), (0, EAVE)]
ground_elems.append(wall("Langside vag (x0)", lp_g, pt(0, 0, 0), side_pts, T, d3(1, 0, 0), d3(0, 1, 0)))
ground_elems.append(wall("Langside vag (x8)", lp_g, pt(7.7, 0, 0), side_pts, T, d3(1, 0, 0), d3(0, 1, 0)))

# ---------- interior core ----------
ground_elems += core_walls(lp_g, 0.0, "ent")
upper_elems += core_walls(lp_u, 0.0, "up")

# ---------- roof ----------
nl = (-math.sin(p), 0, math.cos(p)); dl = (math.cos(p), 0, math.sin(p))
nr = (math.sin(p), 0, math.cos(p));  dr = (-math.cos(p), 0, math.sin(p))
upper_elems.append(roof_plane("Takplan vanster", pt(-0.5, -0.5, ze), d3(*nl), d3(*dl),
                              [(0, 0), (L, 0), (L, 9), (0, 9)], 0.22))
upper_elems.append(roof_plane("Takplan hoger", pt(8.5, 8.5, ze), d3(*nr), d3(*dr),
                              [(0, 0), (L, 0), (L, -9), (0, -9)], 0.22))

# ---------- veranda ----------
ground_elems.append(slab_at("Verandadack", lp_g, [(-0.5, 8), (8.5, 8), (8.5, 10), (-0.5, 10)], 0.2, 0.1, ".FLOOR."))
nv = (0, 0.5 / 1.3, 1.2 / 1.3)
dv = (0, 1.2 / 1.3, -0.5 / 1.3)
upper_elems.append(roof_plane("Verandatak", pt(8.5, 8, 3.9), d3(*nv), d3(*dv),
                              [(0, 0), (1.3, 0), (1.3, -9), (0, -9)], 0.12))
for cx in [0, 2.7, 5.3, 8]:
    s = solid(poly([(-0.075, -0.075), (0.075, -0.075), (0.075, 0.075), (-0.075, 0.075)]),
              place(pt(0, 0, 0), d3(0, 0, 1)), 3.1)
    rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [s])
    pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
    elp = lp(lp_g, place(pt(cx, 9.85, 0.3), d3(0, 0, 1), d3(1, 0, 0)))
    ground_elems.append(e.add("IFCCOLUMN", e.ng(), oh, f"Verandakolonn x={cx}", "$", "$", elp, pds, "$", ".COLUMN."))

# ---------- stair ----------
step_solids = []
risers, tread, run_y0 = 17, 0.27, 3.3
for i in range(risers):
    zt = (i + 1) * 3.0 / risers
    step_solids.append(solid(poly([(4.2, run_y0 + i * tread), (5.2, run_y0 + i * tread),
                                   (5.2, run_y0 + (i + 1) * tread), (4.2, run_y0 + (i + 1) * tread)]),
                             place(pt(0, 0, 0), d3(0, 0, 1)), zt))
rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", step_solids)
pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
elp = lp(lp_g, place(pt(0, 0, 0), d3(0, 0, 1), d3(1, 0, 0)))
ground_elems.append(e.add("IFCSTAIR", e.ng(), oh, "Trappa", "$", "$", elp, pds, "$", ".STRAIGHT_RUN_STAIR."))

# ---------- windows & door ----------
fwin_u = [(1, 3.7, 2.4, 5.5), (3.3, 3.7, 4.7, 5.5), (5.6, 3.7, 7, 5.5)]
fwin_l = [(1, 1, 2.5, 2.5), (5.5, 1, 7, 2.5)]
bwin_u = [(1.5, 3.7, 3, 5.5), (5, 3.7, 6.5, 5.5)]
bwin_l = [(1.5, 1, 3, 2.5), (5, 1, 6.5, 2.5)]
swin_u = [(1.5, 3.7, 2.9, 5.2), (5.1, 3.7, 6.5, 5.2)]
swin_l = [(1.5, 1, 2.9, 2.4), (5.1, 1, 6.5, 2.4)]

for w in fwin_u:
    upper_elems.append(window(f"Fonster front u {w[0]}", lp_u, pt(w[0], 7.94, 0), d3(0, 1, 0), d3(1, 0, 0), *w, 0.12))
for w in fwin_l:
    ground_elems.append(window(f"Fonster front l {w[0]}", lp_g, pt(w[0], 7.94, 0), d3(0, 1, 0), d3(1, 0, 0), *w, 0.12))
for w in bwin_u:
    upper_elems.append(window(f"Fonster back u {w[0]}", lp_u, pt(w[0], 0, 0), d3(0, 1, 0), d3(1, 0, 0), *w, 0.12, flip=True))
for w in bwin_l:
    ground_elems.append(window(f"Fonster back l {w[0]}", lp_g, pt(w[0], 0, 0), d3(0, 1, 0), d3(1, 0, 0), *w, 0.12, flip=True))
for w in swin_u:
    upper_elems.append(window(f"Fonster x0 u {w[0]}", lp_u, pt(0, w[0], 0), d3(1, 0, 0), d3(0, 1, 0), *w, 0.12))
    upper_elems.append(window(f"Fonster x8 u {w[0]}", lp_u, pt(7.88, w[0], 0), d3(1, 0, 0), d3(0, 1, 0), *w, 0.12))
for w in swin_l:
    ground_elems.append(window(f"Fonster x0 l {w[0]}", lp_g, pt(0, w[0], 0), d3(1, 0, 0), d3(0, 1, 0), *w, 0.12))
    ground_elems.append(window(f"Fonster x8 l {w[0]}", lp_g, pt(7.88, w[0], 0), d3(1, 0, 0), d3(0, 1, 0), *w, 0.12))
if 4 * tp + EAVE >= 8.3:
    for nm, yy in [("Gavelfonster fram", 7.7), ("Gavelfonster bak", 0)]:
        upper_elems.append(window(nm, lp_u, pt(3, yy, 0), d3(0, 1, 0), d3(1, 0, 0), 3, 6.7, 5, 7.6, 0.12))

ds = solid(poly([(3.2, 0.3), (4.8, 0.3), (4.8, 2.4), (3.2, 2.4)]), place(pt(0, 0, 0), d3(0, 0, 1)), 0.1)
rep = e.add("IFCSHAPEREPRESENTATION", body, "Body", "SweptSolid", [ds])
pds = e.add("IFCPRODUCTDEFINITIONSHAPE", [rep])
elp = lp(lp_g, place(pt(0, 7.9, 0), d3(0, 1, 0), d3(1, 0, 0)))
ground_elems.append(e.add("IFCDOOR", e.ng(), oh, "Entredor med sidoljus", "$", "$", elp, pds, "$", 2.1, 1.6, ".DOOR.", ".SINGLE_SWING_LEFT.", ".SINGLE_PANEL."))

# ---------- spaces ----------
plan_g = [(0, 0, 5.5, 3, "Kok/matsal"), (5.5, 0, 2.5, 3, "Tvatt/WC"), (0, 3, 2.75, 5, "Vardagsrum"),
          (2.75, 3, 2.5, 2.5, "Trappa"), (2.75, 5.5, 2.5, 2.5, "Entre"), (5.25, 3, 2.75, 5, "Allrum")]
plan_u = [(0, 0, 5.5, 3, "Sovrum"), (5.5, 0, 2.5, 3, "Badrum"), (0, 3, 2.75, 5, "Barnrum"),
          (2.75, 3, 2.5, 5, "Ljusschakt"), (5.25, 3, 2.75, 5, "Barnrum")]
for r in plan_g: spaces_g.append(space(r[4], lp_g, *r[:4], 0.0))
for r in plan_u: spaces_u.append(space(r[4], lp_u, *r[:4], 0.0))

e.add("IFCRELAGGREGATES", e.ng(), oh, "Spaces G", "$", st_g, spaces_g)
e.add("IFCRELAGGREGATES", e.ng(), oh, "Spaces U", "$", st_u, spaces_u)
e.add("IFCRELCONTAINEDINSPATIALSTRUCTURE", e.ng(), oh, "G", "$", ground_elems, st_g)
e.add("IFCRELCONTAINEDINSPATIALSTRUCTURE", e.ng(), oh, "U", "$", upper_elems, st_u)

e.save(OUT)

# ---------- quantities ----------
gable_each = 0.5 * 8 * 4 * tp
win_area = sum((w[2]-w[0])*(w[3]-w[1]) for w in fwin_u + fwin_l + bwin_u + bwin_l + swin_u + swin_l)
n_win = len(fwin_u + fwin_l + bwin_u + bwin_l + swin_u + swin_l) + (2 if 4*tp + EAVE >= 8.3 else 0)
q = {
    "pitch_deg": PITCH, "eave_height_set": EAVE, "ridge_height_m": round(zr, 3), "eave_height_m": round(ze, 3),
    "footprint_m2": 64, "boa_m2": 110, "bta_m2": 128,
    "ext_wall_gross_m2": round(4 * 8 * EAVE + 2 * gable_each, 2),
    "gable_triangle_area_each_m2": round(gable_each, 2),
    "roof_area_m2": round(2 * L * 9, 2),
    "window_count": n_win, "window_area_m2": round(win_area, 2),
    "door_count": 1, "door_area_m2": 1.6 * 2.1,
    "veranda_deck_m2": 18.0, "veranda_roof_m2": round(1.3 * 9, 2),
    "stair_steps": 17, "storey_height_m": 3.0,
    "ground_slab_m3": round(8.2 * 8.2 * 0.25, 2),
    "intermediate_slab_m3": round(64 * 0.2, 2),
}
open(OUT.replace(".ifc", "_quantities.json"), "w").write(json.dumps(q, indent=2))
print(f"OK: {OUT}, {e.n} entities, eave {EAVE} m, ridge {round(zr,2)} m")
