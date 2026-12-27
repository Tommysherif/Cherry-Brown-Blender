# SPDX-License-Identifier: GPL-3.0-or-later
"""Cherry Brown portrait studio. All lighting and finishing nodes stay editable."""
from pathlib import Path

import bpy

PREFIX = 'Cherry Brown · '
_SWITCH = 'Sakura'
_EXPOSURE = -.59


def _object(scene, data, location, rotation):
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def _cameras(scene):
    for label, xyz, rotation, scale in (
        ('Back', (0., 3., .54), (-1.57079625, -3.1415925, 0.), 1.14),
        ('Front', (0., -3., .53), (1.57079649, 0., 0.), 1.15),
    ):
        cam = bpy.data.cameras.new(PREFIX + label)
        cam.type, cam.ortho_scale = 'ORTHO', scale
        scene.camera = _object(scene, cam, xyz, rotation)


def _lights(scene, hair):
    def receivers(label, objects):
        collection = bpy.data.collections.new(PREFIX + label)
        for ob in objects:
            collection.objects.link(ob)
        return collection

    eyes = [o for o in scene.objects if o.name.startswith(PREFIX + 'Eyes') and o.type == 'MESH']
    eye_set = receivers('Catchlight receivers', eyes) if eyes else None
    hair_set = receivers('Hair receivers', [hair])

    def light(label, xyz, angles, size, watts, color=(1., 1., 1.), ev=0., target=None, shadow=True):
        lamp = bpy.data.lights.new(PREFIX + label, 'AREA')
        lamp.shape = 'DISK' if target and target == eye_set else 'RECTANGLE'
        lamp.size, lamp.size_y = size
        lamp.energy, lamp.exposure, lamp.color = watts, ev, color
        lamp.use_shadow = shadow
        if label == 'Fill':
            lamp.specular_factor = .39
        if lamp.shape == 'DISK':
            lamp.diffuse_factor = 0.
        obj = _object(scene, lamp, xyz, angles)
        obj.visible_camera = False
        if target:
            obj.light_linking.receiver_collection = target

    if eyes:
        pale = (.90, .94, 1.)
        light('Catchlight 1', (-.39, -1.62, 1.06), (1.38051736, 0, -.26017752),
              (.088071, .25), 109.5, pale, target=eye_set)
        light('Catchlight 2', (.085, -1.62, 1.11), (1.34182823, 0, .0579555),
              (.061555, .25), 80.92, pale, target=eye_set)

    light('Rear', (0, 1.99, 1.35), (1.17815912, 0, 3.1415925), (2.1, 1.65), 106.)
    light('Rear softbox', (0, 1.05, 1.93), (.82021004, 0, 3.1415925), (1.28, .39), 26.)
    for side, sign in (('L', -1), ('R', 1)):
        light('Bounce ' + side, (1.6 * sign, -.15, 1.06), (1.37424052, 0, 1.47731948 * sign),
              (1.48, 1.21), 19.)

    # Warm bounce cards illuminate only the long strands, leaving the skin neutral.
    for label, xyz, angles, watts in (
        ('Back', (.038, .89, -.12), (-1.34674013, -3.1415925, -.04267073), 8.64),
        ('L', (-.86, .12, -.054), (1.72728026, 0, -1.70943618), 3.2),
        ('R', (.86, .11, -.06), (1.73426008, 0, 1.69801247), 3.2),
        ('Front', (-.036, -.904, -.125), (1.7967757, 0, -.03980198), 3.52),
    ):
        light('Hair lower ' + label, xyz, angles, (1.24, .58), watts, (1., .97, .965), target=hair_set)
    warm = (1., .965, .95)
    light('Hair top', (-.053, .81, 1.92), (.69075817, 0, -3.07625365),
          (.46, .21), 32., warm, target=hair_set)
    light('Hair fringe', (.053, -.96, 1.94), (.69767219, 0, .06301171),
          (.45, .17), 28., warm, target=hair_set)
    for side, sign in (('L', -1), ('R', 1)):
        light('Hair side ' + side, (.95 * sign, -.085, 1.68), (.74035996, 0, 1.46428287 * sign),
              (.55, .26), 11., warm, target=hair_set)
        light('Hair rear ' + side, (.76 * sign, .49, .72), (1.51311493, 0, 2.25906539 * sign),
              (.82, 1.12), 6.4, (1., .82, .73), target=hair_set, shadow=False)

    light('Key', (-.368, -1.915, 1.67), (1.13368189, 0, -.19180788),
          (1.39, .54752), 186.876923, (1., .964, .951), -.74567735)
    light('Fill', (.77, -1.76, .846), (1.52982605, 0, .41662347),
          (1.72, 1.4848), 49.948673, (.915, .954, 1.), .38523683)
    light('Rim L', (-.9744, 1.19712, 1.50088), (1.1031431, 0, -2.4584012),
          (.51968, 1.16928), 63.727615, (.901, .933, 1.), -7.5593972)
    light('Rim R', (1.03008, 1.2528, 1.20392), (1.28160989, 0, 2.45344758),
          (.84448, .5104), 60.282879, (1., .925, .905), -7.5593972)
    light('Hair crown', (-.03, -.69, 1.81), (.64187276, 0, -.04345089),
          (.65, .276), 1.68, (1., .934, .971), 3.12101531, receivers('Crown receivers', [hair]))


def _nodes(tree):
    def create(kind, x, y, label='', **props):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        if label:
            n.label = label
        for prop, value in props.items():
            setattr(n, prop, value)
        return n
    return create, tree.links.new


def _world(scene):
    world = scene.world = bpy.data.worlds.new(PREFIX + 'Portrait')
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    node, link = _nodes(t)
    mix = node('ShaderNodeMixShader', 0, 0)
    link(node('ShaderNodeLightPath', -540, 150).outputs['Is Camera Ray'], mix.inputs[0])
    for index, name, rgb, strength in (
        (1, 'Ambient', (.31, .328, .38, 1.), .53),
        (2, 'Backdrop', (.29, .30, .34, 1.), .38),
    ):
        bg = node('ShaderNodeBackground', -245, 300 - index * 195, name)
        bg.inputs['Color'].default_value = rgb
        bg.inputs['Strength'].default_value = strength
        link(bg.outputs[0], mix.inputs[index])
    link(mix.outputs[0], node('ShaderNodeOutputWorld', 220, 0).inputs['Surface'])


def _render_settings(scene):
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1296, 1620, 100
    r.fps, r.fps_base = 24, 1.
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    c = scene.cycles
    c.samples, c.max_bounces = 24, 6
    c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 1, 5, 6
    c.filter_width = .94
    c.use_pixel_jitter = False
    c.use_adaptive_sampling = c.use_animated_seed = False
    c.use_denoising = True
    # Respect the user's configured device. CPU-only machines use OpenImageDenoise.
    prefs = bpy.context.preferences.addons['cycles'].preferences
    if prefs.compute_device_type == 'OPTIX' and any(d.use and d.type == 'OPTIX' for d in prefs.devices):
        c.device, c.denoiser, c.denoising_use_gpu = 'GPU', 'OPTIX', True
    scene.cycles_curves.shape = 'THICK'
    scene.cycles_curves.subdivisions = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = _EXPOSURE
    scene.view_layers[0].use_pass_object_index = True
    scene.view_layers[0].cycles.denoising_store_passes = True
    scene.render.use_compositing = True


def _finish(tree, raw):
    """Apply the film's six-point display grade. Keep the scene view transform intact."""
    node, link = _nodes(tree)

    def convert(src, x, a, b, y=280):
        n = node('CompositorNodeConvertColorSpace', x, y, from_color_space=a, to_color_space=b)
        n.width = 176
        link(src, n.inputs[0])
        return n.outputs[0]

    def gain(src, x, ev):
        n = node('CompositorNodeExposure', x, 280)
        n.inputs['Exposure'].default_value = ev
        link(src, n.inputs['Image'])
        return n.outputs[0]

    def contrast(src, x, factor):
        # AgX Medium High Contrast pivots at .4 in AgX Log.
        n = node('CompositorNodeCurveRGB', x, 280, 'Log contrast')
        link(src, n.inputs['Image'])
        curves = n.mapping
        curves.initialize()
        curves.use_clip = False
        for i, p in enumerate(curves.curves[3].points):
            p.location = (i, .4 + factor * (i - .4))
            p.handle_type = 'VECTOR'
        curves.update()
        return n.outputs[0]

    straight = node('CompositorNodePremulKey', 500, 280)
    straight.inputs['Type'].default_value = 'To Straight'
    link(raw, straight.inputs['Image'])
    exposed = gain(straight.outputs[0], 690, _EXPOSURE)
    log = convert(exposed, 880, 'Linear Rec.709', 'AgX Log')
    view = convert(contrast(log, 1100, 1.2), 1400, 'AgX Log', 'AgX Base sRGB')

    grade = node('CompositorNodeCurveRGB', 1620, 280, 'Cherry Brown')
    link(view, grade.inputs['Image'])
    m = grade.mapping
    m.initialize()
    for curve, values in zip(m.curves, (
        (6, 22, 56, 146.15, 217.90, 255),
        (2, 18, 49, 141.74, 216.76, 252),
        (6, 22, 58, 147.41, 214.48, 246),
    )):
        curve.points[0].location = (0, values[0] / 255)
        curve.points[-1].location = (1, values[-1] / 255)
        for x, y in zip((24, 66, 147, 213), values[1:-1]):
            curve.points.new(x / 255, y / 255)
        for point in curve.points:
            point.handle_type = 'VECTOR'
    m.update()

    # The packed background is an independent flat painting. Use the camera alpha
    # for strand coverage so the pink background never tints the studio lights.
    image = bpy.data.images.load(str(Path(__file__).parent / 'studio' / 'sakura.png'))
    image.name = PREFIX + 'Sakura'
    image.pack()
    plate = node('CompositorNodeImage', 1180, -160, image=image)
    size = node('CompositorNodeScale', 1400, -160)
    for key, value in (('Type', 'Render Size'), ('Frame Type', 'Stretch'), ('Interpolation', 'Bicubic'),
                       ('Extension X', 'Extend'), ('Extension Y', 'Extend')):
        size.inputs[key].default_value = value
    link(plate.outputs['Image'], size.inputs['Image'])
    bg = convert(size.outputs[0], 1620, 'Linear Rec.709', 'sRGB', -160)
    over = node('CompositorNodeAlphaOver', 1920, 280, 'Sakura background')
    over.inputs['Straight Alpha'].default_value = True
    link(bg, over.inputs['Background'])
    link(grade.outputs[0], over.inputs['Foreground'])

    # Convert the combined display image back to working space for the scene's
    # regular AgX view. This also keeps the uncomposited viewport correctly lit.
    log = convert(over.outputs[0], 2120, 'AgX Base sRGB', 'AgX Log')
    linear = convert(contrast(log, 2340, 1 / 1.2), 2640, 'AgX Log', 'Linear Rec.709')
    return gain(linear, 2860, -_EXPOSURE)


def _compositor(scene, hair):
    hair.pass_index = 1
    tree = bpy.data.node_groups.new(PREFIX + 'Portrait finish', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    node, link = _nodes(tree)
    layer = scene.view_layers[0]
    render = node('CompositorNodeRLayers', -550, 260, scene=scene, layer=layer.name)
    bpy.context.view_layer.update()
    rgb = render.outputs.get('Image') or render.outputs['Combined']
    clean = node('CompositorNodeDenoise', -175, 155)
    link(rgb, clean.inputs['Image'])
    for slot in ('Albedo', 'Normal'):
        link(render.outputs['Denoising ' + slot], clean.inputs[slot])
    mask = node('CompositorNodeIDMask', -240, 455)
    mask.inputs['Index'].default_value = hair.pass_index
    mask.inputs['Anti-Alias'].default_value = False
    link(render.outputs['Object Index'], mask.inputs[0])
    factor = node('ShaderNodeMath', 25, 490, 'Detail', operation='MULTIPLY')
    factor.inputs[1].default_value = .43
    link(mask.outputs[0], factor.inputs[0])
    mix = node('ShaderNodeMix', 240, 280, 'Strand detail', data_type='RGBA')
    sockets = {s.identifier: s for s in mix.inputs}
    link(factor.outputs[0], sockets['Factor_Float'])
    link(clean.outputs[0], sockets['A_Color'])
    link(rgb, sockets['B_Color'])
    raw = next(s for s in mix.outputs if s.identifier == 'Result_Color')
    finished = _finish(tree, raw)
    selector = node('CompositorNodeSwitch', 3080, 450, '樱花 / Sakura', name=_SWITCH)
    link(raw, selector.inputs['Off'])
    link(finished, selector.inputs['On'])
    link(selector.outputs[0], node('NodeGroupOutput', 3290, 450).inputs[0])


def set_sakura(scene, enabled):
    """Toggle the spring backdrop and film grade, preserving the original light rig."""
    scene.compositing_node_group.nodes[_SWITCH].inputs['Switch'].default_value = enabled
    scene.render.film_transparent = enabled


def setup(scene, hair, sakura=True):
    """Build the two portrait cameras and static light rig in a newly created scene."""
    _render_settings(scene)
    _world(scene)
    _lights(scene, hair)
    _cameras(scene)
    _compositor(scene, hair)
    set_sakura(scene, sakura)
