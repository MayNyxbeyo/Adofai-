# ADOFAI 谱面工具箱

<p align="center">
  为 ADOFAI 玩家打造的本地谱面工具箱：一键清理谱面，保留血条机制和多轨道；还能生成判限与血条机制，自定义样式，拖入即用、不覆盖原谱。
</p>

## 下载

| 文件 | 说明 |
| --- | --- |
| [ADOFAI谱面工具箱.exe](download/ADOFAI谱面工具箱.exe) | Windows 程序（约 8.3 MB），下载即用 |
| [ADOFAI谱面工具箱_源码.zip](download/ADOFAI谱面工具箱_源码.zip) | 完整源码、使用与打包说明、第三方许可、精简打包配置与 UPX |

- 运行需要 Microsoft Edge **WebView2 Runtime**（Windows 10/11 一般已自带；缺失时按提示安装即可）。
- 完整使用与打包说明在源码 zip 内的 `使用与打包说明.md`。
- 若启动时提示找不到临时目录 / `Could not create temporary directory`，请把 exe 移到普通文件夹（如 `D:\Tools\ADOFAI谱面工具箱`）再运行。

## 功能

- **清理谱面**：拖入 `.adofai` 文件或文件夹即可批量清理；五种清理预设支持**保留血条机制和多轨道**（保护星球、地板对象及其设置事件），也支持自定义删除、保守机制、强制保留标签。
- **生成判限**：No Miss / Perfect Only / Pure Perfect，支持多个砖块区间；可选择立即失败或整数血量模式，血量在区间之间累计，每次违规扣 1 血。
- **生成血条机制**：分为判定层与显示层。判定层用不可见碰撞装饰处理扣血与死亡（不需要图片素材）；显示层提供连续条、分段条、斜切仪表、荧光线框、心形格、紧凑读数 6 种样式，主色、背景色、低血量颜色与标题均可调，剩余血量不高于 30% 自动变为低血量颜色。
- **本地处理**：文件只在本机读取和保存；清理结果按“原名1.adofai”“原名2.adofai”另存到原谱文件夹，**不覆盖原谱**。
- **自定义主题**：右上角可调主题颜色，整套界面配色连续变化并自动保存。
- 解析大谱与清理/导出均在后台进行，支持拖入批量队列。

## 使用

1. 下载并双击 `download/ADOFAI谱面工具箱.exe`。
2. 把谱面文件（或文件夹）拖入窗口：
   - “清理谱面”支持批量；
   - “判定与血量”会打开第一份谱面。
3. 选好规则后导出。开启游戏内血条显示时，会导出包含谱面与样式素材的 ZIP，请一起解压到原音乐和素材所在的文件夹；只使用隐藏血量判定时导出 `.adofai`。

更详细的说明（清理预设、判定与血量、导出格式、常见问题）见源码 zip 内的 `使用与打包说明.md`。

## 附带：多轨道制作工具（Mod）

![多轨道制作工具 宣传封面](宣传片/多轨道制作工具_宣传封面_1920x1080.png)

**多轨道制作工具**是给 ADOFAI 关卡编辑器用的多轨道演出制作 Mod（当前版本 1.6）。框选一段原轨，进入独立制作页铺出展示路线，就能生成副轨地板、星球、起点宝石、移动装饰和判定中旋。

### 核心：副轨原生事件 → 装饰事件

它最不一样的能力，是把**制作路线（副轨）上的原生轨道事件**自动换算成作用在副轨地板装饰上的事件：

| 在副轨上放的事件 | 生成后变成 |
| --- | --- |
| MoveTrack（移动轨道） | MoveDecorations：位置偏移 / 旋转 / 缩放 / 透明度 / 缓速 / 时长 |
| PositionTrack（位置轨道） | 静态：烘进地板初始坐标与外观；动画版：MoveDecorations |
| ColorTrack（设置轨道颜色） | 烘进副轨地板初始颜色 / 风格（星球没到也显示） |
| RecolorTrack（改变轨道颜色） | SetObject：颜色 / 次要色 / 颜色类型 / 风格 / 时长 / 缓速 |
| MoveCamera（移动镜头） | 生成后时间线上的 MoveCamera |
| RepeatEvents（重复事件） | 按砖 / 按拍展开为对应次数的副轨事件（模板同砖、eventTag 首个命中；SetHitsound 为原生不重复的 solo 类型） |
| PlaySound / SetHitsound / EmitParticle / SetParticle | 音效时间换算；打拍音对齐到生成判定砖；粒子保留 tag，AddParticle 随路线定位（Camera 相对不参与整体变换） |

也就是说：**不用手写成百上千条装饰事件——像做普通谱一样在副轨上铺路、放你熟悉的事件，Mod 会按音乐时刻、时长、缓速、整体旋转/缩放/偏移，把它们换算到副轨上。** 副轨事件不是摆设，而是能真正驱动成品演出的核心；这是本 Mod 与其它「只生成地板」工具最不一样的地方。

其他能力：整段位移跟随（MoveTrack 覆盖全部路线砖时，星球与起点宝石一起平移）；主轨视觉替换（隐藏本组影响区间的真实主轨外观，用 dgdN main 主轨地板重建，真实判定中旋/星球轨迹保留）；草稿保存/恢复、撤销重做、多组共存、重新生成与一键还原。

1.5 精简了界面：移除「整组移动装饰动画」入口与赞赏模块，去掉多余的方案说明——需要整组位移直接在路线砖上放 MoveTrack 即可；旧谱里保存的整组设置仍兼容重新生成。

1.6 新增：副轨上的 **RepeatEvents**（按砖 / 按拍）会把匹配的路线事件展开成对应次数并逐个换算；**播放音效**、**设置打拍音**（对齐到生成的判定砖）、**发射粒子 / 粒子控制** 与路线上的 **AddParticle 发射器** 都会随副轨走。

### UMM 内置教程

安装后按 Ctrl+F10 打开 UnityModManager，在本 Mod 页面即可看完整教程与介绍（**简介 / 开始 / 事件换算 / 常见问题 / 关于**）。第一次用建议先看「开始」；想了解每个原生事件怎么换算、有哪些限制，看「事件换算」。

当前版本 1.6 的安装包与文档在 多轨道制作Mod/ 文件夹里：

- [MayNyxbeyo.MultiTrack_1.6.zip](多轨道制作Mod/MayNyxbeyo.MultiTrack_1.6.zip)（安装包）
- 使用与更新说明见 [使用说明.txt](多轨道制作Mod/使用说明.txt)、[更新日志.txt](多轨道制作Mod/更新日志.txt)
- 宣传封面：[1920×1080](宣传片/多轨道制作工具_宣传封面_1920x1080.png) · [1280×720](宣传片/多轨道制作工具_宣传封面_1280x720.png)

## 从源码运行 / 重新打包

先解压 `download/ADOFAI谱面工具箱_源码.zip`，在解压出的 `ADOFAI谱面工具箱/` 目录里操作。建议使用 64 位 Python 3.13（已在 3.14 下完成打包验证）：

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe "ADOFAI谱面工具箱.py"
```

重新打包（精简版，约 8.3 MB）：

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean "ADOFAI谱面工具箱_精简.spec"
```

- 生成文件在 `dist/ADOFAI谱面工具箱.exe`。
- 精简打包需要 `tools\upx.exe`（源码 zip 已附带，UPX 5.3.1，GPL 许可见 `tools\UPX_LICENSE.txt`）和 `rth_pywebview_dirs.py`；若没有 `tools\upx.exe` 会自动跳过 UPX，产物约 11 MB。
- 旧式普通打包命令见 zip 内的 `使用与打包说明.md`。

## 仓库结构

```text
download/
  ADOFAI谱面工具箱.exe           Windows 程序（约 8.3 MB）
  ADOFAI谱面工具箱_源码.zip       完整源码包（含说明、许可、打包配置、UPX）
多轨道制作Mod/                   多轨道制作工具（Mod）1.6 安装包与说明
README.md / LICENSE / .gitignore
```

> 源码包里的 `tools/` 只是精简打包用的 UPX 与它的许可文件（`_精简.spec` 会调用它把原生 DLL/PYD 预压缩）；现在只在源码 zip 里保留，仓库根目录不再单独放散装源码与 tools。

## 许可与第三方组件

- 本项目自有代码采用 [MIT License](LICENSE)。
- 第三方组件与素材的许可见源码 zip 内的 `第三方组件许可.txt`。
- `tools/upx.exe` 为 UPX 5.3.1，遵循 GPL，许可见 `tools/UPX_LICENSE.txt`（源码 zip 内）。
- `多轨道制作Mod/` 内各组件遵循其随附说明。

## 致谢

- 感谢所有提供建议、测试与反馈的朋友。
- 感谢 pywebview、pythonnet、WebView2、UPX 等开源项目。
