# Builds the task world (v6): a dark blue dusk over pale glowing sand, one colossal bare trunk whose limbs are
# grown in code from the user's GitHub repos (16 sockets), and one hooded figure (copied in code, one per finished task).
# Run: blender -b --factory-startup -P build_world.py
# Writes world.glb, world.blend and preview renders next to this file.
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise

OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
V = Vector

# ---------- materials: colour lives in the vertices, so the file needs no textures ----------
def mat(name, rough=0.8, glow=0.0, glow_col=None, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
    nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if glow:
        if glow_col: p.inputs['Emission Color'].default_value = glow_col
        else: nt.links.new(a.outputs['Color'], p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = glow
    return m

M_SAND = mat('Sand', rough=0.92, glow=1.3)          # the sand gives off its own pale light
M_BARK = mat('Bark', rough=0.75)
M_LIGHT = mat('Glow', rough=0.3, glow=6.0)            # the small drifting lights
M_VEINS = mat('Veins', rough=0.3, glow=9.0)          # neon light in the wood, the roots, the sand and the air
M_FAR = mat('Far', rough=1.0)                           # the dark horizon
M_CORONA = bpy.data.materials.new('Corona'); M_CORONA.use_nodes = True   # adds light and hides nothing behind it
_n = M_CORONA.node_tree; _n.nodes.clear(); _o = _n.nodes.new('ShaderNodeOutputMaterial'); _vc = _n.nodes.new('ShaderNodeVertexColor'); _vc.layer_name = 'Col'
_e = _n.nodes.new('ShaderNodeEmission'); _e.inputs['Strength'].default_value = 6.0; _tr = _n.nodes.new('ShaderNodeBsdfTransparent'); _ad = _n.nodes.new('ShaderNodeAddShader')
_n.links.new(_vc.outputs['Color'], _e.inputs['Color']); _n.links.new(_e.outputs[0], _ad.inputs[0]); _n.links.new(_tr.outputs[0], _ad.inputs[1]); _n.links.new(_ad.outputs[0], _o.inputs[0])
try: M_CORONA.surface_render_method = 'BLENDED'
except Exception: M_CORONA.blend_method = 'BLEND'
M_SUN = mat('Sun', glow=14.0)
M_HALO = mat('Halo', glow=2.5)
M_SKY = mat('Sky', rough=1.0, glow=1.0); M_SKY.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
M_STARS = mat('Stars', glow=9.0)
M_ROBE = mat('Robe', rough=0.85)
M_CORE = mat('Core', glow=5.0)                         # the small light each figure carries

def build(name, bm, mats, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if 'Col' in me.color_attributes:   # mark the colours active, or the exporter leaves them out
        me.color_attributes.active_color = me.color_attributes['Col']; me.color_attributes.render_color_index = me.color_attributes.active_color_index
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = smooth
    return o

def colour(bm, fn, only=None):
    lay = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    for f in bm.faces:
        if only is not None and f.material_index != only: continue
        for l in f.loops: l[lay] = fn(l.vert)

# ---------- ground: wind-carved dunes, fine ripples close to the tree, calmer variety further out ----------
import numpy as np
R = 320.0
WIND = V((0.93, 0.36, 0)).normalized()
def height(x, y):
    d = math.hypot(x, y)
    calm = min(1.0, max(0.0, (d - 20) / 50))
    big = noise.noise(V((x * 0.009, y * 0.009, 0.5))) * 6.0
    # sharp crests: a ridged pattern stretched across the wind, with a long gentle windward side
    w = x * WIND.x + y * WIND.y; c = -x * WIND.y + y * WIND.x
    ridge = 1 - abs(noise.noise(V((w * 0.016, c * 0.006, 2.2))))
    crest = ridge ** 4 * (3.5 + 2.5 * noise.noise(V((x * 0.004, y * 0.004, 9))))
    small = noise.noise(V((x * 0.04, y * 0.04, 3.1))) * 0.3   # calm, clean dunes
    return (big + crest + small) * calm - max(0.0, d - 230) * 0.12   # the far edge sinks below the horizon

def ripple(x, y):
    """Wind ripples: close-set and crisp near the tree, longer and softer out on the dunes."""
    d = math.hypot(x, y); near = math.exp(-d / 45)
    w = noise.noise(V((x * 0.04, y * 0.04, 7))) * 4.0
    fine = 0.5 + 0.5 * math.sin((x * WIND.x + y * WIND.y) * 1.6 + w * 1.4)
    long = 0.5 + 0.5 * math.sin((x * WIND.x + y * WIND.y) * 0.55 + w)
    return fine * near + long * (1 - near), near

bm = bmesh.new(); rings, segs = 160, 250; grid = []
for i in range(rings + 1):
    r = R * (i / rings) ** 1.8; row = []
    for j in range(segs if i else 1):
        a = j / segs * math.tau + (i % 2) * math.pi / segs; x, y = r * math.cos(a), r * math.sin(a)
        rp, near = ripple(x, y)
        row.append(bm.verts.new((x, y, height(x, y) + (0.06 + 0.08 * (1 - near)) * rp)))
    grid.append(row)
for i in range(rings):
    A, B = grid[i], grid[i + 1]
    for j in range(segs):
        if i == 0: bm.faces.new((A[0], B[j], B[(j + 1) % segs]))
        else: bm.faces.new((A[j], B[j], B[(j + 1) % segs], A[(j + 1) % segs]))
def sand_col(v):
    x, y, z = v.co; d = math.hypot(x, y)
    near = math.exp(-d / 55)                        # pale and bright round the tree
    rp, _ = ripple(x, y)
    e = 0.8; slope = (height(x + WIND.x * e, y + WIND.y * e) - height(x - WIND.x * e, y - WIND.y * e)) / (2 * e)
    lee = max(0.0, min(1.0, -slope * 1.6))           # the sheltered side of each crest falls into shadow
    lit = max(0.0, min(1.0, slope * 2.2))            # the windward face catches light
    mottle = 0.85 + 0.3 * noise.noise(V((x * 0.07, y * 0.07, 11)))
    k = (0.04 + 0.42 * near ** 1.2 + 0.06 * lit) * (0.9 + 0.1 * mottle) * (1 - 0.35 * lee)
    c = V((0.56, 0.69, 1.0)) * k + V((0.75, 0.88, 1.0)) * (rp ** 6) * (0.05 + 0.18 * near)
    return (*c, 1)
colour(bm, sand_col)
uv = bm.loops.layers.uv.new('UVMap')   # the grain texture repeats every 5 m
for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 5, l.vert.co.y / 5)
sand = build('Sand', bm, [M_SAND])

def save_img(name, px, srgb):
    n = px.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False); img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    img.pixels.foreach_set(np.dstack((px, np.ones((n, n)))).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(OUT, name + '.png'); img.file_format = 'PNG'; img.save(); img.pack(); return img

def to_normal(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack((-gx, -gy, np.ones_like(h))); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * 0.5 + 0.5

def blur(g, times=1):
    for _ in range(times): g = (g + np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 5
    return g

# The sand's surface: a repeating normal map of wind ripples and loose grains, 1024 px
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N * math.tau
rng = np.random.default_rng(7)
h = np.zeros((N, N))
for fx, fy, amp, ph in ((10, 3, 1.0, 0.0), (13, 4, 0.5, 1.7), (7, 2, 0.35, 4.1), (17, 6, 0.22, 2.3)):   # whole-number waves, so the tile repeats cleanly
    warp = 0.9 * np.sin(xx * 2 + yy * 3 + ph) + 0.6 * np.sin(yy * 5 - xx + ph * 2)
    h += amp * (0.5 + 0.5 * np.sin(fx * xx + fy * yy + warp)) ** 2.4
h = h * 0.85 + blur(rng.random((N, N))) * 0.5 + blur(rng.random((N, N)), 6) * 0.6
img = save_img('sand_grain', to_normal(h, 2.2), False)
nt = M_SAND.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
nt.links.new(tx.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])

# ---------- bark: one material for the trunk and for every limb grown in code ----------
# A 1024 px tile of deep vertical furrows broken into plates, plus its normal map. U runs round the wood, V along it;
# every wave has a whole number of cycles per tile, so it repeats in both directions without a seam.
U, Vv = np.mgrid[0:N, 0:N][::-1] / N   # U across, V down the image
def per(fu, fv, ph): return np.sin(math.tau * (fu * U + fv * Vv) + ph)
warp = 0.55 * per(0, 1, 0.3) + 0.3 * per(1, 2, 1.1) + 0.18 * per(2, 5, 2.0)
fur = np.abs(np.sin(math.pi * 7 * U + warp * 2.2))                                 # seven furrows across a tile
fur = np.clip(fur * 1.25, 0, 1) ** 0.55                                             # flat ridges, narrow deep cracks
plates = np.abs(np.sin(math.tau * 5 * Vv + 1.6 * per(3, 0, 0.7) + 0.8 * per(7, 1, 1.9)))   # cross cracks split the ridges into plates
plates = np.clip(plates * 3.0, 0, 1)
grain = blur(rng.random((N, N)), 1); mid = blur(rng.random((N, N)), 8)
hb = fur * (0.55 + 0.45 * plates) + 0.12 * grain + 0.35 * (mid - 0.5)
hb = (hb - hb.min()) / (hb.max() - hb.min())
ridge = np.clip(hb, 0, 1)
col = np.dstack((0.035 + 0.24 * ridge ** 1.4, 0.045 + 0.27 * ridge ** 1.4, 0.07 + 0.34 * ridge ** 1.3))   # near-black cracks, cold grey-blue plates
col *= (0.85 + 0.3 * mid)[..., None]
bark_col = save_img('bark_colour', np.clip(col, 0, 1), True)
bark_nrm = save_img('bark_normal', to_normal(hb, 6.0), False)
M_BARK.node_tree.nodes.clear(); nt = M_BARK.node_tree
out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], out.inputs[0])
p.inputs['Roughness'].default_value = 0.86
t1 = nt.nodes.new('ShaderNodeTexImage'); t1.image = bark_col; nt.links.new(t1.outputs['Color'], p.inputs['Base Color'])
t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bark_nrm; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.6
nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])

# ---------- the trunk (v4): seven strands of wood wound together like a cable; each strand runs out as a great root ----------
bm = bmesh.new(); buv = bm.loops.layers.uv.new('UVMap'); uvs = {}
UP = V((0, 0, 1)); SEED = random.random() * 100
TILE = 2.4   # metres of wood per texture tile, round and along

def furrow(a, along, r):
    """Deep furrows carved into the wood itself, with swollen burls here and there."""
    w = noise.noise(V((along * 0.1, SEED, 0))) * 2.2
    ridge = abs(math.sin(a * max(3, round(r * 13)) * 0.5 + w + noise.noise(V((a * 1.7, along * 0.3, SEED))) * 1.4))
    fine = abs(math.sin(a * max(5, round(r * 31)) * 0.5 + w * 1.7 + noise.noise(V((a * 3.1, along * 0.9, SEED + 5))) * 2.0))   # finer cracks across the plates
    knot = noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, along * 0.07 + SEED))) * 0.08
    burl = max(0.0, noise.noise(V((math.cos(a) * 0.8, math.sin(a) * 0.8, along * 0.11 + SEED * 2))) - 0.2) ** 2 * 2.4
    return 1 - 0.17 * (1 - ridge) ** 1.4 - 0.06 * (1 - fine) ** 2 + knot + burl

def tube(path, radii, sides, flare=None, cap=None):
    """A tube with UVs: U wraps round the wood a whole number of tiles, V counts metres along it."""
    prev = None; along = 0.0; wraps = max(1, round(math.tau * max(radii) / TILE))
    for k, (p, r) in enumerate(zip(path, radii)):
        if k: along += (p - path[k - 1]).length
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = t.cross(UP if abs(t.dot(UP)) < 0.97 else V((1, 0, 0))).normalized(); fwd = side.cross(t)
        ring = []
        for s in range(sides + 1):   # the last vertex repeats the first, so the texture has a clean seam
            a = (s % sides) / sides * math.tau
            f = furrow(a, along, r)
            if flare: f *= flare(a, p.z)
            v = bm.verts.new(p + (side * math.cos(a) + fwd * math.sin(a)) * r * f); uvs[v] = (s / sides * wraps, along / TILE)
            ring.append(v)
        if prev:
            for s in range(sides): bm.faces.new((prev[s], prev[s + 1], ring[s + 1], ring[s]))
        prev = ring
    if cap: cap(prev, along, path)

def point_cap(ring, along, path):
    tip = bm.verts.new(path[-1] + (path[-1] - path[-2]).normalized() * 0.3); uvs[tip] = (0.5, along / TILE + 0.2)
    for j in range(len(ring) - 1): bm.faces.new((ring[j], ring[j + 1], tip))

H = 24.0; NS = 7
def lean(z): return V((0.8 * math.sin(z * 0.08), 0.5 * math.sin(z * 0.12 + 1), 0)) * max(0.0, z / H)
def env(z): return 2.25 - 0.72 * max(0.0, z) / H          # the outer envelope of the cable
def trunk_r(z): return env(z)
def sr(z): return env(z) * 0.4                             # one strand's radius
def hr(z): return env(z) - sr(z) * 0.95                    # how far each strand's centre sits from the axis
def twist(z): return z * 0.15                              # the strands wind about a third of a turn per 7 m
def groove(j, z): return (j + 0.5) / NS * math.tau + twist(z)

# the core, mostly hidden, fills the cable and carries the crown collar
core_path = [V((0, 0, -1.0 + k * (H + 1.0) / 40)) + lean(-1.0 + k * (H + 1.0) / 40) for k in range(41)]
def crown_cap(ring, along, path):
    """Close the top with a low dome: a clean collar for the limbs."""
    top = path[-1]; ctr = sum((v.co for v in ring[:-1]), V()) / (len(ring) - 1); rings_ = [ring]
    for i, (s, dz) in enumerate(((0.82, 0.35), (0.55, 0.65), (0.25, 0.8))):
        nr = []
        for v in ring:
            q = ctr + (v.co - ctr) * s; q.z = top.z + dz
            nv = bm.verts.new(q); uvs[nv] = (uvs[v][0], along / TILE + (i + 1) * 0.25); nr.append(nv)
        for j in range(len(ring) - 1): bm.faces.new((rings_[-1][j], rings_[-1][j + 1], nr[j + 1], nr[j]))
        rings_.append(nr)
    c = bm.verts.new(V((ctr.x, ctr.y, top.z + 0.85))); uvs[c] = (0.5, along / TILE + 1)
    for j in range(len(ring) - 1): bm.faces.new((rings_[-1][j], rings_[-1][j + 1], c))
tube(core_path, [env(p.z) * 0.66 for p in core_path], 28, cap=crown_cap)

roots = []   # every root as (points, radii), from the trunk outward
def root_line(a0, d0, z0, L, r0, wob):
    pts, rad = [], []
    for k in range(34):
        t = (k / 33) ** 1.35; d = d0 + L * t
        aa = a0 + wob * math.sin(t * 5.0 + a0 * 3) + 0.05 * math.sin(t * 17 + a0)
        x, y = math.cos(aa) * d, math.sin(aa) * d
        r = r0 * (1 - t) ** 1.15 + 0.06
        pts.append(V((x, y, height(x, y) - r * 0.25 + z0 * (1 - t) ** 3))); rad.append(r)   # half sunk in the sand
    return pts, rad

for j in range(NS):
    a0 = j / NS * math.tau
    rp, rr = root_line(a0, hr(1.2), 1.4, random.uniform(42, 60), sr(0) * 1.25, 0.22)
    roots.append((rp, rr))
    trunk_pts, trunk_rad = [], []
    for k in range(110):
        z = 1.6 + k * (H - 1.6) / 109
        lift = max(0.0, (z - (H - 2.0)) / 2.0)             # near the top the strands lean in over the collar
        a = a0 + twist(z); d = hr(z) * (1 - 0.35 * lift)
        trunk_pts.append(V((math.cos(a) * d, math.sin(a) * d, z + 0.4 * lift)) + lean(z)); trunk_rad.append(sr(z) * (1 - 0.3 * lift))
    tube(list(reversed(rp)) + trunk_pts, list(reversed(rr)) + trunk_rad, 22, cap=point_cap)

for i in range(17):   # lesser roots between the strands
    a0 = (i % NS + 0.5) / NS * math.tau + random.uniform(-0.2, 0.2) + (i // NS) * 0.3
    rp, rr = root_line(a0, env(0) * 0.8, 0.8, random.uniform(16, 46), random.uniform(0.45, 0.8), 0.3)
    roots.append((rp, rr)); tube(rp, rr, 10)
root_pts = [p for rp, _ in roots for p in rp]
for f in bm.faces:
    for l in f.loops: l[buv].uv = uvs[l.vert]
tree = build('Trunk', bm, [M_BARK])

# sixteen limb sockets spiralling round the upper trunk; +Z here becomes +Y in the glTF, pointing the way the limb grows
sockets = []
for i in range(16):
    t = i / 15; z = H - 0.8 - 11.5 * t ** 0.9          # Socket_01 sits at the collar, later ones lower down
    a = i * 2.39996 + 0.4                               # the golden angle, so each new limb finds open space
    elev = math.radians(58 - 26 * t)
    out = V((math.cos(a), math.sin(a), 0)); d = (out * math.cos(elev) + UP * math.sin(elev)).normalized()
    e = bpy.data.objects.new(f'Socket_{i + 1:02d}', None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 3
    e.location = V((0, 0, z)) + lean(z) + out * env(z) * 0.85
    e.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    e['trunk_radius'] = round(trunk_r(z), 3)
    scene.collection.objects.link(e); sockets.append(e)

# ---------- light in the wood: veins, root threads, streams in the sand, silk in the air ----------
def neon(b):
    k = random.random()
    c = (0.3 + 0.25 * k, 0.8 + 0.15 * k, 1.0) if random.random() > 0.15 else (0.6, 0.55, 1.0)   # cyan, now and then a violet-blue
    return V(c) * min(1.0, b)

class Glow:
    """Collects thin glowing lines (3-sided tubes) or flat ribbons into one mesh, coloured per vertex."""
    def __init__(self): self.bm = bmesh.new(); self.col = {}
    def line(self, pts, rad, cols, sides=3):
        prev = None
        for k, p in enumerate(pts):
            t = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]
            t = t.normalized() if t.length > 1e-6 else UP
            side = t.cross(UP if abs(t.dot(UP)) < 0.97 else V((1, 0, 0))).normalized(); fwd = side.cross(t)
            ring = []
            for s in range(sides):
                a = s / sides * math.tau; v = self.bm.verts.new(p + (side * math.cos(a) + fwd * math.sin(a)) * rad[k]); self.col[v] = cols[k]; ring.append(v)
            if prev:
                for s in range(sides): self.bm.faces.new((prev[s], prev[(s + 1) % sides], ring[(s + 1) % sides], ring[s]))
            prev = ring
    def ribbon(self, pts, wid, cols):
        prev = None
        for k, p in enumerate(pts):
            t = pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]; s = V((-t.y, t.x, 0)).normalized() if t.length > 1e-6 else V((1, 0, 0))
            a, b = self.bm.verts.new(p + s * wid[k]), self.bm.verts.new(p - s * wid[k]); self.col[a] = self.col[b] = cols[k]
            if prev: self.bm.faces.new((prev[0], prev[1], b, a))
            prev = (a, b)
    def build(self, name):
        lay = self.bm.loops.layers.color.new('Col')
        for f in self.bm.faces:
            for l in f.loops: c = self.col[l.vert]; l[lay] = (c.x, c.y, c.z, 1)
        return build(name, self.bm, [M_VEINS])

def pulse(t, seed, b):
    """Brightness along a line: it swells and fades, so the light seems to travel."""
    return min(1.0, b * (0.85 + 0.25 * noise.noise(V((t * 6, seed, 0.5))) + 0.15 * math.sin(t * 20 + seed)))   # colours are stored as sRGB bytes, so keep them high

# Trunk_Veins: from a root, along its back, into a groove and up to each socket; more veins that climb and fade
veins = Glow()
def vein(j, z_end, target=None, from_t=0.5, b=1.0, fade=False):
    rp, rr = roots[j]; n0 = int(len(rp) * from_t); pts, rad = [], []
    for k in range(n0, 0, -1):   # along the back of strand j's root, toward the trunk
        pts.append(rp[k] + UP * rr[k] * 0.95); rad.append(0.11)
    zs = [1.6 + i * 0.35 for i in range(int((z_end - 1.6) / 0.35) + 1)]
    for z in zs:   # up the groove
        a = groove(j, z); d = env(z) * 0.875
        if target is not None:   # bend round to the socket over the last 3 m
            w = max(0.0, min(1.0, (z - (z_end - 3)) / 3)); ta = math.atan2(target.y - lean(z).y, target.x - lean(z).x)
            da = (ta - a + math.pi) % math.tau - math.pi; a += da * w * w
        pts.append(V((math.cos(a) * d, math.sin(a) * d, z)) + lean(z)); rad.append(0.11 - 0.04 * z / H)
    if target is not None: pts.append(target.copy()); rad.append(0.07)
    seed = random.random() * 50; c0 = neon(1.0)
    cols = [c0 * pulse(k / len(pts), seed, b) * ((1 - k / len(pts)) ** 1.5 if fade else 1) for k in range(len(pts))]
    veins.line(pts, rad, cols)
    FLOW.append({'kind': 'vein', 'socket': CUR_SOCKET[0], 'pts': [p.copy() for p in pts]})
FLOW = []; CUR_SOCKET = [None]
for si, e in enumerate(sockets):   # the groove nearest each socket carries its vein
    CUR_SOCKET[0] = si + 1
    z = e.location.z; a = math.atan2(e.location.y - lean(z).y, e.location.x - lean(z).x)
    j = min(range(NS), key=lambda j: abs((groove(j, z) - a + math.pi) % math.tau - math.pi))
    vein(j, z, target=e.location, from_t=random.uniform(0.35, 0.6))
CUR_SOCKET[0] = None
for i in range(20):
    vein(random.randrange(NS), random.uniform(4, 21), from_t=random.uniform(0.15, 0.5), b=random.uniform(0.75, 1.0), fade=True)
veins_o = veins.build('Trunk_Veins')

# Root_Veins: a line along every root, splitting at the tip into fine threads that creep over the sand
rv = Glow(); thread_ends = []
def creep(p, d, L, b, depth):
    pts, rad, cols = [], [], []; seed = random.random() * 50; n = max(3, int(L / 0.9))
    for k in range(n + 1):
        t = k / n; d = (d + V((random.gauss(0, 0.25), random.gauss(0, 0.25), 0))).normalized()
        q = p + d * (L * t); q.z = height(q.x, q.y) + 0.18
        pts.append(q); rad.append(0.05 * (1 - 0.6 * t) + 0.02); cols.append(neon(1) * pulse(t, seed, b) * (1 - 0.5 * t))
        if k == n: p = q
    rv.line(pts, rad, cols)
    FLOW.append({'kind': 'thread', 'pts': [q.copy() for q in pts]})
    if depth < 1:
        for s in (-1, 1): creep(p, (d + V((-d.y, d.x, 0)) * s * 0.6).normalized(), L * 0.7, b * 0.7, depth + 1)
    else: thread_ends.append((p, d, b))
for rp, rr in roots:
    seed = random.random() * 50; n = len(rp)
    FLOW.append({'kind': 'root', 'pts': [p + UP * r * 0.97 for p, r in zip(rp, rr)]})
    rv.line([p + UP * r * 0.97 for p, r in zip(rp, rr)], [0.08] * n, [neon(1) * pulse(k / n, seed, 0.95) for k in range(n)])
    tipd = (rp[-1] - rp[-4]); tipd.z = 0; tipd.normalize()
    for _ in range(random.randint(3, 4)):
        creep(rp[-1].copy(), (tipd + V((random.gauss(0, 0.5), random.gauss(0, 0.5), 0))).normalized(), random.uniform(6, 16), 0.85, 0)
rv_o = rv.build('Root_Veins')

# Sand_Streams: light running on out from the threads into the plain, fading as it goes
st = Glow()
for p, d, b in thread_ends:
    if random.random() < 0.45: continue
    L = random.uniform(30, 110); n = int(L / 1.6); pts, wid, cols = [], [], []; seed = random.random() * 50; q = p.copy()
    for k in range(n + 1):
        t = k / n; d = (d + V((random.gauss(0, 0.12), random.gauss(0, 0.12), 0)) + V((q.x, q.y, 0)).normalized() * 0.08).normalized()
        q = q + d * 1.6; q.z = height(q.x, q.y) + 0.28
        pts.append(q.copy()); wid.append(0.26 * (1 - t) + 0.05); cols.append(neon(1) * pulse(t, seed, b) * (1 - t) ** 0.8)
    st.ribbon(pts, wid, cols)
    FLOW.append({'kind': 'stream', 'pts': [q.copy() for q in pts]})
st_o = st.build('Sand_Streams')

# Threads: silk-fine strands of light hung in the air round the tree, and a few that drip down
th = Glow()
for i in range(70):
    a1 = random.uniform(0, math.tau); a2 = a1 + random.uniform(0.3, 1.4)
    r1, r2 = random.uniform(3, 24), random.uniform(3, 24); z1, z2 = random.uniform(7, 34), random.uniform(7, 34)
    p1 = V((math.cos(a1) * r1, math.sin(a1) * r1, z1)); p2 = V((math.cos(a2) * r2, math.sin(a2) * r2, z2))
    sag = (p2 - p1).length * random.uniform(0.08, 0.25); seed = random.random() * 50; b = random.uniform(0.5, 0.95)
    pts = [p1.lerp(p2, k / 28) - UP * sag * 4 * (k / 28) * (1 - k / 28) for k in range(29)]
    th.line(pts, [random.uniform(0.028, 0.045)] * 29, [neon(1) * pulse(k / 28, seed, b) for k in range(29)])
for i in range(30):
    a = random.uniform(0, math.tau); r = random.uniform(3, 20); z0 = random.uniform(12, 34); L = random.uniform(3, 12)
    seed = random.random() * 50; b = random.uniform(0.55, 0.95)
    pts = [V((math.cos(a) * r + 0.3 * math.sin(k * 0.7 + seed), math.sin(a) * r, z0 - L * k / 16)) for k in range(17)]
    th.line(pts, [0.03] * 17, [neon(1) * pulse(k / 16, seed, b) * (1 - k / 16) for k in range(17)])
for i in range(90):   # a denser web close round the crown, where the repo limbs grow
    a1 = random.uniform(0, math.tau); a2 = a1 + random.uniform(0.4, 2.0)
    r1, r2 = random.uniform(2.5, 13), random.uniform(2.5, 13); z1, z2 = random.uniform(16, 36), random.uniform(16, 36)
    p1 = V((math.cos(a1) * r1, math.sin(a1) * r1, z1)); p2 = V((math.cos(a2) * r2, math.sin(a2) * r2, z2))
    sag = (p2 - p1).length * random.uniform(0.1, 0.3); seed = random.random() * 50; b = random.uniform(0.5, 1.0)
    pts = [p1.lerp(p2, k / 24) - UP * sag * 4 * (k / 24) * (1 - k / 24) for k in range(25)]
    th.line(pts, [random.uniform(0.022, 0.04)] * 25, [neon(1) * pulse(k / 24, seed, b) for k in range(25)])
th_o = th.build('Threads')

# ---------- Far: a ring of distant dunes, rock spires and long-dead trees, dark against the dusk ----------
far = bmesh.new(); fcol = {}
def fv(p, c=0.012): v = far.verts.new(p); fcol[v] = c; return v
FR = [380, 470, 560, 650, 760]; FS = 200; frs = []
for i, r in enumerate(FR):
    row = []
    for j in range(FS):
        a = j / FS * math.tau; x, y = math.cos(a) * r, math.sin(a) * r
        hgt = [0, 1, 1, 0.8, 0.1][i] * (18 + 40 * max(0, noise.noise(V((math.cos(a) * 2.2, math.sin(a) * 2.2, 4.0)))) + 12 * noise.noise(V((math.cos(a) * 7, math.sin(a) * 7, 1.0))))
        row.append(fv(V((x, y, hgt - 20)), 0.01 + 0.006 * i))
    frs.append(row)
for A, B in zip(frs, frs[1:]):
    for j in range(FS): far.faces.new((A[j], A[(j + 1) % FS], B[(j + 1) % FS], B[j]))
def ftube(path, radii, sides=6):
    prev = None
    for k, (p, r) in enumerate(zip(path, radii)):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = t.cross(UP if abs(t.dot(UP)) < 0.97 else V((1, 0, 0))).normalized(); fwd = side.cross(t)
        ring = [fv(p + (side * math.cos(s / sides * math.tau) + fwd * math.sin(s / sides * math.tau)) * r) for s in range(sides)]
        if prev:
            for s in range(sides): far.faces.new((prev[s], prev[(s + 1) % sides], ring[(s + 1) % sides], ring[s]))
        prev = ring
    tip = fv(path[-1] + (path[-1] - path[-2]).normalized() * radii[-1])
    for s in range(sides): far.faces.new((prev[s], prev[(s + 1) % sides], tip))
def dead(p, d, L, r, depth):
    pts = [p]; q = p.copy()
    for k in range(5):
        d = (d + V((random.gauss(0, 0.2), random.gauss(0, 0.2), 0.05))).normalized(); q = q + d * L / 5; pts.append(q.copy())
    ftube(pts, [r * (1 - 0.7 * k / 5) for k in range(6)], 6 if depth == 0 else 4)
    if depth < 2:
        for _ in range(3 if depth == 0 else 2):
            nd = (d + V((random.gauss(0, 0.8), random.gauss(0, 0.8), 0.3))).normalized()
            dead(pts[random.randint(2, 5)], nd, L * 0.55, r * 0.45, depth + 1)
for i in range(34):
    a = i / 34 * math.tau + random.uniform(-0.08, 0.08); d = random.uniform(430, 820)
    if abs(((a - math.atan2(620, -330)) + math.pi) % math.tau - math.pi) < 0.12: continue   # leave the sun clear
    base = V((math.cos(a) * d, math.sin(a) * d, -14))
    if random.random() < 0.55:   # a rock spire, leaning and uneven
        Hs = random.uniform(45, 150); lean_ = V((random.gauss(0, 0.08), random.gauss(0, 0.08), 1)).normalized()
        path = [base + lean_ * Hs * k / 8 + V((random.gauss(0, 1.5), random.gauss(0, 1.5), 0)) for k in range(9)]
        ftube(path, [Hs * 0.09 * (1 - k / 9) ** 0.8 * random.uniform(0.8, 1.2) for k in range(9)], 7)
    else:   # a long-dead tree
        dead(base, V((random.gauss(0, 0.1), random.gauss(0, 0.1), 1)).normalized(), random.uniform(40, 80), random.uniform(1.6, 3.2), 0)
lay = far.loops.layers.color.new('Col')
for f in far.faces:
    for l in f.loops: c = fcol[l.vert]; l[lay] = (c * 0.6, c * 0.8, c * 1.6, 1)
far_o = build('Far', far, [M_FAR], smooth=False)

# small lights: the motes use them
glow = bmesh.new(); glow_lay = glow.loops.layers.color.new('Col'); tips = []
def light(p, size, tint):
    """One small light: an octahedron, eight triangles."""
    vs = [glow.verts.new(p + d * size) for d in (V((1, 0, 0)), V((-1, 0, 0)), V((0, 1, 0)), V((0, -1, 0)), V((0, 0, 1.3)), V((0, 0, -1.3)))]
    for a, b in ((0, 2), (2, 1), (1, 3), (3, 0)):
        for c in (4, 5):
            f = glow.faces.new((vs[a], vs[b], vs[c]) if c == 4 else (vs[b], vs[a], vs[c]))
            for l in f.loops: l[glow_lay] = tint
def tint():
    b = random.choice((0.35, 0.5, 0.65, 0.8, 1.0, 1.0)); k = random.random()
    c = (0.55 + 0.4 * k, 0.78 + 0.2 * k, 1.0) if random.random() > 0.1 else (1.0, 0.9, 0.72)
    return (c[0] * b, c[1] * b, c[2] * b, 1)
glow.free()

# ---------- the sun: a pale core, a layered corona, long soft rays and one faint ring ----------
SUN_AT = V((-330, 620, 120))
FACE = (-SUN_AT).normalized().to_track_quat('-Y', 'Z').to_euler()   # the flat parts face the plain
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=22)
colour(bm, lambda v: (0.9, 0.95, 1.0, 1)); sun = build('Sun', bm, [M_SUN]); sun.location = SUN_AT

bm = bmesh.new(); lay = bm.loops.layers.color.new('Col')
def glow_at(r):
    """Brightness of the corona at radius r: three soft layers, a thin bright rim, and one faint ring further out."""
    x = r - 22
    return (0.9 * math.exp(-x / 8) + 0.5 * math.exp(-x / 26) + 0.22 * math.exp(-x / 80)
            + 0.5 * math.exp(-((r - 24.5) / 1.6) ** 2)          # a bright rim hugging the disc
            + 0.2 * math.exp(-((r - 62) / 2.6) ** 2))          # the ring: faint and wide, a hint of an eye and no more
def hue(r, b):
    k = min(1.0, (r - 22) / 120)
    return (b * (0.78 - 0.4 * k), b * (0.88 - 0.25 * k), b, 1)   # white-blue close in, deeper blue outward
RS = [22 + 210 * (i / 60) ** 1.7 for i in range(61)]; SEG = 96
rings_ = [[bm.verts.new((math.cos(j / SEG * math.tau) * r, 0, math.sin(j / SEG * math.tau) * r)) for j in range(SEG)] for r in RS]
for i in range(60):
    for j in range(SEG):
        f = bm.faces.new((rings_[i][j], rings_[i][(j + 1) % SEG], rings_[i + 1][(j + 1) % SEG], rings_[i + 1][j]))
        for l in f.loops: l[lay] = hue(RS[i] if l.vert in rings_[i] else RS[i + 1], glow_at(RS[i] if l.vert in rings_[i] else RS[i + 1]))
for n in range(22):   # long soft rays, uneven like light through haze
    a = n / 30 * math.tau + random.uniform(-0.08, 0.08); L = random.uniform(140, 360) * (1.5 if n % 6 == 0 else 1)
    w = random.uniform(9, 20); b = random.uniform(0.06, 0.15)
    d = V((math.cos(a), 0, math.sin(a))); s = V((-d.z, 0, d.x))
    q = [bm.verts.new(d * 23 + s * w), bm.verts.new(d * (23 + L * 0.35) + s * w * 0.75), bm.verts.new(d * (23 + L)),
         bm.verts.new(d * (23 + L * 0.35) - s * w * 0.75), bm.verts.new(d * 23 - s * w)]
    for tri, bs in (((0, 1, 3, 4), (b, b * 0.45, b * 0.45, b)), ((1, 2, 3), (b * 0.45, 0, b * 0.45))):
        f = bm.faces.new([q[i] for i in tri])
        for l, bb in zip(f.loops, bs): l[lay] = hue(40, bb)
corona = build('Sun_Corona', bm, [M_CORONA], smooth=True); corona.parent = sun; corona.rotation_euler = FACE

bm = bmesh.new(); lay = bm.loops.layers.color.new('Col')
for r0, r1, gaps, k in ((40, 40.8, 3, 0.4), (88, 88.5, 5, 0.18)):   # two broken arcs: a halo, never an iris
    n = 200
    for j in range(n):
        a0, a1 = j / n * math.tau, (j + 1) / n * math.tau
        if math.sin(a0 * gaps + r0) > 0.6: continue
        q = [bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)) for a, r in ((a0, r0), (a1, r0), (a1, r1), (a0, r1))]
        f = bm.faces.new(q)
        for l in f.loops: l[lay] = (0.55 * k, 0.72 * k, 1.0 * k, 1)
halo = build('Sun_Halo', bm, [M_HALO]); halo.parent = sun; halo.rotation_euler = FACE

# ---------- the sky: navy overhead, a band of blue at the horizon, stars ----------
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=950)
for f in bm.faces: f.normal_flip()
SD = SUN_AT.normalized()
def sky(v):
    n = v.co.normalized(); h = max(-0.05, n.z)
    c = V((0.008, 0.015, 0.045)).lerp(V((0.032, 0.065, 0.18)), (1 - min(1, h * 2.4)) ** 2.0)   # dusk: navy overhead, lighter blue low down
    c += V((0.07, 0.13, 0.30)) * max(0, n.dot(SD)) ** 8 + V((0.03, 0.06, 0.14)) * max(0, n.dot(SD)) ** 2 * (1 - min(1, h * 3.5))   # brighter toward the sun
    return (*c, 1)
colour(bm, sky)
slay = bm.loops.layers.color['Col']
for _ in range(1400):   # stars
    n = V((random.gauss(0, 1), random.gauss(0, 1), abs(random.gauss(0, 1)) + 0.12)).normalized()
    if n.dot(SD) > 0.93: continue
    c = n * 920; s = random.uniform(0.6, 1.7) * (1.6 if random.random() < 0.05 else 1)
    t1 = n.cross(UP).normalized(); t2 = n.cross(t1)
    f = bm.faces.new([bm.verts.new(c + (t1 * x + t2 * y) * s) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    f.material_index = 1; b = random.uniform(0.35, 1.0) * (1 - 0.7 * max(0, n.dot(SD)))
    for l in f.loops: l[slay] = (0.75 * b, 0.85 * b, b, 1)
sky_o = build('Sky', bm, [M_SKY, M_STARS])

# ---------- light drifting up round the tree ----------
glow = bmesh.new(); glow_lay = glow.loops.layers.color.new('Col')
for _ in range(160):
    a = random.uniform(0, math.tau); d = abs(random.gauss(0, 22)) + 3
    p = V((math.cos(a) * d, math.sin(a) * d, 0)); p.z = height(p.x, p.y) + random.expovariate(1 / 9)
    light(p, random.uniform(0.04, 0.11), tint())
me = bpy.data.meshes.new('Motes'); glow.to_mesh(me); glow.free(); me.materials.append(M_LIGHT)
me.color_attributes.active_color = me.color_attributes['Col']; me.color_attributes.render_color_index = me.color_attributes.active_color_index
motes = bpy.data.objects.new('Motes', me); scene.collection.objects.link(motes)

# ---------- one figure: a slender hooded walker carrying a small light ----------
bm = bmesh.new(); lay = bm.loops.layers.color.new('Col')
prof = [(0.0, 0.0), (0.34, 0.0), (0.30, 0.3), (0.22, 0.75), (0.17, 1.05), (0.2, 1.22), (0.16, 1.36), (0.0, 1.38)]   # robe, shoulders, neck
SEG = 18; rings_ = []
for r, z in prof:
    rings_.append([bm.verts.new((math.cos(j / SEG * math.tau) * r * (1.0 if j % 2 else 0.96), math.sin(j / SEG * math.tau) * r * 0.82, z)) for j in range(SEG)])
for a, b in zip(rings_, rings_[1:]):
    for j in range(SEG): bm.faces.new((a[j], a[(j + 1) % SEG], b[(j + 1) % SEG], b[j]))
bm.faces.new(list(reversed(rings_[0])))
hood = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.2, matrix=Matrix.Translation((0, 0.02, 1.47)) @ Matrix.Diagonal((0.9, 1.05, 1.45, 1)))
for f in bm.faces:
    for l in f.loops: l[lay] = (0.035, 0.045, 0.075, 1)
core = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.075, matrix=Matrix.Translation((0, -0.2, 1.0)))
core_v = set(core['verts'])
for f in bm.faces:
    if set(f.verts) <= core_v:
        f.material_index = 1
        for l in f.loops: l[lay] = (0.7, 0.88, 1.0, 1)
figure = build('Figure', bm, [M_ROBE, M_CORE])   # origin at the feet, 1.7 m tall, facing -Y

# ---------- forty places to stand, clear of the roots ----------
spots = []
def free(x, y): return all((V((x, y, 0)) - V((p.x, p.y, 0))).length > 2.2 for p in root_pts) and all(math.hypot(x - s.location.x, y - s.location.y) > 3.6 for s in spots)
tries = 0
while len(spots) < 40 and tries < 20000:
    tries += 1
    d = random.uniform(12, 48); a = random.uniform(0, math.tau)
    if math.sin(a) > 0.55 and d < 22: continue   # keep the space under the sun side open
    x, y = math.cos(a) * d, math.sin(a) * d
    if not free(x, y): continue
    e = bpy.data.objects.new(f'Spot_{len(spots) + 1:02d}', None); e.empty_display_size = 0.6
    e.location = (x, y, height(x, y)); e.rotation_euler = (0, 0, math.atan2(-x, y))   # each faces the tree (the figure's front is -Y)
    scene.collection.objects.link(e); spots.append(e)
spots.sort(key=lambda e: math.hypot(e.location.x, e.location.y))
for i, e in enumerate(spots): e.name = f'Spot_{i + 1:02d}'   # Spot_01 is nearest the tree

# ---------- cameras ----------
def cam(name, at, look, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); c.data.lens = lens; c.data.clip_end = 4000
    c.location = at; c.rotation_euler = (V(look) - V(at)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(c); return c
cam_start = cam('Camera_Start', (40, -300, 170), SUN_AT * 0.6 + V((0, 0, 0)), 30)
cam_tree = cam('Camera_Tree', (26, -96, 7.5), (0, 0, 27), 22)

# ---------- export ----------
bpy.ops.object.select_all(action='DESELECT')
for o in (sand, tree, veins_o, rv_o, sun, halo, corona, sky_o, motes, figure, cam_start, cam_tree, *spots, *sockets): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'world.glb'), export_format='GLB', use_selection=True, export_cameras=True,
                          export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_image_format='JPEG', export_jpeg_quality=82, export_extras=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'world.blend'))
# The paths light flows along, for particles in code. three.js coordinates: x, z, -y.
import json
def t3(v): return [round(v.x, 2), round(v.z, 2), round(-v.y, 2)]
def mat_dir(e): d = e.matrix_world.to_quaternion() @ V((0, 0, 1)); return t3(d)
json.dump({'flows': [{'kind': f['kind'], 'socket': f.get('socket'), 'pts': [t3(q) for q in f['pts']]} for f in FLOW],
           'sockets': [{'name': e.name, 'pos': t3(e.location), 'dir': mat_dir(e), 'trunk_radius': e['trunk_radius']} for e in sockets],
           'spots': [{'name': e.name, 'pos': t3(e.location)} for e in spots]},
          open(os.path.join(OUT, 'paths.json'), 'w'), separators=(',', ':'))

# ---------- previews: some figures standing about, haze, the sun behind the tree ----------
for e in spots[:26]:
    f = figure.copy(); f.location = e.location; f.rotation_euler = e.rotation_euler; scene.collection.objects.link(f)
figure.location = (900, 900, -80)
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = 0.3
w = bpy.data.worlds.new('W'); scene.world = w; w.use_nodes = True; nt = w.node_tree
nt.nodes['Background'].inputs['Color'].default_value = (0.008, 0.014, 0.04, 1); nt.nodes['Background'].inputs['Strength'].default_value = 1.0
vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 0.0016
vol.inputs['Color'].default_value = (0.45, 0.6, 1.0, 1); vol.inputs['Anisotropy'].default_value = 0.55
nt.links.new(vol.outputs[0], nt.nodes['World Output'].inputs['Volume'])
key = bpy.data.objects.new('Key', bpy.data.lights.new('Key', 'SUN')); key.data.energy = 2.6; key.data.color = (0.62, 0.76, 1.0); key.data.angle = math.radians(1.5)
key.rotation_euler = (V((0, 0, 8)) - SUN_AT).to_track_quat('-Z', 'Y').to_euler(); scene.collection.objects.link(key)
crown = bpy.data.objects.new('Crown', bpy.data.lights.new('Crown', 'POINT')); crown.data.energy = 90000; crown.data.color = (0.55, 0.75, 1.0)
crown.data.shadow_soft_size = 25; crown.location = (0, 0, 44); scene.collection.objects.link(crown)
ee = scene.eevee
for k, v in (('taa_render_samples', 128), ('use_shadows', True), ('volumetric_end', 1000), ('volumetric_tile_size', '4'), ('use_volumetric_shadows', True), ('volumetric_samples', 96)):
    try: setattr(ee, k, v)
    except Exception as e: print('eevee', k, e)
try:
    g = bpy.data.node_groups.new('Glow', 'CompositorNodeTree'); scene.compositing_node_group = g
    i = g.nodes.new('CompositorNodeRLayers'); gl = g.nodes.new('CompositorNodeGlare')
    for k, v in (('glare_type', 'BLOOM'), ('quality', 'HIGH')):
        try: setattr(gl, k, v)
        except Exception: pass
    for name, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Strength', 1.0), ('Size', 0.85), ('Threshold', 0.6)):
        try: gl.inputs[name].default_value = v
        except Exception: pass
    out = g.nodes.new('NodeGroupOutput'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    g.links.new(i.outputs['Image'], gl.inputs['Image']); g.links.new(gl.outputs['Image'], out.inputs[0])
except Exception as e: print('no glow pass:', e)
s0 = min((e for e in spots if e.location.y < -5), key=lambda e: math.hypot(e.location.x, e.location.y)); out = V((s0.location.x, s0.location.y, 0)).normalized()
close = cam('Camera_Close', s0.location - out * 7 + V((2.5, 0, 3.2)), s0.location + out * 8 + V((0, 0, 0.2)), 28)
for c, n in ((cam_tree, 'preview-tree.png'), (cam_start, 'preview-sky.png'), (close, 'preview-figures.png')):
    scene.camera = c; scene.render.filepath = os.path.join(OUT, n); bpy.ops.render.render(write_still=True)
print('DONE', len(spots), 'spots,', len(sockets), 'sockets')
