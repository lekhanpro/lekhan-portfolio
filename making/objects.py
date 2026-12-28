"""The objects. Each builder returns update(u), u from 0 to 1."""
from kit import *
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))


# 1 ---- CycleCare: a ring of 28 beads, one of them half certain
def beads(root):
    box(1.0, .34, .13, wood(), root, bev=.02)
    # a shallow brass cradle the ring rolls in
    for y in (-.10, .10):
        plate([[(.30 * math.cos(math.pi * i / 24), .115 * math.sin(math.pi * i / 24)) for i in range(25)]], .016, brass(), root, (0, y + .008, .125), (math.pi / 2, 0, 0), bev=.004)
    R, n = .74, 28
    wheel = empty(root, (0, 0, .15 + R + .055))
    tube([(R * math.cos(2 * math.pi * i / 64), 0, R * math.sin(2 * math.pi * i / 64)) for i in range(64)], .010, brass(), wheel, cyclic=True)
    pitch = 2 * math.pi / n
    wd = wood('bead', (.028, .0135, .0085), (.150, .070, .036))
    for i in range(n):
        a = math.pi / 2 - (0 if i == 0 else (.2125 + .1625 * (i - 1)) / R * (2 * math.pi * R / (27 * .1625 + .2625)) )
        e = empty(wheel, (R * math.cos(a), 0, R * math.sin(a)), (0, -a, 0))  # local z is along the radius
        r = .079
        prof = []
        for k in range(21):
            th = math.pi * k / 20
            rr = max(.013, r * math.sin(th))
            prof.append((rr, -r * .92 * math.cos(th)))
        if i == 0:
            # half lacquered, half only drawn in wire
            q = .118
            half = [(max(.0131, q * math.sin(math.pi * k / 48)), -q * math.cos(math.pi * k / 48)) for k in range(25)]
            half += [(q * .90, 0)]
            lathe(half, red(), e, seg=64)
            # the open side is dull, so that it never flashes white
            lathe([(q * .90, 0), (q * .88, -.014), (.0131, -.014)], plain('dullred', (.42, .020, .010), 0., .85), e, seg=64)
            for k in range(9):
                f = 2 * math.pi * k / 9
                tube([(q * math.cos(x) * math.cos(f), q * math.cos(x) * math.sin(f), q * math.sin(x)) for x in [math.pi / 2 * j / 10 for j in range(11)]], .0034, red(), e)
            for x in (.42, .85):
                rr = q * math.cos(x)
                tube([(rr * math.cos(t), rr * math.sin(t), q * math.sin(x)) for t in [2 * math.pi * j / 40 for j in range(40)]], .0030, red(), e, cyclic=True)
        else:
            m = brass() if i in (2, 3, 4, 5, 6) else wd
            lathe(prof, m, e, rot=(0, 0, i * 1.7), seg=40)
    # beads sit across the wire: turn each so its hole follows the ring
    for e in wheel.children:
        if e.type == 'EMPTY':
            e.rotation_euler = (0, e.rotation_euler.y + math.pi / 2 + math.pi / 2, 0)

    def up(u):
        # rolls on, bead by bead, with a small settle at every step
        x = -5 + u * 10
        k = math.floor(x)
        f = ease(min(1, (x - k) * 1.35))
        wheel.rotation_euler = (0, (k + f) * pitch, 0)
    return up


# 2 ---- Rewind: sand that falls up
def glass_r(z, H=.72, R=.36, neck=.024):
    u = min(1, abs(z) / H)
    s = ease(min(1, u / .66)) ** .85
    if u > .66:
        s = 1 - .22 * ((u - .66) / .34) ** 2.2
    return neck + (R - neck) * s


def heap_profile(vol, H=.72, k=.42):
    """sand standing on the floor of the lower bulb, as an (r,z) outline"""
    N = 90

    def prof(zc):
        pts = [(0, -H + .012)]
        for i in range(N + 1):
            z = -H + .012 + i * (H - .02) / N
            r = glass_r(z) - .010
            if z >= zc - k * r:
                break
            pts.append((r, z))
        r0, z0 = pts[-1]
        r0 = min(r0, max(.001, (zc - z0) / k)) if len(pts) < 3 else r0
        for j in range(1, 15):
            r = r0 * (1 - j / 14)
            # rounded tip, and a gentle skirt at the glass
            pts.append((max(0, r), zc - k * math.sqrt(r * r + .0016) + .04 * k - .012 * math.sin(math.pi * r / max(r0, .01))))
        return pts

    def volume(p):
        v = 0
        for (r1, z1), (r2, z2) in zip(p, p[1:]):
            v += math.pi * (z2 - z1) * (r1 * r1 + r1 * r2 + r2 * r2) / 3
        return v
    lo, hi = -H + .013, 0
    for _ in range(26):
        m = (lo + hi) / 2
        if volume(prof(m)) < vol:
            lo = m
        else:
            hi = m
    return prof(lo), lo


def sand_mat():
    if 'sand' in M:
        return M['sand']
    m = plain('sand', (.60, .035, .014), 0., .8, bump=.9, bscale=70)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 85
    tc = next(n for n in nt.nodes if n.type == 'TEX_COORD')
    nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (.34, .012, .006, 1)
    r.color_ramp.elements[1].color = (.86, .075, .030, 1)
    nt.links.new(v.outputs['Color'], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs['Base Color'])
    return m


def sandglass(root):
    H = .72
    cz = .13 + H + .02
    for z in (0, cz * 2 - .13):
        o = [(0, 0), (.50, 0), (.53, .02), (.53, .055), (.505, .07), (.505, .085), (.475, .11), (.44, .13), (0, .13)]
        if z:
            o = [(r, .13 - q) for r, q in reversed(o)]
        lathe(o, wood(), root, (0, 0, z), seg=96)
    for k in range(3):
        a = math.radians(90 + 120 * k + 32)
        x, y = .435 * math.cos(a), .435 * math.sin(a)
        L = 2 * (H + .02)
        lathe([(0, 0), (.036, 0), (.036, .03), (.022, .05), (.018, .09), (.018, L / 2 - .05), (.030, L / 2 - .02), (.030, L / 2 + .02), (.018, L / 2 + .05), (.018, L - .09), (.022, L - .05), (.036, L - .03), (.036, L), (0, L)], brass(), root, (x, y, .13), seg=32)
    c = empty(root, (0, 0, cz))
    g = [(glass_r(-H + 2 * H * i / 120), -H + 2 * H * i / 120) for i in range(121)]
    lathe(g, glass(), c, seg=96)
    for s in (-1, 1):
        lathe([(glass_r(H) + .002, -.02), (glass_r(H) + .03, -.02), (glass_r(H) + .03, .02), (glass_r(H) + .002, .02)], brass(), c, (0, 0, s * (H - .005)))
    V = .092
    lowm, upm = bpy.data.meshes.new('low'), bpy.data.meshes.new('up')
    low = link(bpy.data.objects.new('low', lowm), None, c)
    top = link(bpy.data.objects.new('top', upm), None, c, rot=(math.pi, 0, 0))
    lowm.materials.append(sand_mat())
    upm.materials.append(sand_mat())
    rnd = random.Random(4)
    gm = ball(.0078, sand_mat(), seg=8).data
    bpy.data.objects.remove(bpy.data.objects[-1]) if False else None
    grains = []
    for i in range(170):
        o = link(bpy.data.objects.new('g', gm), None, c)
        grains.append((o, rnd.random(), rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.uniform(.6, 1.15)))

    def up(u):
        t = .06 + .88 * u
        p, zl = heap_profile(V * (1 - t))
        lathe_mesh([(max(r, 0), z) for r, z in p], 72, lowm)
        q, zt = heap_profile(V * t)
        lathe_mesh([(max(r, 0), z) for r, z in q], 72, upm)
        a, b = zl - .01, -zt + .01
        for o, f, jx, jy, s in grains:
            x = (f + u * 5) % 1
            z = a + (b - a) * x
            w = .0045 + .0060 * min(1, abs(z) / .4)
            o.location = (jx * w, jy * w, z)
            o.scale = (s, s, s * 1.3)
    return up


# 3 ---- termux-ai-stack: a workshop folded into a tin the size of a phone
def tin(root):
    W, D, Hh = 1.62, .86, .24
    st = steel()
    body = empty(root)
    plate([rrect(W, D, .13), rrect(W - .05, D - .05, .11)], Hh, st, body, bev=.008)
    plate([rrect(W - .02, D - .02, .12)], .02, st, body, (0, 0, .004), bev=.004)
    plate([rrect(W - .06, D - .06, .10)], .012, wood(), body, (0, 0, .024), bev=.003)
    # the red button on the front
    cyl(.062, .02, brass(), body, (.52, -D / 2 + .004, .12), (math.pi / 2, 0, 0))
    btn = cyl(.044, .05, red(), body, (.52, -D / 2 - .014, .12), (math.pi / 2, 0, 0), bev=.014)
    # lid
    lid = empty(body, (0, D / 2, Hh))
    lh = .085
    plate([rrect(W, D, .13, cy=-D / 2), rrect(W - .05, D - .05, .11, cy=-D / 2)], lh, st, lid, bev=.008)
    plate([rrect(W - .004, D - .004, .128, cy=-D / 2)], .022, st, lid, (0, 0, lh - .014), bev=.008)
    plate([rrect(W - .06, D - .06, .10, cy=-D / 2)], .01, wood(), lid, (0, 0, lh - .022), bev=.003)
    for x in (-.45, .45):
        cyl(.017, .26, brass(), body, (x - .13, D / 2 + .012, Hh), (0, math.pi / 2, 0))
    # tools held inside the lid, seen from below when it is open
    L = empty(lid, (0, -D / 2, lh - .024), (math.pi, 0, 0))
    ha = wood('handle', (.16, .062, .026), (.36, .17, .075), axis=0)

    def clip(x, y):
        plate([rrect(.05, .15, .02)], .035, brass(), L, (x, y, 0), bev=.004)
    # hammer
    e = empty(L, (-.10, .24, .022))
    lathe([(0, 0), (.022, 0), (.026, .05), (.017, .25), (.015, .52), (0, .52)], ha, e, rot=(0, math.pi / 2, 0), seg=24)
    box(.075, .22, .046, st, e, (.53, 0, -.018), bev=.010)
    # screwdriver
    e = empty(L, (-.66, .24, .022))
    lathe([(0, 0), (.022, .004), (.030, .03), (.026, .14), (.014, .19), (0, .19)], ha, e, rot=(0, math.pi / 2, 0), seg=24)
    lathe([(0, .18), (.009, .18), (.009, .42), (0, .42)], st, e, rot=(0, math.pi / 2, 0), seg=16)
    # spanner
    e = empty(L, (-.36, .02, .004))
    c1 = [(-.28 + .075 * math.cos(math.radians(a)), .075 * math.sin(math.radians(a))) for a in range(20, 161, 10)]
    jaw = [(-.28 + .075 * math.cos(math.radians(a)), .075 * math.sin(math.radians(a))) for a in range(25, 156, 10)]
    lw = [(x, y) for x, y in jaw] + [(-.36, .032), (-.30, .032), (-.285, 0), (-.30, -.032), (-.36, -.032)] + [(x, -y) for x, y in reversed(jaw)]
    rj = [(.28 - (x + .28), y) for x, y in lw]
    plate([lw], .026, st, e)
    plate([[(-x, y) for x, y in lw]], .026, st, e)
    plate([rrect(.46, .055, .02)], .02, st, e, (0, 0, .003))
    # saw
    e = empty(L, (.16, -.02, .004))
    n = 34
    blade = [(0, .07), (.52, .035)] + [(.52 - .52 * i / n, (-.012 if i % 2 else 0) - .03 - .035 * i / n) for i in range(n + 1)]
    plate([blade], .008, st, e, bev=.001)
    plate([rrect(.17, .17, .05, cx=-.07), rrect(.07, .075, .03, cx=-.075)], .03, ha, e, (0, 0, -.004), bev=.007)
    # files
    for k in range(4):
        e = empty(L, (-.62 + .0 * k, -.17 - .062 * k, .018))
        lathe([(0, 0), (.018, .004), (.021, .05), (.013, .14), (0, .14)], ha, e, rot=(0, math.pi / 2, 0), seg=20)
        lathe([(0, .13), (.008, .13), (.007, .50 - .07 * k), (.002, .54 - .07 * k), (0, .54 - .07 * k)], st, e, rot=(0, math.pi / 2, 0), seg=12)
    # folding rule
    for k in range(3):
        plate([rrect(.60, .045, .010, cx=.36, cy=-.20 - .0 * k)], .010, brass() if k % 2 else ha, L, (.0, -.05 * k * .9, .002 + .0 * k), bev=.002)

    # three instruments on trays that ride up
    trays = []
    for x, wd in ((-.50, .44), (.02, .46), (.52, .40)):
        t = empty(body, (x, .02, .036))
        plate([rrect(wd, .58, .05)], .016, brass(), t, bev=.004)
        legs = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                l = box(.014, .03, .30, st, body, (x + sx * (wd / 2 - .03), .02 + sy * .2, .036), bev=.003)
                legs.append(l)
        trays.append((t, legs))
    # a: engine with a flywheel, folded flat
    t = trays[0][0]
    box(.30, .26, .05, wood(), t, (0, .0, .016), bev=.01)
    eng = empty(t, (0, .0, .066))
    for s in (-.1, .1):
        box(.026, .05, .24, st, eng, (s, 0, 0), bev=.006)
    axle = empty(eng, (0, 0, .215), (0, math.pi / 2, 0))
    cyl(.014, .28, st, axle, (0, 0, -.14))
    fly = empty(axle)
    gear_ring = [circle(.205, 72), circle(.165, 72)]
    plate(gear_ring, .05, brass(), fly, (0, 0, -.025), bev=.008)
    for k in range(6):
        a = math.pi * k / 3
        tube([(.03 * math.cos(a), .03 * math.sin(a), 0), (.17 * math.cos(a), .17 * math.sin(a), 0)], .010, brass(), fly, smooth_path=False)
    cyl(.035, .06, st, fly, (0, 0, -.03))
    # b: a drawer of cards, the memory
    t = trays[1][0]
    plate([rrect(.40, .52, .03), rrect(.36, .48, .015)], .15, wood(), t, (0, 0, .016), bev=.006)
    rn = random.Random(3)
    for k in range(17):
        c = box(.34, .008, .165 + (.045 if k in (5, 11) else 0) + rn.uniform(-.004, .004), paper(), t, (0, -.20 + .0255 * k, .02), (math.radians(-9), 0, 0), bev=.002)
    plate([rrect(.13, .05, .012), rrect(.10, .026, .006)], .008, brass(), t, (0, -.262, .10), (math.pi / 2, 0, 0), bev=.002)
    # c: the bell that answers
    t = trays[2][0]
    cyl(.15, .03, wood(), t, (0, 0, .016), bev=.008)
    lathe([(.165, 0), (.168, .008), (.155, .04), (.125, .10), (.07, .135), (.02, .145), (0, .145)], brass(), t, (0, 0, .055), seg=64)
    lathe([(0, 0), (.012, 0), (.012, .025), (.024, .03), (.024, .045), (0, .05)], st, t, (0, 0, .195), seg=32)

    def up(u):
        o = span(u, .06, .55)
        lid.rotation_euler = (math.radians(-104 * o), 0, 0)
        press = span(u, 0, .05) - span(u, .07, .16)
        btn.location.y = -D / 2 - .014 + .022 * press
        for k, (t, legs) in enumerate(trays):
            r = span(u, .30 + .10 * k, .62 + .12 * k)
            lift = r * (.16, .22, .16)[k]
            t.location.z = .036 + lift
            for l in legs:
                l.scale.z = max(.02, lift / .30)
        s = span(u, .40, .72)
        eng.scale.z = 1
        eng.rotation_euler = (math.radians(-88 * (1 - s)), 0, 0)
        eng.location.y = mix(-.12, 0, s)
        fly.rotation_euler = (0, 0, ease((u - .5) / .7) * 7)
    return up


# 4 ---- gitmortem: a clock taken apart and pinned out
def specimen(root):
    W, D = 1.86, 1.36
    b = empty(root, (0, -.10, .02), (math.radians(66), 0, 0))
    B = empty(b, (0, D / 2, 0))
    plate([rrect(W, D, .02), rrect(W - .10, D - .10, .01)], .11, wood(), B, bev=.010)
    plate([rrect(W - .04, D - .04, .01)], .03, wood(), B)
    plate([rrect(W - .10, D - .10, .005)], .012, paper(), B, (0, 0, .026), bev=.001)
    for s in (-1, 1):
        box(.04, .5, .03, brass(), root, (s * .5, .22, 0), bev=.006)
        tube([(s * .5, .44, .02), (s * .5, .30, .98)], .013, brass(), root, smooth_path=False)
    z0 = .038
    br, st, bl = brass(), steel(), black()
    cx, cy = .0, .02
    parts = []

    def add(ob, x, y, z, xa=0., ya=0., rot=0., rad=.02, spin=0.):
        """x,y is the pinned place, xa,ya the place in the assembled clock"""
        ob.parent = B
        parts.append([ob, x, y, z, xa, ya, spin])
        return ob
    # the broken wheel stays in the middle: one tooth is red
    T = 18
    R = .30
    DP, K = .070, 4
    e = empty(B, rot=(0, 0, math.radians(-3)))
    gear_wheel(T, R, .026, br, e, spokes=6, skip=K, depth=DP)
    a = 2 * math.pi / T
    tooth = empty(B)
    # the broken piece: the tooth and the bite of rim that came away with it
    ri = R - DP - .036
    a0, a1 = a * (K - .12), a * (K + 1.02)
    pc = [(ri * math.cos(a0 + (a1 - a0) * q / 6), (ri + (.012 if q % 2 else 0)) * math.sin(a0 + (a1 - a0) * q / 6)) for q in range(7)]
    pc += [((R - DP) * math.cos(a * (K + .92)), (R - DP) * math.sin(a * (K + .92)))]
    pc += [(rr * math.cos(a * (K + f)), rr * math.sin(a * (K + f))) for f, rr in ((.76, R - DP), (.64, R + .004), (.30, R + .004), (.18, R - DP), (0, R - DP))]
    plate([pc], .036, red(), tooth, bev=.004)
    add(e, 0, 0, z0 + .012)
    ta = a * (K + .45)
    parts.append([tooth, .115 * math.cos(ta), .115 * math.sin(ta), z0 + .016, 0, 0, 0])
    # rings of the blast, drawn on the paper around the broken tooth
    rings = []
    ox, oy = cx + (R + .06) * math.cos(ta), cy + (R + .06) * math.sin(ta)
    for k in range(5):
        rr = .17 + .17 * k
        pts = [(ox + rr * math.cos(2 * math.pi * i / 120), oy + rr * math.sin(2 * math.pi * i / 120)) for i in range(121)]
        ok = [abs(x) < W / 2 - .06 and abs(y) < D / 2 - .06 for x, y in pts]
        st0 = ok.index(False) if False in ok else 0
        run, grp = [], []
        for i in range(121):
            q = (st0 + i) % 120
            if ok[q]:
                run.append((*pts[q], 0))
            elif run:
                grp.append(run)
                run = []
        if run:
            grp.append(run)
        obs = [tube(r_, .0034, plain('ink', (.55, .04, .02), 0, .9), B, (0, 0, z0 + .0005), smooth_path=False) for r_ in grp if len(r_) > 2]
        rings.append(obs)
    # wheels, plates, hands, spring, screws
    P = [
        (gear_wheel(40, .185, .020, br, spokes=6), -.45, .33, .09, .10, .06),
        (gear_wheel(24, .115, .020, st, spokes=4), .36, -.30, .07, -.14, .10),
        (gear_wheel(18, .080, .022, br, spokes=0), .52, -.12, .08, .16, -.10),
        (gear_wheel(14, .055, .030, st, spokes=0), .36, .02, .10, .02, .02),
        (gear_wheel(32, .145, .018, br, spokes=5), -.42, -.36, .11, -.06, -.08),
        (gear_wheel(12, .045, .034, st, spokes=0), -.17, -.42, .10, .06, -.05),
    ]
    for ob, x, y, za, xa, ya in P:
        add(ob, x, y, z0 + .006, xa, ya)
        parts[-1].append(z0 + za)
    ring = plate([circle(.205, 96), circle(.165, 96)], .012, st, bev=.002)
    add(ring, .56, .34, z0 + .004, 0, 0)
    parts[-1].append(z0 + .16)
    for k in range(12):
        an = math.pi * k / 6
        box(.008, .026, .003, bl, ring, (.185 * math.sin(an), .185 * math.cos(an), .012), (0, 0, -an), bev=0)
    pl = plate([circle(.17, 80), *[circle(.030, 28, .105 * math.cos(1.2566 * q + .4), .105 * math.sin(1.2566 * q + .4)) for q in range(5)], circle(.020, 24)], .016, br, bev=.003)
    add(pl, -.68, .02, z0 + .004, 0, 0)
    parts[-1].append(z0 + .055)
    # hands
    h1 = plate([[(-.012, -.05), (.012, -.05), (.014, .05), (.022, .10), (.004, .26), (-.004, .26), (-.022, .10), (-.014, .05)]], .008, bl, bev=.002)
    add(h1, -.055, -.385, z0 + .004, 0, 0, spin=-1.57)
    parts[-1].append(z0 + .185)
    h2 = plate([[(-.012, -.05), (.012, -.05), (.016, .05), (.028, .09), (.004, .18), (-.004, .18), (-.028, .09), (-.016, .05)]], .008, bl, bev=.002)
    add(h2, -.055, -.470, z0 + .004, 0, 0, spin=-1.57)
    parts[-1].append(z0 + .178)
    # hairspring
    sp = empty(B)
    tube([((.016 + .0040 * t) * math.cos(t), (.016 + .0040 * t) * math.sin(t), .012) for t in [i * .2 for i in range(170)]], .0036, st, sp, smooth_path=False)
    add(sp, .72, -.36, z0 + .002, 0, 0)
    parts[-1].append(z0 + .13)
    # screws and pillars in a row
    for k in range(6):
        s = lathe([(0, 0), (.009, .002), (.009, .05), (.021, .052), (.021, .066), (.017, .071), (0, .071)], st if k % 2 else br, seg=24)
        s.rotation_euler = (math.pi / 2, 0, 0)
        add(s, .05 + .062 * k, -.555, z0 + .012, .12 * math.cos(k), .12 * math.sin(k))
        parts[-1].append(z0 + .06)
    pins = []
    for x, y in [(-.45, .33), (.36, -.30), (.52, -.12), (.36, .02), (-.42, -.36), (-.17, -.42), (-.68, .02), (.56, .155), (.56, .525), (.72, -.36), (0, 0)]:
        p = lathe([(0, 0), (.0045, 0), (.0045, .10), (.0145, .102), (.016, .110), (.012, .120), (0, .123)], br if (x, y) != (0, 0) else st, seg=16)
        p.parent = B
        pins.append((p, x + cx, y + cy))
    # little numbered tags
    tags = []
    for n, (x, y) in enumerate([(-.60, .44), (.20, -.36), (.66, -.20), (-.64, -.46), (-.79, .24), (.79, .14), (.86, -.52)], 1):
        t = empty(B, (x, y, z0))
        plate([rrect(.062, .046, .004)], .004, plain('tag', (.86, .84, .78), 0, .8), t, bev=.0008)
        text(str(n), .036, bl, t, (0, -.002, .0045))
        tags.append(t)

    def up(u):
        for i, p in enumerate(parts):
            ob, x, y, z, xa, ya, spin = p[:7]
            za = p[7] if len(p) > 7 else z
            d = .0 + .018 * (len(parts) - i if i > 1 else 0)
            f = span(u, d, d + .42) if i != 1 else span(u, .62, .80)
            lift = math.sin(math.pi * f) * (.16 if len(p) > 7 else 0)
            ob.location = (cx + mix(xa, x, f), cy + mix(ya, y, f), mix(za, z, f) + lift)
            if ob.data is None or ob.data.name[:5] != 'lathe':
                ob.rotation_euler[2] = mix(0, spin, f) + (1 - f) * (1.2 if i > 1 else 0)
        for k, (p, x, y) in enumerate(pins):
            f = span(u, .50 + .02 * k, .62 + .02 * k)
            p.location = (x, y, z0 + mix(.5, -.02, f))
            p.scale = (1, 1, 1) if f > .02 else (.001,) * 3
        for k, o in enumerate(rings):
            f = span(u, .74 + .05 * k, .84 + .05 * k)
            for q in o:
                q.hide_render = f < .05
        for k, t in enumerate(tags):
            f = span(u, .66 + .03 * k, .72 + .03 * k)
            t.scale = (max(.001, f),) * 3
    return up


# 5 ---- Kaval: a lamp that lights only when the wire is really connected
def lamp(root):
    box(1.62, .92, .12, wood(), root, bev=.022)
    br, st, bl = brass(), steel(), black()
    cyl(.17, .04, br, root, (-.28, .10, .12), bev=.012)
    cyl(.045, .36, br, root, (-.28, .10, .15))
    tube([(-.28 + .47 * math.cos(math.radians(a)), .10, .94 + .47 * math.sin(math.radians(a))) for a in range(180, 361, 10)], .026, br, root)
    h = empty(root, (-.28, .10, .94), (math.radians(90), 0, math.radians(24)))  # local z points at the viewer
    for s in (-1, 1):
        cyl(.055, .06, br, root, (-.28 + s * .47 - (0.03), .10, .94), (0, math.pi / 2, 0))
    lathe([(0, -.42), (.10, -.42), (.15, -.40), (.19, -.36), (.37, -.18), (.40, -.12), (.40, .20), (.385, .20), (.385, -.10), (0, -.20)], bl, h, seg=96)
    lathe([(.375, .17), (.432, .17), (.440, .18), (.440, .25), (.428, .262), (.375, .262), (.365, .24), (.365, .18)], br, h, seg=96)
    for k in range(3):
        lathe([(.24 - .06 * k, -.30 - .035 * k - .02), (.27 - .06 * k, -.30 - .035 * k - .02), (.27 - .06 * k, -.30 - .035 * k), (.24 - .06 * k, -.30 - .035 * k)], bl, h, seg=64)
    # reflector and glowing core
    lathe([(0, -.06), (.12, -.045), (.24, 0), (.33, .07), (.38, .16)], plain('mirror', (.75, .76, .78), 1, .16), h, seg=96)
    core = lathe([(0, .0), (.05, .01), (.07, .05), (.05, .10), (0, .115)], emit('filament', (1, .62, .26), 0), h, seg=32)
    # stepped lens
    prof = []
    nr = 6
    for k in range(nr):
        r1, r2 = .37 - k * .055, .37 - (k + 1) * .055 + .004
        prof += [(r1, .20), (r1 - .002, .206), (r2 + .010, .238), (r2, .238), (r2 - .002, .204)]
    prof += [(.035, .235), (0, .245)]
    m, nt, b = _lens()
    lathe(prof, m, h, seg=128)
    disc = lathe([(.365, .185), (0, .186)], m2 := _glow(), h, seg=64)
    # terminals
    post = [(0, 0), (.05, 0), (.05, .02), (.022, .03), (.022, .10), (.040, .105), (.040, .150), (.034, .158), (.012, .16), (.012, .19), (0, .19)]
    A, Bp = (.30, -.22), (.62, -.22)
    for x, y in (A, Bp):
        lathe(post, br, root, (x, y, .12), seg=40)
    # wire 1: from the lamp to post A, always there
    tube([(-.28, .42, .86), (-.18, .52, .62), (.02, .46, .22), (.10, .20, .145), (.16, -.08, .145), (.25, -.20, .19), (A[0], A[1], .205)], .016, bl, root)
    # wire 2, red: rises from the back edge and swings to post B
    wire = tube([(0, 0, 0)] * 8, .020, red(), root)
    plug = empty(root)
    lathe([(0, 0), (.026, 0), (.030, .012), (.030, .10), (.022, .13), (0, .13)], bl, plug, (0, 0, .03), seg=28)
    lathe([(.018, -.05), (.024, -.05), (.026, .035), (.018, .035)], br, plug, seg=28)
    cyl(.03, .05, br, root, (.62, .33, .12))
    li = bpy.data.lights.new('spill', 'SPOT')
    li.color = (1, .66, .32)
    li.spot_size = math.radians(84)
    li.spot_blend = .75
    li.shadow_soft_size = .2
    sp = bpy.data.objects.new('spill', li)
    link(sp, None, h, (0, 0, .30), (math.radians(180 + 46), 0, 0))

    def up(u):
        # comes close, stops short, waits: still dark. Then it touches.
        a = span(u, .02, .42)
        c = span(u, .58, .70)
        gap = mix(.62, .11, a) * (1 - c)
        hx = mix(.16, 0, a) * (1 - c)
        tipz = .12 + .19 + gap
        px, py = Bp[0] + hx, Bp[1] + .12 * (1 - a)
        tilt = math.radians(mix(24, 5, a) * (1 - c))
        plug.location = (px, py, tipz)
        plug.rotation_euler = (0, tilt, 0)
        ex, ez = px + math.sin(tilt) * .15, tipz + math.cos(tilt) * .15
        tube([(.62, .33, .15), (.62, .34, .30), (.70, .36, .55 + gap * .3), (.84, .22, .80 + gap * .7), (ex + .16, py + .10, ez + .26), (ex + .03, py + .01, ez + .14), (ex, py, ez)], .020, None, ob=wire)
        on = 0 if u < .695 else min(1, .35 + (u - .695) / .07)
        emit('filament', (1, .62, .26), 90 * on)
        g = m2.node_tree.nodes['E']
        g.inputs[1].default_value = 1.0 * on
        m2.node_tree.nodes['K'].inputs[2].default_value = 1.0
        m2.node_tree.nodes['X'].inputs[0].default_value = .0 if on == 0 else .80 * on
        li.energy = 60 * on
    return up


def _lens():
    m = bpy.data.materials.new('lens')
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (.86, .93, .92, 1)
    b.inputs['Transmission Weight'].default_value = .94
    b.inputs['Roughness'].default_value = .06
    b.inputs['IOR'].default_value = 1.25
    return m, nt, b


def _glow():
    """clear while dark, warm when on"""
    m = bpy.data.materials.new('glow')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    e = N.new('ShaderNodeEmission')
    e.name = 'E'
    # hot in the middle, amber at the rim
    tc = N.new('ShaderNodeTexCoord')
    ln = N.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    mu = N.new('ShaderNodeVectorMath')
    mu.operation = 'MULTIPLY'
    mu.inputs[1].default_value = (1, 1, 0)
    L.new(tc.outputs['Object'], mu.inputs[0])
    L.new(mu.outputs[0], ln.inputs[0])
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .02
    r.color_ramp.elements[0].color = (9., 6.2, 3.2, 1)
    r.color_ramp.elements[1].position = .37
    r.color_ramp.elements[1].color = (.85, .20, .025, 1)
    k = r.color_ramp.elements.new(.16)
    k.color = (3., 1.25, .30, 1)
    L.new(ln.outputs['Value'], r.inputs[0])
    kk = N.new('ShaderNodeMath')
    kk.name = 'K'
    L.new(r.outputs[0], e.inputs[0])
    t = N.new('ShaderNodeBsdfTransparent')
    x = N.new('ShaderNodeMixShader')
    x.name = 'X'
    o = N.new('ShaderNodeOutputMaterial')
    L.new(t.outputs[0], x.inputs[1])
    L.new(e.outputs[0], x.inputs[2])
    L.new(x.outputs[0], o.inputs[0])
    return m


# 6 ---- Notch: one block, rooms that do not touch
ROOMS = [('r', -.47, .22, .20, .24), ('r', 0, .32, .19, .14), ('c', .47, .24, .20, .20),
         ('r', -.47, -.28, .20, .18), ('r', 0, -.18, .19, .28), ('r', .47, -.25, .20, .21)]
BALLS = [(0, 'b'), (0, 'b'), (1, 'b'), (2, 'b'), (2, 'b'), (3, 'b'), (4, 'x'), (5, 'b'), (5, 'b'), (5, 'b')]
BR = .064


def sim(tilt, steps, sub=24, warm=1):
    """rolls the balls in their rooms; returns positions for every step of the last pass"""
    rnd = random.Random(9)
    pos, vel = [], []
    for k, (r, _) in enumerate(BALLS):
        _, cx, cy, w, h = ROOMS[r]
        pos.append([cx + rnd.uniform(-.09, .09), cy + rnd.uniform(-.09, .09)])
        vel.append([0, 0])
    out = []
    dt = 1 / 24 / sub
    for p in range(warm + 1):
        for s in range(steps):
            if p == warm:
                out.append([tuple(q) for q in pos])
            for q in range(sub):
                gx, gy = tilt((s + q / sub) / steps)
                for i, (r, _) in enumerate(BALLS):
                    k, cx, cy, w, h = ROOMS[r]
                    vel[i][0] += gx * 5.2 * dt
                    vel[i][1] += gy * 5.2 * dt
                    f = 1 - 1.3 * dt
                    for a in (0, 1):
                        vel[i][a] *= f
                        pos[i][a] += vel[i][a] * dt
                    lw, lh = w - BR, h - BR
                    if k == 'r':
                        for a, c, l in ((0, cx, lw), (1, cy, lh)):
                            if abs(pos[i][a] - c) > l:
                                pos[i][a] = c + math.copysign(l, pos[i][a] - c)
                                vel[i][a] *= -.32
                    else:
                        dx, dy = pos[i][0] - cx, pos[i][1] - cy
                        d = math.hypot(dx, dy)
                        if d > lw:
                            nx, ny = dx / d, dy / d
                            pos[i] = [cx + nx * lw, cy + ny * lw]
                            vn = vel[i][0] * nx + vel[i][1] * ny
                            vel[i][0] -= 1.32 * vn * nx
                            vel[i][1] -= 1.32 * vn * ny
                for i in range(len(BALLS)):
                    for j in range(i):
                        if BALLS[i][0] == BALLS[j][0]:
                            dx, dy = pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]
                            d = math.hypot(dx, dy) or 1e-6
                            if d < 2 * BR:
                                o = (2 * BR - d) / 2
                                nx, ny = dx / d, dy / d
                                pos[i][0] += nx * o; pos[i][1] += ny * o
                                pos[j][0] -= nx * o; pos[j][1] -= ny * o
                                vn = (vel[i][0] - vel[j][0]) * nx + (vel[i][1] - vel[j][1]) * ny
                                if vn < 0:
                                    vel[i][0] -= vn * nx * .8; vel[i][1] -= vn * ny * .8
                                    vel[j][0] += vn * nx * .8; vel[j][1] += vn * ny * .8
    return out


def rooms(root, steps=48, lean=0.):
    cyl(.40, .07, wood(), root, bev=.02)
    lathe([(.0, 0), (.20, 0), (.19, .03), (.10, .07), (.06, .12), (.06, .20), (0, .20)], brass(), root, (0, 0, .07))
    ball(.085, brass(), root, (0, 0, .30))
    t = empty(root, (0, 0, .32))
    k = empty(t, (0, 0, .045))
    ho = [rrect(1.54, 1.12, .05)]
    for kind, cx, cy, w, h in ROOMS:
        ho.append(circle(w, 72, cx, cy) if kind == 'c' else rrect(2 * w, 2 * h, .05, cx=cx, cy=cy))
    plate(ho, .185, wood(), k, bev=.012)
    plate([rrect(1.50, 1.08, .05)], .073, wood(), k, (0, 0, .002), bev=0.001)
    obs = []
    for r, c in BALLS:
        obs.append(ball(BR, red() if c == 'x' else brass(), k, (0, 0, .075 + BR)))
    # a slow figure of tilts; starts and ends level so it loops
    ax, ay = .17, .12
    tl = lambda u: (ax * math.sin(2 * math.pi * u) + .03 * math.sin(6 * math.pi * u), ay * math.sin(4 * math.pi * u + .6) + .045)
    path = sim(tl, steps)

    def up(u):
        f = min(steps - 1, u * steps)
        i = int(f)
        g = f - i
        a, b = path[i], path[(i + 1) % steps if i + 1 >= steps else i + 1]
        for o, p, q in zip(obs, a, b):
            o.location.x, o.location.y = mix(p[0], q[0], g), mix(p[1], q[1], g)
        x, y = tl(u)
        t.rotation_euler = (math.asin(-y) + lean, math.asin(x), 0)
    return up


# 7 ---- a year, as pins in a board
def year(root):
    d = json.load(open(os.path.join(HERE, 'github.json')))
    w = d['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    nw = len(w)
    pt = .046
    W, D = pt * (nw + 2.2), pt * 10
    box(W, D, .14, wood(), root, bev=.016)
    hole = bpy.data.meshes.new('hole')
    src = cyl(.0085, .004, black(), None, bev=.0005, seg=16)
    hole = src.data
    bpy.data.objects.remove(src)
    ps = []
    n = 0
    top = max(x['contributionCount'] for a in w for x in a['contributionDays'])
    for i, a in enumerate(w):
        for x in a['contributionDays']:
            import datetime
            wd = (datetime.date.fromisoformat(x['date']).weekday() + 1) % 7
            px, py = (i - (nw - 1) / 2) * pt, (3 - wd) * pt
            c = x['contributionCount']
            if not c:
                link(bpy.data.objects.new('h', hole), black(), root, (px, py, .1375))
            else:
                h = .022 + 1.10 * c / top
                p = lathe([(0, 0), (.0115, 0), (.0115, h - .012), (.0115, h - .006), (.0075, h), (0, h)], red() if c == top else brass(), root, (px, py, .14), seg=20)
                ps.append((p, n, h))
            n += 1

    def up(u):
        for p, k, h in ps:
            f = span(u, .80 * k / n, .80 * k / n + .2)
            p.location.z = .14 - (1 - f) * (h + .01)
            p.scale.z = 1
            p.hide_render = f < .01
    return up


ALL = dict(beads=beads, sandglass=sandglass, tin=tin, specimen=specimen, lamp=lamp, rooms=rooms, year=year)
# camera: azimuth, elevation, distance, target height, turn of the object
VIEW = dict(beads=(0, 12, 6.4, .90, -24), sandglass=(0, 11, 6.5, .86, 0), tin=(0, 24, 6.0, .52, -20), specimen=(0, 15, 6.3, .64, -14),
            lamp=(0, 15, 6.3, .57, 8), rooms=(0, 40, 6.2, .36, -16), year=(0, 17, 7.6, .52, -24))
