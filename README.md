# Cherry Brown · 樱桃棕长发

**Hair 01　·　Blender 5.3　·　v1.0.1**

[下载 Blender 安装包 · Install ZIP](https://github.com/Tommysherif/Cherry-Brown-Blender/releases/download/v1.0.1/cherrybrown-1.0.1.zip)　·　[SHA-256](https://github.com/Tommysherif/Cherry-Brown-Blender/releases/download/v1.0.1/SHA256SUMS.txt)　·　[English](#english)

用原始红发 GLB 在 Blender 中重建可编辑的樱桃棕长发。导入后可以梳开前后长发、调整湿度和侧风，并在时间轴上为四个滑块设置关键帧。

## 效果对比 · Gallery

![同一人物正面，左为原始红发网格，右为樱桃棕长发](conversion.png)

**转换前后**　左边是与人物对齐后的原始红发网格，右边是插件完整模式生成的 **170,240 根可编辑发丝**。两边使用相同的机位和灯光。<br>
**Before and after**　The original red hair mesh fitted to the character (left) and 170,240 editable strands in Full mode (right), with the same camera and lighting.

![正面依次展示自然垂落、梳开和湿发成束的效果](preview.jpg)

**正面**　从左到右为自然、梳开、湿发。可以对照胸前发束的间隙和发尾的变化。<br>
**Front view**　Natural, brushed and wet, from left to right. Compare the gaps between the locks and the shape of the tips.

![背面依次展示自然垂落、湿发成束和侧风吹动发尾](rear.jpg)

**背面**　从左到右为自然、湿发、侧风。湿发会聚成细束，侧风让发尾向一侧飘起。<br>
**Back view**　Natural, wet and windblown, from left to right. Wet strands gather into locks. Breeze sweeps the ends to one side.

## 安装与使用

1. 下载上方的 **cherrybrown-1.0.1.zip**，保留压缩格式。打开 Blender 5.3，在「编辑 → 偏好设置 → 插件」右上菜单选择「从磁盘安装」，选中 ZIP 并启用 **Cherry Brown**。GitHub 的 Source code 归档用于阅读源码，安装时请使用上方的扩展包。
2. 切到物体模式，在 3D 视图按 **N**，打开 **Cherry Brown → 从 GLB 生成**，选择下表中的红发文件。也可从「文件 → 导入 → Cherry Brown · Hair 01」进入。
3. 首次试用建议选「轻量」和「新摄影棚」。如果有配套人物，把它放在红发文件旁，保留下表中的人物文件名。导入器会自动对齐人物。没有人物也可以单独生成发丝。已有匹配场景时可选「当前场景」，只把发丝放在模型原点。
4. 选中生成的头发，在侧栏拖动滑块。将鼠标停在滑块上按 **I** 即可插帧。新摄影棚有前、后两台正交相机，按 **F12** 可用 Cycles 渲染。

| 选项 | 曲线数 | 控制点数 | 用途 |
| --- | ---: | ---: | --- |
| 轻量 · Light | 14,187 | 510,732 | 试造型、检查动作 |
| 完整 · Full | 170,240 | 6,128,640 | 近景与精修 |

## 四个造型控制

| 滑块 | 效果 |
| --- | --- |
| 胸前梳开 · Front | 梳开胸前两侧的长发，背后长发保持原位 |
| 后背梳开 · Back | 整理背后的长发，胸前两束保持原位 |
| 湿发 · Wet | 前后发束逐渐聚拢，改变发丝粗细、颜色与反光 |
| 侧风 · Breeze | 发尾向一侧摆动，发根保持固定 |

前后梳理可独立叠加。提高湿度会逐渐切换到湿发姿态，侧风在最后混合。四个滑块归零即可恢复静止造型。

「添加造型演示」会从当前帧开始写入 10 秒关键帧，仅对没有动画数据的发丝对象启用。静态使用时可以在导入前取消「造型滑块」来减少内存占用。造型由预制姿态混合驱动，适合编辑和插帧。完整制作工程中的梳齿碰撞、油脂与梳后时间模拟留在本地。

## 输入文件 · Supported files

请自备有权使用的原始文件。扩展按文件内容校验版本，仅支持这一组 GLB。重新导出的同名文件无法使用。人物按文件名自动查找，如版本不匹配可取消「配套人物」。人物沿用自备模型的脸型和服装。

| 文件 · File | 用途 · Use | SHA-256 |
| --- | --- | --- |
| `red hair 3d model.glb` | 必需 · Required | `4494c3b1b5a55ca230f8a3bcb1da859adb46f2836693d509b97cdf99d0fbfa24` |
| `bald woman 3d model (11).glb` | 可选 · Optional | `074eadef9746b2522c7f5d1f69eda3b2a487f0ddb3d840cbe3e0881cbbc65726` |

## English

Cherry Brown reconstructs editable native Blender curves from the specific red Hair 01 GLB listed above. Bring your own authorized copy. The extension reads the source mesh locally and applies the bundled strand offsets. It checks both source files by SHA-256. A different export of the same mesh will fail validation.

1. Download **cherrybrown-1.0.1.zip** from the link at the top. In Blender 5.3, use **Preferences → Add-ons → Install from Disk** and enable Cherry Brown.
2. In Object Mode, press **N** in the 3D Viewport and choose **Cherry Brown → Convert**. Select the hair GLB. Choose **Light** for 14,187 curves or **Full** for 170,240 curves.
3. **New studio** creates a separate scene with portrait lights and front and back cameras. Place the matching optional character beside the hair GLB under its original filename for automatic alignment. **Hair only** adds the strands to the current scene at the model origin.
4. Select the curves and adjust **Front** and **Back** independently. **Wet** blends in clumps and damp shading on both sides. **Breeze** blends in a sideways sweep last. Reset all four controls to zero for the dry rest shape.
5. Hover over a slider and press **I** to set a keyframe. **Animate poses** adds ten seconds of keys from the current frame on an unanimated hair object. These are editable pose blends. The production comb-contact solver and time-dependent oil model are outside this release.

## 开发与许可 · Development and license

```sh
blender --command extension validate cherrybrown
blender --command extension build --source-dir cherrybrown
```

基于 [Silver Waves](https://github.com/Tommysherif/Silver-Waves-Blender) 的扩展结构，改用 Hair 01 的源网格定位、发丝数据、造型和材质。<br>
Based on the [Silver Waves](https://github.com/Tommysherif/Silver-Waves-Blender) extension by Gan Gao and Ping Chen, adapted for Hair 01. [GPL-3.0-or-later](cherrybrown/COPYING). Source GLBs are not distributed with the extension.
