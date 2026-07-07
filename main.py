from __future__ import annotations

import base64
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

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CONFIG_PATH = Path(os.environ.get("LAUNCHER_CONFIG", str(BASE_DIR / "apps.json")))
LOG_PATH = Path(os.environ.get("LAUNCHER_LOG", str(BASE_DIR / "launch.log")))
DOUYIN_URL_CONFIG_PATH = Path(r"G:\DouyinLiveRecorder\config\URL_config.ini")

NAME_MAX_LENGTH = 80
INVALID_NAME_CHARS = {"/", "\\", "\x00"}

_config_lock = threading.RLock()
_custom_action_lock = threading.RLock()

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
    cmd = [str(exe), *args]

    try:
        creationflags = 0
        if os.name == "nt":
            creationflags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=creationflags,
        )
    except OSError as exc:
        _log(f"FAILED name={name!r} exe={str(exe)!r} args={args!r} error={exc}")
        raise HTTPException(status_code=500, detail=f"启动失败：{exc}") from exc

    _log(f"OK pid={proc.pid} name={name!r} exe={str(exe)!r} args={args!r} cwd={cwd!r}")
    return {
        "ok": True,
        "pid": proc.pid,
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


@app.get("/api/system/status")
def system_status() -> dict[str, Any]:
    return {
        "ok": True,
        "hostname": socket.gethostname(),
        "ip_addresses": _get_system_ipv4_addresses(),
        "time": datetime.now().isoformat(timespec="seconds"),
    }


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
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] starting host={host} port={port}\n")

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
