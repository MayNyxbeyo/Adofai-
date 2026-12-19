import base64
from collections import OrderedDict
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import uuid

import cleaner


DEFAULT_THEME_COLOR = "#f5c2d0"
_THEME_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def _is_theme_color(value):
    return isinstance(value, str) and _THEME_COLOR_PATTERN.match(value) is not None


class Api:
    def __init__(self, window=None, settings_path=None):
        self._window = window
        self._files = {}
        self._ids = {}
        self._lock = threading.RLock()
        self._dialog_lock = threading.Lock()
        self._last_directory = ""
        self._chart_cache = OrderedDict()
        self._cache_lock = threading.RLock()
        self._settings_path = Path(settings_path) if settings_path else Path(
            os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
        ) / "ADOFAI谱面工具箱" / "settings.json"
        self._theme_color = DEFAULT_THEME_COLOR
        try:
            settings = json.loads(self._settings_path.read_text(encoding="utf-8"))
            if isinstance(settings, dict) and _is_theme_color(settings.get("theme_color")):
                self._theme_color = settings["theme_color"].lower()
        except (OSError, UnicodeError, ValueError):
            pass

    def _error(self, error):
        return {"ok": False, "error": str(error)}

    def set_theme_color(self, color):
        """保存自定义主题颜色（#RRGGBB）。"""
        if not _is_theme_color(color):
            return {"ok": False, "error": "主题颜色须为 #RRGGBB 格式。"}
        color = color.lower()
        temporary = None
        try:
            with self._lock:
                self._settings_path.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", prefix=".settings-", suffix=".tmp",
                    dir=self._settings_path.parent, delete=False
                ) as handle:
                    temporary = Path(handle.name)
                    json.dump({"theme_color": color}, handle)
                os.replace(temporary, self._settings_path)
                temporary = None
                self._theme_color = color
            return {"ok": True, "theme_color": color}
        except OSError as error:
            return self._error(error)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def _file(self, path):
        resolved = path.resolve()
        key = os.path.normcase(str(resolved))
        with self._lock:
            file_id = self._ids.get(key)
            if file_id is None:
                file_id = uuid.uuid4().hex
                self._ids[key] = file_id
                self._files[file_id] = resolved
            self._last_directory = str(resolved.parent)
        return {"id": file_id, "name": resolved.name, "path": str(resolved)}

    def _path(self, file_id):
        with self._lock:
            path = self._files.get(file_id)
        if path is None:
            raise ValueError("该文件已不在当前会话中，请重新添加。")
        if not path.is_file():
            raise FileNotFoundError("找不到谱面文件 " + str(path))
        return path

    def _read(self, path):
        key = str(path)
        stat = path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        with self._cache_lock:
            cached = self._chart_cache.get(key)
            if cached is not None and cached["stamp"] == stamp:
                self._chart_cache.move_to_end(key)
                return cached["text"]
            self._chart_cache.pop(key, None)
        data = path.read_bytes()
        encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = data.decode(encoding)
        if len(data) <= 12 * 1024 * 1024:
            with self._cache_lock:
                self._chart_cache[key] = {"stamp": stamp, "size": len(data), "text": text}
                while len(self._chart_cache) > 3 or sum(entry["size"] for entry in self._chart_cache.values()) > 24 * 1024 * 1024:
                    self._chart_cache.popitem(last=False)
        return text

    def _load(self, path):
        text = self._read(path)
        key = str(path)
        with self._cache_lock:
            cached = self._chart_cache.get(key)
            if cached is not None and cached["text"] is text and "level" in cached:
                return cached["level"]
        level = cleaner.parse_text(text)
        if not isinstance(level, dict):
            raise ValueError("谱面内容应为 JSON 对象。")
        for key in ("actions", "decorations"):
            events = level.get(key)
            if events is not None and (
                not isinstance(events, list)
                or not all(isinstance(event, dict) for event in events)
            ):
                raise ValueError("谱面的 " + key + " 事件列表格式有误。")
        with self._cache_lock:
            cached = self._chart_cache.get(str(path))
            if cached is not None and cached["text"] is text:
                cached["level"] = level
        return level

    def _dialog(self, kind, **options):
        if self._window is None:
            raise RuntimeError("文件对话框需要在桌面窗口中打开。")
        import webview

        with self._dialog_lock:
            return self._window.create_file_dialog(
                getattr(webview.FileDialog, kind), **options
            )

    def add_paths(self, paths):
        if not isinstance(paths, list) or not all(isinstance(path, str) for path in paths):
            return {"ok": False, "files": [], "errors": ["文件路径列表格式有误。"]}
        files = []
        errors = []
        seen = set()
        for raw_path in paths:
            try:
                path = Path(raw_path).resolve()
                if path.is_dir():
                    entries = sorted(
                        (entry for entry in path.iterdir() if entry.is_file() and entry.suffix.lower() == ".adofai"),
                        key=lambda entry: entry.name.casefold(),
                    )
                    if not entries:
                        errors.append("文件夹内没有 .adofai 文件 " + str(path))
                else:
                    entries = [path]
                for entry in entries:
                    if not entry.is_file():
                        errors.append("找不到文件 " + str(entry))
                        continue
                    if entry.suffix.lower() != ".adofai":
                        errors.append("请选择 .adofai 文件 " + str(entry))
                        continue
                    description = self._file(entry)
                    if description["id"] not in seen:
                        seen.add(description["id"])
                        files.append(description)
            except (OSError, ValueError) as error:
                errors.append(str(raw_path) + " — " + str(error))
        return {"ok": bool(files) or not errors, "files": files, "errors": errors}

    def pick_files(self):
        try:
            paths = self._dialog(
                "OPEN",
                directory=self._last_directory,
                allow_multiple=True,
                file_types=("ADOFAI 谱面 (*.adofai)",),
            )
            return self.add_paths(list(paths or []))
        except Exception as error:
            return {"ok": False, "files": [], "errors": [str(error)]}

    def pick_folder(self):
        try:
            paths = self._dialog("FOLDER", directory=self._last_directory)
            return self.add_paths(list(paths or []))
        except Exception as error:
            return {"ok": False, "files": [], "errors": [str(error)]}

    def read_chart(self, file_id):
        try:
            path = self._path(file_id)
            return {"ok": True, "text": self._read(path), "file": self._file(path)}
        except Exception as error:
            return self._error(error)

    def read_chart_payload(self, file_id):
        try:
            path = self._path(file_id)
            text = self._read(path)
            with self._cache_lock:
                cached = self._chart_cache.get(str(path))
                compressed = cached.get("payload") if cached is not None and cached["text"] is text else None
            if compressed is None:
                compressed = base64.b64encode(gzip.compress(text.encode("utf-8"), compresslevel=1, mtime=0)).decode("ascii")
                with self._cache_lock:
                    cached = self._chart_cache.get(str(path))
                    if cached is not None and cached["text"] is text:
                        cached["payload"] = compressed
            return {"ok": True, "gzip": compressed, "file": self._file(path)}
        except Exception as error:
            return self._error(error)

    def read_chart_info(self, file_id):
        try:
            path = self._path(file_id)
            level = self._load(path)
            path_data = level.get("pathData")
            angles = level.get("angleData")
            count = len(path_data) if isinstance(path_data, str) and path_data else len(angles) if isinstance(angles, list) else 0
            if count < 1:
                raise ValueError("谱面没有可用的轨道数据。")
            return {"ok": True, "count": count, "file": self._file(path)}
        except Exception as error:
            return self._error(error)

    def inspect_files(self, ids):
        if not isinstance(ids, list):
            return {"ok": False, "events": [], "errors": ["文件列表格式有误。"]}
        counts = {}
        errors = []
        for file_id in dict.fromkeys(ids):
            try:
                path = self._path(file_id)
                level = self._load(path)
                for event in (level.get("actions") or []) + (level.get("decorations") or []):
                    event_type = str(event.get("eventType", "Unknown"))
                    counts[event_type] = counts.get(event_type, 0) + 1
            except Exception as error:
                errors.append(str(error))
        events = [
            {
                "type": event_type,
                "label": cleaner.EVENT_TRANSLATIONS.get(event_type, event_type),
                "count": count,
            }
            for event_type, count in sorted(counts.items())
        ]
        return {"ok": bool(events) or not errors, "events": events, "errors": errors}

    def _clean_options(self, options):
        if not isinstance(options, dict):
            raise ValueError("清理设置格式有误。")
        preset = str(options.get("preset", "2"))
        if preset not in {"1", "2", "3", "4", "5"}:
            raise ValueError("请选择一个清理预设。")
        targets = options.get("custom_targets", [])
        tags = options.get("force_keep_tags", [])
        if not isinstance(targets, list) or not all(isinstance(item, str) for item in targets):
            raise ValueError("自定义删除事件列表格式有误。")
        if not isinstance(tags, list) or not all(isinstance(item, str) for item in tags):
            raise ValueError("强制保留标签格式有误。")
        if preset == "4" and not targets:
            raise ValueError("请勾选至少一种要删除的事件。")
        flags = {}
        for key, default in (("keep_track", True), ("keep_mechanism", True), ("conservative", False)):
            value = options.get(key, default)
            if not isinstance(value, bool):
                raise ValueError("保护选项格式有误。")
            flags[key] = value
        return preset, set(targets), tags, flags

    def _save_new(self, source, text):
        encoded = text.encode("utf-8")
        temporary = None
        reserved = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix="." + source.stem + "-", suffix=".tmp",
                dir=source.parent, delete=False
            ) as handle:
                temporary = Path(handle.name)
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            with self._lock:
                counter = 1
                while reserved is None:
                    candidate = source.with_name(source.stem + str(counter) + source.suffix)
                    try:
                        descriptor = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    except FileExistsError:
                        counter += 1
                        continue
                    os.close(descriptor)
                    reserved = candidate
                os.replace(temporary, reserved)
                temporary = None
            return reserved
        except Exception:
            if reserved is not None:
                reserved.unlink(missing_ok=True)
            raise
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def clean_file(self, file_id, options):
        try:
            preset, targets, tags, flags = self._clean_options(options)
            source = self._path(file_id)
            # cleaner.process_clean 只整体替换 actions / decorations 列表，不修改单个事件字典；
            # 所以浅拷贝顶层 + 列表即可，避免对大谱面做深拷贝（几万事件时能省 0.1s 以上/文件）。
            cached_level = self._load(source)
            level = dict(cached_level)
            level["actions"] = list(cached_level.get("actions") or [])
            level["decorations"] = list(cached_level.get("decorations") or [])
            before_count = len(level.get("actions") or []) + len(level.get("decorations") or [])
            stats = cleaner.process_clean(
                level,
                preset,
                custom_del_targets=targets if preset == "4" else None,
                force_keep_tags=tags,
                **flags,
            )
            after_count = len(level.get("actions") or []) + len(level.get("decorations") or [])
            text = json.dumps(level, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            output = self._save_new(source, text)
            result = {
                "ok": True,
                "file": self._file(output),
                "stats": stats,
                "beforeCount": before_count,
                "afterCount": after_count,
            }
            if options.get("return_text", True):
                result["text"] = text
            return result
        except Exception as error:
            return self._error(error)

    def save_output(self, payload):
        try:
            if not isinstance(payload, dict):
                raise ValueError("导出内容格式有误。")
            name = payload.get("name")
            if not isinstance(name, str) or Path(name).name != name or "/" in name or "\\" in name:
                raise ValueError("导出文件名格式有误。")
            extension = Path(name).suffix.lower()
            if extension not in {".adofai", ".zip"}:
                raise ValueError("请选择 .adofai 或 .zip 导出格式。")
            data = base64.b64decode(payload.get("base64", ""), validate=True)
            if not data:
                raise ValueError("导出内容为空。")
            source_id = payload.get("sourceId")
            directory = str(self._path(source_id).parent) if source_id else self._last_directory
            title = "ADOFAI 谱面 (*.adofai)" if extension == ".adofai" else "谱面与素材压缩包 (*.zip)"
            selection = self._dialog(
                "SAVE",
                directory=directory,
                save_filename=name,
                file_types=(title,),
            )
            if not selection:
                return {"ok": True, "cancelled": True}
            destination = Path(selection[0] if isinstance(selection, (tuple, list)) else selection)
            if destination.suffix.lower() != extension:
                destination = destination.with_name(destination.name + extension)
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb", prefix="." + destination.stem + "-", suffix=".tmp",
                    dir=destination.parent, delete=False
                ) as handle:
                    temporary = Path(handle.name)
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, destination)
                temporary = None
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            with self._lock:
                self._last_directory = str(destination.parent)
            return {"ok": True, "path": str(destination.resolve()), "cancelled": False}
        except Exception as error:
            return self._error(error)


def _runtime_directory():
    if getattr(sys, "frozen", False):
        bundle_root = getattr(sys, "_MEIPASS", "")
        if bundle_root:
            return Path(bundle_root)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _message_box(message, title, flags):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, title, flags)
    except Exception:
        pass


def _pip_commands():
    commands = []
    if not getattr(sys, "frozen", False) and sys.executable:
        commands.append([sys.executable, "-m", "pip"])
    if os.name == "nt":
        commands.extend([["py", "-3", "-m", "pip"], ["python", "-m", "pip"]])
    else:
        commands.append(["python3", "-m", "pip"])
    unique = []
    seen = set()
    for command in commands:
        key = tuple(command)
        if key not in seen:
            seen.add(key)
            unique.append(command)
    return unique


def _run_pip(command, arguments, root):
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(
        command + arguments,
        cwd=str(root),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=600,
        creationflags=creationflags,
    )


def _install_dependencies():
    root = _runtime_directory()
    requirements = root / "requirements.txt"
    if not requirements.is_file():
        return False, "找不到 requirements.txt，无法自动安装依赖。"
    _message_box(
        "检测到缺少运行依赖，程序将自动下载并安装。\n\n"
        "安装完成后会继续启动，无需手动执行 pip 命令。",
        "正在准备运行环境",
        0x40,
    )
    errors = []
    arguments = [
        "install",
        "--disable-pip-version-check",
        "--no-input",
        "-r",
        str(requirements),
    ]
    variants = [arguments]
    in_virtualenv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if not in_virtualenv:
        variants.append(arguments[:1] + ["--user"] + arguments[1:])
    for command in _pip_commands():
        for variant in variants:
            try:
                result = _run_pip(command, variant, root)
            except (OSError, subprocess.SubprocessError) as error:
                errors.append(str(error))
                continue
            if result.returncode == 0:
                return True, ""
            output = (result.stderr or "") + "\n" + (result.stdout or "")
            if "No module named pip" in output or "No module named 'pip'" in output:
                bootstrap = command[:-1] + ["ensurepip", "--upgrade"]
                try:
                    bootstrap_result = _run_pip(bootstrap, [], root)
                except (OSError, subprocess.SubprocessError) as error:
                    errors.append(str(error))
                else:
                    if bootstrap_result.returncode == 0:
                        try:
                            result = _run_pip(command, variant, root)
                        except (OSError, subprocess.SubprocessError) as error:
                            errors.append(str(error))
                            continue
                        if result.returncode == 0:
                            return True, ""
                        output = (result.stderr or "") + "\n" + (result.stdout or "")
            detail = output.strip().splitlines()
            errors.append(" ".join(detail[-3:]) if detail else "pip 返回错误代码 " + str(result.returncode))
    detail = "\n".join(item for item in errors if item)
    return False, detail or "没有可用的 Python pip 命令。"


def _load_webview():
    try:
        import webview
        from webview.dom import DOMEventHandler
        return webview, DOMEventHandler, ""
    except ImportError:
        installed, detail = _install_dependencies()
        if installed:
            try:
                import webview
                from webview.dom import DOMEventHandler
                return webview, DOMEventHandler, ""
            except ImportError as error:
                detail = str(error)
        return None, None, detail


def main():
    webview, DOMEventHandler, dependency_error = _load_webview()
    if webview is None:
        _message_box(
            "自动安装运行依赖失败。\n\n"
            + dependency_error
            + "\n\n请检查网络连接，或在程序文件夹打开终端运行：\n"
            + "python -m pip install -r requirements.txt",
            "无法启动 ADOFAI 谱面工具箱",
            0x10,
        )
        return
    ui_path = Path(__file__).resolve().parent / "ui.html"
    api = Api()
    html = ui_path.read_text(encoding="utf-8").replace(
        '<html lang="zh-CN">', '<html lang="zh-CN" data-saved-theme-color="' + api._theme_color + '">', 1
    )
    window = webview.create_window(
        "ADOFAI 谱面工具箱",
        html=html,
        js_api=api,
        width=1000,
        height=740,
        min_size=(760, 580),
        background_color="#f3f4ed",
    )
    api._window = window

    def on_drop(event):
        transfer = event.get("dataTransfer") or event.get("domTransfer") or {}
        paths = [
            item.get("pywebviewFullPath")
            for item in transfer.get("files", [])
            if item.get("pywebviewFullPath")
        ]
        if paths:
            window.evaluate_js(
                "window.DesktopTool && window.DesktopTool.addPaths("
                + json.dumps(paths, ensure_ascii=True) + ");"
            )

    def bind_drop():
        document = window.dom.document
        document.events.dragover += DOMEventHandler(lambda event: None, prevent_default=True)
        document.events.drop += DOMEventHandler(on_drop, prevent_default=True)

    window.events.loaded += bind_drop
    icon_path = Path(__file__).resolve().parent / "app.ico"
    webview.start(gui="edgechromium" if sys.platform == "win32" else None,
                  icon=str(icon_path) if icon_path.is_file() else None)


if __name__ == "__main__":
    main()
