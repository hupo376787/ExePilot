from __future__ import annotations

import base64
import io
import ctypes
import getpass
import time
import json
import os
import re
import shlex
import socket
import ipaddress
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ctypes import wintypes

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image, ImageGrab

try:
    from mss import mss as mss_factory
except Exception:
    mss_factory = None

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CONFIG_PATH = Path(os.environ.get("LAUNCHER_CONFIG", str(BASE_DIR / "apps.json")))
LOG_PATH = Path(os.environ.get("LAUNCHER_LOG", str(BASE_DIR / "launch.log")))
DOUYIN_URL_CONFIG_PATH = Path(r"G:\DouyinLiveRecorder\config\URL_config.ini")

NAME_MAX_LENGTH = 80
INVALID_NAME_CHARS = {"/", "\\", "\x00"}

_config_lock = threading.RLock()
_custom_action_lock = threading.RLock()
_screenshot_lock = threading.RLock()
_screen_input_lock = threading.RLock()

app = FastAPI(title="Win Remote Launcher", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class AppConfig(BaseModel):
    name: str = Field(..., min_length=1, max_length=NAME_MAX_LENGTH)
    path: str = Field(..., min_length=1)
    args: str = ""
    cwd: Optional[str] = None
    description: str = ""
    enabled: bool = True


class LaunchRequest(BaseModel):
    args: Optional[str] = None


class CommandRequest(BaseModel):
    command: str = Field(..., min_length=1)


class AddLiveUrlRequest(BaseModel):
    url: str = Field(..., min_length=1)


class ScreenPointerRequest(BaseModel):
    x: float
    y: float
    action: str
    delta: int = 0


class ScreenTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class ScreenKeyRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=20)


def _model_dump(model: BaseModel) -> dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()  # pydantic v2
    return model.dict()  # pydantic v1


def _validate_name(name: str) -> str:
    value = name.strip()
    if not value:
        raise HTTPException(status_code=400, detail="配置名不能为空。")
    if len(value) > NAME_MAX_LENGTH:
        raise HTTPException(status_code=400, detail=f"配置名最长 {NAME_MAX_LENGTH} 个字符。")
    if any(ch in value for ch in INVALID_NAME_CHARS):
        raise HTTPException(status_code=400, detail="配置名不能包含 / 或 \\。")
    return value


def _expand_path(path_text: str) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(path_text.strip().strip('"')))
    return Path(expanded)


def _split_args(args_text: Optional[str]) -> list[str]:
    if not args_text or not args_text.strip():
        return []
    try:
        # shlex 的默认 posix=True 对常见参数引号更友好：
        # demo --name "hello world" -> [demo, --name, hello world]
        return shlex.split(args_text.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"参数解析失败：{exc}") from exc


def _read_store() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {"apps": []}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"apps.json 格式错误：{exc}") from exc

    if isinstance(data, list):
        # 兼容旧格式：直接是列表
        return {"apps": data}
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="apps.json 顶层必须是对象或数组。")
    data.setdefault("apps", [])
    if not isinstance(data["apps"], list):
        raise HTTPException(status_code=500, detail="apps.json 中 apps 必须是数组。")
    return data


def _write_store(data: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = CONFIG_PATH.with_suffix(CONFIG_PATH.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp_path.replace(CONFIG_PATH)


def _get_apps() -> list[dict[str, Any]]:
    with _config_lock:
        data = _read_store()
        apps = []
        for item in data.get("apps", []):
            if not isinstance(item, dict):
                continue
            item.setdefault("args", "")
            item.setdefault("cwd", None)
            item.setdefault("description", "")
            item.setdefault("enabled", True)
            apps.append(item)
        return apps


def _find_app(name: str) -> dict[str, Any]:
    normalized = _validate_name(name)
    for item in _get_apps():
        if str(item.get("name", "")).strip().lower() == normalized.lower():
            return item
    raise HTTPException(status_code=404, detail=f"没有找到配置：{normalized}")


def _log(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}\n"
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(line)



def _get_process_session_id(pid: int) -> Optional[int]:
    """Return the Windows session id for a process, or None when unavailable."""
    if os.name != "nt":
        return None
    session_id = wintypes.DWORD()
    ok = ctypes.windll.kernel32.ProcessIdToSessionId(
        wintypes.DWORD(pid), ctypes.byref(session_id)
    )
    return int(session_id.value) if ok else None


def _shell_execute_windows(exe: Path, args: list[str], cwd: str) -> int:
    """Launch a Windows GUI application through ShellExecuteEx and return its PID.

    This behaves more like launching the application from Explorer than a console-style
    subprocess launch, while still keeping the executable path restricted to apps.json.
    """
    SEE_MASK_NOCLOSEPROCESS = 0x00000040
    SW_SHOWNORMAL = 1

    class SHELLEXECUTEINFOW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("fMask", wintypes.ULONG),
            ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR),
            ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR),
            ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int),
            ("hInstApp", wintypes.HINSTANCE),
            ("lpIDList", wintypes.LPVOID),
            ("lpClass", wintypes.LPCWSTR),
            ("hkeyClass", wintypes.HKEY),
            ("dwHotKey", wintypes.DWORD),
            ("hIconOrMonitor", wintypes.HANDLE),
            ("hProcess", wintypes.HANDLE),
        ]

    params = subprocess.list2cmdline(args) if args else None
    info = SHELLEXECUTEINFOW()
    info.cbSize = ctypes.sizeof(SHELLEXECUTEINFOW)
    info.fMask = SEE_MASK_NOCLOSEPROCESS
    info.lpVerb = "open"
    info.lpFile = str(exe)
    info.lpParameters = params
    info.lpDirectory = cwd
    info.nShow = SW_SHOWNORMAL

    shell_execute_ex = ctypes.windll.shell32.ShellExecuteExW
    shell_execute_ex.argtypes = [ctypes.POINTER(SHELLEXECUTEINFOW)]
    shell_execute_ex.restype = wintypes.BOOL

    if not shell_execute_ex(ctypes.byref(info)):
        error_code = ctypes.get_last_error()
        raise OSError(error_code, f"ShellExecuteExW failed, WinError={error_code}")

    if not info.hProcess:
        raise OSError("ShellExecuteExW succeeded but returned no process handle")

    try:
        pid = int(ctypes.windll.kernel32.GetProcessId(info.hProcess))
    finally:
        ctypes.windll.kernel32.CloseHandle(info.hProcess)

    if pid <= 0:
        raise OSError("Unable to obtain process id after ShellExecuteExW")
    return pid


def _launch_config(item: dict[str, Any], args_override: Optional[str] = None) -> dict[str, Any]:
    name = str(item.get("name", "")).strip()
    if not item.get("enabled", True):
        raise HTTPException(status_code=403, detail=f"配置已禁用：{name}")

    exe = _expand_path(str(item.get("path", "")))
    if exe.suffix.lower() != ".exe":
        raise HTTPException(status_code=400, detail="出于安全考虑，只允许启动 .exe 文件。")
    if not exe.exists() or not exe.is_file():
        raise HTTPException(status_code=404, detail=f"exe 文件不存在：{exe}")

    cwd_text = item.get("cwd")
    cwd: Optional[str] = None
    if isinstance(cwd_text, str) and cwd_text.strip():
        cwd_path = _expand_path(cwd_text)
        if not cwd_path.exists() or not cwd_path.is_dir():
            raise HTTPException(status_code=404, detail=f"工作目录不存在：{cwd_path}")
        cwd = str(cwd_path)
    else:
        cwd = str(exe.parent)

    args_text = item.get("args", "") if args_override is None else args_override
    args = _split_args(args_text)

    try:
        if os.name == "nt":
            pid = _shell_execute_windows(exe, args, cwd)
        else:
            proc = subprocess.Popen(
                [str(exe), *args],
                cwd=cwd,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )
            pid = proc.pid
    except OSError as exc:
        _log(
            f"FAILED name={name!r} exe={str(exe)!r} args={args!r} "
            f"server_pid={os.getpid()} server_session={_get_process_session_id(os.getpid())!r} "
            f"error={exc!r}"
        )
        raise HTTPException(status_code=500, detail=f"启动失败：{exc}") from exc

    child_session = _get_process_session_id(pid)
    server_session = _get_process_session_id(os.getpid())
    _log(
        f"OK pid={pid} child_session={child_session!r} server_pid={os.getpid()} "
        f"server_session={server_session!r} user={getpass.getuser()!r} "
        f"name={name!r} exe={str(exe)!r} args={args!r} cwd={cwd!r}"
    )

    return {
        "ok": True,
        "pid": pid,
        "session_id": child_session,
        "server_session_id": server_session,
        "name": name,
        "exe": str(exe),
        "cwd": cwd,
        "args": args,
    }


def _close_config(item: dict[str, Any]) -> dict[str, Any]:
    """Close all running processes whose ExecutablePath matches this configured exe path.

    This intentionally does not accept arbitrary process names from the web page.
    It only closes processes matching the exe path already present in apps.json.
    """
    name = str(item.get("name", "")).strip()
    exe = _expand_path(str(item.get("path", "")))
    if exe.suffix.lower() != ".exe":
        raise HTTPException(status_code=400, detail="出于安全考虑，只允许关闭 .exe 配置对应的进程。")

    if os.name != "nt":
        raise HTTPException(status_code=400, detail="关闭程序功能目前仅支持 Windows。")

    # 使用 PowerShell 按完整 ExecutablePath 匹配，避免只按进程名误杀同名程序。
    target = str(exe)
    target_ps = target.replace("'", "''")
    ps_script = f"""
$ErrorActionPreference = "Stop"
$target = [System.IO.Path]::GetFullPath('{target_ps}')
$matched = Get-CimInstance Win32_Process | Where-Object {{
  $_.ExecutablePath -and ([System.IO.Path]::GetFullPath($_.ExecutablePath) -ieq $target)
}}
$pids = @()
foreach ($p in $matched) {{
  Stop-Process -Id $p.ProcessId -Force
  $pids += [int]$p.ProcessId
}}
$pids -join ','
"""
    encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-EncodedCommand",
                encoded,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except OSError as exc:
        _log(f"CLOSE_FAILED name={name!r} exe={target!r} error={exc}")
        raise HTTPException(status_code=500, detail=f"关闭失败：无法启动 PowerShell：{exc}") from exc
    except subprocess.TimeoutExpired as exc:
        _log(f"CLOSE_TIMEOUT name={name!r} exe={target!r}")
        raise HTTPException(status_code=504, detail="关闭超时。") from exc

    if result.returncode != 0:
        error = (result.stderr or result.stdout or "PowerShell 执行失败").strip()
        _log(f"CLOSE_FAILED name={name!r} exe={target!r} error={error!r}")
        raise HTTPException(status_code=500, detail=f"关闭失败：{error}")

    output = (result.stdout or "").strip()
    pids: list[int] = []
    if output:
        for part in re.split(r"[,\r\n\s]+", output):
            if part.strip().isdigit():
                pids.append(int(part.strip()))

    _log(f"CLOSE_OK count={len(pids)} pids={pids!r} name={name!r} exe={target!r}")
    return {
        "ok": True,
        "name": name,
        "exe": target,
        "closed": len(pids),
        "pids": pids,
    }


def _get_system_ipv4_addresses() -> list[dict[str, str]]:
    addresses: set[str] = set()
    hostname = socket.gethostname()

    try:
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            address = info[4][0]
            if address and not address.startswith("127."):
                addresses.add(address)
    except OSError:
        pass

    primary_ip: Optional[str] = None
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            primary_ip = sock.getsockname()[0]
            if primary_ip and not primary_ip.startswith("127."):
                addresses.add(primary_ip)
    except OSError:
        pass

    tailscale_network = ipaddress.ip_network("100.64.0.0/10")
    result: list[dict[str, str]] = []

    for address in sorted(addresses, key=lambda value: tuple(int(x) for x in value.split('.'))):
        kind = "ipv4"
        try:
            if ipaddress.ip_address(address) in tailscale_network:
                kind = "tailscale"
            elif address == primary_ip:
                kind = "primary"
        except ValueError:
            pass

        result.append({"address": address, "kind": kind})

    return result




def _get_virtual_screen_bounds() -> tuple[int, int, int, int]:
    """Return the Windows virtual-desktop rectangle as left, top, width, height."""
    if os.name != "nt":
        raise RuntimeError("远程桌面控制目前仅支持 Windows。")

    user32 = ctypes.windll.user32
    left = int(user32.GetSystemMetrics(76))   # SM_XVIRTUALSCREEN
    top = int(user32.GetSystemMetrics(77))    # SM_YVIRTUALSCREEN
    width = int(user32.GetSystemMetrics(78))  # SM_CXVIRTUALSCREEN
    height = int(user32.GetSystemMetrics(79)) # SM_CYVIRTUALSCREEN

    if width <= 0 or height <= 0:
        width = int(user32.GetSystemMetrics(0))
        height = int(user32.GetSystemMetrics(1))
        left = 0
        top = 0

    if width <= 0 or height <= 0:
        raise RuntimeError("无法获取屏幕尺寸。")

    return left, top, width, height


def _normalized_to_screen(x: float, y: float) -> tuple[int, int]:
    if not 0.0 <= x <= 1.0 or not 0.0 <= y <= 1.0:
        raise ValueError("坐标必须位于 0 到 1 之间。")

    left, top, width, height = _get_virtual_screen_bounds()
    screen_x = left + round(x * max(0, width - 1))
    screen_y = top + round(y * max(0, height - 1))
    return screen_x, screen_y


# Windows SendInput definitions. All remote mouse and keyboard injection goes through this API.
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", INPUTUNION)]


INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004


if os.name == "nt":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    _user32.SendInput.restype = wintypes.UINT
else:
    _user32 = None


def _send_inputs(inputs: list[INPUT]) -> None:
    """Send input events in small batches and report meaningful errors."""
    if os.name != "nt" or _user32 is None:
        raise RuntimeError("远程输入目前仅支持 Windows。")
    if not inputs:
        return

    # Small batches are more reliable for long Unicode text payloads.
    batch_size = 128
    for offset in range(0, len(inputs), batch_size):
        batch = inputs[offset:offset + batch_size]
        array_type = INPUT * len(batch)
        input_array = array_type(*batch)

        ctypes.set_last_error(0)
        sent = int(_user32.SendInput(len(batch), input_array, ctypes.sizeof(INPUT)))
        if sent != len(batch):
            error_code = ctypes.get_last_error()
            if error_code:
                raise ctypes.WinError(error_code)
            raise RuntimeError(
                f"SendInput 只发送了 {sent}/{len(batch)} 个输入事件；"
                "可能是输入桌面不可用或目标窗口权限高于 ExePilot。"
            )


def _mouse_input(flags: int, dx: int = 0, dy: int = 0, data: int = 0) -> INPUT:
    item = INPUT()
    item.type = INPUT_MOUSE
    item.mi = MOUSEINPUT(
        dx,
        dy,
        ctypes.c_uint32(data & 0xFFFFFFFF).value,
        flags,
        0,
        0,
    )
    return item


def _keyboard_input(vk: int = 0, scan: int = 0, flags: int = 0) -> INPUT:
    item = INPUT()
    item.type = INPUT_KEYBOARD
    item.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return item


def _screen_to_sendinput_absolute(screen_x: int, screen_y: int) -> tuple[int, int]:
    left, top, width, height = _get_virtual_screen_bounds()
    abs_x = round((screen_x - left) * 65535 / max(1, width - 1))
    abs_y = round((screen_y - top) * 65535 / max(1, height - 1))
    return max(0, min(65535, abs_x)), max(0, min(65535, abs_y))


def _absolute_move_input(screen_x: int, screen_y: int) -> INPUT:
    abs_x, abs_y = _screen_to_sendinput_absolute(screen_x, screen_y)
    return _mouse_input(
        MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        dx=abs_x,
        dy=abs_y,
    )


def _perform_pointer_action(action: str, x: float, y: float, delta: int = 0) -> tuple[int, int]:
    if os.name != "nt":
        raise RuntimeError("远程桌面控制目前仅支持 Windows。")

    action = action.strip().lower()
    allowed = {"click", "double_click", "right_click", "scroll"}
    if action not in allowed:
        raise ValueError(f"不支持的鼠标操作：{action}")

    screen_x, screen_y = _normalized_to_screen(x, y)
    move = _absolute_move_input(screen_x, screen_y)

    if action == "click":
        _send_inputs([
            move,
            _mouse_input(MOUSEEVENTF_LEFTDOWN),
            _mouse_input(MOUSEEVENTF_LEFTUP),
        ])
    elif action == "double_click":
        _send_inputs([
            move,
            _mouse_input(MOUSEEVENTF_LEFTDOWN),
            _mouse_input(MOUSEEVENTF_LEFTUP),
        ])
        time.sleep(0.08)
        _send_inputs([
            _mouse_input(MOUSEEVENTF_LEFTDOWN),
            _mouse_input(MOUSEEVENTF_LEFTUP),
        ])
    elif action == "right_click":
        _send_inputs([
            move,
            _mouse_input(MOUSEEVENTF_RIGHTDOWN),
            _mouse_input(MOUSEEVENTF_RIGHTUP),
        ])
    else:
        if delta == 0:
            raise ValueError("滚轮操作的 delta 不能为 0。")
        delta = max(-1200, min(1200, int(delta)))
        _send_inputs([
            move,
            _mouse_input(MOUSEEVENTF_WHEEL, data=delta),
        ])

    return screen_x, screen_y


def _detect_focused_text_input() -> bool:
    """Best-effort detection of whether the currently focused UI Automation element accepts text.

    This uses Windows UI Automation so it works better than HWND class-name checks for
    WPF/WinUI/Chromium controls. Detection failure is non-fatal and simply returns False.
    """
    if os.name != "nt":
        return False

    ps_script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
$element = [System.Windows.Automation.AutomationElement]::FocusedElement
if ($null -eq $element) {
    Write-Output '0'
    exit 0
}

$isText = $false
try {
    $controlType = $element.Current.ControlType
    if ($controlType -eq [System.Windows.Automation.ControlType]::Edit) {
        $isText = $true
    }

    if (-not $isText) {
        $patternObject = $null
        if ($element.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$patternObject)) {
            $valuePattern = [System.Windows.Automation.ValuePattern]$patternObject
            if (-not $valuePattern.Current.IsReadOnly) {
                $isText = $true
            }
        }
    }
} catch {
    $isText = $false
}

if ($isText) { Write-Output '1' } else { Write-Output '0' }
"""
    encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-EncodedCommand",
                encoded,
            ],
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=creationflags,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "UI Automation 查询失败").strip())
        lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
        return bool(lines and lines[-1] == "1")
    except Exception as exc:
        _log(f"TEXT_FOCUS_DETECT_FAILED error={exc!r}")
        return False


def _send_unicode_text(text_value: str) -> None:
    """Send Unicode text to the currently focused window using SendInput."""
    if os.name != "nt":
        raise RuntimeError("远程键盘控制目前仅支持 Windows。")
    if not text_value:
        raise ValueError("文本不能为空。")

    utf16 = text_value.encode("utf-16-le")
    units = [int.from_bytes(utf16[i:i + 2], "little") for i in range(0, len(utf16), 2)]

    inputs: list[INPUT] = []
    for unit in units:
        inputs.append(_keyboard_input(scan=unit, flags=KEYEVENTF_UNICODE))
        inputs.append(_keyboard_input(scan=unit, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))

    _send_inputs(inputs)


def _send_virtual_key(vk_code: int) -> None:
    """Send one virtual key press using SendInput."""
    if os.name != "nt":
        raise RuntimeError("远程键盘控制目前仅支持 Windows。")

    _send_inputs([
        _keyboard_input(vk=vk_code),
        _keyboard_input(vk=vk_code, flags=KEYEVENTF_KEYUP),
    ])


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "config": str(CONFIG_PATH),
        "log": str(LOG_PATH),
        "time": datetime.now().isoformat(timespec="seconds"),
    }


def _capture_desktop_image() -> tuple[Image.Image, str]:
    """Capture all monitors. Prefer MSS on Windows, then fall back to Pillow ImageGrab."""
    errors: list[str] = []

    if mss_factory is not None:
        try:
            with mss_factory() as sct:
                monitor = sct.monitors[0]  # virtual desktop covering all monitors
                shot = sct.grab(monitor)
                image = Image.frombytes(
                    "RGB",
                    (shot.width, shot.height),
                    shot.rgb,
                )
                return image, "mss"
        except Exception as exc:
            errors.append(f"MSS: {exc!r}")

    try:
        image = ImageGrab.grab(all_screens=True)
        return image.convert("RGB"), "pillow"
    except Exception as exc:
        errors.append(f"Pillow ImageGrab: {exc!r}")

    raise RuntimeError("；".join(errors) or "没有可用的屏幕截图后端")


@app.get("/api/system/screenshot")
def system_screenshot() -> Response:
    """Capture the current interactive Windows desktop and return a compressed JPEG."""
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="屏幕截图功能目前仅支持 Windows。")

    try:
        with _screenshot_lock:
            image, capture_method = _capture_desktop_image()
            max_width = 1920
            if image.width > max_width:
                new_height = max(1, round(image.height * max_width / image.width))
                image = image.resize(
                    (max_width, new_height),
                    Image.Resampling.LANCZOS,
                )

            buffer = io.BytesIO()
            image.convert("RGB").save(
                buffer,
                format="JPEG",
                quality=72,
                optimize=True,
            )
            payload = buffer.getvalue()
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(
            f"SCREENSHOT_FAILED server_pid={os.getpid()} "
            f"server_session={session_id!r} error={exc!r}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"获取屏幕截图失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return Response(
        content=payload,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Capture-Method": capture_method,
        },
    )


@app.post("/api/screen/pointer")
def screen_pointer(req: ScreenPointerRequest) -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程桌面控制目前仅支持 Windows。")

    try:
        with _screen_input_lock:
            screen_x, screen_y = _perform_pointer_action(
                req.action,
                float(req.x),
                float(req.y),
                int(req.delta),
            )
            text_input_focused = False
            if req.action.strip().lower() in {"click", "double_click"}:
                # Give the target application a brief moment to move keyboard focus, then query UI Automation.
                time.sleep(0.10)
                text_input_focused = _detect_focused_text_input()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(
            f"SCREEN_POINTER_FAILED action={req.action!r} x={req.x!r} y={req.y!r} "
            f"delta={req.delta!r} session={session_id!r} error={exc!r}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"鼠标操作失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {
        "ok": True,
        "action": req.action,
        "screen_x": screen_x,
        "screen_y": screen_y,
        "text_input_focused": text_input_focused,
    }


@app.post("/api/screen/text")
def screen_text(req: ScreenTextRequest) -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程键盘控制目前仅支持 Windows。")

    try:
        with _screen_input_lock:
            _send_unicode_text(req.text)
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(f"SCREEN_TEXT_FAILED length={len(req.text)} session={session_id!r} error={exc!r}")
        raise HTTPException(
            status_code=500,
            detail=f"文本输入失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {"ok": True, "length": len(req.text)}


@app.post("/api/screen/key")
def screen_key(req: ScreenKeyRequest) -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程键盘控制目前仅支持 Windows。")

    key = req.key.strip().lower()
    key_map = {
        "enter": 0x0D,
        "esc": 0x1B,
        "escape": 0x1B,
        "backspace": 0x08,
        "tab": 0x09,
        "delete": 0x2E,
        "arrow_left": 0x25,
        "arrow_up": 0x26,
        "arrow_right": 0x27,
        "arrow_down": 0x28,
    }
    vk_code = key_map.get(key)
    if vk_code is None:
        raise HTTPException(status_code=400, detail=f"不支持的按键：{req.key}")

    try:
        with _screen_input_lock:
            _send_virtual_key(vk_code)
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(f"SCREEN_KEY_FAILED key={key!r} session={session_id!r} error={exc!r}")
        raise HTTPException(
            status_code=500,
            detail=f"按键发送失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {"ok": True, "key": key}


@app.get("/api/system/status")
def system_status() -> JSONResponse:
    payload = {
        "ok": True,
        "hostname": socket.gethostname(),
        "ip_addresses": _get_system_ipv4_addresses(),
        "time": datetime.now().isoformat(timespec="seconds"),
    }
    return JSONResponse(
        content=payload,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@app.post("/api/system/restart")
def restart_system() -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="重启电脑功能目前仅支持 Windows。")

    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            [
                "shutdown.exe",
                "/r",
                "/t",
                "5",
                "/f",
                "/c",
                "ExePilot remote restart",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=creationflags,
        )
    except OSError as exc:
        _log(f"SYSTEM_RESTART_FAILED error={exc}")
        raise HTTPException(status_code=500, detail=f"发送重启命令失败：{exc}") from exc

    _log("SYSTEM_RESTART_REQUESTED delay=5s")
    return {
        "ok": True,
        "message": "重启命令已发送，电脑将在 5 秒后重启。",
        "delay_seconds": 5,
    }


@app.get("/api/apps")
def list_apps() -> dict[str, Any]:
    return {"apps": _get_apps()}


@app.put("/api/apps/{name}")
def upsert_app(name: str, item: AppConfig) -> dict[str, Any]:
    path_name = _validate_name(name)
    body = _model_dump(item)
    body["name"] = _validate_name(body.get("name") or path_name)
    if body["name"].lower() != path_name.lower():
        raise HTTPException(status_code=400, detail="URL 中的配置名和请求体中的配置名不一致。")

    body["path"] = str(body["path"]).strip().strip('"')
    body["args"] = str(body.get("args") or "")
    body["cwd"] = body.get("cwd") or None
    body["description"] = str(body.get("description") or "")
    body["enabled"] = bool(body.get("enabled", True))

    with _config_lock:
        data = _read_store()
        apps = data.get("apps", [])
        replaced = False
        for idx, old in enumerate(apps):
            if isinstance(old, dict) and str(old.get("name", "")).strip().lower() == path_name.lower():
                apps[idx] = body
                replaced = True
                break
        if not replaced:
            apps.append(body)
        data["apps"] = sorted(apps, key=lambda x: str(x.get("name", "")).lower())
        _write_store(data)

    return {"ok": True, "app": body}


@app.delete("/api/apps/{name}")
def delete_app(name: str) -> dict[str, Any]:
    normalized = _validate_name(name)
    with _config_lock:
        data = _read_store()
        apps = data.get("apps", [])
        kept = [
            item
            for item in apps
            if not (isinstance(item, dict) and str(item.get("name", "")).strip().lower() == normalized.lower())
        ]
        if len(kept) == len(apps):
            raise HTTPException(status_code=404, detail=f"没有找到配置：{normalized}")
        data["apps"] = kept
        _write_store(data)
    return {"ok": True}


@app.post("/api/launch/{name}")
def launch_by_name(name: str, req: LaunchRequest) -> dict[str, Any]:
    item = _find_app(name)
    return _launch_config(item, args_override=req.args)




@app.post("/api/close/{name}")
def close_by_name(name: str) -> dict[str, Any]:
    item = _find_app(name)
    return _close_config(item)


@app.post("/api/command")
def launch_by_command(req: CommandRequest) -> dict[str, Any]:
    parts = _split_args(req.command)
    if not parts:
        raise HTTPException(status_code=400, detail="命令不能为空。")
    name = parts[0]
    args_text = " ".join(shlex.quote(x) for x in parts[1:])
    item = _find_app(name)
    # 命令行里没写参数时，使用配置里的默认参数；写了参数时，以命令行参数为准。
    return _launch_config(item, args_override=args_text if len(parts) > 1 else None)


@app.post("/api/custom/douyin-live-url")
def add_douyin_live_url(req: AddLiveUrlRequest) -> dict[str, Any]:
    value = req.url.strip()
    if not value:
        raise HTTPException(status_code=400, detail="直播地址不能为空。")

    if not DOUYIN_URL_CONFIG_PATH.exists() or not DOUYIN_URL_CONFIG_PATH.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"配置文件不存在：{DOUYIN_URL_CONFIG_PATH}",
        )

    try:
        with _custom_action_lock:
            needs_newline = DOUYIN_URL_CONFIG_PATH.stat().st_size > 0
            if needs_newline:
                with DOUYIN_URL_CONFIG_PATH.open("rb") as f:
                    f.seek(-1, os.SEEK_END)
                    last_byte = f.read(1)
                needs_newline = last_byte not in (b"\n", b"\r")

            with DOUYIN_URL_CONFIG_PATH.open("ab") as f:
                if needs_newline:
                    f.write(b"\r\n")
                f.write(value.encode("utf-8"))
                f.write(b"\r\n")

        _log(f"CUSTOM_ADD_DOUYIN_URL path={str(DOUYIN_URL_CONFIG_PATH)!r} url={value!r}")
        return {
            "ok": True,
            "path": str(DOUYIN_URL_CONFIG_PATH),
            "value": value,
        }
    except OSError as exc:
        _log(
            f"CUSTOM_ADD_DOUYIN_URL_FAILED path={str(DOUYIN_URL_CONFIG_PATH)!r} "
            f"url={value!r} error={exc}"
        )
        raise HTTPException(status_code=500, detail=f"写入失败：{exc}") from exc


@app.get("/api/logs")
def read_logs(limit: int = 120) -> dict[str, Any]:
    limit = max(1, min(limit, 500))
    if not LOG_PATH.exists():
        return {"lines": []}
    with LOG_PATH.open("r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()[-limit:]
    return {"lines": [line.rstrip("\n") for line in lines]}


if __name__ == "__main__":
    import sys
    import traceback
    import uvicorn

    # pythonw.exe runs without a console. In that environment stdout/stderr
    # may be None, while Uvicorn's default logging setup expects streams.
    # Redirect missing console streams to Windows NUL so logging can initialize.
    _null_stream = None
    if sys.stdout is None or sys.stderr is None:
        _null_stream = open(os.devnull, "w", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = _null_stream
        if sys.stderr is None:
            sys.stderr = _null_stream

    host = os.environ.get("LAUNCHER_HOST", "0.0.0.0")
    port = int(os.environ.get("LAUNCHER_PORT", "5201"))
    startup_log = BASE_DIR / "exepilot_startup.log"

    try:
        with startup_log.open("a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] starting host={host} port={port} pid={os.getpid()} session={_get_process_session_id(os.getpid())} user={getpass.getuser()}\n")

        uvicorn.run(
            "main:app",
            host=host,
            port=port,
            reload=False,
            use_colors=False,
        )
    except Exception as exc:
        with startup_log.open("a", encoding="utf-8") as f:
            f.write(
                f"[{datetime.now().isoformat(timespec='seconds')}] "
                f"startup failed: {exc!r}\n{traceback.format_exc()}\n"
            )
        raise
