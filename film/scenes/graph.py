# Blender 5.x script: a GitHub contribution graph made of glass tiles on a stone table, re-dated by Carbon Date.
# Usage: blender -b --factory-startup -noaudio -P graph.py -- --report REPORT.json --out DIR --frames A:B --pct 50 --spp 32 [--still F]
import bpy, json, sys, math, os, datetime, random
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d
REPORT = arg('--report'); OUT = arg('--out', '/tmp/out'); PCT = int(arg('--pct', '50')); SPP = int(arg('--spp', '32'))
FR = arg('--frames', '1:1'); STILL = arg('--still')
rep = json.load(open(REPORT))
commits = rep['commits']
FPS = 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = PCT
sc.render.fps = FPS
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'

# ---------- materials ----------
def mat(name, color, rough=0.3, trans=0.0, emit=None, ior=1.45, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['IOR'].default_value = ior
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
M_TABLE = mat('table', srgb('#E9E7E1'), 0.55)
M_G = [mat('g1', srgb('#9BE9A8'), 0.15, 0.35), mat('g2', srgb('#40C463'), 0.15, 0.35), mat('g3', srgb('#216E39'), 0.18, 0.25)]
M_RED = mat('red', srgb('#E5432A'), 0.2, 0.2, emit=(srgb('#E5432A'), 0.6))
M_EMPTY = mat('empty', srgb('#DCE3EC'), 0.6)

# ---------- table ----------
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
bpy.context.object.data.materials.append(M_TABLE)

# ---------- world: soft daylight ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']
sky = w.node_tree.nodes.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(140)
except Exception: pass
w.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.35
bpy.ops.object.light_add(type='AREA', location=(-6, -8, 12)); L = bpy.context.object
L.data.energy = 4500; L.data.size = 8; L.rotation_euler = (math.radians(40), 0, math.radians(-30))
bpy.ops.object.light_add(type='AREA', location=(10, 6, 6)); L2 = bpy.context.object
L2.data.energy = 900; L2.data.size = 10; L2.rotation_euler = (math.radians(60), 0, math.radians(120))

# ---------- the graph ----------
DAY = 86400; WEEK = 7 * DAY
def wk(t):
    d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc); s = datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp() - ((d.weekday() + 1) % 7) * DAY
    return s
ts = [c['a'] for c in commits] + [c.get('f') or c['a'] for c in commits if c.get('k') == 'impossible']
T0 = wk(min(ts)); T1 = wk(max(ts)) + WEEK
COLS = int(round((T1 - T0) / WEEK))
CELL = 1.0; GAP = 0.16; S = CELL - GAP
def pos(t):
    col = int((wk(t) - T0) // WEEK); row = (datetime.datetime.fromtimestamp(t, datetime.timezone.utc).weekday() + 1) % 7
    return (col * CELL - COLS * CELL / 2, (3 - row) * CELL, 0)
# faint empty lattice (the construction grid)
bpy.ops.mesh.primitive_cube_add(size=1); base = bpy.context.object
base.scale = (S, S, 0.04); bpy.ops.object.transform_apply(scale=True)
base.data.materials.append(M_EMPTY)
for c in range(COLS):
    for r in range(7):
        o = base.copy(); o.data = base.data; o.location = (c * CELL - COLS * CELL / 2, (3 - r) * CELL, 0.02); bpy.context.collection.objects.link(o)
bpy.data.objects.remove(base)
# tiles
bpy.ops.mesh.primitive_cube_add(size=1); proto = bpy.context.object
proto.scale = (S, S, 0.45); bpy.ops.object.transform_apply(scale=True)
bev = proto.modifiers.new('b', 'BEVEL'); bev.width = 0.06; bev.segments = 3
cnt = {}
for c in commits:
    k = pos(c['a']); cnt[k] = cnt.get(k, 0) + 1
mx = max(cnt.values())
rnd = random.Random(7)
seen = {}
F_DROP0, F_MOVE0 = 1, int(arg('--move', '72'))
for i, c in enumerate(sorted(commits, key=lambda c: c['a'])):
    p = pos(c['a'])
    stack = seen.get(p, 0); seen[p] = stack + 1
    if stack > 2: continue
    o = proto.copy(); o.data = proto.data.copy(); bpy.context.collection.objects.link(o)
    lvl = cnt[p] / mx
    o.data.materials.append(M_G[0 if lvl < 0.34 else 1 if lvl < 0.67 else 2])
    z = 0.27 + stack * 0.47
    # drop in, one by one in time order
    f_in = F_DROP0 + int(i * 0.6)
    o.location = (p[0], p[1], z + 6); o.keyframe_insert('location', frame=f_in)
    o.location = (p[0], p[1], z); o.keyframe_insert('location', frame=f_in + 10)
    if c.get('k') == 'impossible':
        q = pos(c['f'])
        st = seen.get(('dst',) + q, 0); seen[('dst',) + q] = st + 1
        fm = F_MOVE0 + int(rnd.random() * 30)
        o.keyframe_insert('location', frame=fm)
        o.location = (p[0], p[1], z + 2.5); o.keyframe_insert('location', frame=fm + 8)
        o.location = (q[0] + rnd.uniform(-0.05, 0.05), q[1], 0.27 + st * 0.47 + 2.5); o.keyframe_insert('location', frame=fm + 34)
        o.location = (q[0], q[1], 0.27 + st * 0.47); o.keyframe_insert('location', frame=fm + 42)
        o.data.materials[0] = M_RED
bpy.data.objects.remove(proto)

# ---------- camera ----------
bpy.ops.object.camera_add(location=(-COLS * 0.35, -16, 9)); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 40; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0
tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt); tgt.location = (-COLS * 0.2, 0, 0)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; cam.data.dof.focus_object = tgt
cam.location = (-COLS * 0.45, -14, 7); cam.keyframe_insert('location', frame=1)
cam.location = (-COLS * 0.1, -18, 11); cam.keyframe_insert('location', frame=F_MOVE0)
cam.location = (COLS * 0.25, -20, 14); cam.keyframe_insert('location', frame=F_MOVE0 + 90)
tgt.location = (-COLS * 0.25, 0, 0); tgt.keyframe_insert('location', frame=1)
tgt.location = (0, 0, 0); tgt.keyframe_insert('location', frame=F_MOVE0)
tgt.location = (COLS * 0.35, 0, 0); tgt.keyframe_insert('location', frame=F_MOVE0 + 90)
a, b = map(int, FR.split(':'))
sc.frame_start, sc.frame_end = a, b
os.makedirs(OUT, exist_ok=True)
if STILL:
    for f in [int(x) for x in STILL.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, 'still_%04d.png' % f); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_'); bpy.ops.render.render(animation=True)
print('COLS', COLS, 'tiles', len([o for o in bpy.data.objects if o.type == 'MESH']))
