# Builds the task world (v3): a dark blue dusk over pale glowing sand, one colossal bare trunk whose limbs are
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
    small = noise.noise(V((x * 0.04, y * 0.04, 3.1))) * 0.9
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
    k = (0.035 + 0.4 * near ** 1.3 + 0.05 * lit) * mottle * (1 - 0.55 * lee)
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

# ---------- the trunk: 24 m, 4.5 m across at the foot, buttress roots into the sand, a crown collar at the top ----------
bm = bmesh.new(); buv = bm.loops.layers.uv.new('UVMap'); uvs = {}
UP = V((0, 0, 1)); SEED = random.random() * 100
TILE = 2.4   # metres of wood per texture tile, round and along

def furrow(a, along, r):
    """Deep vertical furrows carved into the shape itself, so the silhouette is rough, not only the texture."""
    w = noise.noise(V((along * 0.1, SEED, 0))) * 2.2
    ridge = abs(math.sin(a * max(3, round(r * 9)) * 0.5 + w + noise.noise(V((a * 1.7, along * 0.3, SEED))) * 1.4))
    knot = noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, along * 0.07 + SEED))) * 0.08
    return 1 - 0.2 * (1 - ridge) ** 1.4 + knot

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
    if cap:
        cap(prev, along)

H = 24.0
def lean(z): return V((0.8 * math.sin(z * 0.08), 0.5 * math.sin(z * 0.12 + 1), 0)) * max(0.0, z / H)
def trunk_r(z): return 2.25 - 0.72 * max(0.0, z) / H
BUTT = [i / 6 * math.tau + random.uniform(-0.25, 0.25) for i in range(6)]
def buttress(a, z):
    s = sum(max(0.0, math.cos(a - b)) ** 14 for b in BUTT)   # six fins of wood flaring out at the foot
    collar = 1 + 0.16 * math.exp(-((z - (H - 1.0)) / 0.9) ** 2)   # a swollen collar just under the top, where limbs meet
    return (1 + (0.3 + 2.6 * s) * math.exp(-max(z, -2) / 3.4)) * collar
path, radii = [], []
for k in range(66):
    z = -2.5 + k * (H + 2.5) / 65
    path.append(V((0, 0, z)) + lean(z)); radii.append(trunk_r(z))
def crown_cap(ring, along):
    """Close the top with a low dome, so limbs can sit on a clean collar."""
    top = path[-1]; ctr = sum((v.co for v in ring[:-1]), V()) / (len(ring) - 1)
    rings_ = [ring]
    for i, (s, dz) in enumerate(((0.82, 0.35), (0.55, 0.65), (0.25, 0.8))):
        nr = []
        for j, v in enumerate(ring):
            q = ctr + (v.co - ctr) * s; q.z = top.z + dz
            nv = bm.verts.new(q); uvs[nv] = (uvs[v][0], along / TILE + (i + 1) * 0.25); nr.append(nv)
        for j in range(len(ring) - 1): bm.faces.new((rings_[-1][j], rings_[-1][j + 1], nr[j + 1], nr[j]))
        rings_.append(nr)
    c = bm.verts.new(V((ctr.x, ctr.y, top.z + 0.85))); uvs[c] = (0.5, along / TILE + 1)
    for j in range(len(ring) - 1): bm.faces.new((rings_[-1][j], rings_[-1][j + 1], c))
tube(path, radii, 64, flare=buttress, cap=crown_cap)

# buttress roots: they leave the fins and dive into the sand
root_pts = []
for b in BUTT + [random.uniform(0, math.tau) for _ in range(5)]:
    L = random.uniform(10, 24); pts = []
    for k in range(14):
        d = 3.0 + L * k / 13; aa = b + 0.22 * math.sin(k * 0.6 + b * 3)
        x, y = math.cos(aa) * d, math.sin(aa) * d
        pts.append(V((x, y, height(x, y) + 1.4 * (1 - k / 13) ** 1.6 - 0.25)))
    root_pts += pts
    tube(pts, [1.5 * (1 - k / 14) ** 1.25 + 0.06 for k in range(14)], 14)
for f in bm.faces:
    for l in f.loops: l[buv].uv = uvs[l.vert]
tree = build('Trunk', bm, [M_BARK])

# sixteen limb sockets spiralling round the upper trunk; +Z here becomes +Y in the glTF, pointing the way the limb grows
sockets = []
for i in range(16):
    t = i / 15; z = H - 0.8 - 11.5 * t ** 0.9          # Socket_01 sits at the collar, later ones lower down
    a = i * 2.39996 + 0.4                               # the golden angle, so each new limb finds open space
    elev = math.radians(58 - 26 * t)                    # high limbs climb steeply, low ones reach out
    out = V((math.cos(a), math.sin(a), 0)); d = (out * math.cos(elev) + UP * math.sin(elev)).normalized()
    r = trunk_r(z) * buttress(a, z) * 0.85
    e = bpy.data.objects.new(f'Socket_{i + 1:02d}', None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = 3
    e.location = V((0, 0, z)) + lean(z) + out * r
    e.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    e['trunk_radius'] = round(trunk_r(z), 3)            # a good starting radius for the limb
    scene.collection.objects.link(e); sockets.append(e)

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
def free(x, y): return all((V((x, y, 0)) - V((p.x, p.y, 0))).length > 2.8 for p in root_pts) and all(math.hypot(x - s.location.x, y - s.location.y) > 3.6 for s in spots)
tries = 0
while len(spots) < 40 and tries < 20000:
    tries += 1
    d = random.uniform(13, 40); a = random.uniform(0, math.tau)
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
for o in (sand, tree, sun, halo, corona, sky_o, motes, figure, cam_start, cam_tree, *spots, *sockets): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'world.glb'), export_format='GLB', use_selection=True, export_cameras=True,
                          export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_image_format='JPEG', export_jpeg_quality=82, export_extras=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'world.blend'))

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
