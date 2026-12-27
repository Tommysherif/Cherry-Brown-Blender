# Cherry Brown · 樱桃棕长发

**Hair 01　·　Blender 5.3　·　v1.1.0**

[下载 Blender 安装包 · Install ZIP](https://github.com/Tommysherif/Cherry-Brown-Blender/releases/download/v1.1.0/cherrybrown-1.1.0.zip)　·　[SHA-256](https://github.com/Tommysherif/Cherry-Brown-Blender/releases/download/v1.1.0/SHA256SUMS.txt)　·　[English](#english)

从原版红发 GLB 重建 170,240 根可编辑的樱桃棕发丝。新摄影棚沿用精细版的脸型、眼神光、发丝双层反射、灯光和正背面机位。可分别梳开前后长发，调整湿度和侧风。

**复现下图需要自备两份匹配的 GLB 和 Aera 人物素材。** 导入时选择「完整」「新摄影棚」「配套人物」「樱花背景」，确认侧栏显示「精细人物」后按 **F12**。已有旧版场景的用户需要重新导入，旧场景会保留原来的材质和灯光。

![左为红发原始网格，右为插件重建的樱桃棕发丝](conversion.png?v=110)

**转换前后**　左图用原始红发网格对齐人物，右图由扩展在完整模式下生成。两图采用同一人物、摄影棚与正面机位。<br>
**Before and after**　Original red mesh fitted for comparison (left) and editable Full-density curves (right), with the same portrait, studio and camera.

## 造型对比 · Gallery

![正面展示自然垂落、梳开和湿发成束](preview.jpg?v=110)

**正面**　从左到右为自然、梳开、湿发。梳开后，胸前的两束头发更贴合。湿发的发丝会聚成更细的绺。<br>
**Front**　Natural, brushed and wet. Brushing gathers the front locks. Wet hair separates into finer clumps.

![背面展示自然垂落、湿发成束和侧风](rear.jpg?v=110)

**背面**　从左到右为自然、湿发、侧风。注意后背发束的间隙和发尾的走向。<br>
**Back**　Natural, wet and windblown. Compare the gaps between locks and the sweep of the ends.

以上樱桃棕画面均由扩展生成，在 Blender 5.3.1 中用 Cycles 重新渲染，单张原图为 1296 × 1620、24 采样。对比图仅做了裁边、缩放和并排排版。樱花背景是静态画面。<br>
All Cherry Brown views were rendered from the extension in Blender 5.3.1 with Cycles at 1296 × 1620 and 24 samples. The gallery crops, scales and pairs these renders. The Sakura backdrop is static.

## 如何渲染

1. 下载 **cherrybrown-1.1.0.zip**，在 Blender 的「偏好设置 → 插件 → 从磁盘安装」中选择安装包，启用 Cherry Brown。
2. 将自备素材按下方目录放好。切到物体模式，在 3D 视图中按 **N**，选择 **Cherry Brown → 从 GLB 生成**，打开红发 GLB。
3. 使用默认的「完整」和「新摄影棚」。新场景里有前后两台正交相机、21 盏灯和樱花合成。取消「樱花背景」可以渲染中性灰底。材质预览用于编辑，**F12** 才会计算 Cycles 发丝反射和合成。
4. 选中曲线查看侧栏。确认显示「精细人物」，四项滑块归零后按 **F12** 即可得到自然造型。切换背面时，在大纲中选中 `Cherry Brown · Back`，按 **Ctrl + 小键盘 0** 设为活动相机。
5. 调节滑块，悬停按 **I** 插帧。也可在没有动画的发丝对象上使用「添加造型演示」，从当前帧开始写入十秒关键帧。

| 造型 / Look | 胸前 / Front | 后背 / Back | 湿发 / Wet | 侧风 / Breeze |
| --- | ---: | ---: | ---: | ---: |
| 自然 / Natural | 0 | 0 | 0 | 0 |
| 梳开 / Brushed | 1 | 1 | 0 | 0 |
| 湿发 / Wet | 0 | 0 | 1 | 0 |
| 侧风 / Breeze | 0 | 0 | 0 | 1 |

「完整」有 170,240 根曲线、6,128,640 个控制点。「轻量」保留 14,187 根曲线，适合预览。选择「当前场景」只会在模型原点添加发丝。无需动画时可以取消「造型滑块」以减少内存占用。

公开版通过预制造型混合实现四项控制。湿发覆盖梳开造型，侧风最后混合。梳齿接触、动态碰撞、梳后回落和油脂随时间变化的计算保留在制作工程中。

## 自备素材 · Required assets

请使用自己有权使用的原始素材。插件在本地校验文件内容，重新导出的同名文件无法通过校验。安装包不附带源模型和人物贴图。

```text
red hair 3d model.glb
bald woman 3d model (11).glb
MH_AnyHair_F_Aera/
├── MH_AnyHair_F_Aera_Head.fbx
└── textures/
    ├── T_Face_Basecolor.png
    ├── T_Face_Normal.png
    ├── T_Iris001_01_D.png
    └── T_EyeSclera_D.png
```

- 只有红发文件时可生成独立头发。配套人物 GLB 需与红发文件同目录并保留原文件名。
- 只有两份 GLB 时会显示「基础面部」，眼睛和皮肤细节会有差异。
- 「Aera 目录」留空会自动查找。素材在其他位置时，手动选择包含 FBX 的 `MH_AnyHair_F_Aera` 文件夹。若手动指定的文件不匹配，导入会停止。可在 [portrait.py](cherrybrown/portrait.py) 中核对五个文件的 SHA-256。

| 文件 / File | SHA-256 |
| --- | --- |
| `red hair 3d model.glb` | `4494c3b1b5a55ca230f8a3bcb1da859adb46f2836693d509b97cdf99d0fbfa24` |
| `bald woman 3d model (11).glb` | `074eadef9746b2522c7f5d1f69eda3b2a487f0ddb3d840cbe3e0881cbbc65726` |

## English

Cherry Brown turns the supported Hair 01 mesh into native Blender curves. **To reproduce the gallery, bring authorized copies of both GLBs and the five matching Aera files listed above.** Only the hair GLB is required for standalone curves. With both GLBs alone, the extension uses a simplified skin and eye treatment. Original character assets and textures are excluded.

1. Install **cherrybrown-1.1.0.zip** via **Preferences → Add-ons → Install from Disk**. Enable Cherry Brown. Reimport the original GLB after upgrading to build a fresh studio. Existing scenes keep their previous lighting and materials.
2. In Object Mode, press **N** and choose **Cherry Brown → Convert**. Select the hair GLB. Keep the matching character beside it. Leave **Detail folder** blank for automatic discovery or point it to the directory containing the head FBX. An explicitly selected folder must pass all five checks.
3. Choose **Full → New studio** with **Paired model** and **Sakura** enabled. Select the hair, check for **Full portrait** in the sidebar and press **F12** to render in Cycles. For the rear view, select `Cherry Brown · Back` and press **Ctrl + Numpad 0**. Light mode uses 14,187 curves for preview.
4. Use the slider values above. Hover over a slider and press **I** to keyframe it. **Animate poses** adds ten seconds of editable keys on an unanimated hair object. Wet blends over the two brush poses, then Breeze blends over that result.

This release provides four baked pose controls. The production comb-contact, collision, settling and oil simulations stay private.

## 开发与许可 · Development and license

```sh
blender --command extension validate cherrybrown
blender --command extension build --source-dir cherrybrown
```

基于 [Silver Waves](https://github.com/Tommysherif/Silver-Waves-Blender) 的扩展结构，改用 Hair 01 的源网格定位、发丝数据和摄影棚。<br>
Based on [Silver Waves](https://github.com/Tommysherif/Silver-Waves-Blender) by Gan Gao and Ping Chen, adapted for Hair 01. [GPL-3.0-or-later](cherrybrown/COPYING).
