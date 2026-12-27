# SPDX-License-Identifier: GPL-3.0-or-later
"""Restore the fitted portrait at rest from a validated local character GLB."""
from pathlib import Path
import hashlib
import json
import tempfile
import zlib

import bpy
import numpy as np


_DATA = Path(__file__).parent / 'portrait'
_DETAILS = 'MH_AnyHair_F_Aera'
_HEAD = _DETAILS + '_Head.fbx'
_FILES = {
    _HEAD: 'e9d7cc6fc32d7c2ec06aa6af75e56f14b62f3c0f9e88e9c003c1b83264a3bb67',
    'T_Face_Basecolor.png': '3d6814d33e649f71a16653ce6d3ede357a459b2af685725ac654552cad6938e1',
    'T_Face_Normal.png': '6addfb81f97c2aa9926bd265d96ab92fe1ea32dd0bdbea8a6f926bf27be32f1e',
    'T_Iris001_01_D.png': '211d3680a055a166170332eacf1703fe0df6957ba3899cd75b97ae2d96bfce23',
    'T_EyeSclera_D.png': '95ac6b130115755c617b6bba477c17d25f6481d229e8bd271d43a768049749ac'
}


def _details(path, folder):
    if folder:
        bases = [Path(bpy.path.abspath(str(folder)))]
    else:
        bases = [path.parent / _DETAILS]
        if len(path.parents) >= 3:
            bases.append(path.parents[2] / 'Unreal/AnyHairLab/SourceAssets/MetaHuman' / _DETAILS)
    for base in bases:
        files = {name: (base if name == _HEAD else base / 'textures') / name for name in _FILES}
        if all(f.is_file() and f.stat().st_size < 10_000_000 and
               hashlib.sha256(f.read_bytes()).hexdigest() == _FILES[k] for k, f in files.items()):
            return files
    if folder:
        raise ValueError('请选择匹配的 Aera 目录或留空 / Select matching Aera folder or leave blank')
    return {}


def _packed(path, name):
    im = bpy.data.images.load(str(path), check_existing=False)
    im.pack()
    im.filepath_raw = '//textures/' + name
    im.name = 'Cherry Brown · ' + name
    if 'Normal' in name:
        im.colorspace_settings.name = 'Non-Color'
    return im


def _images(path, files):
    with path.open('rb') as src, tempfile.TemporaryDirectory() as tmp:
        # Base colour in the validated GLB. The extension contains no source textures.
        src.seek(2000)
        jpeg = Path(tmp) / 'body.jpg'
        jpeg.write_bytes(src.read(5564161))
        images = {'body.jpg': _packed(jpeg, 'body.jpg')}
    if files:
        for name, f in files.items():
            if name != _HEAD:
                images[name] = _packed(f, name)
        return images
    # Small independent swatches and procedural iris for the two-GLB setup.
    for name, rgb in [('T_Face_Basecolor.png', (.535, .233, .145)),
                      ('T_Face_Normal.png', (.5, .5, 1.)),
                      ('T_EyeSclera_D.png', (.49, .48, .48)),
                      ('T_Iris001_01_D.png', (.077, .041, .031))]:
        n = 256 if 'Iris' in name else 4
        im = bpy.data.images.new('Cherry Brown · ' + name, n, n, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        pixels = np.ones((n, n, 4), 'f')
        pixels[:, :, :3] = rgb
        if n > 4:
            y, x = np.mgrid[-1:1:256j, -1:1:256j]
            t = np.arctan2(y, x)
            r = np.hypot(x, y)
            light = 1. + .22 * np.sin(127*t + 5*r) + .13 * np.sin(217*t - 10*r)
            pixels[:, :, :3] *= (light * np.clip((1.08-r)*4., .12, 1.))[..., None]
        im.pixels.foreach_set(pixels.ravel())
        im.pack()
        images[name] = im
    return images


def _material(label, graph, images):
    mat = bpy.data.materials.new('Cherry Brown · ' + label)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    nodes = []
    for spec in graph[0]:
        n = tree.nodes.new(spec['t'])
        n.location = spec['xy']
        for key, value in spec['p'].items():
            setattr(n, key, value)
        if 'img' in spec:
            n.image = images[spec['img']]
        if 'ramp' in spec:
            ramp = n.color_ramp
            ramp.interpolation, ramp.color_mode, ramp.hue_interpolation, stops = spec['ramp']
            ramp.elements.remove(ramp.elements[1])
            for j, (pos, rgba) in enumerate(stops):
                e = ramp.elements.new(pos) if j else ramp.elements[0]
                e.position, e.color = pos, rgba
        for idx, value in spec['default'].items():
            n.inputs[int(idx)].default_value = value
        nodes.append(n)
    for i, a, j, b in graph[1]:
        tree.links.new(nodes[i].outputs[a], nodes[j].inputs[b])
    return mat


def _geometry(scene, name, pos, idx, poly, slots=None):
    label = 'Cherry Brown · ' + name
    me = bpy.data.meshes.new(label)
    me.vertices.add(len(pos))
    me.vertices.foreach_set('co', np.asarray(pos, 'f').ravel())
    me.loops.add(idx.size)
    me.loops.foreach_set('vertex_index', np.asarray(idx, 'i').ravel())
    me.polygons.add(len(poly))
    me.polygons.foreach_set('loop_start', np.asarray(poly, 'i'))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(poly), bool))
    if slots is not None and np.any(slots):
        me.polygons.foreach_set('material_index', slots)
    obj = bpy.data.objects.new(label, me)
    scene.collection.objects.link(obj)
    return me


def _uv(me, name, data):
    layer = me.uv_layers.new(name=name, do_init=False)
    layer.uv.foreach_set('vector', np.asarray(data, 'f').ravel())


def _mask(me, key, data):
    vector = data.size != len(me.vertices)
    a = me.attributes.new(key, 'FLOAT_VECTOR' if vector else 'FLOAT', 'POINT')
    a.data.foreach_set('vector' if vector else 'value', data.ravel())


def _body(scene, path):
    with np.load(_DATA / 'Model.npz', allow_pickle=False) as data:
        with path.open('rb') as src:
            src.seek(9517048)
            points = np.fromfile(src, '<f4', 2497194*3).reshape(-1, 3)
            src.seek(69449704)
            texture = np.fromfile(src, '<f4', 2497194*2).reshape(-1, 2)
        xyz = points[data['anchor']][:, [0, 2, 1]].copy()
        xyz[:, 1] *= -1.
        theta = np.deg2rad(35.75)
        c, s = np.cos(theta), np.sin(theta)
        xyz[:, :2] = xyz[:, :2] @ np.array([[c, s], [-s, c]], 'f')
        xyz[:, 0] -= .004
        xyz += data['offset']
        idx = np.cumsum(data['loops'], dtype='i')
        me = _geometry(scene, 'Model', xyz, idx, np.arange(0, idx.size, 3, dtype='i'))
        texture[:, 1] = 1. - texture[:, 1]
        uv = texture[data['texture'][idx]]
        uv[data['seams']] = texture[data['samples']]
        _uv(me, 'UVMap', uv)
        _uv(me, 'AeraSkin', data['faceuv'][idx])
        me.uv_layers.active_index = 0
        me.uv_layers[0].active_render = True
        del points, texture, uv
    with np.load(_DATA / 'Masks.npz', allow_pickle=False) as data:
        for key in data.files:
            if key.endswith(('_i', '_v')):
                continue
            default, width = data[key]
            values = np.full(len(xyz)*int(width), default, dtype='f')
            values[np.cumsum(data[key+'_i'], dtype='i')] = data[key+'_v']
            _mask(me, key, values)
    return me


def _eyes(scene, files):
    if files:
        # Read only three typed arrays of the exact fingerprinted FBX. No rig is imported.
        src = files[_HEAD].read_bytes()

        def array(start, size, dtype, width):
            return np.frombuffer(zlib.decompress(src[start:start+size]), dtype).reshape(-1, width)

        vertices = array(135484, 416495, '<f8', 3)[29691:31295]
        indices = array(552023, 261780, '<i4', 1).ravel()[172074:181290]
        idx = np.where(indices < 0, ~indices, indices) - 29691
        uv = array(1311276, 245875, '<f8', 2)[29691:31295].astype('f')
        right = (vertices[:, 0] > 0).astype('i')
        uv[:, 0] += np.where(right, .0191, -.0191).astype('f')
        uv[:, 1] -= .0184
        with np.load(_DATA / 'Eyes.npz', allow_pickle=False) as data:
            pos = np.einsum('ij,ijk->ik', np.c_[vertices, np.ones(len(vertices))], data['matrix'][right])
            pos += data['adjust'] / 3200000.
            me = _geometry(scene, 'Eyes', pos, idx, np.arange(0, idx.size, 3, dtype='i'))
            _uv(me, 'Aera', uv[idx])
            for key in data.files:
                if key.startswith('cb_face_'):
                    _mask(me, key, data[key])
        return me
    # Analytic front surfaces when the companion eye geometry isn't present.
    with np.load(_DATA / 'Cornea.npz', allow_pickle=False) as data:
        x, y = np.meshgrid(np.linspace(.175, .825, 41), np.linspace(.30, .70, 25))
        basis = np.stack([((x-.5)**i * (y-.5)**j).ravel() for i in range(7) for j in range(7-i)], axis=1)
        pos = (basis @ data['profiles']).reshape(-1, 3)
        uv = np.tile(np.stack((x.ravel(), y.ravel()), axis=1), (2, 1))
        first = np.arange(len(pos), dtype='i').reshape(2, 25, 41)[:, :-1, :-1]
        idx = (first[..., None] + np.array([0, 1, 42, 41])).ravel()
        me = _geometry(scene, 'Eyes', pos, idx, np.arange(0, idx.size, 4, dtype='i'))
        _uv(me, 'Aera', uv[idx])
        for key in data.files:
            if key.startswith('cb_face_'):
                _mask(me, key, data[key])
        return me


def add_body(scene, path, detail_dir=''):
    """Build the static portrait from verified local files. Return True for full detail."""
    files = _details(Path(path), detail_dir)
    images = _images(Path(path), files)
    materials = json.loads((_DATA / 'materials.json').read_text('ascii'))
    for name, graphs in materials.items():
        if name == 'Model':
            me = _body(scene, Path(path))
        elif name == 'Eyes':
            me = _eyes(scene, files)
        else:
            with np.load(_DATA / (name+'.npz'), allow_pickle=False) as part:
                me = _geometry(scene, name, part['pos'], part['idx'], part['poly'], part['slot'])
        for graph in graphs:
            me.materials.append(_material(name, graph, images))
        me.update()
    return bool(files)
