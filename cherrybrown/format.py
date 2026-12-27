# SPDX-License-Identifier: GPL-3.0-or-later
"""Cherry Brown. Reconstruct fixed-length strands relative to the supported GLB."""
from pathlib import Path
import hashlib
import numpy as np

HAIR = '4494c3b1b5a55ca230f8a3bcb1da859adb46f2836693d509b97cdf99d0fbfa24'
BODY = '074eadef9746b2522c7f5d1f69eda3b2a487f0ddb3d840cbe3e0881cbbc65726'
BODY_NAME = 'bald woman 3d model (11).glb'
HAIR_NAME = 'red hair 3d model.glb'
STRANDS = 170240
POINTS = 36
BLOCKS = 14


def check(stream, expected):
    h = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        h.update(chunk)
    if h.hexdigest() != expected:
        name = HAIR_NAME if expected == HAIR else BODY_NAME
        raise ValueError('文件不匹配，请使用原版 / Original file required: ' + name)


def source(path):
    with Path(path).open('rb') as f:
        check(f, HAIR)
        # POSITION accessor of this exact GLB. Convert Y up to Blender Z up.
        f.seek(11160048)
        raw = np.fromfile(f, '<f4', 2806971 * 3).reshape(-1, 3)
    xyz = raw[:, [0, 2, 1]].copy()
    xyz[:, 1] *= -1
    return xyz


def scaffold(vertices, anchors):
    # Anchor samples are placed at points 0, 9, 18, 27 and 35.
    spans = np.array([0, 9, 18, 27, 35])
    j = np.arange(POINTS)
    i = np.minimum(j // 9, 3)
    t = ((j - spans[i]) / np.diff(spans)[i]).astype('f')[None, :, None]
    knots = vertices[anchors]
    return knots[:, i] + (knots[:, i + 1] - knots[:, i]) * t


def restore(seq, take, scale):
    # Inverse second differences, independently for each curve.
    a = seq[:, take, :].transpose(1, 2, 0)
    y = np.cumsum(a, axis=1, dtype='<i4')
    return np.cumsum(y, axis=1, dtype='<i4').astype('f') / scale


FIBRE_ATTRIBUTES = ('cb_pigment', 'cb_roughness', 'cb_tilt', 'cb_gloss')
CURVE_ATTRIBUTES = {*FIBRE_ATTRIBUTES, 'cb_front'}


def unpack(vertices, block, count, stride, base, poses):
    """Decode one group in strand order. All three offsets are relative to rest."""
    take = slice((-base) % stride, None, stride)
    anchors = block['anchor']
    if anchors.shape != (count, 5) or anchors.max() >= len(vertices):
        raise ValueError('Invalid Hair 01 anchors')
    reference = scaffold(vertices, anchors[take])
    n = len(reference)
    pos = reference + restore(block['shape'], take, 524288.)
    radius = block['width'][take].astype('f') / 100000000.
    if stride > 1:
        radius *= stride ** .84
    result = {'position': pos.reshape(-1, 3), 'radius': radius.ravel()}
    for name, values in zip(FIBRE_ATTRIBUTES, block['fibre'][:, take], strict=True):
        result[name] = values.copy()
    if poses:
        result['cb_front'] = block['front'][take].astype('f')
        for key in ('brush', 'wet', 'breeze'):
            result['cb_' + key] = restore(block[key], take, 262144.).reshape(-1, 3)
        # Moisture falls off at the roots according to each individual curve.
        result['cb_wicking'] = block['wicking'][take].astype('f').ravel() / 65535.
    return n, result
