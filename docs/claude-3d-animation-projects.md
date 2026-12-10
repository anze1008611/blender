# GitHub 上用 Claude 做三维动画的项目

> 数据截至 2026-12-10，来自 GitHub 仓库搜索（按星数排序）。星数和用途取自各仓库的简介，未逐个安装试用；使用前请看各项目的 README 和许可证。

## 一、让 Claude 直接操作 Blender

| 项目 | ⭐ | 最近更新 | 做什么 |
|---|---|---|---|
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | 38.1k | 2026-12-08 | 通过 MCP 让大模型（含 Claude）控制本机打开的 Blender。社区插件，非 Blender 官方项目 |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | 6.5k | 2026-11-06 | 94 个 Blender 专项技能，支持 Cursor、Claude Code、Kiro、Codex，基于 MCP 的制作流程 |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | 5.5k | 2026-12-07 | Blender 5.3 专业工作流技能包（Claude Code、Codex、Gemini CLI 等通用） |
| [EL4CTEO/rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) | 1.2k | 2026-12-08 | 用 Rust 写的 Blender MCP，调用更快 |
| [squall01337/mixamo-llm-mocap](https://github.com/squall01337/mixamo-llm-mocap) | 491 | 2026-09-26 | 把视频转成 Mixamo 骨骼动画，通过 MCP 在 Blender 里应用 |
| [kevinbadi/blender-skills](https://github.com/kevinbadi/blender-skills) | 463 | 2026-04-04 | 产品 3D 生成与镜头运动动画 |
| [mromidev/claude-blender-skills](https://github.com/mromidev/claude-blender-skills) | 339 | 2026-10-25 | 写实风 Blender 动画的工作流和脚本 |
| [mifsopo1/MifBlender](https://github.com/mifsopo1/MifBlender) | 286 | 2026-12-09 | Blender MCP 服务器加插件，741 个工具，覆盖建模、雕刻、绑骨、动画 |
| [elithril/blender-kiln](https://github.com/elithril/blender-kiln) | 264 | 2026-11-23 | Claude Code 插件：描述物体或给照片，在 Blender 里建模 |
| [HoldMyBeer-gg/blenderwright](https://github.com/HoldMyBeer-gg/blenderwright) | 250 | 2026-11-23 | Blender MCP 服务器，建模、材质、渲染等工具 |
| [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill) | 235 | 2026-10-12 | 用自然语言驱动 Blender 5.x 的 Claude Code 技能 |
| [lurkar/just-add-z](https://github.com/lurkar/just-add-z) | 161 | 2026-12-09 | Claude 在对话里驱动的 3D 工作区：图生模型、骨骼、动画 |

## 二、用代码做 3D 动画短片或网页（three.js / Remotion）

| 项目 | ⭐ | 最近更新 | 做什么 |
|---|---|---|---|
| [artemnovitckii/claude-animation-skills](https://github.com/artemnovitckii/claude-animation-skills) | 2.4k | 2026-12-06 | 11 个 Claude Code 技能，不用素材做短视频动画（低多边形、体素风等） |
| [freshtechbro/claudedesignskills](https://github.com/freshtechbro/claudedesignskills) | 1.5k | 2025-11-20 | 网页 3D 图形与动画技能合集 |
| [AThevon/genjutsu](https://github.com/AThevon/genjutsu) | 976 | 2026-12-09 | 动效与创意编程技能 |
| [Moh4696/open-3d-skills](https://github.com/Moh4696/open-3d-skills) | 707 | 2026-11-30 | three.js 场景、滚动动画、透明背景视频 |
| [fahniazz/claude-shorts-skills](https://github.com/fahniazz/claude-shorts-skills) | 636 | 2026-12-08 | 3D 卡通故事短片（three.js + Remotion） |
| [kiselas/every-frame-is-code](https://github.com/kiselas/every-frame-is-code) | 113 | 2026-10-01 | 用代码生成动态图形和 3D 场景 |
| [matinsizen/ai-3d-animator-skill](https://github.com/matinsizen/ai-3d-animator-skill) | 100 | 2026-11-04 | three.js 与 Blender 两条动画流程 |
| [iart-ai/webgl-animation-skills](https://github.com/iart-ai/webgl-animation-skills) | 84 | 2026-12-08 | three.js、GLSL 着色器、粒子系统 |

## 三、其他引擎

| 项目 | ⭐ | 最近更新 | 做什么 |
|---|---|---|---|
| [youichi-uda/godot-mcp-pro](https://github.com/youichi-uda/godot-mcp-pro) | 656 | 2026-12-09 | 162 个 MCP 工具，用 AI 做 Godot 4 的场景、动画、物理 |

## 怎么选

- **想在自己电脑上边看边改 Blender 场景**：装 mcp-for-blender，再挑一个 blender-skills 技能包。Claude 会实时操作你打开的 Blender，你可以随时手动调整。
- **想批量做短视频动画**：参考 claude-animation-skills 或 claude-shorts-skills。
- **本仓库的做法**：无界面方式，Claude 写 bpy 脚本，在服务器上直接建模和渲染，不需要本机安装 Blender。见 [scripts/](../scripts/) 和 [kaiping-placename-film/clay/](../kaiping-placename-film/clay/)。
