# Blender 5.x: Carbon Date film world v3. One paper studio, contribution graphs of glass tiles.
# blender -b --factory-startup -noaudio -P world3.py -- --shot s6 --out DIR [--pct 50 --spp 32 --still 10,50 | --frames a:b]
import bpy, json, sys, math, os, datetime, random
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
OUT = arg('--out', '/tmp/out'); PCT = int(arg('--pct', '50')); SPP = int(arg('--spp', '32'))
SHOT = arg('--shot', 's6'); STILL = arg('--still'); FR = arg('--frames')
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = json.load(open(os.path.join(HERE, 'portfolio.json')))
PERS = json.load(open(os.path.join(HERE, 'persona.json')))
HON = json.load(open(os.path.join(HERE, 'honest.json')))
NUM = json.load(open(os.path.join(HERE, 'numbers.json')))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 6
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = PCT; sc.render.fps = 24
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
PAPER = srgb('#EDEBE5'); INK = srgb('#14161A'); GRID = srgb('#CBD8EA'); RED = srgb('#E5432A'); AMB = srgb('#D98A1F')
G = [srgb('#9BE9A8'), srgb('#40C463'), srgb('#216E39')]
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bgn = w.node_tree.nodes['Background']; bgn.inputs['Color'].default_value = (*PAPER, 1); bgn.inputs['Strength'].default_value = 1.05
def principled(name, color, rough=0.4, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.5, 0.5, 0.5)
    return m, b
M_TABLE, tbl = principled('table', PAPER, 0.65)
_nt = M_TABLE.node_tree; _out = _nt.nodes['Material Output']
_cd = _nt.nodes.new('ShaderNodeCameraData'); _mr = _nt.nodes.new('ShaderNodeMapRange')
_mr.inputs['From Min'].default_value = float(os.environ.get('FADE0', '60')); _mr.inputs['From Max'].default_value = float(os.environ.get('FADE1', '260'))
_em = _nt.nodes.new('ShaderNodeEmission'); _em.inputs['Color'].default_value = (*PAPER, 1); _em.inputs['Strength'].default_value = 1.05
_mx = _nt.nodes.new('ShaderNodeMixShader')
_nt.links.new(_cd.outputs['View Distance'], _mr.inputs['Value']); _nt.links.new(_mr.outputs['Result'], _mx.inputs['Fac'])
_nt.links.new(tbl.outputs['BSDF'], _mx.inputs[1]); _nt.links.new(_em.outputs['Emission'], _mx.inputs[2]); _nt.links.new(_mx.outputs['Shader'], _out.inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=6000); bpy.context.object.data.materials.append(M_TABLE)
M_TILE, tb = principled('tile', G[1], 0.14, coat=0.7, sss=0.3)
oi = M_TILE.node_tree.nodes.new('ShaderNodeObjectInfo'); M_TILE.node_tree.links.new(oi.outputs['Color'], tb.inputs['Base Color'])
M_GRID, _ = principled('grid', GRID, 0.75)
M_INK, _ = principled('ink', INK, 0.5)
M_TAG, _ = principled('tag', srgb('#F7F5EF'), 0.45)
bpy.ops.object.light_add(type='SUN', location=(0, 0, 50)); sun = bpy.context.object
sun.data.energy = 4.6; sun.data.angle = math.radians(7); sun.rotation_euler = (math.radians(42), 0, math.radians(-28))
DAY = 86400; WEEK = 7 * DAY
def utc(t): return datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
class Graph:
    def __init__(s, commits, x0=0.0, y0=0.0, extra_ts=()):
        s.commits = commits
        ts = [c['a'] for c in commits] + list(extra_ts)
        s.T0 = s.wk(min(ts)); s.T1 = s.wk(max(ts)) + WEEK
        s.cols = int(round((s.T1 - s.T0) / WEEK)); s.x0 = x0; s.y0 = y0
    def wk(s, t):
        d = utc(t); return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp() - ((d.weekday() + 1) % 7) * DAY
    def xy(s, t):
        col = int((s.wk(t) - s.T0) // WEEK); row = (utc(t).weekday() + 1) % 7
        return (s.x0 + col, s.y0 + (3 - row))
    def lattice(s, c0=None, c1=None):
        bpy.ops.mesh.primitive_cube_add(size=1); g0 = bpy.context.object; g0.scale = (0.86, 0.86, 0.02); bpy.ops.object.transform_apply(scale=True)
        g0.data.materials.append(M_GRID)
        for c in range(int(c0 or 0), int(min(c1 or s.cols, s.cols))):
            for r in range(7):
                o = g0.copy(); o.location = (s.x0 + c, s.y0 + (3 - r), 0.01); bpy.context.collection.objects.link(o)
        bpy.data.objects.remove(g0)
    def years(s, size=1.3):
        for y in range(utc(s.T0).year, utc(s.T1).year + 1):
            t = datetime.datetime(y, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
            if t < s.T0: t = s.T0
            bpy.ops.object.text_add(location=(s.xy(t)[0] - 0.4, s.y0 - 4.6, 0.005)); tx = bpy.context.object
            tx.data.body = str(y); tx.data.size = size; tx.data.materials.append(M_INK)
_proto = None
def tile_mesh():
    global _proto
    if _proto is None:
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (0.84, 0.84, 0.42); bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.07; bv.segments = 3
        bpy.ops.object.modifier_apply(modifier='b')
        o.data.materials.append(M_TILE); _proto = o.data; bpy.data.objects.remove(o)
    return _proto
def tile(loc, color):
    o = bpy.data.objects.new('t', tile_mesh()); bpy.context.collection.objects.link(o)
    o.location = loc; o.color = (*color, 1); return o
def key(o, f, loc=None, color=None, scale=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if color is not None: o.color = (*color, 1); o.keyframe_insert('color', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
def tiles_for(g, commits):
    cnt = {}; out = []; st = {}
    for c in commits: k = g.xy(c['a']); cnt[k] = cnt.get(k, 0) + 1
    mx = max(cnt.values())
    for c in sorted(commits, key=lambda c: c['a']):
        p = g.xy(c['a']); h = st.get(p, 0); st[p] = h + 1
        lvl = cnt[p] / mx; col = G[0 if lvl < 0.34 else 1 if lvl < 0.67 else 2]
        out.append((tile((p[0], p[1], 0.23 + h * 0.44), col), c, p, h, col))
    return out
def text(body, loc, size=0.6, rot=(0, 0, 0), mat=None, extrude=0.0, align='LEFT'):
    bpy.ops.object.text_add(location=loc); tx = bpy.context.object
    tx.data.body = body; tx.data.size = size; tx.data.extrude = extrude; tx.data.align_x = align
    tx.rotation_euler = rot; tx.data.materials.append(mat or M_INK); return tx
# ---------- camera ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4
tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt)
cam.constraints.new('TRACK_TO').target = tgt; cam.data.dof.focus_object = tgt
def ck(f, loc, look):
    cam.location = loc; cam.keyframe_insert('location', frame=f); tgt.location = look; tgt.keyframe_insert('location', frame=f)
N = 192
rnd = random.Random(11)
port = [c for c in PORT['commits']]
bad = [c for c in port if c.get('k') == 'impossible']
if SHOT in ('s1', 's2', 's3', 's5', 's6'):
    g = Graph(port, extra_ts=[c['f'] for c in bad])
    claim_end = max(g.xy(c['a'])[0] for c in port)
    g.lattice(0, claim_end + 30 if SHOT != 's6' else None); g.years()
    T = tiles_for(g, port)
    first = g.xy(min(c['a'] for c in port))
    if SHOT == 's1':
        for i, (o, c, p, h, col) in enumerate(T):
            f = 1 + int(i * 3.4); z = o.location.z
            key(o, f, (p[0], p[1], z + 6)); key(o, f + 8, (p[0], p[1], z))
        cam.data.lens = 70; cam.data.dof.aperture_fstop = 2.2
        ck(1, (first[0] - 3, -6.5, 1.9), (first[0] + 6, 0.5, 0.3)); ck(N, (first[0] + 22, -7.5, 2.6), (first[0] + 32, 0.5, 0.3))
    elif SHOT == 's2':
        cam.data.lens = 35; cam.data.dof.aperture_fstop = 9
        mid = claim_end / 2
        ck(1, (mid - 14, -16, 6), (mid - 2, 0, 0)); ck(N, (mid + 4, -34, 26), (mid + 2, 0, 0))
    elif SHOT == 's3':
        # the whole history appears in one frame: made in one go
        for o, c, p, h, col in T:
            o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
            o.hide_render = True; o.keyframe_insert('hide_render', frame=95)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=96)
        cam.data.lens = 35; cam.data.dof.aperture_fstop = 9
        mid = claim_end / 2
        ck(1, (mid + 6, -30, 20), (mid + 2, 0, 0)); ck(N, (mid + 10, -27, 17), (mid + 4, 0, 0))
    elif SHOT == 's5':
        # tiles lift and turn red; a tag shows the package and its publish date
        o0 = None
        for i, (o, c, p, h, col) in enumerate(T):
            if c.get('k') != 'impossible': continue
            f0 = 24 + int(rnd.random() * 60); z0 = o.location.z
            key(o, f0, (p[0], p[1], z0), col); key(o, f0 + 18, (p[0], p[1], z0 + 1.4), RED)
            if o0 is None: o0 = (o, p, z0)
        o, p, z0 = o0
        tagz = z0 + 2.3
        plate = bpy.ops.mesh.primitive_cube_add(size=1, location=(p[0] + 3.6, p[1] + 0.2, tagz)); pl = bpy.context.object
        pl.scale = (6.0, 0.05, 1.5); pl.data.materials.append(M_TAG); pl.rotation_euler = (math.radians(80), 0, 0)
        b0 = bad[0]
        name = b0['w'].replace('@', ' ')
        pub = utc(b0['f']).strftime('%-d %b %Y')
        t1 = text(name, (p[0] + 0.9, p[1] + 0.12, tagz + 0.2), 0.62, (math.radians(80), 0, 0))
        t2 = text('first published ' + pub, (p[0] + 0.9, p[1] + 0.12, tagz - 0.45), 0.42, (math.radians(80), 0, 0))
        for ob in (pl, t1, t2):
            ob.hide_render = True; ob.keyframe_insert('hide_render', frame=1); ob.hide_render = False; ob.keyframe_insert('hide_render', frame=70)
        cam.data.lens = 60; cam.data.dof.aperture_fstop = 3.2
        ck(1, (p[0] - 3, p[1] - 9, z0 + 2.5), (p[0] + 2, p[1], z0 + 1)); ck(N, (p[0] + 1, p[1] - 8, z0 + 3.4), (p[0] + 3.4, p[1], tagz - 0.2))
    elif SHOT == 's6':
        dests = {}
        for i, (o, c, p, h, col) in enumerate(T):
            if c.get('k') != 'impossible': continue
            d = g.xy(c['f']); s = dests.get(d, 0); dests[d] = s + 1
            f0 = 10 + int(rnd.random() * 40); z0 = o.location.z
            key(o, 1, (p[0], p[1], z0 + 1.4), RED)
            key(o, f0, (p[0], p[1], z0 + 1.4))
            mid = (p[0] + (d[0] - p[0]) * 0.5, (p[1] + d[1]) / 2, 14 + rnd.random() * 6)
            key(o, f0 + 100, mid); key(o, f0 + 210, (d[0], d[1], 0.23 + s * 0.44 + 0.6)); key(o, f0 + 222, (d[0], d[1], 0.23 + s * 0.44))
        d = list(dests.keys())[0]; H = dests[d] * 0.44
        lbl = text(utc(bad[0]['f']).strftime('%-d %b %Y'), (d[0] + 1.2, d[1] - 2.2, 0.005), 1.6)
        cam.data.lens = 28; cam.data.dof.aperture_fstop = 16
        ck(1, (claim_end * 0.5, -14, 5), (claim_end * 0.5 + 40, 0, 6))
        ck(150, ((claim_end + d[0]) / 2, -18, 10), (d[0], 0, 10))
        ck(300, (d[0] - 34, -36, H * 0.42), (d[0], d[1], H * 0.42))
        ck(384, (d[0] - 40, -44, H * 0.46), (d[0] - 6, d[1], H * 0.46))
        N = 384
elif SHOT == 's7':
    pc = PERS['commits']
    g = Graph(pc, extra_ts=[c['c'] for c in pc])
    g.lattice(); g.years()
    T = tiles_for(g, pc)
    dests = {}
    late = [(o, c, p, h, col) for (o, c, p, h, col) in T if c['c'] - c['a'] > DAY]
    for i, (o, c, p, h, col) in enumerate(late):
        d = g.xy(c['c']); s = dests.get(d, 0); dests[d] = s + 1
        f0 = 30 + int((p[0] / g.cols) * 70 + rnd.random() * 20); z0 = o.location.z
        lx, ly, lz = (s % 4) - 1.5, ((s // 4) % 4) - 1.5, s // 16
        key(o, f0, (p[0], p[1], z0), col); key(o, f0 + 12, (p[0], p[1], z0 + 1.2), AMB)
        key(o, f0 + 150, (d[0] + 3 + lx, d[1] + ly, 0.23 + lz * 0.44))
    d = max(dests, key=dests.get); H = dests[d] / 16 * 0.44; d = (d[0] + 3, d[1])
    big = max(c['c'] for c in pc)
    text(utc(late[0][1]['c']).strftime('%-d %b %Y'), (d[0] + 1.5, d[1] - 2.4, 0.005), 3.0)
    cam.data.lens = 28; cam.data.dof.aperture_fstop = 16
    ck(1, (g.cols * 0.15, -30, 12), (g.cols * 0.35, 0, 0))
    ck(170, (g.cols * 0.55, -60, 34), (g.cols * 0.8, 0, 6))
    ck(360, (d[0] - 70, -70, H * 0.9), (d[0] - 20, d[1], H * 0.35))
    N = 360
elif SHOT == 's8':
    N = 120
    hc = HON['commits'][-400:]
    g = Graph(hc); g.lattice(); g.years()
    T = tiles_for(g, hc)
    for i, (o, c, p, h, col) in enumerate(T):
        f0 = 6 + int(p[0] * 0.8) % 70; z0 = o.location.z
        key(o, f0, (p[0], p[1], z0)); key(o, f0 + 14, (p[0], p[1], z0 + 0.5)); key(o, f0 + 30, (p[0], p[1], z0))
    cam.data.lens = 40; cam.data.dof.aperture_fstop = 8
    ck(1, (g.cols * 0.2, -18, 9), (g.cols * 0.45, 0, 0)); ck(120, (g.cols * 0.4, -20, 10), (g.cols * 0.6, 0, 0))
elif SHOT == 's9':
    h = NUM['holdout']['carbon_date']
    honest, faked, caught, ff = h['honest'], h['faked'], h['caught'], h['false_flags']
    # one tile per test history: honest on the left, faked on the right
    def field(n, x0, cols=8):
        return [(x0 + (i % cols) * 1.15, (i // cols) * 1.15) for i in range(n)]
    HT = [tile((x, y, 0.23), G[1]) for (x, y) in field(honest, -12)]
    FT = [tile((x, y, 0.23), G[1]) for (x, y) in field(faked, 3)]
    idx = list(range(faked)); rnd.shuffle(idx); hit = set(idx[:caught])
    for i, o in enumerate(FT):
        if i in hit:
            f0 = 40 + int(rnd.random() * 80); x, y, z = o.location
            key(o, f0, (x, y, z), G[1]); key(o, f0 + 10, (x, y, z + 0.9), RED)
    fh = set(rnd.sample(range(honest), ff)) if ff else set()
    for i, o in enumerate(HT):
        if i in fh:
            f0 = 120; x, y, z = o.location; key(o, f0, (x, y, z), G[1]); key(o, f0 + 10, (x, y, z + 0.9), RED)
    text('%d honest' % honest, (-12, -2.4, 0.005), 1.0); text('%d faked' % faked, (3, -2.4, 0.005), 1.0)
    cam.data.lens = 35; cam.data.dof.aperture_fstop = 11
    ck(1, (-1, -22, 16), (-1, 3.5, 0)); ck(216, (-1, -19, 13), (-1, 3.5, 0))
    N = 216
elif SHOT == 's11':
    # the name, built from tiles on the grid (3x5 letters)
    F = {'C': ['01111','10000','10000','10000','01111'], 'A': ['01110','10001','11111','10001','10001'], 'R': ['11110','10001','11110','10010','10001'], 'B': ['11110','10001','11110','10001','11110'],
         'O': ['01110','10001','10001','10001','01110'], 'N': ['10001','11001','10101','10011','10001'], 'D': ['11110','10001','10001','10001','11110'], 'T': ['11111','00100','00100','00100','00100'], 'E': ['11111','10000','11110','10000','11111'], ' ': ['000'] * 5}
    word = 'CARBON DATE'; cells = []; x = 0
    for ch in word:
        rows = F[ch]
        for r, row in enumerate(rows):
            for c, b in enumerate(row):
                if b == '1': cells.append((x + c, 4 - r))
        x += len(rows[0]) + 1
    W_ = x - 1
    bpy.ops.mesh.primitive_cube_add(size=1); g0 = bpy.context.object; g0.scale = (0.86, 0.86, 0.02); bpy.ops.object.transform_apply(scale=True); g0.data.materials.append(M_GRID)
    for x in range(-2, W_ + 2):
        for y in range(-1, 6):
            o = g0.copy(); o.location = (x, y, 0.01); bpy.context.collection.objects.link(o)
    bpy.data.objects.remove(g0)
    order = sorted(cells, key=lambda c: (c[0], -c[1]))
    for i, (x, y) in enumerate(order):
        col = RED if i == len(order) - 1 else G[1]
        o = tile((x, y, 0.23), col)
        f = 1 + int(i * 1.2); key(o, f, (x, y, 9)); key(o, f + 10, (x, y, 0.23))
    cam.data.lens = 45; cam.data.dof.aperture_fstop = 11
    cam.data.lens = 50
    ck(1, (W_ / 2 - 8, -66, 26), (W_ / 2, 2, 0)); ck(N, (W_ / 2, -62, 32), (W_ / 2, 2, 0))
sc.frame_start, sc.frame_end = 1, N
if FR: sc.frame_start, sc.frame_end = map(int, FR.split(':'))
os.makedirs(OUT, exist_ok=True)
if STILL:
    for f in [int(x) for x in STILL.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, '%s_%04d.png' % (SHOT, f)); bpy.ops.render.render(write_still=True)
else:
    tmp = '/tmp/frames_' + SHOT; os.makedirs(tmp, exist_ok=True)
    sc.render.filepath = os.path.join(tmp, 'f_'); bpy.ops.render.render(animation=True)
    import subprocess
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-start_number', str(sc.frame_start), '-i', os.path.join(tmp, 'f_%04d.png'), '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', os.path.join(OUT, SHOT + '.mp4')], check=True)
print('SHOT', SHOT, 'frames', N)
