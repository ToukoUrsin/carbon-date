# Blender 5.x: Carbon Date film world. One studio table, a contribution graph of glass tiles, re-dated.
# blender -b --factory-startup -noaudio -P world.py -- --report R.json --shot s1 --out DIR [--pct 50 --spp 32 --still 10,50] [--frames a:b]
import bpy, json, sys, math, os, datetime, random
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
REPORT = arg('--report'); OUT = arg('--out', '/tmp/out'); PCT = int(arg('--pct', '50')); SPP = int(arg('--spp', '32'))
SHOT = arg('--shot', 's6'); STILL = arg('--still'); FR = arg('--frames')
rep = json.load(open(REPORT)); commits = rep['commits']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 6; sc.cycles.transmission_bounces = 6
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = PCT; sc.render.fps = 24
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.render.image_settings.file_format = 'PNG'
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
def principled(name, color, rough=0.4, trans=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if coat: b.inputs['Coat Weight'].default_value = coat
    return m, b
PAPER = srgb('#ECEAE4'); INK = srgb('#14161A'); GRID = srgb('#C9D7EA')
G = [srgb('#9BE9A8'), srgb('#40C463'), srgb('#216E39')]; RED = srgb('#E5432A')
# world: seamless paper studio
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (*PAPER, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
M_TABLE, _ = principled('table', PAPER, 0.62)
bpy.ops.mesh.primitive_plane_add(size=2000); bpy.context.object.data.materials.append(M_TABLE)
# tile material: colour from the object's colour (animatable), glassy acrylic
M_TILE, b = principled('tile', G[1], 0.12, 0.0, coat=0.6)
nt = M_TILE.node_tree; oi = nt.nodes.new('ShaderNodeObjectInfo'); nt.links.new(oi.outputs['Color'], b.inputs['Base Color'])
b.inputs['Subsurface Weight'].default_value = 0.25; b.inputs['Subsurface Radius'].default_value = (0.4, 0.4, 0.4)
M_GRID, _ = principled('grid', GRID, 0.7)
M_INK, _ = principled('ink', INK, 0.5)
# lights: big soft key, fill, rim
def area(loc, rot, energy, size, color=(1, 0.97, 0.92)):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.data.energy = energy; L.data.size = size; L.data.color = color; L.rotation_euler = [math.radians(a) for a in rot]; return L
area((-14, -18, 22), (38, 0, -32), 26000, 16)
area((22, -6, 10), (64, 0, 72), 6000, 14, (0.92, 0.95, 1.0))
area((0, 22, 9), (-70, 0, 0), 5000, 18)
# ---------- graph geometry ----------
DAY = 86400; WEEK = 7 * DAY
def utc(t): return datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
def wk(t):
    d = utc(t); return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp() - ((d.weekday() + 1) % 7) * DAY
allts = [c['a'] for c in commits] + [c['f'] for c in commits if c.get('k') == 'impossible' and c.get('f')]
T0 = wk(min(allts)); T1 = wk(max(allts)) + WEEK
COLS = int(round((T1 - T0) / WEEK)); CELL = 1.0; S = 0.84
def xy(t):
    col = int((wk(t) - T0) // WEEK); row = (utc(t).weekday() + 1) % 7
    return (col * CELL, (3 - row) * CELL)
# inlaid construction grid: one thin plate per week column
bpy.ops.mesh.primitive_cube_add(size=1); g0 = bpy.context.object; g0.scale = (S, S, 0.02); bpy.ops.object.transform_apply(scale=True)
g0.data.materials.append(M_GRID)
for c in range(COLS):
    for r in range(7):
        o = g0.copy(); o.location = (c * CELL, (3 - r) * CELL, 0.01); bpy.context.collection.objects.link(o)
bpy.data.objects.remove(g0)
# year numerals inlaid in front of the graph
for y in range(utc(T0).year, utc(T1).year + 1):
    t = datetime.datetime(y, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    if t < T0: t = T0
    bpy.ops.object.text_add(location=(xy(t)[0] - 0.4, -4.6, 0.005)); tx = bpy.context.object
    tx.data.body = str(y); tx.data.size = 1.3; tx.data.extrude = 0.0
    tx.data.materials.append(M_INK)
# tiles
bpy.ops.mesh.primitive_cube_add(size=1); proto = bpy.context.object
proto.scale = (S, S, 0.42); bpy.ops.object.transform_apply(scale=True)
bv = proto.modifiers.new('b', 'BEVEL'); bv.width = 0.07; bv.segments = 4
cnt = {}
for c in commits: k = xy(c['a']); cnt[k] = cnt.get(k, 0) + 1
mx = max(cnt.values())
order = sorted(commits, key=lambda c: c['a'])
rnd = random.Random(11)
F_MOVE = int(arg('--move', '30'))
tiles = []; stackS = {}; stackD = {}
for i, c in enumerate(order):
    p = xy(c['a']); h = stackS.get(p, 0); stackS[p] = h + 1
    o = proto.copy(); o.data = proto.data; o.modifiers.clear() if False else None
    bpy.context.collection.objects.link(o)
    lvl = cnt[p] / mx; col = G[0 if lvl < 0.34 else 1 if lvl < 0.67 else 2]
    o.color = (*col, 1)
    o.location = (p[0], p[1], 0.23 + h * 0.44)
    tiles.append((o, c, p, h))
bpy.data.objects.remove(proto)
for o in [t[0] for t in tiles]:
    if not o.data.materials: o.data.materials.append(M_TILE)
def key(o, f, loc=None, color=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if color is not None: o.color = (*color, 1); o.keyframe_insert('color', frame=f)
tower = None
if SHOT in ('s1',):
    # tiles fall in, one per ~2 frames, in date order
    for i, (o, c, p, h) in enumerate(tiles):
        f = 1 + int(i * 2.2); z = o.location.z
        key(o, f, (p[0], p[1], z + 7)); key(o, f + 9, (p[0], p[1], z))
if SHOT in ('s5', 's6'):
    for i, (o, c, p, h) in enumerate(tiles):
        if c.get('k') != 'impossible': continue
        d = xy(c['f']); s = stackD.get(d, 0); stackD[d] = s + 1
        f0 = F_MOVE + int(rnd.random() * 24) + (i % 7)
        z0 = o.location.z; col0 = tuple(o.color[:3])
        key(o, f0, (p[0], p[1], z0), col0)
        key(o, f0 + 10, (p[0], p[1], z0 + 1.6), RED)
        mid = ((p[0] + d[0]) / 2, (p[1] + d[1]) / 2, 9 + rnd.random() * 3)
        key(o, f0 + 10 + 40, mid)
        key(o, f0 + 10 + 80, (d[0], d[1], 0.23 + s * 0.44 + 0.0))
        tower = (d, s)
# ---------- camera per shot ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt)
con = cam.constraints.new('TRACK_TO'); con.target = tgt; cam.data.dof.focus_object = tgt
first = xy(order[0]['a']); last = xy(order[-1]['a'])
mid_claim = ((first[0] + last[0]) / 2, 0)
def cam_key(f, loc, look):
    cam.location = loc; cam.keyframe_insert('location', frame=f); tgt.location = look; tgt.keyframe_insert('location', frame=f)
if SHOT == 's1':
    cam.data.lens = 65
    cam_key(1, (first[0] - 4, -7, 2.2), (first[0] + 6, 0, 0.3))
    cam_key(192, (first[0] + 18, -8, 3.2), (first[0] + 30, 0, 0.3))
    sc.frame_start, sc.frame_end = 1, 192
elif SHOT == 's2':
    cam.data.lens = 35; cam.data.dof.aperture_fstop = 8
    cam_key(1, (mid_claim[0] - 20, -26, 10), (mid_claim[0], 0, 0))
    cam_key(192, (mid_claim[0] + 10, -40, 34), (mid_claim[0] + 6, 0, 0))
    sc.frame_start, sc.frame_end = 1, 192
elif SHOT == 's6':
    cam.data.lens = 28; cam.data.dof.aperture_fstop = 11
    d = tower[0] if tower else last
    cam_key(1, (mid_claim[0], -22, 16), (mid_claim[0] + 10, 0, 2))
    cam_key(F_MOVE + 60, ((mid_claim[0] + d[0]) / 2, -20, 12), ((mid_claim[0] + d[0]) / 2 + 20, 0, 4))
    cam_key(F_MOVE + 130, (d[0] - 9, -13, 5), (d[0], d[1], 6))
    cam_key(F_MOVE + 180, (d[0] - 6, -10, 3), (d[0], d[1], 9))
    sc.frame_start, sc.frame_end = 1, F_MOVE + 180
os.makedirs(OUT, exist_ok=True)
if FR: sc.frame_start, sc.frame_end = map(int, FR.split(':'))
if STILL:
    for f in [int(x) for x in STILL.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, '%s_%04d.png' % (SHOT, f)); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, SHOT + '_'); bpy.ops.render.render(animation=True)
print('COLS', COLS, 'tiles', len(tiles), 'tower', tower)
