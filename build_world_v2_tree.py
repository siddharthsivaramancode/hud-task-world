# Builds the task world: a dark blue dusk over pale glowing sand, one colossal tree whose crown is a
# cloud of small lights, and one hooded figure (copied in code, one per finished task).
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
M_LIGHT = mat('Canopy', rough=0.3, glow=6.0)          # the crown: thousands of small lights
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

# ---------- ground ----------
R = 320.0
def height(x, y):
    d = math.hypot(x, y)
    calm = min(1.0, max(0.0, (d - 18) / 45))
    dune = noise.noise(V((x * 0.011, y * 0.011, 0.5))) * 7.0 + noise.noise(V((x * 0.035, y * 0.035, 3.1))) * 1.6
    return dune * calm - max(0.0, d - 230) * 0.12   # the far edge sinks below the horizon

def ripple(x, y):
    w = noise.noise(V((x * 0.04, y * 0.04, 7))) * 4.0
    return 0.5 + 0.5 * math.sin(x * 0.55 + y * 0.22 + w)

bm = bmesh.new(); rings, segs = 120, 220; grid = []
for i in range(rings + 1):
    r = R * (i / rings) ** 1.75; row = []
    for j in range(segs if i else 1):
        a = j / segs * math.tau + (i % 2) * math.pi / segs; x, y = r * math.cos(a), r * math.sin(a)
        row.append(bm.verts.new((x, y, height(x, y) + 0.12 * ripple(x, y))))
    grid.append(row)
for i in range(rings):
    A, B = grid[i], grid[i + 1]
    for j in range(segs):
        if i == 0: bm.faces.new((A[0], B[j], B[(j + 1) % segs]))
        else: bm.faces.new((A[j], B[j], B[(j + 1) % segs], A[(j + 1) % segs]))
def sand_col(v):
    x, y, z = v.co; d = math.hypot(x, y)
    near = math.exp(-d / 55)                        # pale and bright round the tree
    crest = ripple(x, y) ** 6 * (0.35 + 0.65 * near)   # thin lit lines along the ripples
    mottle = 0.8 + 0.4 * noise.noise(V((x * 0.09, y * 0.09, 11)))   # patches of finer and coarser sand
    k = (0.03 + 0.42 * near ** 1.3 + 0.04 * max(0, min(1, z / 6))) * mottle
    c = V((0.58, 0.70, 1.0)) * k + V((0.75, 0.88, 1.0)) * crest * 0.2
    return (*c, 1)
colour(bm, sand_col)
uv = bm.loops.layers.uv.new('UVMap')   # the grain texture repeats every 6 m
for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 6, l.vert.co.y / 6)
sand = build('Sand', bm, [M_SAND])

# The sand's surface: a small repeating normal map of wind ripples and loose grains, 1024 px
import numpy as np
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N * math.tau
h = np.zeros((N, N))
for fx, fy, amp, ph in ((9, 3, 1.0, 0.0), (11, 4, 0.55, 1.7), (7, 2, 0.35, 4.1), (14, 5, 0.25, 2.3)):   # whole-number waves, so the tile repeats cleanly
    warp = 0.9 * np.sin(xx * 2 + yy * 3 + ph) + 0.6 * np.sin(yy * 5 - xx + ph * 2)
    h += amp * (0.5 + 0.5 * np.sin(fx * xx + fy * yy + warp)) ** 2.2
rng = np.random.default_rng(7)
g = rng.random((N, N)); g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(np.roll(g, 1, 0), 1, 1)) / 4   # grains, a pixel or two wide
h = h * 0.9 + g * 0.55
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2.2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.2
n = np.dstack((-gx, -gy, np.ones_like(h))); n /= np.linalg.norm(n, axis=2, keepdims=True)
px = np.dstack((n * 0.5 + 0.5, np.ones((N, N)))).astype(np.float32)
img = bpy.data.images.new('SandGrain', N, N, alpha=False); img.colorspace_settings.name = 'Non-Color'
img.pixels.foreach_set(px.ravel()); img.filepath_raw = os.path.join(OUT, 'sand_grain.png'); img.file_format = 'PNG'; img.save(); img.pack()
nt = M_SAND.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
nt.links.new(tx.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])

# ---------- the tree: one old trunk with buttress roots, real bark, limbs thinning into twigs ----------
bm = bmesh.new(); glow = bmesh.new(); glow_lay = glow.loops.layers.color.new('Col')
UP = V((0, 0, 1)); shade = {}   # how deep each bark vertex sits in a furrow: dark in the cracks, pale on the ridges
SEED = random.random() * 100

def bark_r(a, along, r):
    """Radius at angle a and distance along the wood: vertical furrows that wander and split, like old bark."""
    w = noise.noise(V((along * 0.12, SEED, 0))) * 2.5
    ridge = abs(math.sin(a * max(3, round(r * 9)) * 0.5 + w + noise.noise(V((a * 1.7, along * 0.35, SEED))) * 1.6))
    knot = noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, along * 0.08 + SEED))) * 0.09
    return 1 - 0.11 * (1 - ridge) ** 1.5 + knot, ridge

def tube(path, radii, sides, flare=None, cap=True):
    prev = None; along = 0.0
    for k, (p, r) in enumerate(zip(path, radii)):
        if k: along += (p - path[k - 1]).length
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = t.cross(UP if abs(t.dot(UP)) < 0.97 else V((1, 0, 0))).normalized(); fwd = side.cross(t)
        ring = []
        for s in range(sides):
            a = s / sides * math.tau
            f, ridge = bark_r(a, along, r) if sides > 5 else (1.0, 0.6)
            if flare: f *= flare(a, p.z)
            v = bm.verts.new(p + (side * math.cos(a) + fwd * math.sin(a)) * r * f); shade[v] = ridge
            ring.append(v)
        if prev:
            for s in range(sides): bm.faces.new((prev[s], prev[(s + 1) % sides], ring[(s + 1) % sides], ring[s]))
        prev = ring
    if cap:
        tip = bm.verts.new(path[-1] + (path[-1] - path[-2]).normalized() * radii[-1] * 0.6); shade[tip] = 0.6
        for s in range(sides): bm.faces.new((prev[s], prev[(s + 1) % sides], tip))

def sides_for(r): return 3 if r < 0.06 else 4 if r < 0.12 else 6 if r < 0.3 else 9 if r < 0.6 else 14 if r < 1.1 else 20

def light(p, size, tint):
    """One small light: an octahedron, eight triangles."""
    vs = [glow.verts.new(p + d * size) for d in (V((1, 0, 0)), V((-1, 0, 0)), V((0, 1, 0)), V((0, -1, 0)), V((0, 0, 1.3)), V((0, 0, -1.3)))]
    for a, b in ((0, 2), (2, 1), (1, 3), (3, 0)):
        for c in (4, 5):
            f = glow.faces.new((vs[a], vs[b], vs[c]) if c == 4 else (vs[b], vs[a], vs[c]))
            for l in f.loops: l[glow_lay] = tint

def tint():
    """Mostly cool white-blue, a few warm, and most of them dimmer so only some flare."""
    b = random.choice((0.35, 0.5, 0.65, 0.8, 1.0, 1.0)) ; k = random.random()
    c = (0.55 + 0.4 * k, 0.78 + 0.2 * k, 1.0) if random.random() > 0.1 else (1.0, 0.9, 0.72)
    return (c[0] * b, c[1] * b, c[2] * b, 1)

tips = []
def branch(start, d, length, r, depth):
    n = max(3, int(length / max(0.6, r * 2.2)))   # finer steps on thick wood, so the bark reads
    pts, rad = [start], [r]; p = start.copy(); dd = d.copy()
    for k in range(1, n + 1):
        wander = V((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))) * (0.10 + 0.03 * depth)
        lift = V((0, 0, 0.04 if depth < 3 else -0.02 * (depth - 2)))   # the main limbs reach up, the outer wood sags a little
        dd = (dd + wander + lift).normalized(); p = p + dd * length / n
        pts.append(p.copy()); rad.append(r * (1 - 0.45 * k / n))
    tube(pts, rad, sides_for(r))
    if r < 0.12:   # the lights live out on the thin wood
        for q in pts[1:]:
            if random.random() < 0.62: light(q + V([random.gauss(0, 0.35) for _ in range(3)]), random.uniform(0.04, 0.11), tint())
    if depth >= 7 or r < 0.035:
        tips.append(p)
        for _ in range(random.randint(3, 6)):
            light(p + V([random.gauss(0, 0.5) for _ in range(3)]), random.uniform(0.05, 0.16), tint())
        return
    # side branches leave along the limb, not only at its end; the limb itself carries on
    kids = 2 if depth >= 4 else 3
    for c in range(kids):
        k = random.randint(max(1, n // 3), n - 1) if c else n
        at, rr = pts[k], rad[k]
        a = random.uniform(0, math.tau); perp = dd.cross(V((math.cos(a), math.sin(a), 0.3))).normalized()
        spread = 0.35 if c == 0 else random.uniform(0.55, 0.95)
        nd = (dd + perp * spread + V((0, 0, 0.15 if depth < 3 else 0))).normalized()
        branch(at, nd, length * (0.78 if c == 0 else random.uniform(0.55, 0.7)), rr * (0.82 if c == 0 else random.uniform(0.5, 0.62)), depth + 1)

# the trunk: thick at the foot where the buttresses spread, leaning and twisting slightly as it climbs
H = 22.0; trunk, tr = [], []
for k in range(45):
    z = -1.5 + k * (H + 1.5) / 44
    lean = V((0.9 * math.sin(z * 0.09), 0.6 * math.sin(z * 0.13 + 1), 0)) * (z / H)
    trunk.append(V((0, 0, z)) + lean); tr.append(2.0 - 0.55 * z / H)
BUTT = [random.uniform(0, math.tau) for _ in range(6)]
def buttress(a, z):
    s = sum(max(0.0, math.cos(a - b)) ** 18 for b in BUTT)   # six fins of wood flaring out at the base
    return 1 + (0.35 + 2.2 * s) * math.exp(-max(z, -1) / 2.6)
tube(trunk, tr, 40, flare=buttress, cap=False)

# limbs leave the upper trunk in turn, so it divides like a real crown
for i in range(7):
    k = 30 + i * 2; a = i / 7 * math.tau * 1.0 + random.uniform(-0.3, 0.3)
    d = (V((math.cos(a), math.sin(a), 0)) * 0.75 + V((0, 0, 0.9 - 0.05 * i))).normalized()
    branch(trunk[k], d, random.uniform(15, 19), tr[k] * random.uniform(0.5, 0.6), 1)
branch(trunk[-1], V((0.1, -0.05, 1)).normalized(), 16, tr[-1] * 0.75, 1)   # the leader carries on upward

# surface roots: they leave the buttresses and dive into the sand
root_pts = []
for b in BUTT + [random.uniform(0, math.tau) for _ in range(5)]:
    L = random.uniform(9, 22); pts = []
    for k in range(12):
        d = 2.2 + L * k / 11; aa = b + 0.25 * math.sin(k * 0.7 + b * 3)
        x, y = math.cos(aa) * d, math.sin(aa) * d
        pts.append(V((x, y, height(x, y) + 0.9 * (1 - k / 11) ** 1.5 - 0.15)))
    root_pts += pts
    tube(pts, [1.3 * (1 - k / 12) ** 1.3 + 0.05 for k in range(12)], 10)

def bark(v):
    z = v.co.z; ridge = shade.get(v, 0.6)
    k = (0.03 + 0.05 * ridge ** 2) * (1 + 0.6 * min(1, max(0, z / 40)))   # cracks near black, ridges catch a little blue
    return (k * 0.72, k * 0.88, k * 1.4, 1)
colour(bm, bark)
for f in glow.faces: f.material_index = 1
tmp = bpy.data.meshes.new('t'); glow.to_mesh(tmp); glow.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
tree = build('Tree', bm, [M_BARK, M_LIGHT])

# ---------- the sun: a pale disc low over the dunes, a faint broken halo ----------
SUN_AT = V((-330, 620, 120))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=26)
colour(bm, lambda v: (0.85, 0.92, 1.0, 1)); sun = build('Sun', bm, [M_SUN]); sun.location = SUN_AT
bm = bmesh.new(); lay = bm.loops.layers.color.new('Col')
for r0, r1, gaps, k in ((40, 41.2, 3, 0.55), (52, 52.6, 5, 0.25)):   # arcs, not a ring: a halo, never an iris
    n = 160
    for j in range(n):
        a0, a1 = j / n * math.tau, (j + 1) / n * math.tau
        if math.sin(a0 * gaps + r0) > 0.55: continue
        q = [bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)) for a, r in ((a0, r0), (a1, r0), (a1, r1), (a0, r1))]
        f = bm.faces.new(q)
        for l in f.loops: l[lay] = (0.55 * k, 0.72 * k, 1.0 * k, 1)
halo = build('Sun_Halo', bm, [M_HALO]); halo.parent = sun
halo.rotation_euler = (0, 0, math.atan2(-SUN_AT.x, SUN_AT.y) * 0)   # faces the plain

# ---------- the sky: navy overhead, a band of blue at the horizon, stars ----------
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=950)
for f in bm.faces: f.normal_flip()
SD = SUN_AT.normalized()
def sky(v):
    n = v.co.normalized(); h = max(-0.05, n.z)
    c = V((0.004, 0.007, 0.022)).lerp(V((0.03, 0.06, 0.17)), (1 - min(1, h * 2.6)) ** 2.2)
    c += V((0.05, 0.10, 0.24)) * max(0, n.dot(SD)) ** 8 + V((0.02, 0.04, 0.09)) * max(0, n.dot(SD)) ** 2 * (1 - min(1, h * 4))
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
for o in (sand, tree, sun, halo, sky_o, motes, figure, cam_start, cam_tree, *spots): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'world.glb'), export_format='GLB', use_selection=True, export_cameras=True,
                          export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_image_format='JPEG', export_jpeg_quality=70)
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
print('DONE', len(spots), 'spots,', len(tips), 'tips')
