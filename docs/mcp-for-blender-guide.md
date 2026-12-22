# mcp-for-blender 安装和使用步骤

> 依据官方仓库 [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) 的 README 整理（版本 2.5.2，2026-12-08）。这是社区项目，不是 Blender 官方出品。官方说明只认这一个仓库，**不要从别的账号下载 ZIP 包**。步骤以后可能变化，遇到出入请以官方 README 为准。

## 它是什么

它让 Claude 直接操作你电脑上**正在运行的 Blender**。你在 Claude 里用中文描述要什么，Claude 写 Blender Python 代码送进 Blender 执行，还能截取视口画面或渲染图来检查自己的成果。

它由两部分组成：
- **Blender 插件**：在 Blender 里开一个本地端口（默认 `localhost:9876`），接收命令。
- **MCP 服务器**：由 Claude Desktop 或 Claude Code 启动，负责把 Claude 的工具调用转发给这个插件。

## 准备

- Blender 3.0 或更新版本（官网 blender.org 免费下载）
- Claude Desktop 或 Claude Code 二选一
- Python 3.10 或更新版本。由下一步的 `uv` 自动管理，一般不用自己装。

## 方式一：一条命令自动安装（推荐）

**Windows**：打开 PowerShell，运行：

```powershell
irm https://www.mcp-for-blender.com/install.ps1 | iex
```

**macOS / Linux**：打开终端，运行：

```bash
curl -LsSf https://www.mcp-for-blender.com/install.sh | sh
```

这个脚本会做四件事：
1. 安装 `uv`（Python 包管理器）。
2. 找出你电脑上的 AI 客户端（Claude Desktop、Claude Code、Cursor 等），让你选择要配置哪几个。
3. 在配置里加一条 `blender`，原配置保留，并为每个改动的文件备份一个 `.bak`。
4. 安装并启用 Blender 插件。

如果 Windows Defender 拦截了脚本，或者你不想直接运行网上的脚本，可以先装 uv，再运行官方的设置命令：

```powershell
winget install --id=astral-sh.uv -e
```

装完后**重新打开**一个终端，再运行：

```powershell
uvx mcp-for-blender setup
```

装好后：
1. **完全退出 Claude 再重新打开**。Windows 上要从右下角托盘退出，只关窗口不算。
2. 打开 Blender。插件会随 Blender 自动启动。

## 方式二：手动安装（自动安装失败时用）

### 1. 安装 uv

Windows：

```powershell
winget install --id=astral-sh.uv -e
```

macOS：

```bash
brew install uv
```

Linux：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

注意：要用官方安装方式，**不要用 `pip install uv`**，否则可能没有 `uvx` 命令。装完后要开一个新终端。

### 2. 把 MCP 服务器加到 Claude

**Claude Desktop**：菜单 **Settings → Developer → Edit Config**，打开 `claude_desktop_config.json`，加入：

```json
{
    "mcpServers": {
        "blender": {
            "command": "uvx",
            "args": ["mcp-for-blender"]
        }
    }
}
```

**Claude Code**：在终端运行：

```bash
claude mcp add blender uvx mcp-for-blender
```

### 3. 安装 Blender 插件

```bash
uvx mcp-for-blender install-addon
```

然后在 Blender 里启用：菜单 **Edit → Preferences → Add-ons**，搜索 “MCP for Blender”，勾选 **Interface: MCP for Blender**。

如果命令找不到你的 Blender，也可以手动装：
1. 从官方仓库下载 `addon.py`。
2. 在 Blender 的 **Preferences → Add-ons → Install…** 里选中这个文件。
3. 勾选启用。

### 4. 连接

1. 在 Blender 的 3D 视图里按 `N`，打开右侧栏。
2. 找到 **MCP for Blender** 标签。如果服务没运行，点 **Start MCP Server**（README 的另一处也写作 **Connect to Claude**）。
3. 重启 Claude。

在 Claude Desktop 的输入框附近能看到 Blender 的工具，就说明连上了。

## 怎么用

Blender 和 Claude 都打开后，直接在 Claude 里用中文提要求，例如：

- 「做一个低多边形的地牢场景，有一条龙守着一罐金子」
- 「把这辆车改成红色金属漆」
- 「在立方体上方放一个球」
- 「把灯光调成摄影棚风格」
- 「让相机对准场景，改成等轴测视角」
- 「做一个碉楼，镜头绕它转一圈，做成 5 秒动画」

它的主要工具有：
| 工具 | 用途 |
|---|---|
| `execute_blender_code` | 在 Blender 里运行 Python（建模、材质、动画、绑骨都靠它） |
| `look` | 从视口、相机或多角度看结果，也能查看动画关键帧条和渲染图，Claude 用它检查自己的成果 |
| `get_scene_info` | 读取当前场景里有哪些物体和材质 |
| `search_assets` / `import_asset` | 搜索并导入 Poly Haven 的免费 HDRI、贴图、模型（CC0，无需账号），以及 Sketchfab、Poly Pizza 的模型（需要它们的 API Key） |
| `generate_3d`、`generate_image`、`generate_video` | AI 生成模型、图片、视频（Tripo、Meshy、Hunyuan3D、Rodin 等）。需要付费的 Premium 服务或你自己的 API Key |

**建议：**
- 复杂要求分几步提，一次一件事，否则容易超时。
- 让 Claude 每一步做完后用 `look` 看一眼再继续。

完整例子见 [用 mcp-for-blender 做一个逼真的老茶楼](mcp-realistic-teahouse-prompts.md)。

## 常见问题

| 问题 | 解决 |
|---|---|
| 连不上 | 确认 Blender 侧栏里的服务已启动，Claude 配置已加好。**不要**自己在终端里运行 `uvx mcp-for-blender`，它由 Claude 启动。第一次命令有时不通，再试一次即可。还不行就把 Claude 和 Blender 都重启。 |
| 报错 `spawn uvx ENOENT` | 从桌面图标打开的 Claude 找不到 `uvx`。查出 uvx 的完整路径（Windows 运行 `where uvx`，macOS 运行 `which uvx`），填到配置的 `"command"` 里。Windows 也可以写成 `"command": "cmd", "args": ["/c", "uvx", "mcp-for-blender"]`。 |
| Windows 报 OS error 4551 | 系统的智能应用控制拦截了未签名程序。改用 python.org 装的 Python：先运行 `py -m pip install mcp-for-blender`，再把配置改成 `"command": "py", "args": ["-m", "blender_mcp"]`。 |
| 电脑上有 conda 或 pyenv，安装失败 | 在配置的 args 里固定 Python 版本：`["--python", "3.11", "mcp-for-blender"]`，并加上环境变量 `"env": {"UV_PYTHON_PREFERENCE": "only-managed"}`。 |
| 超时 | 把要求拆小一些。 |

**升级**：运行 `uvx mcp-for-blender@latest update`，然后重启 Claude，并在 Blender 里重新启用插件。

## 安全提醒

- Claude 能在你的 Blender 里**运行任意 Python 代码**。使用前**先保存你的 .blend 文件**。
- 想更稳妥，可以开启安全模式：在配置里加 `"env": {"BLENDER_MCP_SAFE_MODE": "1"}`。开启后，读写文件、联网、运行其他程序这类代码会被拦下，正常建模、渲染、保存不受影响。
- 插件端口没有密码，也不加密。保持默认的 `localhost`，**不要**开放给局域网或公网。
- 同一时间只让一个客户端连接，例如 Claude Desktop 和 Cursor 不要同时开。
- 遥测：默认只收集匿名的工具使用统计，不收集你的提示词和场景。想完全关闭，在配置里加 `"env": {"DISABLE_TELEMETRY": "true"}`。
- 许可证：2.4.0 起为 GPL-3.0。

## 和本仓库做法的区别

本仓库的大部分模型是 Claude 在云端写 bpy 脚本、无界面渲染的（老茶楼场景例外，它是在云端通过 mcp-for-blender 搭的），你不用装 Blender，但不能实时看着改。mcp-for-blender 是 Claude 实时操作你本机的 Blender，你能边看边手动调整，更适合学习建模。两种方式可以搭配：用本仓库 `scripts/`、`kaiping-placename-film/clay/` 里的脚本，在你自己的 Blender 里打开 Scripting 面板运行，或者让 Claude 通过 mcp-for-blender 帮你修改它们。
