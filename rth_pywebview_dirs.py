# pywebview 的 edgechromium 在导入时会把 win-arm64 / win-x64 / win-x86 三个 runtime 目录都加进 PATH 探测，
# 我们只打包了 win-x64 的 WebView2Loader.dll；这里在导入 webview 之前补出另外两个空目录，省掉 130KB 多余 DLL。
import os
import sys

_base = getattr(sys, "_MEIPASS", None)
if _base:
    for _arch in ("win-arm64", "win-x86"):
        try:
            os.makedirs(os.path.join(_base, "webview", "lib", "runtimes", _arch, "native"), exist_ok=True)
        except OSError:
            pass
