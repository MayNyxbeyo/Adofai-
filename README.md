# ChartStar

**ChartStar** 是给 ADOFAI（A Dance of Fire and Ice）关卡编辑器使用的多轨道演出制作 Mod（当前版本 **1.9**）。

框选一段原轨，进入独立制作页铺出展示路线，就能生成副轨地板、星球、起点宝石、移动装饰和判定中旋。它最核心的能力，是把**制作路线（副轨）上的原生轨道事件**自动换算成作用在副轨地板装饰上的事件——像做普通谱一样铺路、放你熟悉的事件，Mod 会按音乐时刻、时长、缓速与整体旋转 / 缩放 / 偏移完成换算。

## 下载与安装

| 文件 | 说明 |
| --- | --- |
| [ChartStar_1.9.zip](多轨道制作Mod/ChartStar_1.9.zip) | Mod 安装包（UMM 拖入安装） |
| [使用说明.txt](多轨道制作Mod/使用说明.txt) | 完整使用说明、事件换算与限制 |
| [v1.9 Release](https://github.com/MayNyxbeyo/Adofai-/releases/tag/v1.9) | GitHub Release；更新日志见附件 [ChartStar_1.9_Changelog.txt](https://github.com/MayNyxbeyo/Adofai-/releases/download/v1.9/ChartStar_1.9_Changelog.txt) |

安装步骤（安装包面向 UnityModManager 0.32.5）：

1. 在 UnityModManager 中选择 **A Dance of Fire and Ice**。
2. 进入 **Mods** 页面，把 `ChartStar_1.9.zip` 拖入管理器安装。
3. 启动游戏并打开关卡编辑器，点击左侧标签栏最下方的**齿轮**，显示内嵌制作面板。
4. 按 **Ctrl+F10** 打开 UnityModManager 的 ChartStar 页面，内置教程就在其中。

安装包内只有 `Info.json`、`MayNyxbeyo.MultiTrack.dll` 与 `使用说明.txt`。

## 核心：副轨原生事件 → 装饰事件

在制作路线的砖上放置以下原生事件，生成时会换算成作用在副轨地板装饰上的事件：

| 在副轨上放的事件 | 生成后变成 |
| --- | --- |
| `MoveTrack`（移动轨道） | `MoveDecorations`：位置偏移 / 旋转 / 缩放 / 透明度 / 缓速 / 时长 |
| `PositionTrack`（位置轨道） | 静态：位置 / 旋转 / 缩放已烘进路线坐标，只换算透明度并烘进初始外观；动画版：`MoveDecorations` |
| `ColorTrack`（设置轨道颜色） | 烘进副轨地板初始颜色 / 风格（含 alpha、次要色、颜色类型；不用等星球到达） |
| `RecolorTrack`（改变轨道颜色） | `SetObject`：颜色 / 次要色 / 颜色类型 / 风格 / 时长 / 缓速 |
| `MoveCamera`（移动镜头） | 生成后时间线上的 `MoveCamera` |
| `RepeatEvents`（重复事件） | 按砖 / 按拍展开为对应次数的副轨事件（模板同砖、eventTag 首个命中；`SetHitsound` 为原生不重复的 solo 类型） |
| `PlaySound` / `SetHitsound` / `EmitParticle` / `SetParticle` | 触发时刻按音乐时间换算；打拍音对齐到生成判定砖；粒子保留 tag，`AddParticle` 随路线定位（`relativeTo=Camera` 不参与整体变换） |

- 角度偏移与时长按制作时的展示路线时间 / 拍长换算到选区首砖拍长，保持触发音乐时刻与持续秒数一致。
- 仍不换算（会提示）：`AnimateTrack`、`SetTrackAnimation`、`SetFloorIcon`、`ChangeTrack`、`SetHoldSound`、路线上的 `MoveDecoration`。
- 主轨上的 `MoveTrack` / `PositionTrack` / `ColorTrack` / `RecolorTrack` 也会换算到主轨地板；按砖重复的视觉事件在隐藏区间内转换，按拍重复的视觉事件暂不转换并提示。细节见 [使用说明.txt](多轨道制作Mod/使用说明.txt) 与 UMM 内置「事件换算」。

## 其他能力

- **整段位移跟随**：在路线砖上放覆盖全部路线砖的 `MoveTrack`，整条副轨地板、星球与起点宝石会一起平移；旋转 / 缩放只作用于地板（会提示）。
- **主轨视觉替换**：只替换本组影响的主轨区间（选区起点 → 最远判定落点所在砖）：隐藏真实主轨外观，用 `dgdN main` 主轨地板重现；真实主轨的砖块、判定中旋与星球运动仍由游戏原生计算。
- **判定中旋**：按制作路线的节奏合成实际需要敲击的主轨节点（普通砖 + 原生 999 中旋），把展示路线的落点加入原选区。
- **起点 / 收尾动画**：开场整条副轨淡入、星球展开并旋转；收尾时星球收拢到终点并缩小，剩余副轨（地板、宝石、星球）在收尾期间一起淡出（不反向旋转）。「经过的地板消失」可单独开关。
- **制作体验**：独立制作页、草稿保存 / 恢复、撤销 / 重做、多组共存、重新生成与删除还原。
- **自动方块**：自动区段保留地板与星球运动、跳过按键判定；可单独设置自动方块地板的透明度（0–100%）、颜色与风格，整段自动路线也可以生成。

## UMM 内置教程

安装后按 **Ctrl+F10** 打开 UnityModManager，在 ChartStar 页面即可看到完整教程与介绍：

- **简介**：Mod 是什么、核心能力与能做什么；
- **开始**：零基础流程、常用配方与新手容易踩的坑；
- **事件换算**：每个原生事件的目标、时间换算与限制；
- **常见问题**：主轨为何在编辑器里不变、颜色 / 透明度为什么会等、报错与重叠、撤销 / 多组 / 草稿等；
- **关于**：版本、作者与许可。

第一次用建议先看「开始」；想了解每个原生事件怎么换算、有哪些限制，看「事件换算」。页面下方还可切换游戏内制作面板的显示状态。

## 快速上手

1. 在原谱中选择连续的砖块区间，起点编号至少为 1（不包含编号 0 的起始轨道）。
2. 点击「用当前选区进入制作页面」。制作页会保留选区首砖作为铺砖起点，移除选区内其余原轨。
3. 使用编辑器原有的铺砖、改角度和轨道事件操作铺设展示路线；保持制作起点之前和结束边界之后的砖块结构。
4. 在左侧原生属性页设置偏移、旋转、缩放、地板颜色和风格。
5. 点击「制作完成并生成到原谱」。Mod 返回原谱，将制作路线转换为地板与星球对象，并在原选区内加入对应节奏的判定节点。
6. 使用编辑器的保存 / 另存为保存结果。可在面板中选择已有组，应用设置重新生成或删除该组。

制作页按 **Ctrl+S** 保存恢复草稿；草稿也会每 15 秒自动保存到 Mod 安装目录的 `Recovery` 文件夹。生成、重新生成和删除组均可使用编辑器的撤销 / 重做。与已有多轨道组的主轨替换范围重叠时会报错并保留草稿，请先删除或移开重叠的组；不重叠的组可共存。

## 仓库内容

```text
多轨道制作Mod/
  ChartStar_1.9.zip      Mod 安装包（UMM 拖入安装）
  使用说明.txt             完整使用说明（与安装包内一致）
  更新日志.txt             与 Release 附件 ChartStar_1.9_Changelog.txt 内容一致
README.md / LICENSE / .gitignore / manifest.json（SHA-256 清单）
```

本仓库只包含 ChartStar Mod 的安装包与文档。更新日志请见 [v1.9 Release](https://github.com/MayNyxbeyo/Adofai-/releases/tag/v1.9) 的 `ChartStar_1.9_Changelog.txt` 附件。

## 许可

本仓库中的 ChartStar Mod 安装包与文档采用 [MIT License](LICENSE)。© 2026 MayNyxbeyo
