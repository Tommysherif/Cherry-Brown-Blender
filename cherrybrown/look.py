# SPDX-License-Identifier: GPL-3.0-or-later
"""Cherry Brown fibre response, scalp and four editable poses."""
from pathlib import Path

import bpy
import numpy as np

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
    mat = bpy.data.materials.new(NAME + ' · Silk')
    h.data.materials.append(mat)
    mat.diffuse_color = (.11, .019, .025, 1.)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    node, link = _factory(tree)

    def attr(k, y):
        return node('ShaderNodeAttribute', -1650, y, attribute_name='cb_' + k).outputs['Fac']

    def send(value, socket):
        if isinstance(value, (float, tuple)):
            socket.default_value = value
        else:
            link(value, socket)

    def calc(a, b, x, y, op='MULTIPLY'):
        n = node('ShaderNodeMath', x, y, operation=op)
        send(a, n.inputs[0])
        send(b, n.inputs[1])
        return n.outputs[0]

    def remap(label, value, x, y, lo, hi, a, b, smooth=False):
        n = node('ShaderNodeMapRange', x, y, label=label, clamp=True,
                 interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i, v in enumerate((value, lo, hi, a, b)):
            send(v, n.inputs[i])
        return n.outputs['Result']

    def scale(rgb, fac, x):
        n = node('ShaderNodeVectorMath', x, 850, operation='SCALE')
        send(rgb, n.inputs[0])
        link(fac, n.inputs['Scale'])
        return n.outputs[0]

    info = node('ShaderNodeHairInfo', -1650, 910)
    u = info.outputs['Intercept']
    wet, pigment = attr('damp', 625), attr('pigment', 380)
    roughness, tilt, gloss = attr('roughness', 135), attr('tilt', -110), attr('gloss', -355)
    roots = remap('Roots', u, -1410, 1070, 0., .23, 1.035, 1.)
    tips = remap('Tips', u, -1410, 775, .6, 1., 1., .77)
    depth = remap('Depth', wet, -1410, 480, 0., 1., 1., 1.22)
    sheen = remap('Wet roughness', wet, -1410, 182, 0., 1., 1., .55)
    tint = remap('Wet tint', wet, -1190, 447, 0., 1., 1., .36)
    level = calc(calc(roots, tips, -1190, 926), depth, -990, 926)
    rgb = (.017327625304460526, .002405652077868581, .003714822931215167)
    color = scale(rgb, calc(1., level, -790, 926, 'DIVIDE'), -590)
    color = scale(scale(color, tint, -390), pigment, -190)

    # Use the full Huang scattering lobes and a second narrow surface highlight.
    core = node('ShaderNodeBsdfHairPrincipled', 155, 730, model='HUANG', parametrization='COLOR')
    core.inputs['Aspect Ratio'].default_value = 1.
    link(color, core.inputs['Color'])
    link(calc(calc(sheen, roughness, -1070, 130), .837, -850, 130), core.inputs['Roughness'])
    link(calc(tilt, .0436, -1080, -85, 'ADD'), core.inputs['Offset'])
    link(calc(calc(gloss, .105, -1080, -300), 1.431, -850, -300, 'ADD'), core.inputs['IOR'])
    core.inputs['Random Roughness'].default_value = .165
    link(info.outputs['Random'], core.inputs['Random'])
    distance = calc(u, info.outputs['Length'], -820, -570)
    for i, (identifier, low, high) in enumerate((
        ('R lobe', .375, .67), ('TT lobe', .92, .98), ('TRT lobe', .92, .97)
    )):
        band = remap(identifier, distance, -580 + 198*i, -385, .006, .18, low, high, True)
        link(band, next(s for s in core.inputs if s.identifier == identifier))
        if i == 0:
            reflect = band

    coat = node('ShaderNodeBsdfHair', 155, 60, component='Reflection')
    coat.inputs['Color'].default_value = (.78, .603, .599, 1.)
    coat.inputs['Offset'].default_value = .058
    coat.inputs['RoughnessU'].default_value = .082
    coat.inputs['RoughnessV'].default_value = .35
    mix = node('ShaderNodeMixShader', 470, 650)
    link(calc(calc(gloss, .013, -550, -745), reflect, -315, -745), mix.inputs[0])
    link(core.outputs[0], mix.inputs[1])
    link(coat.outputs[0], mix.inputs[2])
    link(mix.outputs[0], node('ShaderNodeOutputMaterial', 735, 650, target='CYCLES').inputs['Surface'])

    preview = node('ShaderNodeBsdfPrincipled', 438, 230)
    preview.inputs['Base Color'].default_value = (.1, .018, .022, 1.)
    preview.inputs['Roughness'].default_value = .38
    link(preview.outputs[0], node('ShaderNodeOutputMaterial', 735, 230, target='EEVEE').inputs['Surface'])


def scalp(scene, hair):
    """Feather the hairline at the roots of the paired portrait."""
    # Use the local character's triangles, including when Blender has suffixed
    # the imported object's name after a previous studio was created.
    body = next(o.data for o in scene.objects
                if o.type == 'MESH' and o.name.startswith(NAME + ' · Model')
                and o.data.uv_layers.get('AeraSkin') is not None)
    coords = np.empty((len(body.vertices), 3), dtype='f')
    body.vertices.foreach_get('co', coords.ravel())
    indices = np.empty(len(body.loops), dtype='i')
    body.loops.foreach_get('vertex_index', indices)
    with np.load(Path(__file__).parent / 'blocks' / 'scalp.npz', allow_pickle=False) as data:
        triangles = indices.reshape(-1, 3)[data['triangles']]
        anchors, local = np.unique(triangles, return_inverse=True)
        v = coords[anchors] + data['lift']
        f = local.astype('i').reshape(-1, 3)
        alpha = data['opacity']
    mesh = bpy.data.meshes.new(NAME + ' · Scalp')
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set('co', v.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set('vertex_index', f.ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i'))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(f), dtype=bool))
    mesh.attributes.new('cb_coverage', 'FLOAT', 'POINT').data.foreach_set('value', alpha.ravel())
    mat = bpy.data.materials.new(mesh.name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (.045, .018, .015, 1.)
    shader.inputs['Roughness'].default_value = .85
    shader.inputs['Specular IOR Level'].default_value = .15
    node, link = _factory(tree)
    link(node('ShaderNodeAttribute', -510, 320, attribute_name='cb_coverage').outputs['Fac'],
         shader.inputs['Alpha'])
    mesh.materials.append(mat)
    cap = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(cap)
    cap.parent = hair
    cap.visible_shadow = False
    return cap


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

    moisture = node('ShaderNodeMath', 60, 120, operation='MULTIPLY')
    link(attr('wicking', -170, 65, 'FLOAT')['Attribute'], moisture.inputs[0])
    link(wet, moisture.inputs[1])
    store = node('GeometryNodeStoreNamedAttribute', 320, 650, data_type='FLOAT', domain='POINT')
    store.inputs['Name'].default_value = 'cb_damp'
    link(moisture.outputs[0], store.inputs['Value'])
    link(position.outputs[0], store.inputs['Geometry'])
    link(store.outputs[0], node('NodeGroupOutput', 630, 650).inputs[0])
