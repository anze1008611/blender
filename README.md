# Blender 三维建模练习

| 项目 | 预览 | 脚本 | 模型文件 |
|---|---|---|---|
| 1 低多边形小树林 | ![](renders/01_lowpoly_trees.png) | [scripts/01_lowpoly_trees.py](scripts/01_lowpoly_trees.py) | [models/01_lowpoly_trees.blend](models/01_lowpoly_trees.blend) |
| 2 马克杯 | ![](renders/02_mug.png) | [scripts/02_mug.py](scripts/02_mug.py) | [models/02_mug.blend](models/02_mug.blend) |
| 3 国际象棋 | ![](renders/03_chess.png) | [scripts/03_chess.py](scripts/03_chess.py) | [models/03_chess.blend](models/03_chess.blend) |
| 4 木桌和椅子 | ![](renders/04_table_chair.png) | [scripts/04_table_chair.py](scripts/04_table_chair.py) | [models/04_table_chair.blend](models/04_table_chair.blend) |

入门项目清单见 [docs/blender-beginner-projects.md](docs/blender-beginner-projects.md)。GitHub 上用 Claude 做三维动画的项目见 [docs/claude-3d-animation-projects.md](docs/claude-3d-animation-projects.md)，在自己电脑上让 Claude 操作 Blender 见 [mcp-for-blender 安装使用步骤](docs/mcp-for-blender-guide.md)。

## 逼真场景：岭南老茶楼靠窗一角

| 主图 | 特写 | 全景 |
|---|---|---|
| ![](realistic-teahouse/renders/main.jpg) | ![](realistic-teahouse/renders/close.jpg) | ![](realistic-teahouse/renders/wide.jpg) |

通过 mcp-for-blender 搭建，Cycles 渲染。[**怎么打开**](#打开老茶楼) · [分步提示词](docs/mcp-realistic-teahouse-prompts.md) · [场景文件](realistic-teahouse/teahouse.blend) · [重建脚本](realistic-teahouse/build.py) · [素材来源](realistic-teahouse/ASSETS.md)

## 视频

地名科普短视频：[佛山古地名提示词包](docs/foshan-placename-animation-prompts.md) · [开平地名由来脚本](docs/kaiping-placename-script.md)

开平地名动画：[水墨版 v1](videos/kaiping-v1-ink.mp4) · [黏土定格版 v2](videos/kaiping-v2-clay.mp4)。黏土场景由 `kaiping-placename-film/clay/scenes.py` 用 Blender 建模渲染（人物见 `clay/claychar.py`，用 metaball 捏出整块黏土身体），动画工程在 `kaiping-placename-film/`。

## 打开老茶楼

只需要 [`teahouse.blend`](realistic-teahouse/teahouse.blend) 这一个文件，贴图都在里面。

1. 安装 Blender 5.3 或更新的版本，从 [blender.org](https://www.blender.org/download/) 下载。第一次启动会弹出设置窗口，「语言」（Language）选「简体中文」。
2. 在 Blender 里点「文件 → 打开」，选 `teahouse.blend`。
3. 刚打开是灰色模型，这是正常的。按小键盘 `0` 进入相机视角，再按 `Z` 选「渲染」看真实效果。没有小键盘就点「视图 → 摄像机 → 活动摄像机」。虚线框里就是最终画面，按 `Home` 键可以把它放大到合适大小。
4. 有独立显卡的话，在「编辑 → 偏好设置 → 系统 → Cycles 渲染设备」里勾选显卡，再到右侧「渲染」属性里把「设备」改成「GPU 计算」。文件默认用 CPU。
5. 在「渲染」属性的「采样 → 渲染」里，把「最大采样」从 300 改成 128，会快很多。「视图」里也有一个「最大采样」（1024），那个不用动。仓库里的成品图用的是 120 到 130。
6. 按 `F12` 渲染，完成后在渲染窗口点「图像 → 另存为」。没有显卡时，4 核 CPU 一张大约要 15 分钟。

**换镜头：** 在右上角的大纲视图里选中下表的相机，点「视图 → 摄像机 → 设置活动物体为摄像机」（快捷键 `Ctrl` + 小键盘 `0`），再到「输出」属性里改分辨率。

| 相机 | 画面 | 分辨率 X × Y |
|---|---|---|
| `cam_main` | 主图（默认） | 1080 × 1920 |
| `cam_close` | 桌面特写 | 1080 × 1350 |
| `cam_wide` | 全景 | 1920 × 1080 |

**`realistic-teahouse` 文件夹里都有什么：**

| 文件 | 是什么 | 要不要管 |
|---|---|---|
| `teahouse.blend` | 完整场景 | **打开这个就行** |
| `renders/` | 三张成品图 | 可以直接看 |
| `ASSETS.md` | 素材来源和许可 | 要商用时看一下 |
| `build.py`、`textures/`、`lychee_poses.json` | 从头重建场景用的脚本和数据 | 不用管 |
| `check.py`、`render.py`、`paint_textures.py` | 检查、渲染、画青花贴图的脚本，只能用命令行运行 | 不用管 |

<details>
<summary>进阶：改了 <code>build.py</code> 的参数，想重建场景（Windows）</summary>

`build.py` 不能粘进 Blender 点「运行脚本」，要用命令行：

1. 打开 `realistic-teahouse` 文件夹，在地址栏输入 `cmd`，按回车。
2. 运行下面的命令。Blender 装在别的位置时，把引号里的路径换成你的。

```bat
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P build.py -- --out teahouse_new.blend
```

第一次会从 Poly Haven 下载约 100 MB 素材。结果存成新文件 `teahouse_new.blend`，不会覆盖原来的。这条命令在 Linux 上测过，没有在 Windows 上测过。

</details>

## 练习模型的两种用法

下面两种方法只适用于最上面表格里的 4 个练习模型（`models/` 和 `scripts/`）。

**方法一：直接打开模型**
下载 `models/` 里的 `.blend` 文件，用 Blender 打开即可（用 Blender 5.3 生成，建议用 5.x 版本打开）。按 `F12` 渲染。

**方法二：运行 `scripts/` 里的脚本生成（推荐，可以改参数）**
1. 打开 Blender，切到顶部的 **Scripting（脚本）** 工作区。
2. 在文本编辑器里点「新建」，把 `scripts/` 里某个 `.py` 文件的全部内容粘贴进去。
3. 点 ▶「运行脚本」。⚠️ 脚本会**清空当前场景**。
4. 回到 Layout 工作区查看，按 `F12` 渲染。

## 怎么用这些脚本学习

- 脚本里的注释说明了每一步对应的手动操作（螺旋修改器、镜像、倒角、布尔……）。
- 运行后在右侧「修改器」面板里能看到每个修改器，试着改参数观察变化。
- 改脚本里的数字（尺寸、颜色、数量）再运行一次，比如把马克杯截面改高，或者把树的数量改成 30。
- 熟悉以后，试着**不用脚本**，手动把同一个模型做一遍。
