"""Small modelling kit: materials, lathe, plates with holes, tubes, studio light."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

M = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M.clear()


# ---------- materials ----------
def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b


def plain(name, col, metallic=0., rough=.4, coat=0., bump=0., bscale=60.):
    if name in M:
        return M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .12
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bscale
        n.inputs['Detail'].default_value = 5
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .01
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = max(.05, rough - .1)
        mr.inputs['To Max'].default_value = rough + .14
        nt.links.new(n.outputs[0], mr.inputs['Value'])
        nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    M[name] = m
    return m


def wood(name='walnut', a=(.020, .0105, .0070), c=(.115, .056, .030), axis=0):
    key = name + str(axis)
    if key in M:
        return M[key]
    m, nt, b = _new(key)
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    s = [13., 13., 13.]
    s[axis] = .8
    mp.inputs['Scale'].default_value = s
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 1.1
    n1.inputs['Detail'].default_value = 7
    n1.inputs['Distortion'].default_value = .5
    L.new(mp.outputs[0], n1.inputs['Vector'])
    mp2 = N.new('ShaderNodeMapping')
    s2 = [95., 95., 95.]
    s2[axis] = 3.
    mp2.inputs['Scale'].default_value = s2
    L.new(tc.outputs['Object'], mp2.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Detail'].default_value = 3
    L.new(mp2.outputs[0], n2.inputs['Vector'])
    mx = N.new('ShaderNodeMath')
    mx.operation = 'MULTIPLY_ADD'
    mx.inputs[1].default_value = .32
    L.new(n2.outputs[0], mx.inputs[0])
    L.new(n1.outputs[0], mx.inputs[2])
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .46
    r.color_ramp.elements[0].color = (*a, 1)
    r.color_ramp.elements[1].position = .86
    r.color_ramp.elements[1].color = (*c, 1)
    L.new(mx.outputs[0], r.inputs[0])
    L.new(r.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .42
    b.inputs['Coat Weight'].default_value = .22
    b.inputs['Coat Roughness'].default_value = .3
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .22
    bp.inputs['Distance'].default_value = .006
    L.new(n2.outputs[0], bp.inputs['Height'])
    L.new(bp.outputs[0], b.inputs['Normal'])
    M[key] = m
    return m


def brass():
    return plain('brass', (.74, .50, .22), 1., .27, bump=.05, bscale=14)


def steel():
    return plain('steel', (.56, .57, .58), 1., .30, bump=.05, bscale=20)


def red():
    return plain('red', (.66, .035, .012), 0., .28, coat=.55)


def black():
    return plain('black', (.016, .017, .018), 0., .38, coat=.25)


def paper():
    return plain('paper', (.66, .64, .59), 0., .85, bump=.25, bscale=90)


def glass():
    if 'glass' in M:
        return M['glass']
    m = bpy.data.materials.new('glass')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    o = N.new('ShaderNodeOutputMaterial')
    tr = N.new('ShaderNodeBsdfTransparent')
    gl = N.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = .03
    dk = N.new('ShaderNodeBsdfDiffuse')
    dk.inputs['Color'].default_value = (.10, .13, .13, 1)
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = .5
    p = N.new('ShaderNodeMath')
    p.operation = 'POWER'
    p.inputs[1].default_value = 7.
    L.new(lw.outputs['Facing'], p.inputs[0])
    edge = N.new('ShaderNodeMath')
    edge.operation = 'MULTIPLY'
    edge.inputs[1].default_value = .42
    L.new(p.outputs[0], edge.inputs[0])
    m1 = N.new('ShaderNodeMixShader')
    L.new(edge.outputs[0], m1.inputs[0])
    L.new(tr.outputs[0], m1.inputs[1])
    L.new(dk.outputs[0], m1.inputs[2])
    fr = N.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 1.5
    m2 = N.new('ShaderNodeMixShader')
    cap = N.new('ShaderNodeMath')
    cap.operation = 'MULTIPLY'
    cap.inputs[1].default_value = .42
    L.new(fr.outputs[0], cap.inputs[0])
    L.new(cap.outputs[0], m2.inputs[0])
    L.new(m1.outputs[0], m2.inputs[1])
    L.new(gl.outputs[0], m2.inputs[2])
    L.new(m2.outputs[0], o.inputs[0])
    M['glass'] = m
    return m


def emit(name, col, strength):
    if name not in M:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.clear()
        e = N.new('ShaderNodeEmission')
        e.name = 'E'
        e.inputs[0].default_value = (*col, 1)
        o = N.new('ShaderNodeOutputMaterial')
        L.new(e.outputs[0], o.inputs[0])
        M[name] = m
    M[name].node_tree.nodes['E'].inputs[1].default_value = strength
    return M[name]


# ---------- geometry ----------
def link(ob, mat=None, parent=None, loc=None, rot=None):
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    if loc is not None:
        ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    return ob


def empty(parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new('e', None)
    return link(ob, None, parent, loc, rot)


def smooth(me, angle=35):
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass


def lathe_mesh(profile, seg=72, me=None):
    """profile: list of (r, z) from bottom to top. Closed at the axis when r == 0."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.normal_update()
    if me is None:
        me = bpy.data.meshes.new('lathe')
    me.clear_geometry()
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    return me


def lathe(profile, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=72):
    return link(bpy.data.objects.new('lathe', lathe_mesh(profile, seg)), mat, parent, loc, rot)


def cyl(r, h, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=.008, seg=64):
    """standing on z=0"""
    b = min(bev, r * .45, h * .45)
    prof = [(0, 0), (r - b, 0), (r - b * .3, b * .3), (r, b), (r, h - b), (r - b * .3, h - b * .3), (r - b, h), (0, h)]
    return lathe(prof, mat, parent, loc, rot, seg)


def ball(r, mat, parent=None, loc=(0, 0, 0), seg=40, squash=1.):
    n = seg // 2
    prof = [(r * math.sin(math.pi * i / n) if 0 < i < n else 0, -r * squash * math.cos(math.pi * i / n)) for i in range(n + 1)]
    return lathe(prof, mat, parent, loc, seg=seg)


def box(sx, sy, sz, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=.012, segs=3):
    """centred in x,y, standing on z=0"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + .5) * sz))
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, sx * .45, sy * .45, sz * .45), segments=segs, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new('box')
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    return link(bpy.data.objects.new('box', me), mat, parent, loc, rot)


def rrect(w, h, r, n=8, cx=0, cy=0):
    """rounded rectangle outline, w and h are full sizes"""
    out = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + qx * (w / 2 - r) + r * math.cos(a), cy + qy * (h / 2 - r) + r * math.sin(a)))
    return out


def circle(r, n=64, cx=0, cy=0):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def plate(loops, h, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bev=.006):
    """flat piece from 2D outlines (first is the outside, the rest are holes), standing on z=0"""
    cu = bpy.data.curves.new('plate', 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    b = min(bev, h * .45)
    cu.extrude = h / 2 - b
    cu.bevel_depth = b
    cu.bevel_resolution = 2
    cu.offset = -b
    for lp in loops:
        s = cu.splines.new('POLY')
        s.points.add(len(lp) - 1)
        for p, (x, y) in zip(s.points, lp):
            p.co = (x, y, 0, 1)
        s.use_cyclic_u = True
    tmp = bpy.data.objects.new('plate', cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    me.transform(Matrix.Translation((0, 0, h / 2)))
    smooth(me)
    return link(bpy.data.objects.new('plate', me), mat, parent, loc, rot)


def tube(pts, r, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), cyclic=False, smooth_path=True, ob=None):
    cu = ob.data if ob else bpy.data.curves.new('tube', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 5
    cu.use_fill_caps = True
    cu.splines.clear()
    s = cu.splines.new('NURBS' if smooth_path else 'POLY')
    s.points.add(len(pts) - 1)
    for p, c in zip(s.points, pts):
        p.co = (*c, 1)
    s.use_cyclic_u = cyclic
    if smooth_path:
        s.order_u = 4
        s.use_endpoint_u = not cyclic
        s.resolution_u = 6
    s.use_smooth = True
    if ob:
        return ob
    return link(bpy.data.objects.new('tube', cu), mat, parent, loc, rot)


def text(s, size, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body = s
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = .0008
    return link(bpy.data.objects.new('t', cu), mat, parent, loc, rot)


def gear_loop(teeth, r, depth, skip=None):
    out = []
    p = 2 * math.pi / teeth
    for i in range(teeth):
        a = i * p
        if skip is not None and i == skip:
            out += [((r - depth) * math.cos(a + f * p), (r - depth) * math.sin(a + f * p)) for f in (0., .3, .6, .9)]
            continue
        for f, rr in ((0., r - depth), (.18, r - depth), (.32, r), (.62, r), (.76, r - depth)):
            out.append((rr * math.cos(a + f * p), rr * math.sin(a + f * p)))
    return out


def gear_wheel(teeth, r, h, mat, parent=None, loc=(0, 0, 0), spokes=5, skip=None, depth=None):
    depth = depth or 2 * math.pi * r / teeth * .55
    loops = [gear_loop(teeth, r, depth, skip), circle(max(.012, r * .07), 24)]
    ro, ri = r - depth - r * .14, r * .22
    if spokes:
        for k in range(spokes):
            a0 = 2 * math.pi * k / spokes
            wo, wi = .075 * r / ro, .075 * r / ri
            a1 = a0 + 2 * math.pi / spokes
            n = 12
            lp = [(ro * math.cos(a0 + wo + (a1 - a0 - 2 * wo) * i / n), ro * math.sin(a0 + wo + (a1 - a0 - 2 * wo) * i / n)) for i in range(n + 1)]
            lp += [(ri * math.cos(a1 - wi - (a1 - a0 - 2 * wi) * i / 5), ri * math.sin(a1 - wi - (a1 - a0 - 2 * wi) * i / 5)) for i in range(6)]
            loops.append(lp)
    return plate(loops, h, mat, parent, loc, bev=.003)


# ---------- studio ----------
def area(loc, target, size, power, col=(1, 1, 1), size_y=None, spread=180):
    li = bpy.data.lights.new('a', 'AREA')
    li.energy = power
    li.color = col
    li.size = size
    li.spread = math.radians(spread)
    if size_y:
        li.shape = 'RECTANGLE'
        li.size_y = size_y
    ob = bpy.data.objects.new('a', li)
    bpy.context.scene.collection.objects.link(ob)
    aim(ob, loc, target)
    return ob


def aim(ob, loc, target):
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def studio(res=(800, 800), samples=48, floor=True, night=False):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'OPTIX'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'OPTIX'
    c = sc.cycles
    c.device = 'GPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .03
    c.use_denoising = True
    c.denoiser = 'OPTIX'
    c.max_bounces = 6
    c.transparent_max_bounces = 12
    c.film_transparent_glass = True
    c.sample_clamp_indirect = 4
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.compression = 20
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = 0
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    N.clear()
    # soft vertical gradient so metal has something to reflect
    tc = N.new('ShaderNodeTexCoord')
    sx = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sx.inputs[0])
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = .35
    r.color_ramp.elements[0].color = (.20, .20, .21, 1)
    r.color_ramp.elements[1].position = .95
    r.color_ramp.elements[1].color = (.62, .64, .67, 1)
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    L.new(sx.outputs['Z'], mr.inputs['Value'])
    L.new(mr.outputs[0], r.inputs[0])
    bg = N.new('ShaderNodeBackground')
    bg.inputs[1].default_value = .11 if night else .55
    L.new(r.outputs[0], bg.inputs[0])
    o = N.new('ShaderNodeOutputWorld')
    L.new(bg.outputs[0], o.inputs[0])
    key = area((-3.6, -2.3, 5.2), (0, 0, .5), .8, 560, (1, .955, .89))
    rim = area((3.4, 3.4, 3.0), (0, 0, .8), 1.4, 210, (.90, .95, 1), size_y=3)
    strip = area((-1.2, -6.5, 2.6), (0, 0, .9), .5, 38, (1, 1, 1), size_y=3.2)
    if night:
        # after hours: one warm lamp high on the left, a cold window behind, hardly any fill
        aim(key, (-2.5, -2.4, 6.0), (0, 0, .5))
        key.data.energy, key.data.size, key.data.color = 430, .55, (1, .80, .56)
        rim.data.energy, rim.data.color = 250, (.50, .70, 1)
        strip.data.energy, strip.data.color = 7, (.70, .82, 1)
    if floor:
        me = bpy.data.meshes.new('fl')
        S = 14
        me.from_pydata([(-S, -S, 0), (S, -S, 0), (S, S, 0), (-S, S, 0)], [], [(0, 1, 2, 3)])
        fl = link(bpy.data.objects.new('floor', me), plain('floor', (.6, .6, .6), 0, .9))
        fl.is_shadow_catcher = True
        # the rim and front lights shape the object but leave the ground alone: one shadow only
        col = bpy.data.collections.new('no-floor')
        col.objects.link(fl)
        for l in (rim, strip):
            l.light_linking.receiver_collection = col
        for c_ in col.collection_objects:
            c_.light_linking.link_state = 'EXCLUDE'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 85
    cam.data.sensor_width = 36
    return dict(key=key, rim=rim, strip=strip, cam=cam, floor=fl if floor else None)


def camera(cam, az, el, dist, target, lens=85):
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    loc = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    aim(cam, loc, t)
    cam.data.lens = lens


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def span(t, a, b):
    return ease((t - a) / (b - a))


def mix(a, b, t):
    return a + (b - a) * t
