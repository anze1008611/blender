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

通过 mcp-for-blender 搭建，Cycles 渲染。[分步提示词](docs/mcp-realistic-teahouse-prompts.md) · [场景文件](realistic-teahouse/teahouse.blend) · [重建脚本](realistic-teahouse/build.py) · [素材来源](realistic-teahouse/ASSETS.md)

## 视频

地名科普短视频：[佛山古地名提示词包](docs/foshan-placename-animation-prompts.md) · [开平地名由来脚本](docs/kaiping-placename-script.md)

开平地名动画：[水墨版 v1](videos/kaiping-v1-ink.mp4) · [黏土定格版 v2](videos/kaiping-v2-clay.mp4)。黏土场景由 `kaiping-placename-film/clay/scenes.py` 用 Blender 建模渲染（人物见 `clay/claychar.py`，用 metaball 捏出整块黏土身体），动画工程在 `kaiping-placename-film/`。

## 两种用法

**方法一：直接打开模型**
下载 `models/` 里的 `.blend` 文件，用 Blender 打开即可（用 Blender 5.3 生成，建议用 5.x 版本打开）。按 `F12` 渲染。

**方法二：自己运行脚本生成（推荐，可以改参数）**
1. 打开 Blender，切到顶部的 **Scripting（脚本）** 工作区。
2. 在文本编辑器里点「新建」，把 `scripts/` 里某个 `.py` 文件的全部内容粘贴进去。
3. 点 ▶「运行脚本」。⚠️ 脚本会**清空当前场景**。
4. 回到 Layout 工作区查看，按 `F12` 渲染。

## 怎么用这些脚本学习

- 脚本里的注释说明了每一步对应的手动操作（螺旋修改器、镜像、倒角、布尔……）。
- 运行后在右侧「修改器」面板里能看到每个修改器，试着改参数观察变化。
- 改脚本里的数字（尺寸、颜色、数量）再运行一次，比如把马克杯截面改高，或者把树的数量改成 30。
- 熟悉以后，试着**不用脚本**，手动把同一个模型做一遍。
