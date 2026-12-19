<p align="center">
  <img src="app.png" width="128" alt="ADOFAI 谱面工具箱图标">
</p>

<h1 align="center">ADOFAI 谱面工具箱</h1>

<p align="center">为 ADOFAI 玩家打造的本地谱面工具箱：一键清理谱面，保留血条机制和多轨道；还能生成判限与血条机制，自定义样式，拖入即用、不覆盖原谱。</p>

## 下载

- **直接下载 exe**：[ADOFAI谱面工具箱.exe](ADOFAI谱面工具箱.exe)（Windows，约 8.3 MB）
- 源码压缩包：[ADOFAI谱面工具箱_源码.zip](ADOFAI谱面工具箱_源码.zip)
- 运行需要 Microsoft Edge **WebView2 Runtime**（Windows 10/11 一般已自带；缺失时按提示安装即可）
- 完整使用与打包说明见 [使用与打包说明.md](使用与打包说明.md)

## 功能

- **清理谱面**：拖入 `.adofai` 文件或文件夹即可批量清理；五种清理预设支持**保留血条机制和多轨道**（保护星球、地板对象及其设置事件），也支持自定义删除、保守机制、强制保留标签。
- **生成判限**：No Miss / Perfect Only / Pure Perfect，支持多个砖块区间；可选择立即失败或整数血量模式，血量在区间之间累计，每次违规扣 1 血。
- **生成血条机制**：分为判定层与显示层。判定层用不可见碰撞装饰处理扣血与死亡（不需要图片素材）；显示层提供连续条、分段条、斜切仪表、荧光线框、心形格、紧凑读数 6 种样式，主色、背景色、低血量颜色与标题均可调，剩余血量不高于 30% 自动变为低血量颜色。
- **本地处理**：文件只在本机读取和保存；清理结果按“原名1.adofai”“原名2.adofai”另存到原谱文件夹，**不覆盖原谱**。
- **自定义主题**：右上角可调主题颜色，整套界面配色连续变化并自动保存。
- 解析大谱与清理/导出均在后台进行，支持拖入批量队列。

## 使用

1. 双击 `ADOFAI谱面工具箱.exe`。
2. 把谱面文件（或文件夹）拖入窗口：  
   - “清理谱面”支持批量；  
   - “判定与血量”会打开第一份谱面。
3. 选好规则后导出。开启游戏内血条显示时，会导出包含谱面与样式素材的 ZIP，请一起解压到原音乐和素材所在的文件夹；只使用隐藏血量判定时导出 `.adofai`。

更详细的说明（清理预设、判定与血量、导出格式、常见问题）见 [使用与打包说明.md](使用与打包说明.md)。

## 附带：多轨道制作 Mod

文件夹里同时附带了多轨道制作 Mod 的当前版本（0.5.11）：

- [MayNyxbeyo.MultiTrack_0.5.11.zip](多轨道制作Mod/MayNyxbeyo.MultiTrack_0.5.11.zip)（安装包）
- [多轨道制作Mod_源码_0.5.11.zip](多轨道制作Mod/多轨道制作Mod_源码_0.5.11.zip)（源码）
- 说明见 [使用说明.txt](多轨道制作Mod/使用说明.txt)
- 不装 Mod 也可按 [多轨道制作说明.txt](多轨道制作说明.txt) 手动制作多轨道

## 从源码运行 / 重新打包

建议使用 64 位 Python 3.13（已在 3.14 下完成打包验证），在项目根目录执行：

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
- 精简打包需要 `tools\upx.exe`（已附带，UPX 5.3.1，GPL 许可见 `tools\UPX_LICENSE.txt`）和 `rth_pywebview_dirs.py`；若没有 `tools\upx.exe` 会自动跳过 UPX，产物约 11 MB。
- 旧式普通打包命令见 [使用与打包说明.md](使用与打包说明.md)。

## 目录结构

```text
ADOFAI谱面工具箱.py      桌面窗口、文件读写与 Python 接口
cleaner.py               清理规则
ui.html                  界面、判定与血量处理
app.ico / app.png        程序图标
ADOFAI谱面工具箱_精简.spec  精简打包配置
rth_pywebview_dirs.py    运行期给 pywebview 补目录的小钩子
tools/upx.exe            UPX（GPL）
多轨道制作Mod/           多轨道制作 Mod 0.5.11 安装包与源码
```

## 许可与第三方组件

- 本项目自有代码采用 [MIT License](LICENSE)。
- 第三方组件与素材的许可见 [第三方组件许可.txt](第三方组件许可.txt)。
- `tools/upx.exe` 为 UPX 5.3.1，遵循 GPL，许可见 [tools/UPX_LICENSE.txt](tools/UPX_LICENSE.txt)。
- `多轨道制作Mod/` 内各组件遵循其随附说明。

## 致谢

- 感谢所有提供建议、测试与反馈的朋友。
- 感谢 pywebview、pythonnet、WebView2、UPX 等开源项目。
