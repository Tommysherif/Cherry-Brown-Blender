# SPDX-License-Identifier: GPL-3.0-or-later
"""Cherry Brown display material, editable shape controls and portrait lighting."""
import bpy
from mathutils import Vector

NAME = 'Cherry Brown'
KNOBS = ('胸前梳开 · Front', '后背梳开 · Back', '湿发 · Wet', '侧风 · Breeze')


def _factory(tree):
    def node(kind, x, y, **options):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        for key, value in options.items():
            setattr(n, key, value)
        return n
    return node, tree.links.new


def appearance(h):
    mat = bpy.data.materials.new(NAME + ' · Chestnut')
    h.data.materials.append(mat)
    mat.diffuse_color = (.125, .035, .045, 1.)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    node, link = _factory(tree)
    tint = node('ShaderNodeAttribute', -850, 480, attribute_name='cb_tint')
    wet = node('ShaderNodeAttribute', -850, 140, attribute_name='cb_damp')

    def by_wetness(socket, y, dry, soaked):
        n = node('ShaderNodeMath', -595, y, operation='MULTIPLY_ADD')
        link(wet.outputs['Fac'], n.inputs[0])
        n.inputs[1].default_value = soaked - dry
        n.inputs[2].default_value = dry
        link(n.outputs[0], socket)

    base = node('ShaderNodeEmission', -335, 480)
    link(tint.outputs['Color'], base.inputs['Color'])
    by_wetness(base.inputs['Strength'], 320, 1., .47)
    silk = node('ShaderNodeBsdfHair', -335, 200, component='Reflection')
    silk.inputs['Color'].default_value = (.135, .086, .093, 1.)
    silk.inputs['RoughnessV'].default_value = .31
    by_wetness(silk.inputs['RoughnessU'], 70, .19, .115)
    coat = node('ShaderNodeMixShader', -50, 440)
    by_wetness(coat.inputs[0], 645, .062, .136)
    link(base.outputs[0], coat.inputs[1])
    link(silk.outputs[0], coat.inputs[2])
    # Give the camera a strand-level tint, but keep indirect bounces non-emissive.
    scatter = node('ShaderNodeBsdfDiffuse', -45, 70)
    scatter.inputs['Color'].default_value = (.13, .045, .05, 1.)
    view = node('ShaderNodeLightPath', -45, 810)
    result = node('ShaderNodeMixShader', 190, 415)
    link(view.outputs['Is Camera Ray'], result.inputs[0])
    link(scatter.outputs[0], result.inputs[1])
    link(coat.outputs[0], result.inputs[2])
    link(result.outputs[0], node('ShaderNodeOutputMaterial', 420, 415).inputs['Surface'])
    if hasattr(mat, 'cycles'):
        mat.cycles.emission_sampling = 'NONE'


def morphs(h):
    modifier = h.modifiers.new(NAME, 'NODES')
    tree = bpy.data.node_groups.new(NAME + ' · Hair poses', 'GeometryNodeTree')
    modifier.node_group = tree
    tree.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for label in KNOBS:
        s = tree.interface.new_socket(name=label, in_out='INPUT', socket_type='NodeSocketFloat')
        s.min_value, s.max_value, s.default_value = 0., 1., 0.
        s.subtype = 'FACTOR'
        s.force_non_field = True
    node, link = _factory(tree)
    inputs = node('NodeGroupInput', -1150, 650).outputs
    front, back, wet, breeze = [inputs[key] for key in KNOBS]

    def attr(name, x, y, kind='FLOAT_VECTOR'):
        n = node('GeometryNodeInputNamedAttribute', x, y, data_type=kind)
        n.inputs['Name'].default_value = 'cb_' + name
        return n.outputs

    def mix(a, b, t, x, y, kind='VECTOR'):
        n = node('ShaderNodeMix', x, y, data_type=kind)
        suffix = kind.title()
        sockets = {s.identifier: s for s in n.inputs}
        link(t, sockets['Factor_Float'])
        link(a, sockets['A_' + suffix])
        link(b, sockets['B_' + suffix])
        return next(s for s in n.outputs if s.identifier == 'Result_' + suffix)

    mask = attr('front', -1150, 75, 'FLOAT')
    strength = mix(back, front, mask['Attribute'], -905, 325, 'FLOAT')
    brush = node('ShaderNodeVectorMath', -665, 325, operation='SCALE')
    link(attr('brush', -905, -40)['Attribute'], brush.inputs[0])
    link(strength, brush.inputs['Scale'])
    offset = mix(brush.outputs[0], attr('wet', -660, -40)['Attribute'], wet, -435, 325)
    offset = mix(offset, attr('breeze', -435, -40)['Attribute'], breeze, -190, 325)
    position = node('GeometryNodeSetPosition', 30, 650)
    link(inputs['Geometry'], position.inputs['Geometry'])
    link(offset, position.inputs['Offset'])

    # Preserve the editable dry radius at every control point.
    ratio = attr('wet_radius', -625, -320, 'FLOAT')
    factor = node('ShaderNodeMix', -400, -320, data_type='FLOAT')
    link(wet, factor.inputs[0])
    factor.inputs[2].default_value = 1.
    link(ratio['Attribute'], factor.inputs[3])
    width = node('ShaderNodeMath', 20, -110, operation='MULTIPLY')
    link(node('GeometryNodeInputRadius', -195, -100).outputs['Radius'], width.inputs[0])
    link(factor.outputs[0], width.inputs[1])
    radius = node('GeometryNodeSetCurveRadius', 280, 650)
    link(position.outputs[0], radius.inputs['Curve'])
    link(ratio['Exists'], radius.inputs['Selection'])
    link(width.outputs[0], radius.inputs['Radius'])
    store = node('GeometryNodeStoreNamedAttribute', 510, 650, data_type='FLOAT', domain='CURVE')
    store.inputs['Name'].default_value = 'cb_damp'
    link(wet, store.inputs['Value'])
    link(radius.outputs[0], store.inputs['Geometry'])
    link(store.outputs[0], node('NodeGroupOutput', 750, 650).inputs['Geometry'])


def studio(scene):
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1350
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 48
    scene.cycles.max_bounces = 4
    scene.cycles_curves.shape = 'THICK'
    scene.cycles_curves.subdivisions = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -.35
    # The pink backdrop is visible to the camera only, leaving the fill neutral.
    scene.world = bpy.data.worlds.new(NAME + ' · Sakura')
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    tree.nodes.clear()
    node, link = _factory(tree)
    ambient = node('ShaderNodeBackground', -300, 220)
    ambient.inputs['Color'].default_value = (.88, .85, .85, 1.)
    ambient.inputs['Strength'].default_value = .23
    backdrop = node('ShaderNodeBackground', -300, 50)
    backdrop.inputs['Color'].default_value = (1., .56, .65, 1.)
    backdrop.inputs['Strength'].default_value = 1.85
    ray = node('ShaderNodeLightPath', -300, 640)
    mix = node('ShaderNodeMixShader', -60, 250)
    link(ray.outputs['Is Camera Ray'], mix.inputs[0])
    link(ambient.outputs[0], mix.inputs[1])
    link(backdrop.outputs[0], mix.inputs[2])
    link(mix.outputs[0], node('ShaderNodeOutputWorld', 160, 250).inputs['Surface'])

    def aim(data, location, z):
        obj = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0., 0., z)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        return obj

    for label, xyz, watts, size, color in (
        ('Key', (-1.2, -1.8, 1.53), 185, 1.05, (1., .94, .89)),
        ('Fill', (1.5, -1.25, 1.), 65, 1.48, (.92, .96, 1.)),
        ('Rim L', (-1., 1.4, 1.5), 112, .70, (1., .78, .82)),
        ('Rim R', (1.1, 1.25, 1.3), 135, .72, (1., .90, .89)),
        ('Catchlight', (.11, -.87, .88), 2.4, .125, (1., .97, .93)),
    ):
        lamp = bpy.data.lights.new(NAME + ' · ' + label, 'AREA')
        lamp.energy, lamp.size, lamp.color = watts, size, color
        aim(lamp, xyz, .78 if label == 'Catchlight' else .66)
    for label, y in [('Back', 3.), ('Front', -3.)]:
        cam = bpy.data.cameras.new(NAME + ' · ' + label)
        cam.type = 'ORTHO'
        cam.ortho_scale = 1.15
        scene.camera = aim(cam, (0., y, .53), .53)


def detail(scene, hair):
    """Denoise the portrait while retaining fine hair detail."""
    layer = scene.view_layers[0]
    hair.pass_index = 1
    layer.use_pass_object_index = True
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.filter_width = 1.
    layer.cycles.denoising_store_passes = True
    tree = bpy.data.node_groups.new(NAME + ' · Detail', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.render.use_compositing = True
    node, link = _factory(tree)
    passes = node('CompositorNodeRLayers', -570, 260, scene=scene, layer=layer.name)
    bpy.context.view_layer.update()
    rgb = passes.outputs.get('Image') or passes.outputs['Combined']
    denoise = node('CompositorNodeDenoise', -225, 120)
    link(rgb, denoise.inputs['Image'])
    for slot in ['Normal', 'Albedo']:
        guide = passes.outputs.get('Denoising ' + slot)
        if guide is not None:
            link(guide, denoise.inputs[slot])
    mask = node('CompositorNodeIDMask', -225, 470)
    mask.inputs['Index'].default_value = hair.pass_index
    link(next(x for x in passes.outputs if x.name in ('Object Index', 'IndexOB', 'Object Index Pass')), mask.inputs[0])
    strength = node('ShaderNodeMath', 25, 495, operation='MULTIPLY')
    strength.inputs[1].default_value = .16
    link(mask.outputs[0], strength.inputs[0])
    composite = node('ShaderNodeMix', 265, 250, data_type='RGBA')
    io = {s.identifier: s for s in composite.inputs}
    link(strength.outputs[0], io['Factor_Float'])
    link(denoise.outputs[0], io['A_Color'])
    link(rgb, io['B_Color'])
    image = next(s for s in composite.outputs if s.identifier == 'Result_Color')
    link(image, node('NodeGroupOutput', 490, 250).inputs[0])
