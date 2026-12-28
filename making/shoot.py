"""blender -b -P shoot.py -- mode name ...
test  name[,name] u   : one still each -> frames/test/
seq   name frames res samples orbit outdir
hero  frames w h samples outdir [phone]"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *
import objects as O

a = sys.argv[sys.argv.index('--') + 1:]
NIGHT = 'night' in a
a = [x for x in a if x != 'night']
TX = .13
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames')
sc = lambda: bpy.context.scene


def setup(name, res, samples, **kw):
    reset()
    s = studio(res, samples, night=NIGHT)
    root = empty()
    up = O.ALL[name](root, **kw)
    az, el, dist, tz, turn = O.VIEW[name]
    root.rotation_euler.z = math.radians(turn)
    # loose helper meshes are left at the origin by nobody; make sure of it
    return s, root, up


def shot(path):
    sc().render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('DONE', os.path.basename(path), round(time.time() - t, 1), flush=True)


def beam(s, path, samples=24):
    """only the lamp, falling on a plain table; everything else is cut out. Laid over the shadow later."""
    S = sc()
    keep = []
    fl = s['floor']
    fl.is_shadow_catcher = False
    for o in S.objects:
        if o.type == 'LIGHT' and o.name[:5] != 'spill':
            keep.append((o, 'hide_render', o.hide_render)); o.hide_render = True
        elif o.type in ('MESH', 'CURVE', 'FONT') and o is not fl:
            keep.append((o, 'is_holdout', o.is_holdout)); o.is_holdout = True
    bg = next(n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND')
    w, bg.inputs[1].default_value = bg.inputs[1].default_value, 0
    vt, S.view_settings.view_transform = S.view_settings.view_transform, 'Raw'
    sm, S.cycles.samples = S.cycles.samples, samples
    lamp = [o for o in S.objects if o.name[:5] == 'spill']
    for o in lamp: o.data.energy *= 1.1
    shot(path)
    S.cycles.samples, S.view_settings.view_transform = sm, vt
    for o in lamp: o.data.energy /= 1.1
    bg.inputs[1].default_value = w
    for o, k, v in keep:
        setattr(o, k, v)
    fl.is_shadow_catcher = True


if a[0] == 'test':
    us = [float(x) for x in a[2].split(',')]
    for n in a[1].split(','):
        s, root, up = setup(n, (640, 640), 40)
        az, el, dist, tz, turn = O.VIEW[n]
        for u in us:
            up(u)
            camera(s['cam'], az, el, dist, (TX, 0, tz))
            shot(f'{OUT}/test/{n}-{int(u*100):03d}{"n" if NIGHT else ""}.png')
            if n == 'lamp' and u > .69: beam(s, f'{OUT}/test/{n}-{int(u*100):03d}{"n" if NIGHT else ""}.beam.png')
elif a[0] == 'seq':
    n, N, res, smp, orbit, out = a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), a[6]
    kw = dict(steps=N) if n == 'rooms' else {}
    s, root, up = setup(n, (res, res), smp, **kw)
    az, el, dist, tz, turn = O.VIEW[n]
    for i in range(N):
        u = i / N if n == 'rooms' and not orbit else i / (N - 1)
        up(u)
        root.rotation_euler.z = math.radians(turn - orbit / 2 + orbit * u)
        camera(s['cam'], az, el, dist, (TX, 0, tz))
        shot(f'{OUT}/{out}/{n}/{i:03d}.png')
        if n == 'lamp' and u >= .695: beam(s, f'{OUT}/{out}/lampbeam/{i:03d}.png')
elif a[0] == 'hero':
    N, W, H, smp, out = int(a[1]), int(a[2]), int(a[3]), int(a[4]), a[5]
    only = [int(x) for x in a[6].split(',')] if len(a) > 6 else range(N)
    reset()
    s = studio((W, H), smp, night=NIGHT)
    # name, x, y, turn, state
    LAY = [('beads', -4.55, .15, -24, .5), ('sandglass', -2.93, .05, 8, .55), ('tin', -1.22, -.15, -8, 1.), ('specimen', .82, .20, -10, 1.),
           ('lamp', 2.92, .05, 6, 1.), ('rooms', 4.90, -.20, 12, .3)]
    for n, x, y, turn, u in LAY:
        r = empty(None, (x, y, 0), (0, 0, math.radians(turn)))
        kw = dict(lean=.42) if n == 'rooms' else {}
        O.ALL[n](r, **kw)(u)
    s['rim'].data.energy = 480 if NIGHT else 420
    s['rim'].data.size = 5
    s['rim'].location = (2, 6.5, 5.0)
    aim(s['rim'], s['rim'].location, (0, 0, .6))
    s['strip'].data.energy = 26 if NIGHT else 160
    s['strip'].data.size = 6
    aim(s['strip'], (0, -10, 4.5), (0, 0, .8))
    camera(s['cam'], 0, 11, 26, (.15, 0, .92), lens=36 * 26 / 12.3)
    k = bpy.data.lights.new('sun', 'SUN')
    s['key'].hide_render = True
    s['key'] = link(bpy.data.objects.new('sun', k))
    k.angle = math.radians(2.6)
    for i in only:
        f = i / (N - 1) * 2 - 1            # -1 light from the left, 1 from the right
        az = f * 112
        el = 17 + 35 * math.cos(f * math.pi / 2)
        A, E = math.radians(az), math.radians(el)
        p = (math.sin(A) * math.cos(E) * 10, -math.cos(A) * math.cos(E) * 10, math.sin(E) * 10)
        aim(s['key'], p, (0, 0, 0))
        warm = abs(f) ** 1.5
        k.color = (1, mix(.965, .82, warm), mix(.91, .62, warm))
        k.energy = mix(3.3, 4.4, warm)
        if NIGHT:
            k.color = (1, mix(.84, .70, warm), mix(.62, .42, warm))
            k.energy = mix(2.1, 2.7, warm)
        shot(f'{OUT}/{out}/{i:03d}.png')
        if i == only[0]: beam(s, f'{OUT}/{out}/beam.png')
