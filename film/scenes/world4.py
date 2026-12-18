# Blender 5.x: Carbon Date film, v2 world. Dark studio, glowing glass tiles, a laptop, type in the world.
# blender -b --factory-startup -noaudio -P world4.py -- --shot ID --out DIR [--pct 50 --spp 16] [--still 1,40]
import bpy, json, sys, math, os, datetime, random, subprocess
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
OUT = arg('--out', 'out'); PCT = int(arg('--pct', '50')); SPP = int(arg('--spp', '16')); SHOT = arg('--shot'); STILL = arg('--still')
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, f)))
PORT, PERS, HON, NUM = J('portfolio.json'), J('persona.json'), J('honest.json'), J('numbers.json')
FONT = os.path.join(HERE, 'fonts', 'Hanken.ttf'); MONO = os.path.join(HERE, 'fonts', 'PlexMono.ttf')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 6
sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = PCT; sc.render.fps = 24
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
BG = srgb('#0C0E11'); TABLE = srgb('#16191E'); GRID = srgb('#233041'); OFF = srgb('#F2EFE8')
G = [srgb('#0E4429'), srgb('#26A641'), srgb('#39D353')]; RED = srgb('#FF4A2B'); AMB = srgb('#F2A12E')
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (*srgb('#1A2029'), 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
def mat(name, color, rough=0.4, emit=0.0, coat=0.0, trans=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m, b
M_TABLE, _ = mat('table', TABLE, 0.45)
bpy.ops.mesh.primitive_plane_add(size=8000); bpy.context.object.data.materials.append(M_TABLE)
# tiles: colour per object; glass with inner glow
M_TILE, tb = mat('tile', G[1], 0.08, coat=1.0, trans=0.35)
nt = M_TILE.node_tree; oi = nt.nodes.new('ShaderNodeObjectInfo')
nt.links.new(oi.outputs['Color'], tb.inputs['Base Color']); nt.links.new(oi.outputs['Color'], tb.inputs['Emission Color'])
tb.inputs['Emission Strength'].default_value = 0.9
M_GRID, _ = mat('grid', GRID, 0.6)
M_TYPE, _ = mat('type', OFF, 0.5, emit=1.2)
M_TYPE_R, _ = mat('typer', RED, 0.5, emit=2.0)
M_TYPE_A, _ = mat('typea', AMB, 0.5, emit=2.0)
M_ALU, _ = mat('alu', srgb('#8C9096'), 0.28, metal=1.0)
def area(loc, rot, e, size, col=(1, 0.96, 0.9)):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.data.energy = e; L.data.size = size; L.data.color = col; L.rotation_euler = [math.radians(a) for a in rot]; return L
bpy.ops.object.light_add(type='SUN', location=(0, 0, 40)); KEY = bpy.context.object; KEY.data.energy = 2.2; KEY.data.angle = math.radians(12); KEY.rotation_euler = (math.radians(50), 0, math.radians(-35))
TOP = area((0, 0, 30), (0, 0, 0), 9000, 40, (0.9, 0.95, 1.0))
RIM = area((14, 18, 8), (-60, 0, 150), 7000, 14, (0.75, 0.85, 1.0))
DAY = 86400; WEEK = 7 * DAY
def utc(t): return datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
class Graph:
    def __init__(s, commits, extra=(), x0=0.0):
        ts = [c['a'] for c in commits] + list(extra)
        s.T0 = s.wk(min(ts)); s.T1 = s.wk(max(ts)) + WEEK; s.cols = int(round((s.T1 - s.T0) / WEEK)); s.x0 = x0
    def wk(s, t):
        d = utc(t); return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp() - ((d.weekday() + 1) % 7) * DAY
    def xy(s, t):
        return (s.x0 + int((s.wk(t) - s.T0) // WEEK), 3 - (utc(t).weekday() + 1) % 7)
    def lattice(s, c0=0, c1=None):
        bpy.ops.mesh.primitive_cube_add(size=1); g0 = bpy.context.object; g0.scale = (0.9, 0.9, 0.01); bpy.ops.object.transform_apply(scale=True); g0.data.materials.append(M_GRID)
        for c in range(int(c0), int(min(c1 or s.cols, s.cols))):
            for r in range(7):
                o = bpy.data.objects.new('g', g0.data); o.location = (s.x0 + c, 3 - r, 0.005); bpy.context.collection.objects.link(o)
        bpy.data.objects.remove(g0)
    def years(s, size=1.2):
        for y in range(utc(s.T0).year, utc(s.T1).year + 1):
            t = max(s.T0, datetime.datetime(y, 1, 1, tzinfo=datetime.timezone.utc).timestamp())
            text(str(y), (s.xy(t)[0] - 0.45, -4.8, 0.01), size, font=MONO)
_pm = None
def tile(loc, col):
    global _pm
    if _pm is None:
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (0.84, 0.84, 0.42); bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.08; bv.segments = 3; bpy.ops.object.modifier_apply(modifier='b')
        o.data.materials.append(M_TILE); _pm = o.data; bpy.data.objects.remove(o)
    o = bpy.data.objects.new('t', _pm); bpy.context.collection.objects.link(o); o.location = loc; o.color = (*col, 1); return o
def key(o, f, loc=None, col=None, rot=None, scale=None, hide=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if col is not None: o.color = (*col, 1); o.keyframe_insert('color', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)
    if hide is not None: o.hide_render = hide; o.keyframe_insert('hide_render', frame=f)
def text(body, loc, size, rot=(0, 0, 0), m=None, font=None, extrude=0.04, align='LEFT'):
    cu = bpy.data.curves.new('tx', 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align
    cu.font = bpy.data.fonts.load(font or FONT, check_existing=True)
    o = bpy.data.objects.new('tx', cu); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    cu.materials.append(m or M_TYPE); return o
def tiles_for(g, commits):
    cnt, st, out = {}, {}, []
    for c in commits: k = g.xy(c['a']); cnt[k] = cnt.get(k, 0) + 1
    mx = max(cnt.values())
    for c in sorted(commits, key=lambda c: c['a']):
        p = g.xy(c['a']); h = st.get(p, 0); st[p] = h + 1
        lv = cnt[p] / mx; col = G[0 if lv < 0.34 else 1 if lv < 0.67 else 2]
        out.append([tile((p[0], p[1], 0.22 + h * 0.44), col), c, p, h, col])
    return out
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
tgt = bpy.data.objects.new('tgt', None); bpy.context.collection.objects.link(tgt)
cam.constraints.new('TRACK_TO').target = tgt; cam.data.dof.focus_object = tgt
def ck(f, loc, look):
    cam.location = loc; cam.keyframe_insert('location', frame=f); tgt.location = look; tgt.keyframe_insert('location', frame=f)
def laptop(at=(0, 0, 0), screen_img=None, open_angle=105, movie=None, movie_offset=0, frames=200):
    # simple aluminium laptop: base, keyboard well, hinged lid with an emissive screen
    bx, by = 13.0, 9.0
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + 0.25)); base = bpy.context.object; base.scale = (bx, by, 0.5)
    b = base.modifiers.new('b', 'BEVEL'); b.width = 0.3; b.segments = 4; base.data.materials.append(M_ALU)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1] + 1.2, at[2] + 0.5)); kb = bpy.context.object; kb.scale = (bx * 0.86, by * 0.45, 0.04)
    km, _ = mat('kb', srgb('#1B1D21'), 0.6); kb.data.materials.append(km)
    piv = bpy.data.objects.new('hinge', None); bpy.context.collection.objects.link(piv); piv.location = (at[0], at[1] + by / 2, at[2] + 0.5)
    bpy.ops.mesh.primitive_cube_add(size=1); lid = bpy.context.object; lid.scale = (bx, 0.3, by); lid.location = (0, 0, by / 2); lid.parent = piv
    lb = lid.modifiers.new('b', 'BEVEL'); lb.width = 0.3; lb.segments = 4; lid.data.materials.append(M_ALU)
    bpy.ops.mesh.primitive_plane_add(size=1); bz = bpy.context.object; bz.scale = (bx * 0.97, by * 0.95, 1); bz.rotation_euler = (math.radians(90), 0, 0); bz.location = (0, -0.155, by / 2); bz.parent = piv
    bzm, _ = mat('bezel', srgb('#050607'), 0.2); bz.data.materials.append(bzm)
    bpy.ops.mesh.primitive_plane_add(size=1); scr = bpy.context.object; scr.scale = (bx * 0.9, bx * 0.9 * 9 / 16, 1); scr.rotation_euler = (math.radians(90), 0, 0)
    scr.location = (0, -0.165, by / 2); scr.parent = piv
    for ob in (base, lid):
        sm_ = ob.modifiers.new('s', 'SUBSURF'); sm_.levels = 1; sm_.render_levels = 2
    sm = bpy.data.materials.new('screen'); sm.use_nodes = True; n = sm.node_tree
    em = n.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0 if movie is not None else 22.0
    if movie is not None:
        im = bpy.data.images.load(movie); im.source = 'MOVIE'
        it = n.nodes.new('ShaderNodeTexImage'); it.image = im
        it.image_user.frame_duration = frames; it.image_user.frame_start = 1; it.image_user.frame_offset = movie_offset; it.image_user.use_auto_refresh = True
        n.links.new(it.outputs['Color'], em.inputs['Color'])
    elif screen_img is not None:
        it = n.nodes.new('ShaderNodeTexImage'); it.image = screen_img; n.links.new(it.outputs['Color'], em.inputs['Color'])
    n.links.new(em.outputs['Emission'], n.nodes['Material Output'].inputs['Surface']); scr.data.materials.append(sm)
    piv.rotation_euler = (math.radians(open_angle - 90), 0, 0)
    return piv, em
def graph_image(commits, w=1400, h=900):
    # the candidate's profile page as a dark screen: one contribution graph per year, stacked like on GitHub
    import numpy as np
    a = np.zeros((h, w, 4), dtype=np.float32); a[:, :, :3] = srgb('#0D1117'); a[:, :, 3] = 1
    cnt = {}
    for c in commits:
        d = utc(c['a']); jan1 = datetime.datetime(d.year, 1, 1, tzinfo=datetime.timezone.utc)
        off = (jan1.weekday() + 1) % 7; doy = (d - jan1).days + off
        k = (d.year, doy // 7, doy % 7); cnt[k] = cnt.get(k, 0) + 1
    years = sorted({k[0] for k in cnt}); cell = (w - 160) // 53; gap = 3
    for yi, y in enumerate(years):
        top = 120 + yi * (7 * cell + 70)
        for wk in range(53):
            for dw in range(7):
                v = cnt.get((y, wk, dw), 0); col = srgb('#1C2330') if v == 0 else (srgb('#39D353') if v >= 2 else srgb('#26A641'))
                x0 = 80 + wk * cell; y0 = top + dw * cell
                a[h - (y0 + cell - gap):h - y0, x0:x0 + cell - gap, :3] = col
    img = bpy.data.images.new('screen', w, h); img.pixels.foreach_set(a.ravel()); img.update(); return img
rnd = random.Random(11); N = 96
port = PORT['commits']; bad = [c for c in port if c.get('k') == 'impossible']
pers = PERS['commits']; sit = PERS['summary']['one_sitting']
if SHOT == 'd1':   # compact: the 2019 graph on the left, the publish day on the right, the commits fly across
    N = 168; ordered = sorted(port, key=lambda c: c['a']); lst = []
    t0 = min(c['a'] for c in port)
    for i, c in enumerate(ordered):
        wk_ = int((c['a'] - t0) // WEEK); x = -26 + wk_ * 0.12; y = 3 - (utc(c['a']).weekday() + 1) % 7
        o = tile((x, y, 0.22), G[1]); lst.append((o, x, y))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(22, 0, 0.02)); pl = bpy.context.object; pl.scale = (3, 3, 0.04); pl.data.materials.append(M_TYPE_R)
    text('2019', (-24, 8, 0.0), 4.0, (math.radians(90), 0, 0))
    text(utc(bad[0]['f']).strftime('%-d %b %Y'), (10.0, 8, 0.0), 3.0, (math.radians(90), 0, 0), m=M_TYPE_R)
    for i, (o, x, y) in enumerate(lst):
        f0 = 14 + int(rnd.random() * 26)
        key(o, f0, (x, y, 0.22), G[1]); key(o, f0 + 10, (x, y, 1.3), RED)
        f1 = 46 + int(i * 1.3)
        key(o, f1, (x, y, 1.3)); key(o, f1 + 36, ((x + 22) / 2, 0, 9 + rnd.random() * 2)); key(o, f1 + 70, (22, 0, 0.22 + i * 0.44))
    cam.data.lens = 30; cam.data.dof.aperture_fstop = 16
    ck(1, (-6, -46, 12), (-4, 0, 4)); ck(N, (2, -50, 16), (2, 0, 7))
elif SHOT in ('l0', 'l1', 'l2', 'l3'):
    mv = {'l0': ('github.mp4', 0, 168), 'l1': ('home.mp4', 60, 168), 'l2': ('portfolio.mp4', 84, 96), 'l3': ('candidate.mp4', 24, 120)}[SHOT]
    N = mv[2]
    piv, em = laptop((0, 0, 0), movie=os.path.join(HERE, 'caps', mv[0]), movie_offset=mv[1], frames=N + mv[1] + 10)
    cam.data.lens = 50; cam.data.dof.aperture_fstop = 4
    sc_c = (0, 4.4, 4.6)
    cam.data.dof.aperture_fstop = 9
    ck(1, (-11, -16, 7.5), sc_c); ck(int(N * 0.5), (-5, -15, 6.5), sc_c); ck(N, (-2, -14.5, 6), sc_c)
elif SHOT in ('a1', 'a2', 'a3'):
    img = graph_image(port)
    piv, em = laptop((0, 0, 0), img)
    if SHOT == 'a1':   # dark desk; the screen wakes; slow push past the lid edge (parallax)
        N = 120; key_ = em.inputs['Strength']
        key_.default_value = 0.0; key_.keyframe_insert('default_value', frame=1); key_.default_value = 22.0; key_.keyframe_insert('default_value', frame=30)
        cam.data.lens = 40; cam.data.dof.aperture_fstop = 2.0
        ck(1, (-15, -22, 9), (0, 3, 5)); ck(N, (-6, -15, 7), (0, 4, 5))
    elif SHOT == 'a2':   # close on the screen, lateral move
        N = 96; cam.data.lens = 65; cam.data.dof.aperture_fstop = 2.2
        ck(1, (-5, -9, 6), (-1, 4, 5.5)); ck(N, (4, -9, 6.5), (1.5, 4, 5.5))
    else:   # the tiles rise out of the screen and fall onto the table
        N = 144; g = Graph(port); sx = 0.35
        for i, c in enumerate(sorted(port, key=lambda c: c['a'])):
            p = g.xy(c['a']); f0 = 8 + int(i * 1.4)
            o = tile((0, 0, 0), G[1]); o.scale = (0.2, 0.2, 0.2)
            sp = (-5.5 + p[0] / g.cols * 11, 4.4, 5 + p[1] * 0.4)
            dst = (-12 + p[0] * 0.6, -6 - (3 - p[1]) * 0.7, 0.13)
            key(o, 1, sp, hide=True); key(o, f0, sp, hide=False, scale=(0.2, 0.2, 0.2))
            key(o, f0 + 14, ((sp[0] + dst[0]) / 2, (sp[1] + dst[1]) / 2, 9), scale=(0.55, 0.55, 0.55)); key(o, f0 + 30, dst, scale=(0.55, 0.55, 0.55))
        cam.data.lens = 35; cam.data.dof.aperture_fstop = 4
        ck(1, (-16, -24, 10), (-2, 0, 4)); ck(N, (-22, -20, 6), (-8, -5, 1))
elif SHOT in ('b1', 'b2', 'c1', 'c2', 'd1', 'd2'):
    g = Graph(port, extra=[c['f'] for c in bad]); cend = max(g.xy(c['a'])[0] for c in port)
    g.lattice(0, None if SHOT in ('d1', 'd2') else cend + 25); g.years()
    T = tiles_for(g, port); first = g.xy(min(c['a'] for c in port))
    M_GRID.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*srgb('#2E4A6B'), 1); M_GRID.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6
    if SHOT == 'b1':   # low and close along the rows, moving
        N = 96; cam.data.lens = 50; cam.data.dof.aperture_fstop = 1.8
        ck(1, (first[0] - 2, -2.4, 0.9), (first[0] + 8, 1, 0.3)); ck(N, (first[0] + 20, -2.6, 1.1), (first[0] + 30, 1, 0.3))
    elif SHOT == 'b2':   # git lets anyone write any date: a tile slides back in time on its own
        N = 96; o = T[-1][0]; p = T[-1][2]
        key(o, 10, o.location.copy()); key(o, 70, (p[0] - 30, p[1], o.location.z))
        cam.data.lens = 35; cam.data.dof.aperture_fstop = 5
        ck(1, (p[0] - 4, -12, 4), (p[0] - 6, 0, 0)); ck(N, (p[0] - 26, -12, 4), (p[0] - 28, 0, 0))
    elif SHOT == 'c1':   # one tile lifts, turns red, and its label stands up next to it
        N = 120; o, c, p, h, col = next(t for t in T if t[1].get('k') == 'impossible')
        key(o, 12, o.location.copy(), col); key(o, 36, (p[0], p[1], 2.2), RED); key(o, 36, rot=(0, 0, 0)); key(o, N, rot=(0, 0, math.radians(40)))
        name = c['w'].replace('@', '  '); pub = utc(c['f']).strftime('%-d %b %Y')
        t1 = text(name, (p[0] + 1.6, p[1] - 0.2, 2.6), 0.9, (math.radians(90), 0, 0), font=MONO)
        t2 = text('first published ' + pub, (p[0] + 1.6, p[1] - 0.2, 1.6), 0.62, (math.radians(90), 0, 0), m=M_TYPE_R)
        for t in (t1, t2): key(t, 1, hide=True); key(t, 44, hide=False)
        cam.data.lens = 55; cam.data.dof.aperture_fstop = 2.4
        ck(1, (p[0] - 2, p[1] - 9, 3.4), (p[0] + 1.5, p[1], 2)); ck(N, (p[0] + 3, p[1] - 8, 3.0), (p[0] + 3, p[1], 2))
    elif SHOT == 'c2':   # all the impossible tiles light up red where they stand
        N = 96
        for o, c, p, h, col in T:
            if c.get('k') == 'impossible': f0 = 8 + int(rnd.random() * 40); key(o, f0, o.location.copy(), col); key(o, f0 + 10, (p[0], p[1], o.location.z + 0.9), RED)
        cam.data.lens = 28; cam.data.dof.aperture_fstop = 8
        ck(1, (cend * 0.2, -14, 6), (cend * 0.45, 0, 0)); ck(N, (cend * 0.55, -15, 7), (cend * 0.75, 0, 0))
    else:   # d1/d2: the flight to the day the contents existed, and the tower
        dests = {}
        for o, c, p, h, col in T:
            if c.get('k') != 'impossible': continue
            d = g.xy(c['f']); s = dests.get(d, 0); dests[d] = s + 1
            f0 = 4 + int(rnd.random() * 30)
            key(o, 1, (p[0], p[1], o.location.z + 0.9), RED); key(o, f0, (p[0], p[1], o.location.z + 0.9))
            mid = ((p[0] + d[0]) / 2, (p[1] + d[1]) / 2, 10 + rnd.random() * 5)
            key(o, f0 + 70, mid); key(o, f0 + 140, (d[0], d[1], 0.22 + s * 0.44 + 0.5)); key(o, f0 + 150, (d[0], d[1], 0.22 + s * 0.44))
        d = list(dests)[0]; H = dests[d] * 0.44
        lbl = text(utc(bad[0]['f']).strftime('%-d %b %Y'), (d[0] + 1.4, d[1] - 2.4, 0.01), 1.4, font=MONO, m=M_TYPE_R)
        if SHOT == 'd1':   # the swarm leaves 2019 and lands on the day the packages were published
            N = 168; cam.data.lens = 28; cam.data.dof.aperture_fstop = 11
            y0 = text('2019', (first[0] - 1, 6, 0.0), 6.0, (math.radians(90), 0, 0))
            y1 = text(utc(bad[0]['f']).strftime('%-d %b %Y'), (d[0] - 6, 6, 0.0), 4.0, (math.radians(90), 0, 0), m=M_TYPE_R)
            ck(1, (first[0] + 14, -26, 8), (first[0] + 10, 0, 4)); ck(40, (first[0] + 30, -30, 12), (first[0] + 40, 0, 8))
            ck(110, (d[0] - 60, -34, 14), (d[0] - 20, 0, 9)); ck(N, (d[0] - 22, -30, 9), (d[0], 2, 7))
        else:   # the tower lands; the headline sits in the world
            N = 120
            h1 = text(str(len(bad)) + ' commits.', (d[0] - 14, d[1] + 6, H * 0.62), 2.6, (math.radians(90), 0, 0))
            h2 = text('Too new.', (d[0] - 14, d[1] + 6, H * 0.62 - 3.4), 2.6, (math.radians(90), 0, 0), m=M_TYPE_R)
            for t in (h1, h2): key(t, 1, hide=True); key(t, 40, hide=False)
            cam.data.lens = 32; cam.data.dof.aperture_fstop = 8
            ck(150, (d[0] - 20, -20, H * 0.3), (d[0] - 4, d[1], H * 0.5)); ck(150 + N, (d[0] - 26, -26, H * 0.5), (d[0] - 6, d[1], H * 0.55))
            for t in (h1, h2): t.animation_data_clear(); key(t, 150, hide=True); key(t, 175, hide=False)
            D2_START = 150
elif SHOT in ('e1', 'e2', 'e3'):
    g = Graph(pers, extra=[c['c'] for c in pers]); g.lattice(); g.years()
    T = tiles_for(g, pers); late = [t for t in T if t[1]['c'] - t[1]['a'] > DAY]
    dests = {}
    for o, c, p, h, col in late:
        d = g.xy(c['c']); s = dests.get(d, 0); dests[d] = s + 1
        lx, ly, lz = (s % 5) - 2, ((s // 5) % 5) - 2, s // 25
        f0 = (5 if SHOT == 'e2' else 900) + int((p[0] / g.cols) * 50 + rnd.random() * 15)
        key(o, f0, (p[0], p[1], o.location.z), col); key(o, f0 + 10, (p[0], p[1], o.location.z + 1.0), AMB)
        key(o, f0 + 110, (d[0] + 3 + lx, d[1] + ly, 0.22 + lz * 0.44))
    d = max(dests, key=dests.get); d = (d[0] + 3, d[1]); H = (max(dests.values()) // 25 + 1) * 0.44
    if SHOT == 'e1':   # five and a half years of green, low and moving
        N = 120; cam.data.lens = 35; cam.data.dof.aperture_fstop = 3
        ck(1, (g.cols * 0.15, -5, 2), (g.cols * 0.3, 0, 0.5)); ck(N, (g.cols * 0.45, -5, 2.2), (g.cols * 0.6, 0, 0.5))
    elif SHOT == 'e2':   # all of it lifts and pours into one afternoon
        N = 192; cam.data.lens = 28; cam.data.dof.aperture_fstop = 11
        ck(1, (g.cols * 0.5, -40, 22), (g.cols * 0.7, 0, 2)); ck(N, (d[0] - 40, -44, 18), (d[0] - 4, d[1], 4))
    else:   # the block, with the numbers in the world
        N = 120
        for o, c, p, h, col in late:   # already landed
            o.animation_data_clear(); dd = g.xy(c['c']); s = dests.setdefault(('n',) + dd, 0); dests[('n',) + dd] += 1
            o.location = (dd[0] + 3 + (s % 5) - 2, dd[1] + ((s // 5) % 5) - 2, 0.22 + (s // 25) * 0.44); o.color = (*AMB, 1)
        h1 = text('%d commits.' % sit['commits'], (d[0] - 26, d[1] + 8, 9), 3.2, (math.radians(90), 0, 0))
        mins = round((datetime.datetime.fromisoformat(sit['committed_to'].replace('Z', '+00:00')) - datetime.datetime.fromisoformat(sit['committed_from'].replace('Z', '+00:00'))).total_seconds() / 60)
        h2 = text('%d minutes.' % mins, (d[0] - 26, d[1] + 8, 5), 3.2, (math.radians(90), 0, 0), m=M_TYPE_A)
        for t in (h1, h2): key(t, 1, hide=True); key(t, 30, hide=False)
        cam.data.lens = 30; cam.data.dof.aperture_fstop = 9
        ck(1, (d[0] - 30, -30, 9), (d[0] - 10, d[1], 6)); ck(N, (d[0] - 38, -36, 11), (d[0] - 12, d[1], 6))
elif SHOT == 'f1':   # the held-out test: one tile per repository
    h = NUM['holdout']['carbon_date']; honest, faked, caught, ff = h['honest'], h['faked'], h['caught'], h['false_flags']
    fld = lambda n, x0, cols: [(x0 + (i % cols) * 1.15, (i // cols) * 1.15) for i in range(n)]
    HT = [tile((x, y, 0.22), G[1]) for x, y in fld(honest, -14, 9)]
    FT = [tile((x, y, 0.22), G[1]) for x, y in fld(faked, 4, 5)]
    idx = list(range(faked)); rnd.shuffle(idx); hit = set(idx[:caught])
    for i, o in enumerate(FT):
        if i in hit: f0 = 30 + int(rnd.random() * 70); x, y, z = o.location; key(o, f0, (x, y, z), G[1]); key(o, f0 + 10, (x, y, z + 1.0), RED)
    for i in (rnd.sample(range(honest), ff) if ff else []):
        o = HT[i]; x, y, z = o.location; key(o, 90, (x, y, z), G[1]); key(o, 100, (x, y, z + 1.0), RED)
    text('%d honest developers' % honest, (-14, -3.0, 0.01), 1.3); text('%d faked histories' % faked, (4, -3.0, 0.01), 1.3)
    t1 = text('%d of %d honest flagged' % (ff, honest), (-14, 8, 3.5), 1.5, (math.radians(90), 0, 0))
    t2 = text('%d of %d fakes caught' % (caught, faked), (4, 8, 3.5), 1.5, (math.radians(90), 0, 0), m=M_TYPE_R)
    for t in (t1, t2): key(t, 1, hide=True); key(t, 110, hide=False)
    N = 168; cam.data.lens = 35; cam.data.dof.aperture_fstop = 10
    ck(1, (-4, -30, 12), (-2, 3, 2)); ck(N, (0, -27, 11), (0, 3, 2.5))
elif SHOT == 'f2':   # careful fakes: what a reader of the log sees vs what the clocks see
    s4 = NUM['set4']; n = s4['carbon_date']['faked']; ours = s4['carbon_date']['caught']; llm = s4['model_reading_log']['caught']
    fld = lambda x0, y0: [(x0 + (i % 10) * 1.15, y0 + (i // 10) * 1.15) for i in range(n)]
    A = [tile((x, y, 0.22), G[1]) for x, y in fld(-14, 0)]
    B = [tile((x, y, 0.22), G[1]) for x, y in fld(3, 0)]
    for i, o in enumerate(A):
        if i < llm: x, y, z = o.location; f0 = 40 + i * 6; key(o, f0, (x, y, z), G[1]); key(o, f0 + 10, (x, y, z + 1.0), RED)
    for i in range(ours):
        o = B[i]; x, y, z = o.location; f0 = 70 + int(i * 1.6); key(o, f0, (x, y, z), G[1]); key(o, f0 + 10, (x, y, z + 1.0), RED)
    text('30 real portfolios, re-dated', (-14, -3.0, 0.01), 1.3); text('the same 30, re-dated', (3, -3.0, 0.01), 1.3)
    t1 = text('AI reading the log: %d of %d' % (llm, n), (-14, 6, 3.2), 1.25, (math.radians(90), 0, 0))
    t2 = text('Carbon Date: %d of %d' % (ours, n), (3, 6, 3.2), 1.25, (math.radians(90), 0, 0), m=M_TYPE_R)
    key(t1, 1, hide=True); key(t1, 30, hide=False); key(t2, 1, hide=True); key(t2, 66, hide=False)
    t3 = text('Honest originals: %d asked, %d proven' % (s4['carbon_date']['false_flags'], s4['carbon_date_proof_only']['false_flags']), (3, 6, 1.7), 0.85, (math.radians(90), 0, 0))
    key(t3, 1, hide=True); key(t3, 110, hide=False)
    N = 216; cam.data.lens = 35; cam.data.dof.aperture_fstop = 10
    ck(1, (-4, -30, 13), (-2, 3, 2)); ck(N, (-1, -27, 12), (0, 3, 2.5))
elif SHOT == 'g1':   # an honest history: tiles breathe but stay
    hc = HON['commits'][-500:]; g = Graph(hc); g.lattice(); T = tiles_for(g, hc)
    for o, c, p, h, col in T:
        f0 = 4 + int(p[0] * 0.9) % 60; z = o.location.z; key(o, f0, (p[0], p[1], z)); key(o, f0 + 12, (p[0], p[1], z + 0.6)); key(o, f0 + 26, (p[0], p[1], z))
    N = 120; cam.data.lens = 40; cam.data.dof.aperture_fstop = 3
    ck(1, (g.cols * 0.2, -9, 3.5), (g.cols * 0.35, 0, 0)); ck(N, (g.cols * 0.45, -9, 4), (g.cols * 0.6, 0, 0))
elif SHOT == 'h1':   # the name built from tiles, the last one red
    F = {'C': ['01111','10000','10000','10000','01111'], 'A': ['01110','10001','11111','10001','10001'], 'R': ['11110','10001','11110','10010','10001'], 'B': ['11110','10001','11110','10001','11110'],
         'O': ['01110','10001','10001','10001','01110'], 'N': ['10001','11001','10101','10011','10001'], 'D': ['11110','10001','10001','10001','11110'], 'T': ['11111','00100','00100','00100','00100'], 'E': ['11111','10000','11110','10000','11111'], ' ': ['000'] * 5}
    cells, x = [], 0
    for ch in 'CARBON DATE':
        for r, row in enumerate(F[ch]):
            for c, b in enumerate(row):
                if b == '1': cells.append((x + c, 4 - r))
        x += len(F[ch][0]) + 1
    W_ = x - 1
    for i, (cx, cy) in enumerate(sorted(cells, key=lambda c: (c[0], -c[1]))):
        o = tile((cx, cy, 0.22), RED if i == len(cells) - 1 else G[1 + (i % 2)]); f = 1 + int(i * 0.9); key(o, f, (cx, cy, 10)); key(o, f + 12, (cx, cy, 0.22))
    url = text('hk-hackthehalls.fly.dev', (W_ / 2, -3.2, 0.01), 1.1, font=MONO, align='CENTER'); key(url, 1, hide=True); key(url, 120, hide=False)
    N = 168; cam.data.lens = 45; cam.data.dof.aperture_fstop = 11
    cam.data.lens = 35
    ck(1, (W_ / 2 - 8, -62, 30), (W_ / 2, 1, 0)); ck(N, (W_ / 2, -56, 34), (W_ / 2, 1, 0))
sc.frame_start, sc.frame_end = (D2_START, D2_START + N) if 'D2_START' in globals() else (1, N)
os.makedirs(OUT, exist_ok=True)
if STILL:
    for f in [int(v) for v in STILL.split(',')]:
        sc.frame_set(f); sc.render.filepath = os.path.join(OUT, '%s_%04d.png' % (SHOT, f)); bpy.ops.render.render(write_still=True)
else:
    tmp = '/tmp/fr_' + SHOT; os.makedirs(tmp, exist_ok=True); sc.render.filepath = os.path.join(tmp, 'f_'); bpy.ops.render.render(animation=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-start_number', str(sc.frame_start), '-i', os.path.join(tmp, 'f_%04d.png'), '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', os.path.join(OUT, SHOT + '.mp4')], check=True)
print('SHOT', SHOT, 'frames', N)
