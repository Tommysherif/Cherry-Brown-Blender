# SPDX-License-Identifier: GPL-3.0-or-later
"""Cherry Brown. Based on the Silver Waves Blender extension for Hair 26."""
import hashlib
import io
import json
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.io_utils import ImportHelper

from . import format as fmt
from . import look


def convert(source, stride, poses, wm):
    vertices = fmt.source(source)
    folder = Path(__file__).parent / 'blocks'
    index = json.loads((folder / 'index.json').read_text('utf8'))
    if len(index) != fmt.BLOCKS or sum(item[1] for item in index) != fmt.STRANDS:
        raise ValueError('数据块不完整 / Incomplete style data')
    total = (fmt.STRANDS + stride - 1) // stride
    result = {}
    offset = base = 0
    for i, (name, count, checksum) in enumerate(index):
        if name != f'strand_{i:02d}.npz' or not 1 <= count <= fmt.STRANDS:
            raise ValueError('Unexpected Cherry Brown block')
        blob = (folder / name).read_bytes()
        if hashlib.sha256(blob).hexdigest() != checksum:
            raise ValueError('数据损坏 / Damaged style block: ' + name)
        with np.load(io.BytesIO(blob), allow_pickle=False) as block:
            n, part = fmt.unpack(vertices, block, count, stride, base, poses)
        for key, values in part.items():
            scale = 1 if key in fmt.CURVE_ATTRIBUTES else fmt.POINTS
            if len(values) != n * scale or not np.isfinite(values).all():
                raise ValueError('Invalid attribute: ' + key)
            if key not in result:
                result[key] = np.empty((total * scale,) + values.shape[1:], dtype='f')
            result[key][offset * scale:(offset + n) * scale] = values
        offset += n
        base += count
        wm.progress_update(i + 1)
    if offset != total:
        raise ValueError('Curve count mismatch')

    cv = bpy.data.hair_curves.new('Cherry Brown · Hair 01')
    hair = None
    try:
        cv.add_curves([fmt.POINTS] * total)
        resolution = cv.attributes.get('resolution') or cv.attributes.new('resolution', 'INT', 'CURVE')
        resolution.data.foreach_set('value', np.full(total, 2, dtype='i'))
        kinds = {1: ('FLOAT', 'value'), 3: ('FLOAT_VECTOR', 'vector')}
        while result:
            key, values = result.popitem()
            typ, prop = kinds[1 if values.ndim == 1 else values.shape[1]]
            domain = 'CURVE' if key in fmt.CURVE_ATTRIBUTES else 'POINT'
            attr = cv.attributes.get(key) or cv.attributes.new(key, typ, domain)
            attr.data.foreach_set(prop, values.ravel())
        hair = bpy.data.objects.new('Cherry Brown · Hair 01', cv)
        hair['cb_curves'] = total
        hair['cb_stride'] = stride
        look.appearance(hair)
        if poses:
            look.morphs(hair)
        return hair
    except Exception:
        if hair is not None:
            bpy.data.objects.remove(hair, do_unlink=True)
        bpy.data.hair_curves.remove(cv)
        raise


class CB_OT_import(bpy.types.Operator,ImportHelper):
    bl_idname='import_curve.cherry_brown'
    bl_label='生成樱桃棕长发 · Cherry Brown'
    bl_description='Select the original red hair GLB to generate editable strand curves'
    bl_options={'REGISTER','UNDO'}
    filename_ext='.glb'
    filter_glob:bpy.props.StringProperty(default='*.glb', options={'HIDDEN'})
    density:bpy.props.EnumProperty(name='发量 / Density',items=[
        ('FULL','完整 / Full · 170,240','Full-density strands'),
        ('LIGHT','轻量 / Light · 14,187','One in twelve strands for preview')],default='FULL')
    target:bpy.props.EnumProperty(name='导入到 / Target',items=[
        ('STUDIO','新摄影棚 / New studio','Create a separate scene with cameras and lights'),
        ('HERE','当前场景 / Hair only','Add only the hair in model coordinates at the origin')], default='STUDIO')
    paired:bpy.props.BoolProperty(name='配套人物 / Paired model',description='Use the matching bald GLB in the same folder when available',default=True)
    detail_dir: bpy.props.StringProperty(
        name='Aera 目录 / Detail folder', subtype='DIR_PATH', default='',
        description='Optional MH_AnyHair_F_Aera directory with head and texture files. Leave blank for automatic lookup')
    sakura: bpy.props.BoolProperty(
        name='樱花背景 / Sakura', description='Composite the studio portrait over cherry blossoms', default=True)
    poses:bpy.props.BoolProperty(name='造型滑块 / Pose controls',description='Include keyframeable baked brush, wet and breeze poses',default=True)

    def draw(self, context):
        layout=self.layout
        layout.label(text=fmt.HAIR_NAME,icon='CURVES_DATA')
        layout.prop(self,'target')
        if self.target=='STUDIO':
            layout.prop(self,'paired')
            if self.paired:
                layout.label(text=fmt.BODY_NAME)
                layout.prop(self,'detail_dir')
            layout.prop(self,'sakura')
        layout.prop(self,'density')
        layout.prop(self,'poses')

    def execute(self,context):
        if context.mode!='OBJECT':
            self.report({'ERROR'},'请切到物体模式 / Switch to Object Mode')
            return {'CANCELLED'}
        path=Path(bpy.path.abspath(self.filepath))
        model=path.parent/fmt.BODY_NAME
        studio=self.target=='STUDIO'
        include=studio and self.paired and model.is_file()
        prev=context.window.scene
        detailed=False
        new=None
        hair=None
        wm=context.window_manager
        wm.progress_begin(0,16)
        try:
            if include:
                with model.open('rb') as f:
                    fmt.check(f,fmt.BODY)
            hair=convert(path,1 if self.density=='FULL' else 12,self.poses,wm)
            if studio:
                new=bpy.data.scenes.new('Cherry Brown · Studio')
                context.window.scene=new
                if include:
                    from . import portrait
                    detail = bpy.path.abspath(self.detail_dir) if self.detail_dir else ''
                    detailed = portrait.add_body(new, model, detail)
                    new['cb_detail'] = bool(detailed)
            wm.progress_update(15)
            scene=context.window.scene
            scene.collection.objects.link(hair)
            if studio:
                from . import studio as lighting
                if include:
                    look.scalp(scene, hair)
                lighting.setup(scene, hair, sakura=self.sakura)
            for ob in context.selected_objects:
                ob.select_set(False)
            hair.select_set(True)
            context.view_layer.objects.active=hair
            if studio and context.screen:
                for area in context.screen.areas:
                    if area.type=='VIEW_3D':
                        space=area.spaces.active
                        space.region_3d.view_perspective='CAMERA'
                        space.region_3d.view_camera_zoom=0
            if studio and self.paired and not include:
                self.report({'WARNING'},'已生成独立头发，未找到配套人物 / Hair only. Paired GLB not found')
            elif include and not detailed:
                self.report({'WARNING'},'缺少匹配的 Aera 素材，使用基础面部 / Portrait fallback. Check Aera folder')
            else:
                self.report({'INFO'},f"Cherry Brown · {hair['cb_curves']:,} strands")
            return {'FINISHED'}
        except Exception as e:
            if new is not None:
                context.window.scene=prev
                for ob in list(new.objects):
                    if ob!=hair and len(ob.users_scene)==1:
                        bpy.data.objects.remove(ob,do_unlink=True)
                bpy.data.scenes.remove(new)
            if hair is not None:
                cv=hair.data
                bpy.data.objects.remove(hair,do_unlink=True)
                if cv.users==0:
                    bpy.data.hair_curves.remove(cv)
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        finally:
            wm.progress_end()

def pose_channels(ob):
    if not ob or ob.type!='CURVES' or 'cb_curves' not in ob:
        return []
    mod=ob.modifiers.get(look.NAME)
    if not mod or mod.type!='NODES' or not mod.node_group:
        return []
    table={item.name:item.identifier for item in mod.node_group.interface.items_tree if item.name in look.KNOBS}
    if len(table)!=len(look.KNOBS):
        return []
    return [getattr(mod.properties.inputs,table[name]) for name in look.KNOBS]

class CB_OT_showcase(bpy.types.Operator):
    bl_idname='object.cherry_brown_preview'
    bl_label='添加造型演示 / Animate poses'
    bl_description='在未动画的头发上从当前帧开始插入 10 秒造型关键帧 / Add a ten-second pose reel on unanimated hair'
    bl_options={'REGISTER','UNDO'}

    @classmethod
    def poll(cls,context):
        h=context.active_object
        return bool(pose_channels(h)) and h.animation_data is None

    def execute(self,context):
        sc=context.scene
        start=sc.frame_current
        channels=pose_channels(context.active_object)
        fps=sc.render.fps/sc.render.fps_base
        for sec,state in [(0,'0000'),(1.1,'1000'),(2.2,'1100'),(3,'1100'),
                          (4.6,'0000'),(5.6,'0010'),(6.5,'0010'),(7.4,'0000'),
                          (8.5,'0001'),(10,'0000')]:
            frame=start+round(fps*sec)
            for c,v in zip(channels,state):
                c.value=float(v)
                c.keyframe_insert(data_path='value',frame=frame,group='Cherry Brown')
        sc.frame_end=max(sc.frame_end,frame)
        sc.frame_set(start)
        return {'FINISHED'}

class CB_PT_brown(bpy.types.Panel):
    bl_label='樱桃棕长发 · Cherry Brown'
    bl_idname='CB_PT_brown'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Cherry Brown'

    def draw(self,context):
        layout=self.layout
        layout.operator(CB_OT_import.bl_idname,icon='IMPORT',text='从 GLB 生成 / Convert')
        layout.label(text=fmt.HAIR_NAME)
        ob=context.active_object
        if not ob or ob.type!='CURVES' or 'cb_curves' not in ob:
            layout.label(text='选中转换后的头发 / Select hair')
            return
        layout.separator()
        layout.label(text=f"{ob['cb_curves']:,} 发丝 / strands",icon='CURVES_DATA')
        if 'cb_detail' in context.scene:
            if context.scene['cb_detail']:
                layout.label(text='精细人物 / Full portrait',icon='CHECKMARK')
            else:
                layout.label(text='基础面部 / Aera files missing',icon='INFO')
        channels=pose_channels(ob)
        if not channels:
            return
        for name,prop in zip(look.KNOBS,channels):
            layout.prop(prop,'value',text=name,slider=True)
        layout.operator(CB_OT_showcase.bl_idname,icon='PLAY')
        layout.label(text='悬停按 I 插帧 / I to keyframe')
        layout.label(text='湿发、风姿态会覆盖梳开造型')
        layout.label(text='Wet and breeze blend over brushing')

def menu(self,context):
    self.layout.operator(CB_OT_import.bl_idname,text='Cherry Brown · Hair 01 (.glb)')

def register():
    bpy.utils.register_class(CB_OT_import)
    bpy.utils.register_class(CB_OT_showcase)
    bpy.utils.register_class(CB_PT_brown)
    bpy.types.TOPBAR_MT_file_import.append(menu)

def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu)
    bpy.utils.unregister_class(CB_PT_brown)
    bpy.utils.unregister_class(CB_OT_showcase)
    bpy.utils.unregister_class(CB_OT_import)
