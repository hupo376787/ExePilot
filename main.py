from __future__ import annotations

import asyncio
import base64
import codecs
import io
import locale
import math
import ctypes
import getpass
import hashlib
import time
import json
import os
import re
import shlex
import shutil
import socket
import uuid
import zipfile
import ipaddress
import subprocess
import threading
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from fractions import Fraction
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Optional

import numpy as np

import av
import aiortc.codecs as aiortc_codecs
from aiortc.codecs.h264 import H264Encoder as AiortcH264Encoder

from ctypes import wintypes

from aiortc import (
    RTCConfiguration,
    RTCPeerConnection,
    RTCRtpSender,
    RTCSessionDescription,
    AudioStreamTrack,
    VideoStreamTrack,
)
from av import AudioFrame, VideoFrame
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.background import BackgroundTask
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image, ImageGrab

try:
    from mss import mss as mss_factory
except Exception:
    mss_factory = None

try:
    import pyaudiowpatch as pyaudio
    _pyaudio_import_error: Optional[Exception] = None
except Exception as exc:
    pyaudio = None
    _pyaudio_import_error = exc

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CONFIG_PATH = Path(os.environ.get("LAUNCHER_CONFIG", str(BASE_DIR / "apps.json")))
LOG_PATH = Path(os.environ.get("LAUNCHER_LOG", str(BASE_DIR / "launch.log")))
DOUYIN_URL_CONFIG_PATH = Path(r"G:\DouyinLiveRecorder\config\URL_config.ini")
TRANSFER_ROOT = BASE_DIR / "transfers"
UPDATE_TARGET_DIR = Path(os.environ.get("EXEPILOT_UPDATE_TARGET", r"D:\Programs\ExePilot"))
UPDATE_MAX_UPLOAD_BYTES = 512 * 1024 * 1024
UPDATE_MAX_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
UPDATE_MAX_ZIP_ENTRIES = 20_000
REMOTE_TEXT_MAX_BYTES = 10 * 1024 * 1024
REMOTE_TEXT_MAX_CHARS = 10_000_000
SERVER_INSTANCE_ID = uuid.uuid4().hex
SERVER_STARTED_AT = datetime.now().isoformat(timespec="seconds")

NAME_MAX_LENGTH = 80
INVALID_NAME_CHARS = {"/", "\\", "\x00"}

_config_lock = threading.RLock()
_custom_action_lock = threading.RLock()
_screenshot_lock = threading.RLock()
_screen_input_lock = threading.RLock()
_clipboard_lock = threading.RLock()
_remote_held_keys_lock = threading.RLock()
_remote_held_keys: dict[str, tuple[int, bool]] = {}
_system_update_lock = threading.Lock()
_system_update_log_lock = threading.RLock()
_remote_text_file_lock = threading.RLock()
_peer_connections: set[RTCPeerConnection] = set()
_peer_connections_by_id: dict[str, RTCPeerConnection] = {}

WEBRTC_FPS = max(5, min(30, int(os.environ.get("WEBRTC_FPS", "15"))))
WEBRTC_MAX_WIDTH = max(640, min(1920, int(os.environ.get("WEBRTC_MAX_WIDTH", "1920"))))
WEBRTC_TARGET_BITRATE = max(1_000_000, int(os.environ.get("WEBRTC_TARGET_BITRATE", "6000000")))
WEBRTC_MIN_BITRATE = min(WEBRTC_TARGET_BITRATE, max(500_000, int(os.environ.get("WEBRTC_MIN_BITRATE", "1000000"))))
WEBRTC_H264_LEVEL = "4.0"
WEBRTC_H264_LEVEL_OPTION = "40"
WEBRTC_H264_LEVEL_IDC = "28"
VIDEO_CLOCK_RATE = 90000
VIDEO_TIME_BASE = Fraction(1, VIDEO_CLOCK_RATE)
AUDIO_SAMPLE_RATE = 48000
AUDIO_CHANNELS = 2
AUDIO_PTIME_MS = 20
AUDIO_SAMPLES_PER_FRAME = AUDIO_SAMPLE_RATE * AUDIO_PTIME_MS // 1000
AUDIO_TIME_BASE = Fraction(1, AUDIO_SAMPLE_RATE)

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


class ScreenDragRequest(BaseModel):
    start_x: float
    start_y: float
    end_x: float
    end_y: float
    duration_ms: int = Field(default=220, ge=80, le=1200)


class ScreenTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class ScreenKeyRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=20)


class ScreenKeyboardRequest(BaseModel):
    key: str = Field(default="", max_length=50)
    code: str = Field(default="", max_length=50)
    event_type: str = Field(default="press", max_length=10)
    ctrl: bool = False
    alt: bool = False
    shift: bool = False
    meta: bool = False


class ClipboardTextRequest(BaseModel):
    text: str = Field(default="", max_length=200_000)


class WebRTCOfferRequest(BaseModel):
    sdp: str = Field(..., min_length=1)
    type: str = Field(..., min_length=1, max_length=20)


class RemoteTextFileOpenRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=32_767)


class RemoteTextFileSaveRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=32_767)
    content: str = Field(default='', max_length=REMOTE_TEXT_MAX_CHARS)
    encoding: str = Field(default='utf-8', min_length=1, max_length=40)
    newline: str = Field(default='crlf', min_length=1, max_length=10)
    expected_mtime_ns: Optional[int] = None
    force: bool = False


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


def _is_zip_symlink(info: zipfile.ZipInfo) -> bool:
    file_type = (info.external_attr >> 16) & 0o170000
    return file_type == 0o120000


def _safe_extract_update_zip(zip_path: Path, extract_root: Path) -> Path:
    extract_root.mkdir(parents=True, exist_ok=True)
    root_resolved = extract_root.resolve()

    with zipfile.ZipFile(zip_path, "r") as archive:
        entries = archive.infolist()
        if not entries:
            raise ValueError("压缩包为空。")
        if len(entries) > UPDATE_MAX_ZIP_ENTRIES:
            raise ValueError(f"压缩包文件数量过多，最多允许 {UPDATE_MAX_ZIP_ENTRIES} 项。")

        total_size = 0
        for info in entries:
            if info.flag_bits & 0x1:
                raise ValueError("不支持加密 ZIP 压缩包。")
            if _is_zip_symlink(info):
                raise ValueError(f"压缩包中不允许包含符号链接：{info.filename}")

            normalized_name = info.filename.replace("\\", "/")
            member_path = PurePosixPath(normalized_name)
            parts = [part for part in member_path.parts if part not in {"", "."}]
            if member_path.is_absolute() or ".." in parts:
                raise ValueError(f"压缩包中包含不安全路径：{info.filename}")
            if parts and ":" in parts[0]:
                raise ValueError(f"压缩包中包含盘符路径：{info.filename}")

            total_size += max(0, int(info.file_size))
            if total_size > UPDATE_MAX_UNCOMPRESSED_BYTES:
                raise ValueError("压缩包解压后的总大小超过 2 GB 限制。")

            if not parts:
                continue
            destination = (extract_root.joinpath(*parts)).resolve()
            try:
                destination.relative_to(root_resolved)
            except ValueError as exc:
                raise ValueError(f"压缩包路径越界：{info.filename}") from exc

            if info.is_dir() or normalized_name.endswith("/"):
                destination.mkdir(parents=True, exist_ok=True)
                continue

            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info, "r") as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)

    visible_items = [item for item in extract_root.iterdir() if item.name != "__MACOSX"]
    payload_root = visible_items[0] if len(visible_items) == 1 and visible_items[0].is_dir() else extract_root

    def has_relative_case_insensitive(relative: str) -> bool:
        current = payload_root
        for part in PurePosixPath(relative).parts:
            if not current.is_dir():
                return False
            match = next((child for child in current.iterdir() if child.name.casefold() == part.casefold()), None)
            if match is None:
                return False
            current = match
        return current.exists()

    required = [
        "main.py",
        "static/index.html",
        "static/app.js",
        "stop.bat",
        "1-install_deps.bat",
        "4-start.bat",
    ]
    missing = [name for name in required if not has_relative_case_insensitive(name)]
    if missing:
        raise ValueError("不是完整的 ExePilot 更新包，缺少：" + "、".join(missing))
    return payload_root


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _append_update_log(target: Path, update_id: str, message: str, level: str = "INFO") -> None:
    '''Write update diagnostics before and after the detached PowerShell runner starts.

    Two copies are kept:
    - D:\\Programs\\ExePilot\\update.log: combined history for all updates.
    - updates\\logs\\update-<id>.log: complete log for this update only.
    '''
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    line = f"[{timestamp}] [{update_id}] [{level}] [python pid={os.getpid()}] {message}\n"
    paths = [
        target / "update.log",
        target / "updates" / "logs" / f"update-{update_id}.log",
    ]
    with _system_update_log_lock:
        for path in paths:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8", newline="") as output:
                    output.write(line)
                    output.flush()
                    try:
                        os.fsync(output.fileno())
                    except OSError:
                        pass
            except Exception as exc:
                _log(f"SYSTEM_UPDATE_LOG_WRITE_FAILED path={str(path)!r} error={exc!r}")


def _create_update_runner_script(target: Path, update_id: str) -> Path:
    '''Create a persistent diagnostic PowerShell runner under updates/runners.

    Keeping the script outside %TEMP% makes parser/quoting problems inspectable after a
    failed update. The PowerShell process writes every stage to both update.log and the
    per-update detail log before ExePilot is stopped.
    '''
    script = r'''param(
    [Parameter(Mandatory=$true)][string]$Target,
    [Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$UpdateId,
    [Parameter(Mandatory=$true)][string]$SummaryLog,
    [Parameter(Mandatory=$true)][string]$DetailLog,
    [Parameter(Mandatory=$true)][string]$HandshakeFile
)

# This marker is written before StrictMode and before any updater function is invoked.
# If it is absent, Windows PowerShell did not enter the script body at all.
try {
    $handshakeParent = Split-Path -Parent $HandshakeFile
    if ($handshakeParent) { New-Item -ItemType Directory -Path $handshakeParent -Force | Out-Null }
    [System.IO.File]::WriteAllText(
        $HandshakeFile,
        ('RUNNER_SCRIPT_ENTER pid=' + $PID + ' time=' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff')),
        [System.Text.UTF8Encoding]::new($false)
    )
} catch {
}

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$script:Stage = 'BOOT'
$script:RunnerExitCode = 0

function Write-UpdateLog([string]$message, [string]$level = 'INFO') {
    $timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'
    $line = '[' + $timestamp + '] [' + $UpdateId + '] [' + $level + '] [ps pid=' + $PID + '] [' + $script:Stage + '] ' + $message
    foreach ($path in @($SummaryLog, $DetailLog) | Select-Object -Unique) {
        try {
            $parent = Split-Path -Parent $path
            if ($parent) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
            Add-Content -LiteralPath $path -Value $line -Encoding UTF8
        } catch {
            # Logging must never hide the original updater failure.
        }
    }
}

function Set-UpdateStage([string]$name) {
    $script:Stage = $name
    Write-UpdateLog ('STAGE_BEGIN ' + $name)
}

function Write-Block([string]$title, [object]$value) {
    Write-UpdateLog ('----- ' + $title + ' -----')
    (($value | Out-String -Width 4096).TrimEnd() -split "`r?`n") | ForEach-Object {
        if ($_ -ne '') { Write-UpdateLog ([string]$_) }
    }
    Write-UpdateLog ('----- END ' + $title + ' -----')
}

function Write-FileSnapshot([string]$label) {
    Write-UpdateLog ('FILE_SNAPSHOT_BEGIN ' + $label)
    $relativePaths = @(
        'main.py',
        'requirements.txt',
        'stop.bat',
        '1-install_deps.bat',
        '4-start.bat',
        'static\index.html',
        'static\app.js',
        'static\styles.css'
    )
    foreach ($relative in $relativePaths) {
        foreach ($root in @(@{Name='SOURCE';Path=$Source}, @{Name='TARGET';Path=$Target})) {
            $path = Join-Path $root.Path $relative
            if (Test-Path -LiteralPath $path -PathType Leaf) {
                try {
                    $item = Get-Item -LiteralPath $path
                    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
                    Write-UpdateLog ($root.Name + ' ' + $relative + ' size=' + $item.Length + ' modified=' + $item.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss.fff') + ' sha256=' + $hash)
                } catch {
                    Write-UpdateLog ($root.Name + ' ' + $relative + ' snapshot_error=' + $_.Exception.Message) 'WARN'
                }
            } else {
                Write-UpdateLog ($root.Name + ' ' + $relative + ' MISSING') 'WARN'
            }
        }
    }
    Write-UpdateLog ('FILE_SNAPSHOT_END ' + $label)
}

function Invoke-UpdateBatch([string]$path, [bool]$allowFailure = $false) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw '找不到脚本：' + $path
    }
    $fileName = [System.IO.Path]::GetFileName($path)
    $command = 'call "' + $path + '" < NUL'
    Write-UpdateLog ('BATCH_BEGIN file=' + $fileName + ' path=' + $path)
    Write-UpdateLog ('BATCH_COMMAND cmd.exe /d /s /c ' + $command)
    Push-Location $Target
    try {
        & $env:ComSpec /d /s /c $command 2>&1 | ForEach-Object {
            Write-UpdateLog ('[' + $fileName + '] ' + [string]$_)
        }
        $exitCode = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    Write-UpdateLog ('BATCH_END file=' + $fileName + ' exit_code=' + $exitCode)
    if ($exitCode -ne 0 -and -not $allowFailure) {
        throw ($fileName + ' 执行失败，退出码：' + $exitCode)
    }
    return $exitCode
}

try {
    Write-UpdateLog 'RUNNER_ENTER'
    try {
        $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    } catch {
        $identity = '<unknown>'
    }
    try {
        $parent = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $PID) | ForEach-Object { Get-CimInstance Win32_Process -Filter ('ProcessId=' + $_.ParentProcessId) }
        $parentText = if ($parent) { ' parent_pid=' + $parent.ProcessId + ' parent_name=' + $parent.Name + ' parent_command=' + $parent.CommandLine } else { ' parent=<unknown>' }
    } catch {
        $parentText = ' parent_lookup_error=' + $_.Exception.Message
    }
    Write-UpdateLog ('RUNNER_CONTEXT identity=' + $identity + ' cwd=' + (Get-Location).Path + ' powershell=' + $PSVersionTable.PSVersion.ToString() + $parentText)
    Write-UpdateLog ('RUNNER_ARGUMENTS Target=' + $Target + ' Source=' + $Source + ' SummaryLog=' + $SummaryLog + ' DetailLog=' + $DetailLog + ' HandshakeFile=' + $HandshakeFile)
    Write-UpdateLog 'RUNNER_HANDSHAKE_CONFIRMED'
    # Give the HTTP request enough time to return before the old server is stopped.
    Start-Sleep -Milliseconds 1200

    Set-UpdateStage 'PRECHECK'
    if (-not (Test-Path -LiteralPath $Source -PathType Container)) { throw '更新来源目录不存在：' + $Source }
    New-Item -ItemType Directory -Path $Target -Force | Out-Null
    Write-Block 'SOURCE_TOP_LEVEL' (Get-ChildItem -LiteralPath $Source -Force | Select-Object Name,Length,LastWriteTime,Attributes)
    Write-FileSnapshot 'BEFORE_COPY'

    Set-UpdateStage 'COPY'
    $robocopyArgs = @(
        $Source, $Target,
        '/E', '/COPY:DAT', '/DCOPY:DAT', '/R:2', '/W:1',
        '/IS', '/IT', '/IM', '/NFL', '/NDL', '/NP', '/NJH',
        '/XD', '.venv', 'updates', 'transfers',
        '/XF', 'apps.json', 'launch.log', 'update.log', 'exepilot_startup.log'
    )
    Write-UpdateLog ('ROBOCOPY_COMMAND robocopy.exe ' + (($robocopyArgs | ForEach-Object { '"' + $_ + '"' }) -join ' '))
    & robocopy.exe @robocopyArgs 2>&1 | ForEach-Object {
        Write-UpdateLog ('[robocopy] ' + [string]$_)
    }
    $robocopyExit = $LASTEXITCODE
    Write-UpdateLog ('ROBOCOPY_EXIT_CODE ' + $robocopyExit)
    if ($robocopyExit -ge 8) {
        throw '覆盖文件失败，Robocopy 退出码：' + $robocopyExit
    }
    Write-FileSnapshot 'AFTER_COPY'

    $env:EXEPILOT_NONINTERACTIVE = '1'

    Set-UpdateStage 'STOP'
    try {
        $task = Get-ScheduledTask -TaskName 'ExePilot' -ErrorAction SilentlyContinue | Select-Object TaskName,State,TaskPath
        $taskInfo = Get-ScheduledTaskInfo -TaskName 'ExePilot' -ErrorAction SilentlyContinue | Select-Object LastRunTime,LastTaskResult,NextRunTime,NumberOfMissedRuns
        Write-Block 'SCHEDULED_TASK_BEFORE_STOP' @($task, $taskInfo)
    } catch {
        Write-UpdateLog ('SCHEDULED_TASK_QUERY_FAILED ' + $_.Exception.Message) 'WARN'
    }
    try {
        $escapedTarget = [Regex]::Escape((Join-Path $Target 'main.py'))
        $matchingProcesses = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match $escapedTarget } | Select-Object ProcessId,ParentProcessId,SessionId,Name,ExecutablePath,CommandLine
        Write-Block 'EXEPILOT_PROCESSES_BEFORE_STOP' $matchingProcesses
    } catch {
        Write-UpdateLog ('PROCESS_QUERY_FAILED ' + $_.Exception.Message) 'WARN'
    }
    Write-UpdateLog 'STOP_SURVIVAL_MARKER_BEFORE_BATCH'
    $stopBat = Join-Path $Target 'stop.bat'
    $stopExit = Invoke-UpdateBatch $stopBat $true
    Write-UpdateLog 'STOP_SURVIVAL_MARKER_AFTER_BATCH'
    Write-UpdateLog ('STOP_BAT_RESULT exit_code=' + $stopExit)

    Set-UpdateStage 'WAIT_PORT_RELEASE'
    $deadline = (Get-Date).AddSeconds(20)
    $attempt = 0
    $listener = $null
    do {
        $attempt++
        $listener = Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $listener) {
            Write-UpdateLog ('PORT_RELEASED attempts=' + $attempt)
            break
        }
        Write-UpdateLog ('PORT_STILL_LISTENING attempt=' + $attempt + ' pid=' + $listener.OwningProcess) 'WARN'
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    if ($listener) {
        try {
            $owner = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $listener.OwningProcess) | Select-Object ProcessId,SessionId,Name,ExecutablePath,CommandLine
            Write-Block 'PORT_OWNER' $owner
        } catch {}
        throw ('停止服务失败，5201 仍由 PID ' + $listener.OwningProcess + ' 占用。')
    }

    Set-UpdateStage 'INSTALL_DEPENDENCIES'
    $installBat = Join-Path $Target '1-install_deps.bat'
    $installExit = Invoke-UpdateBatch $installBat $false
    Write-UpdateLog ('INSTALL_RESULT exit_code=' + $installExit)

    Set-UpdateStage 'START'
    $startBat = Join-Path $Target '4-start.bat'
    if (-not (Test-Path -LiteralPath $startBat -PathType Leaf)) {
        throw '找不到启动脚本：' + $startBat
    }
    $logDirectory = Split-Path -Parent $DetailLog
    New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
    $startStdout = Join-Path $logDirectory ('start-' + $UpdateId + '.stdout.log')
    $startStderr = Join-Path $logDirectory ('start-' + $UpdateId + '.stderr.log')
    $startCommand = 'call "' + $startBat + '" < NUL'
    Write-UpdateLog ('START_COMMAND cmd.exe /d /s /c ' + $startCommand)
    Write-UpdateLog ('START_REDIRECT stdout=' + $startStdout + ' stderr=' + $startStderr)
    $startProcess = Start-Process -FilePath $env:ComSpec -ArgumentList @('/d','/s','/c',$startCommand) -WorkingDirectory $Target -WindowStyle Hidden -RedirectStandardOutput $startStdout -RedirectStandardError $startStderr -PassThru
    Write-UpdateLog ('START_PROCESS_CREATED pid=' + $startProcess.Id)

    Set-UpdateStage 'VERIFY_START'
    $startDeadline = (Get-Date).AddSeconds(90)
    $verifyAttempt = 0
    $startedListener = $null
    do {
        $verifyAttempt++
        Start-Sleep -Seconds 2
        $startedListener = Get-NetTCPConnection -LocalPort 5201 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($startedListener) {
            Write-UpdateLog ('SERVICE_LISTENING attempt=' + $verifyAttempt + ' pid=' + $startedListener.OwningProcess)
            break
        }
        $startProcess.Refresh()
        Write-UpdateLog ('SERVICE_NOT_LISTENING attempt=' + $verifyAttempt + ' launcher_pid=' + $startProcess.Id + ' launcher_exited=' + $startProcess.HasExited) 'WARN'
        if ($startProcess.HasExited) {
            Write-UpdateLog ('START_PROCESS_EXITED exit_code=' + $startProcess.ExitCode) 'ERROR'
            if (Test-Path -LiteralPath $startStdout) { Write-Block 'START_STDOUT_TAIL' (Get-Content -LiteralPath $startStdout -Tail 120 -ErrorAction SilentlyContinue) }
            if (Test-Path -LiteralPath $startStderr) { Write-Block 'START_STDERR_TAIL' (Get-Content -LiteralPath $startStderr -Tail 120 -ErrorAction SilentlyContinue) }
            throw ('4-start.bat 已退出，退出码：' + $startProcess.ExitCode)
        }
    } while ((Get-Date) -lt $startDeadline)
    if (-not $startedListener) {
        if (Test-Path -LiteralPath $startStdout) { Write-Block 'START_STDOUT_TAIL' (Get-Content -LiteralPath $startStdout -Tail 120 -ErrorAction SilentlyContinue) }
        if (Test-Path -LiteralPath $startStderr) { Write-Block 'START_STDERR_TAIL' (Get-Content -LiteralPath $startStderr -Tail 120 -ErrorAction SilentlyContinue) }
        throw '等待 90 秒后，5201 端口仍未开始监听。'
    }

    Set-UpdateStage 'CLEANUP'
    try {
        $cleanupPath = Split-Path $Source -Parent
        Write-UpdateLog ('CLEANUP_PATH ' + $cleanupPath)
        Remove-Item -LiteralPath $cleanupPath -Recurse -Force -ErrorAction Stop
        Write-UpdateLog 'CLEANUP_COMPLETED'
    } catch {
        Write-UpdateLog ('CLEANUP_FAILED ' + $_.Exception.Message) 'WARN'
    }

    Set-UpdateStage 'SUCCESS'
    Write-UpdateLog 'UPDATE_COMPLETED_SUCCESSFULLY'
} catch {
    $script:RunnerExitCode = 1
    Write-UpdateLog ('UPDATE_FAILED exception_type=' + $_.Exception.GetType().FullName + ' message=' + $_.Exception.Message) 'ERROR'
    Write-UpdateLog ('UPDATE_FAILED position=' + $_.InvocationInfo.PositionMessage) 'ERROR'
    Write-UpdateLog ('UPDATE_FAILED script_stack=' + $_.ScriptStackTrace) 'ERROR'
    Write-UpdateLog ('UPDATE_FAILED full=' + ($_ | Out-String -Width 4096)) 'ERROR'
} finally {
    Write-UpdateLog ('RUNNER_EXIT exit_code=' + $script:RunnerExitCode + ' final_stage=' + $script:Stage)
}
exit $script:RunnerExitCode
'''
    runner_dir = target / "updates" / "runners"
    runner_dir.mkdir(parents=True, exist_ok=True)
    runner_path = runner_dir / f"update-runner-{update_id}.ps1"
    runner_path.write_text(script, encoding="utf-8-sig", newline="\r\n")
    digest = _sha256_file(runner_path)
    _append_update_log(
        target,
        update_id,
        f"RUNNER_SCRIPT_CREATED path={runner_path!s} size={runner_path.stat().st_size} sha256={digest}",
    )
    return runner_path


def _read_text_tail(path: Path, max_chars: int = 12000) -> str:
    try:
        if not path.exists():
            return "<missing>"
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        return text[-max_chars:] if len(text) > max_chars else text
    except Exception as exc:
        return f"<read failed: {exc!r}>"


def _cmd_set_line(name: str, value: Path | str) -> str:
    # CMD escapes embedded percent signs by doubling them. Paths are quoted by SET itself.
    text = str(value).replace("%", "%%").replace('"', '""')
    return f'set "{name}={text}"'


def _launch_detached_update_runner(target: Path, payload_root: Path, update_id: str) -> dict[str, Any]:
    """Launch the updater independently and leave diagnostics before PowerShell starts.

    The previous implementation directly created powershell.exe as a child of the
    ExePilot scheduled-task process. That made early startup failures difficult to
    distinguish and also risked the updater being terminated with the ExePilot task.

    This version uses a persistent CMD bootstrap plus Win32_Process.Create (CIM/WMI).
    The updater is therefore created by the Windows process provider rather than as a
    child in ExePilot's task process tree. Every layer writes a separate log.
    """
    log_dir = target / "updates" / "logs"
    runner_dir = target / "updates" / "runners"
    log_dir.mkdir(parents=True, exist_ok=True)
    runner_dir.mkdir(parents=True, exist_ok=True)

    summary_log = target / "update.log"
    detail_log = log_dir / f"update-{update_id}.log"
    bootstrap_log = log_dir / f"bootstrap-{update_id}.log"
    bootstrap_stdout = log_dir / f"runner-{update_id}.stdout.log"
    bootstrap_stderr = log_dir / f"runner-{update_id}.stderr.log"
    handshake_file = log_dir / f"runner-{update_id}.handshake.txt"
    helper_stdout = log_dir / f"launcher-{update_id}.stdout.log"
    helper_stderr = log_dir / f"launcher-{update_id}.stderr.log"

    # Pre-create every expected diagnostic file. Therefore, a missing file later is
    # itself meaningful and cannot be confused with an uncreated directory.
    for path in (
        detail_log,
        bootstrap_log,
        bootstrap_stdout,
        bootstrap_stderr,
        helper_stdout,
        helper_stderr,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)

    runner_path = _create_update_runner_script(target, update_id)

    powershell_path = Path(
        os.environ.get(
            "SystemRoot", r"C:\Windows"
        )
    ) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if not powershell_path.exists():
        discovered = shutil.which("powershell.exe")
        if not discovered:
            raise RuntimeError("找不到 Windows PowerShell powershell.exe。")
        powershell_path = Path(discovered)

    powershell_command = [
        str(powershell_path),
        "-NoLogo",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy", "Bypass",
        "-File", str(runner_path),
        "-Target", str(target),
        "-Source", str(payload_root),
        "-UpdateId", update_id,
        "-SummaryLog", str(summary_log),
        "-DetailLog", str(detail_log),
        "-HandshakeFile", str(handshake_file),
    ]
    powershell_command_line = subprocess.list2cmdline(powershell_command)

    bootstrap_path = runner_dir / f"update-bootstrap-{update_id}.cmd"
    bootstrap_lines = [
        "@echo off",
        "setlocal EnableExtensions DisableDelayedExpansion",
        _cmd_set_line("UPDATE_ID", update_id),
        _cmd_set_line("BOOT_LOG", bootstrap_log),
        _cmd_set_line("RUNNER_STDOUT", bootstrap_stdout),
        _cmd_set_line("RUNNER_STDERR", bootstrap_stderr),
        '>>"%BOOT_LOG%" echo [%date% %time%] BOOTSTRAP_ENTER update_id=%UPDATE_ID% pid-not-available',
        '>>"%BOOT_LOG%" echo [%date% %time%] CWD_BEFORE=%CD%',
        f'cd /d "{str(target).replace("%", "%%")}"',
        '>>"%BOOT_LOG%" echo [%date% %time%] CWD_AFTER=%CD%',
        '>>"%BOOT_LOG%" echo [%date% %time%] POWERSHELL_COMMAND_BEGIN',
        f'>>"%BOOT_LOG%" echo {powershell_command_line.replace("%", "%%")}',
        '>>"%BOOT_LOG%" echo [%date% %time%] POWERSHELL_COMMAND_END',
        f'{powershell_command_line} 1>>"%RUNNER_STDOUT%" 2>>"%RUNNER_STDERR%"',
        'set "RUNNER_EC=%ERRORLEVEL%"',
        '>>"%BOOT_LOG%" echo [%date% %time%] POWERSHELL_EXIT_CODE=%RUNNER_EC%',
        'exit /b %RUNNER_EC%',
    ]
    bootstrap_path.write_text("\r\n".join(bootstrap_lines) + "\r\n", encoding="utf-8", newline="")
    _append_update_log(
        target,
        update_id,
        f"BOOTSTRAP_CREATED path={bootstrap_path!s} size={bootstrap_path.stat().st_size} "
        f"sha256={_sha256_file(bootstrap_path)} bootstrap_log={bootstrap_log!s}",
    )

    cmd_path = Path(os.environ.get("ComSpec", r"C:\Windows\System32\cmd.exe"))
    if not cmd_path.exists():
        discovered_cmd = shutil.which("cmd.exe")
        if not discovered_cmd:
            raise RuntimeError("找不到 cmd.exe。")
        cmd_path = Path(discovered_cmd)

    updater_command = subprocess.list2cmdline([
        str(cmd_path), "/d", "/s", "/c", str(bootstrap_path)
    ])
    _append_update_log(
        target,
        update_id,
        "RUNNER_LAUNCH_REQUEST provider=Win32_Process.Create command=" + updater_command,
    )

    # Use the Windows process provider so the updater does not remain in the
    # ExePilot scheduled task's process tree. The helper itself runs synchronously
    # and its output is persisted before this API returns.
    helper_script = (
        "$ErrorActionPreference='Stop';"
        "$cmd=$env:EXEPILOT_UPDATE_RUNNER_COMMAND;"
        "$result=Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
        "-Arguments @{CommandLine=$cmd};"
        "$result | Select-Object ReturnValue,ProcessId | ConvertTo-Json -Compress"
    )
    helper_env = os.environ.copy()
    helper_env["EXEPILOT_UPDATE_RUNNER_COMMAND"] = updater_command
    helper_command = [
        str(powershell_path),
        "-NoLogo",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy", "Bypass",
        "-Command", helper_script,
    ]
    _append_update_log(
        target,
        update_id,
        "WMI_LAUNCH_HELPER_BEGIN command=" + subprocess.list2cmdline(helper_command),
    )
    helper_result = subprocess.run(
        helper_command,
        cwd=str(target),
        env=helper_env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0),
        check=False,
    )
    helper_stdout.write_text(helper_result.stdout or "", encoding="utf-8", errors="replace")
    helper_stderr.write_text(helper_result.stderr or "", encoding="utf-8", errors="replace")
    _append_update_log(
        target,
        update_id,
        f"WMI_LAUNCH_HELPER_END exit_code={helper_result.returncode} "
        f"stdout={helper_result.stdout.strip()!r} stderr={helper_result.stderr.strip()!r}",
        "INFO" if helper_result.returncode == 0 else "ERROR",
    )
    if helper_result.returncode != 0:
        raise RuntimeError(
            "创建独立更新进程失败：" + (helper_result.stderr.strip() or helper_result.stdout.strip() or f"exit={helper_result.returncode}")
        )

    try:
        launch_data = json.loads(helper_result.stdout.strip()) if helper_result.stdout.strip() else {}
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"无法解析 Win32_Process.Create 返回值：{helper_result.stdout!r}") from exc
    return_value = int(launch_data.get("ReturnValue", -1))
    runner_pid = int(launch_data.get("ProcessId", 0) or 0)
    _append_update_log(
        target,
        update_id,
        f"WMI_PROCESS_CREATED return_value={return_value} pid={runner_pid}",
        "INFO" if return_value == 0 and runner_pid > 0 else "ERROR",
    )
    if return_value != 0 or runner_pid <= 0:
        raise RuntimeError(f"Win32_Process.Create 失败，ReturnValue={return_value}，ProcessId={runner_pid}。")

    # Wait only for startup diagnostics, not for the update itself. The runner has a
    # short deliberate delay before stopping ExePilot, so this check can finish while
    # the HTTP request is still alive.
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        if handshake_file.exists() or bootstrap_log.stat().st_size > 0:
            break
        time.sleep(0.1)

    bootstrap_text = _read_text_tail(bootstrap_log, 5000)
    stderr_text = _read_text_tail(bootstrap_stderr, 5000)
    handshake_text = _read_text_tail(handshake_file, 1000) if handshake_file.exists() else "<missing>"
    _append_update_log(
        target,
        update_id,
        f"RUNNER_STARTUP_DIAGNOSTICS pid={runner_pid} handshake={handshake_text!r} "
        f"bootstrap_tail={bootstrap_text!r} stderr_tail={stderr_text!r}",
        "INFO" if handshake_file.exists() else "WARN",
    )

    return {
        "runner_path": runner_path,
        "bootstrap_path": bootstrap_path,
        "pid": runner_pid,
        "summary_log": summary_log,
        "detail_log": detail_log,
        "bootstrap_log": bootstrap_log,
        "bootstrap_stdout": bootstrap_stdout,
        "bootstrap_stderr": bootstrap_stderr,
        "handshake_file": handshake_file,
        "helper_stdout": helper_stdout,
        "helper_stderr": helper_stderr,
    }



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
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VK_TO_VSC_EX = 4


if os.name == "nt":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _shell32 = ctypes.WinDLL("shell32", use_last_error=True)

    _user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    _user32.SendInput.restype = wintypes.UINT
    _user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
    _user32.MapVirtualKeyW.restype = wintypes.UINT
    _user32.OpenClipboard.argtypes = (wintypes.HWND,)
    _user32.OpenClipboard.restype = wintypes.BOOL
    _user32.CloseClipboard.argtypes = ()
    _user32.CloseClipboard.restype = wintypes.BOOL
    _user32.EmptyClipboard.argtypes = ()
    _user32.EmptyClipboard.restype = wintypes.BOOL
    _user32.IsClipboardFormatAvailable.argtypes = (wintypes.UINT,)
    _user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    _user32.GetClipboardData.argtypes = (wintypes.UINT,)
    _user32.GetClipboardData.restype = wintypes.HANDLE
    _user32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
    _user32.SetClipboardData.restype = wintypes.HANDLE

    _kernel32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
    _kernel32.GlobalAlloc.restype = wintypes.HANDLE
    _kernel32.GlobalLock.argtypes = (wintypes.HANDLE,)
    _kernel32.GlobalLock.restype = wintypes.LPVOID
    _kernel32.GlobalUnlock.argtypes = (wintypes.HANDLE,)
    _kernel32.GlobalUnlock.restype = wintypes.BOOL
    _kernel32.GlobalFree.argtypes = (wintypes.HANDLE,)
    _kernel32.GlobalFree.restype = wintypes.HANDLE

    _shell32.DragQueryFileW.argtypes = (wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT)
    _shell32.DragQueryFileW.restype = wintypes.UINT
else:
    _user32 = None
    _kernel32 = None
    _shell32 = None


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


def _physical_keyboard_input(vk_code: int, *, key_up: bool = False, force_extended: bool = False) -> INPUT:
    """Build a physical-key SendInput event using scan codes.

    Scan-code injection behaves more like a real keyboard than virtual-key-only
    injection and is substantially more reliable for remote IMEs, Explorer
    shortcuts, Enter/Tab, and held Ctrl/Shift states.
    """
    if os.name != "nt" or _user32 is None:
        raise RuntimeError("远程键盘控制目前仅支持 Windows。")

    mapped = int(_user32.MapVirtualKeyW(vk_code, MAPVK_VK_TO_VSC_EX))
    if mapped:
        scan_code = mapped & 0xFF
        prefix = (mapped >> 8) & 0xFF
        flags = KEYEVENTF_SCANCODE
        if force_extended or prefix in {0xE0, 0xE1}:
            flags |= KEYEVENTF_EXTENDEDKEY
        if key_up:
            flags |= KEYEVENTF_KEYUP
        return _keyboard_input(scan=scan_code, flags=flags)

    # Fallback for unusual virtual keys that do not have a scan-code mapping.
    flags = KEYEVENTF_EXTENDEDKEY if force_extended else 0
    if key_up:
        flags |= KEYEVENTF_KEYUP
    return _keyboard_input(vk=vk_code, flags=flags)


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


def _perform_drag_action(
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
    duration_ms: int = 220,
) -> tuple[int, int, int, int]:
    """Hold the left mouse button and move from start to end.

    This supports Explorer rubber-band selection and also generic dragging of
    files, scrollbars, and windows. The complete gesture runs under the shared
    screen-input lock so keyboard modifiers such as Ctrl/Shift remain ordered.
    """
    if os.name != "nt":
        raise RuntimeError("远程拖拽目前仅支持 Windows。")

    start_screen_x, start_screen_y = _normalized_to_screen(start_x, start_y)
    end_screen_x, end_screen_y = _normalized_to_screen(end_x, end_y)
    duration_ms = max(80, min(1200, int(duration_ms)))

    distance = math.hypot(end_screen_x - start_screen_x, end_screen_y - start_screen_y)
    steps = max(8, min(48, round(distance / 24)))
    step_delay = max(0.004, duration_ms / 1000 / steps)
    button_is_down = False

    try:
        _send_inputs([
            _absolute_move_input(start_screen_x, start_screen_y),
            _mouse_input(MOUSEEVENTF_LEFTDOWN),
        ])
        button_is_down = True
        time.sleep(0.035)

        for step in range(1, steps + 1):
            ratio = step / steps
            current_x = round(start_screen_x + (end_screen_x - start_screen_x) * ratio)
            current_y = round(start_screen_y + (end_screen_y - start_screen_y) * ratio)
            _send_inputs([_absolute_move_input(current_x, current_y)])
            time.sleep(step_delay)

        time.sleep(0.025)
        _send_inputs([
            _absolute_move_input(end_screen_x, end_screen_y),
            _mouse_input(MOUSEEVENTF_LEFTUP),
        ])
        button_is_down = False
    finally:
        if button_is_down:
            # Never leave the remote left mouse button stuck down after errors.
            try:
                _send_inputs([_mouse_input(MOUSEEVENTF_LEFTUP)])
            except Exception:
                pass

    return start_screen_x, start_screen_y, end_screen_x, end_screen_y


def _detect_focused_text_input(screen_x: Optional[int] = None, screen_y: Optional[int] = None) -> Optional[bool]:
    """Best-effort detection of whether the remote click target is editable.

    The query checks both the currently focused UI Automation element and the
    element located at the click coordinates, then walks a few parents. This is
    more reliable for WPF/WinUI/Chromium than checking only FocusedElement.
    Detection failure is non-fatal and returns None (unknown).
    """
    if os.name != "nt":
        return False

    point_x = int(screen_x) if screen_x is not None else 0
    point_y = int(screen_y) if screen_y is not None else 0
    has_point = screen_x is not None and screen_y is not None

    ps_script = rf"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName WindowsBase

function Test-EditableElement($element) {{
    if ($null -eq $element) {{ return $false }}

    try {{
        if ($element.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit) {{
            return $true
        }}
    }} catch {{}}

    try {{
        $patternObject = $null
        if ($element.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$patternObject)) {{
            $valuePattern = [System.Windows.Automation.ValuePattern]$patternObject
            if (-not $valuePattern.Current.IsReadOnly -and $element.Current.IsKeyboardFocusable) {{
                return $true
            }}
        }}
    }} catch {{}}

    return $false
}}

$candidates = New-Object System.Collections.Generic.List[System.Object]
try {{
    $focused = [System.Windows.Automation.AutomationElement]::FocusedElement
    if ($null -ne $focused) {{ $candidates.Add($focused) }}
}} catch {{}}

if ({'$true' if has_point else '$false'}) {{
    try {{
        $point = New-Object System.Windows.Point({point_x}, {point_y})
        $atPoint = [System.Windows.Automation.AutomationElement]::FromPoint($point)
        if ($null -ne $atPoint) {{ $candidates.Add($atPoint) }}
    }} catch {{}}
}}

$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
foreach ($candidate in $candidates) {{
    $current = $candidate
    for ($i = 0; $i -lt 6 -and $null -ne $current; $i++) {{
        if (Test-EditableElement $current) {{
            Write-Output '1'
            exit 0
        }}
        try {{ $current = $walker.GetParent($current) }} catch {{ $current = $null }}
    }}
}}

Write-Output '0'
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
            timeout=5,
            creationflags=creationflags,
        )
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "UI Automation 查询失败").strip())
        lines = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]
        if not lines:
            return None
        return lines[-1] == "1"
    except Exception as exc:
        _log(f"TEXT_FOCUS_DETECT_FAILED x={screen_x!r} y={screen_y!r} error={exc!r}")
        return None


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
    _send_key_chord(vk_code)


VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LSHIFT = 0xA0
VK_RSHIFT = 0xA1
VK_LCONTROL = 0xA2
VK_RCONTROL = 0xA3
VK_LMENU = 0xA4
VK_RMENU = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

_EXTENDED_VK_CODES = {
    0x21, 0x22, 0x23, 0x24,  # PageUp, PageDown, End, Home
    0x25, 0x26, 0x27, 0x28,  # arrows
    0x2D, 0x2E,              # Insert, Delete
    VK_RCONTROL, VK_RMENU,
    VK_LWIN, VK_RWIN,
    0x6F,                    # Numpad divide
    0x90,                    # NumLock
}

_SPECIAL_CODE_TO_VK: dict[str, int] = {
    "Backspace": 0x08,
    "Tab": 0x09,
    "Enter": 0x0D,
    "NumpadEnter": 0x0D,
    "ShiftLeft": VK_LSHIFT,
    "ShiftRight": VK_RSHIFT,
    "ControlLeft": VK_LCONTROL,
    "ControlRight": VK_RCONTROL,
    "AltLeft": VK_LMENU,
    "AltRight": VK_RMENU,
    "Pause": 0x13,
    "CapsLock": 0x14,
    "Escape": 0x1B,
    "Space": 0x20,
    "PageUp": 0x21,
    "PageDown": 0x22,
    "End": 0x23,
    "Home": 0x24,
    "ArrowLeft": 0x25,
    "ArrowUp": 0x26,
    "ArrowRight": 0x27,
    "ArrowDown": 0x28,
    "PrintScreen": 0x2C,
    "Insert": 0x2D,
    "Delete": 0x2E,
    "MetaLeft": VK_LWIN,
    "MetaRight": VK_RWIN,
    "ContextMenu": 0x5D,
    "NumLock": 0x90,
    "ScrollLock": 0x91,
    "Semicolon": 0xBA,
    "Equal": 0xBB,
    "Comma": 0xBC,
    "Minus": 0xBD,
    "Period": 0xBE,
    "Slash": 0xBF,
    "Backquote": 0xC0,
    "BracketLeft": 0xDB,
    "Backslash": 0xDC,
    "BracketRight": 0xDD,
    "Quote": 0xDE,
}

_KEY_NAME_TO_VK: dict[str, int] = {
    "enter": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "backspace": 0x08,
    "tab": 0x09,
    "delete": 0x2E,
    "insert": 0x2D,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "arrowleft": 0x25,
    "arrow_left": 0x25,
    "arrowup": 0x26,
    "arrow_up": 0x26,
    "arrowright": 0x27,
    "arrow_right": 0x27,
    "arrowdown": 0x28,
    "arrow_down": 0x28,
    "space": 0x20,
}

_EXTENDED_CODES = {
    "ControlRight", "AltRight", "NumpadEnter", "NumpadDivide",
    "Insert", "Delete", "Home", "End", "PageUp", "PageDown",
    "ArrowLeft", "ArrowUp", "ArrowRight", "ArrowDown",
    "MetaLeft", "MetaRight", "ContextMenu", "PrintScreen", "NumLock",
}


def _resolve_virtual_key(code: str, key: str) -> int:
    code = (code or "").strip()
    key = (key or "").strip()

    if code.startswith("Key") and len(code) == 4 and code[3].isalpha():
        return ord(code[3].upper())
    if code.startswith("Digit") and len(code) == 6 and code[5].isdigit():
        return ord(code[5])
    if code.startswith("Numpad") and len(code) == 7 and code[6].isdigit():
        return 0x60 + int(code[6])
    if code.startswith("F") and code[1:].isdigit():
        number = int(code[1:])
        if 1 <= number <= 24:
            return 0x70 + number - 1
    if code in _SPECIAL_CODE_TO_VK:
        return _SPECIAL_CODE_TO_VK[code]

    lowered = key.lower()
    if lowered in _KEY_NAME_TO_VK:
        return _KEY_NAME_TO_VK[lowered]
    if len(key) == 1 and key.isascii() and key.isalnum():
        return ord(key.upper())

    raise ValueError(f"无法映射按键：key={key!r}, code={code!r}")


def _is_extended_key(code: str, vk_code: int) -> bool:
    return (code or "").strip() in _EXTENDED_CODES or vk_code in _EXTENDED_VK_CODES


def _key_identity(code: str, vk_code: int) -> str:
    normalized = (code or "").strip()
    return normalized or f"vk:{vk_code}"


def _send_key_state(vk_code: int, *, code: str = "", is_down: bool) -> None:
    extended = _is_extended_key(code, vk_code)
    _send_inputs([
        _physical_keyboard_input(vk_code, key_up=not is_down, force_extended=extended)
    ])

    identity = _key_identity(code, vk_code)
    with _remote_held_keys_lock:
        if is_down:
            _remote_held_keys[identity] = (vk_code, extended)
        else:
            _remote_held_keys.pop(identity, None)


def _release_all_remote_keys() -> int:
    """Release tracked keys plus all common modifiers to avoid stuck states."""
    with _remote_held_keys_lock:
        held = list(_remote_held_keys.values())
        _remote_held_keys.clear()

    # Always release all modifier variants, even if browser keyup was lost.
    release_candidates = held + [
        (VK_LSHIFT, False), (VK_RSHIFT, False),
        (VK_LCONTROL, False), (VK_RCONTROL, True),
        (VK_LMENU, False), (VK_RMENU, True),
        (VK_LWIN, True), (VK_RWIN, True),
    ]
    seen: set[tuple[int, bool]] = set()
    inputs: list[INPUT] = []
    for vk_code, extended in reversed(release_candidates):
        item = (vk_code, extended)
        if item in seen:
            continue
        seen.add(item)
        inputs.append(_physical_keyboard_input(vk_code, key_up=True, force_extended=extended))
    _send_inputs(inputs)
    return len(inputs)


def _send_key_chord(
    vk_code: int,
    *,
    code: str = "",
    ctrl: bool = False,
    alt: bool = False,
    shift: bool = False,
    meta: bool = False,
) -> None:
    """Send a complete shortcut using physical scan-code events.

    Modifiers, main key, and releases are sent in separate short batches. Some
    desktop applications and Explorer miss shortcuts when every event arrives
    in one zero-delay batch, even though Ctrl+A often still appears to work.
    """
    if os.name != "nt":
        raise RuntimeError("远程键盘控制目前仅支持 Windows。")

    modifiers: list[tuple[int, str]] = []
    if ctrl:
        modifiers.append((VK_LCONTROL, "ControlLeft"))
    if shift:
        modifiers.append((VK_LSHIFT, "ShiftLeft"))
    if alt:
        modifiers.append((VK_LMENU, "AltLeft"))
    if meta:
        modifiers.append((VK_LWIN, "MetaLeft"))

    if modifiers:
        _send_inputs([
            _physical_keyboard_input(vk, force_extended=_is_extended_key(mod_code, vk))
            for vk, mod_code in modifiers
        ])
        time.sleep(0.012)

    extended = _is_extended_key(code, vk_code)
    _send_inputs([
        _physical_keyboard_input(vk_code, force_extended=extended),
    ])
    time.sleep(0.008)
    _send_inputs([
        _physical_keyboard_input(vk_code, key_up=True, force_extended=extended),
    ])

    if modifiers:
        time.sleep(0.012)
        _send_inputs([
            _physical_keyboard_input(vk, key_up=True, force_extended=_is_extended_key(mod_code, vk))
            for vk, mod_code in reversed(modifiers)
        ])


CF_UNICODETEXT = 13
CF_HDROP = 15
GMEM_MOVEABLE = 0x0002
GMEM_ZEROINIT = 0x0040


class DROPFILES(ctypes.Structure):
    _fields_ = [
        ("pFiles", wintypes.DWORD),
        ("pt", wintypes.POINT),
        ("fNC", wintypes.BOOL),
        ("fWide", wintypes.BOOL),
    ]


@contextmanager
def _opened_clipboard():
    if os.name != "nt" or _user32 is None:
        raise RuntimeError("剪贴板功能目前仅支持 Windows。")

    opened = False
    for _ in range(20):
        if _user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.025)
    if not opened:
        error_code = ctypes.get_last_error()
        if error_code:
            raise ctypes.WinError(error_code)
        raise RuntimeError("Windows 剪贴板正被其他程序占用，请稍后重试。")

    try:
        yield
    finally:
        _user32.CloseClipboard()


def _read_clipboard_text_ctypes() -> str:
    if os.name != "nt" or _user32 is None or _kernel32 is None:
        raise RuntimeError("剪贴板功能目前仅支持 Windows。")

    with _clipboard_lock, _opened_clipboard():
        if not _user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
            return ""
        handle = _user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        pointer = _kernel32.GlobalLock(handle)
        if not pointer:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.wstring_at(pointer)
        finally:
            _kernel32.GlobalUnlock(handle)


def _write_clipboard_text_ctypes(text_value: str) -> None:
    if os.name != "nt" or _user32 is None or _kernel32 is None:
        raise RuntimeError("剪贴板功能目前仅支持 Windows。")

    payload = (text_value + "\0").encode("utf-16-le")
    with _clipboard_lock, _opened_clipboard():
        if not _user32.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error())
        handle = _kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, len(payload))
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        transferred = False
        try:
            pointer = _kernel32.GlobalLock(handle)
            if not pointer:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                ctypes.memmove(pointer, payload, len(payload))
            finally:
                _kernel32.GlobalUnlock(handle)
            if not _user32.SetClipboardData(CF_UNICODETEXT, handle):
                raise ctypes.WinError(ctypes.get_last_error())
            transferred = True
        finally:
            if not transferred:
                _kernel32.GlobalFree(handle)


def _read_clipboard_files_ctypes() -> list[Path]:
    if os.name != "nt" or _user32 is None or _shell32 is None:
        raise RuntimeError("文件剪贴板功能目前仅支持 Windows。")

    with _clipboard_lock, _opened_clipboard():
        if not _user32.IsClipboardFormatAvailable(CF_HDROP):
            return []
        handle = _user32.GetClipboardData(CF_HDROP)
        if not handle:
            return []
        count = int(_shell32.DragQueryFileW(handle, 0xFFFFFFFF, None, 0))
        paths: list[Path] = []
        for index in range(count):
            length = int(_shell32.DragQueryFileW(handle, index, None, 0))
            buffer = ctypes.create_unicode_buffer(length + 1)
            _shell32.DragQueryFileW(handle, index, buffer, len(buffer))
            paths.append(Path(buffer.value))
        return paths


def _write_clipboard_files_ctypes(paths: list[Path]) -> None:
    if os.name != "nt" or _user32 is None or _kernel32 is None:
        raise RuntimeError("文件剪贴板功能目前仅支持 Windows。")
    normalized = [Path(path).resolve() for path in paths]
    if not normalized:
        raise ValueError("没有可写入剪贴板的文件。")
    for path in normalized:
        if not path.exists():
            raise FileNotFoundError(f"文件不存在：{path}")

    path_payload = ("\0".join(str(path) for path in normalized) + "\0\0").encode("utf-16-le")
    drop_files = DROPFILES()
    drop_files.pFiles = ctypes.sizeof(DROPFILES)
    drop_files.pt = wintypes.POINT(0, 0)
    drop_files.fNC = False
    drop_files.fWide = True
    total_size = ctypes.sizeof(DROPFILES) + len(path_payload)

    with _clipboard_lock, _opened_clipboard():
        if not _user32.EmptyClipboard():
            raise ctypes.WinError(ctypes.get_last_error())
        handle = _kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, total_size)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        transferred = False
        try:
            pointer = _kernel32.GlobalLock(handle)
            if not pointer:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                ctypes.memmove(pointer, ctypes.byref(drop_files), ctypes.sizeof(DROPFILES))
                ctypes.memmove(pointer + ctypes.sizeof(DROPFILES), path_payload, len(path_payload))
            finally:
                _kernel32.GlobalUnlock(handle)
            if not _user32.SetClipboardData(CF_HDROP, handle):
                raise ctypes.WinError(ctypes.get_last_error())
            transferred = True
        finally:
            if not transferred:
                _kernel32.GlobalFree(handle)


def _run_clipboard_powershell(script: str, *, timeout: int = 12) -> str:
    # Run clipboard work in a dedicated STA PowerShell process. Windows Forms
    # performs the OLE/STA initialization Explorer clipboard formats expect.
    if os.name != "nt":
        raise RuntimeError("剪贴板功能目前仅支持 Windows。")
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-STA",
            "-ExecutionPolicy",
            "Bypass",
            "-EncodedCommand",
            encoded,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
        creationflags=creationflags,
    )
    if result.returncode != 0:
        error = (result.stderr or result.stdout or "PowerShell 剪贴板操作失败").strip()
        raise RuntimeError(error)
    return (result.stdout or "").strip()


def _powershell_retry_body(operation: str) -> str:
    return rf'''Add-Type -AssemblyName System.Windows.Forms
$lastError = $null
for ($i = 0; $i -lt 25; $i++) {{
    try {{
        {operation}
        exit 0
    }} catch {{
        $lastError = $_
        Start-Sleep -Milliseconds 40
    }}
}}
throw $lastError
'''


def _read_clipboard_text_sta() -> str:
    script = _powershell_retry_body(r'''
$text = [System.Windows.Forms.Clipboard]::GetText([System.Windows.Forms.TextDataFormat]::UnicodeText)
$bytes = [System.Text.Encoding]::UTF8.GetBytes($text)
[Console]::Out.Write([Convert]::ToBase64String($bytes))
''')
    output = _run_clipboard_powershell(script)
    if not output:
        return ""
    return base64.b64decode(output).decode("utf-8")


def _write_clipboard_text_sta(text_value: str) -> None:
    payload = base64.b64encode(text_value.encode("utf-8")).decode("ascii")
    operation = rf'''
$text = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{payload}'))
[System.Windows.Forms.Clipboard]::SetText($text, [System.Windows.Forms.TextDataFormat]::UnicodeText)
'''
    _run_clipboard_powershell(_powershell_retry_body(operation))


def _read_clipboard_files_sta() -> list[Path]:
    script = _powershell_retry_body(r'''
$items = New-Object System.Collections.Generic.List[string]
foreach ($item in [System.Windows.Forms.Clipboard]::GetFileDropList()) {
    $items.Add([string]$item)
}
$joined = [string]::Join([char]0, $items)
$bytes = [System.Text.Encoding]::UTF8.GetBytes($joined)
[Console]::Out.Write([Convert]::ToBase64String($bytes))
''')
    output = _run_clipboard_powershell(script)
    if not output:
        return []
    decoded = base64.b64decode(output).decode("utf-8")
    return [Path(item) for item in decoded.split("\0") if item]


def _write_clipboard_files_sta(paths: list[Path]) -> None:
    normalized = [str(Path(path).resolve()) for path in paths]
    if not normalized:
        raise ValueError("没有可写入剪贴板的文件。")
    for path_text in normalized:
        if not Path(path_text).exists():
            raise FileNotFoundError(f"文件不存在：{path_text}")

    payload = base64.b64encode(json.dumps(normalized, ensure_ascii=False).encode("utf-8")).decode("ascii")
    operation = rf'''
$json = [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{payload}'))
$paths = ConvertFrom-Json -InputObject $json
$list = New-Object System.Collections.Specialized.StringCollection
foreach ($path in @($paths)) {{
    [void]$list.Add([string]$path)
}}
[System.Windows.Forms.Clipboard]::SetFileDropList($list)
'''
    _run_clipboard_powershell(_powershell_retry_body(operation), timeout=20)


def _read_clipboard_text() -> str:
    try:
        return _read_clipboard_text_sta()
    except Exception as primary:
        _log(f"CLIPBOARD_TEXT_READ_STA_FAILED error={primary!r}; falling back to ctypes")
        return _read_clipboard_text_ctypes()


def _write_clipboard_text(text_value: str) -> None:
    try:
        _write_clipboard_text_sta(text_value)
    except Exception as primary:
        _log(f"CLIPBOARD_TEXT_WRITE_STA_FAILED error={primary!r}; falling back to ctypes")
        _write_clipboard_text_ctypes(text_value)


def _read_clipboard_files() -> list[Path]:
    try:
        return _read_clipboard_files_sta()
    except Exception as primary:
        _log(f"CLIPBOARD_FILES_READ_STA_FAILED error={primary!r}; falling back to ctypes")
        return _read_clipboard_files_ctypes()


def _write_clipboard_files(paths: list[Path]) -> None:
    try:
        _write_clipboard_files_sta(paths)
    except Exception as primary:
        _log(f"CLIPBOARD_FILES_WRITE_STA_FAILED error={primary!r}; falling back to ctypes")
        _write_clipboard_files_ctypes(paths)


def _paste_text_via_clipboard(text_value: str) -> None:
    if not text_value:
        raise ValueError("文本不能为空。")
    _release_all_remote_keys()
    _write_clipboard_text(text_value)
    time.sleep(0.12)
    _send_key_chord(ord("V"), code="KeyV", ctrl=True)


def _paste_files_from_clipboard() -> None:
    _release_all_remote_keys()
    time.sleep(0.08)
    _send_key_chord(ord("V"), code="KeyV", ctrl=True)


def _safe_upload_name(filename: str, fallback_index: int) -> str:
    candidate = Path(filename or "").name.strip()
    if not candidate or candidate in {".", ".."}:
        candidate = f"file-{fallback_index}"
    candidate = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", candidate)
    return candidate[:180] or f"file-{fallback_index}"


def _unique_path(directory: Path, filename: str) -> Path:
    target = directory / filename
    if not target.exists():
        return target
    stem = target.stem
    suffix = target.suffix
    for index in range(1, 10_000):
        candidate = directory / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError("无法生成唯一文件名。")


def _zip_clipboard_paths(paths: list[Path]) -> Path:
    TRANSFER_ROOT.mkdir(parents=True, exist_ok=True)
    zip_path = TRANSFER_ROOT / f"remote-clipboard-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        used_roots: set[str] = set()
        for index, source in enumerate(paths, start=1):
            source = source.resolve()
            root_name = source.name or f"item-{index}"
            if root_name.lower() in used_roots:
                root_name = f"{index}-{root_name}"
            used_roots.add(root_name.lower())
            if source.is_dir():
                for child in source.rglob("*"):
                    if child.is_file():
                        archive.write(child, Path(root_name) / child.relative_to(source))
            elif source.is_file():
                archive.write(source, root_name)
    return zip_path



class ExePilotH264Encoder(AiortcH264Encoder):
    """aiortc H.264 encoder configured for 1080p / 15 FPS / 6 Mbps / Level 4.0.

    aiortc 1.14 defaults to 1 Mbps and H.264 Level 3.1.  This subclass keeps
    aiortc's RTP packetisation logic, but configures libx264 with the values
    required by ExePilot.  Receiver REMB feedback may lower the encoder target
    when the network cannot sustain 6 Mbps, but it cannot raise it above the
    configured 6 Mbps target.
    """

    def __init__(self) -> None:
        super().__init__()
        self._exepilot_target_bitrate = WEBRTC_TARGET_BITRATE

    @property
    def target_bitrate(self) -> int:
        return self._exepilot_target_bitrate

    @target_bitrate.setter
    def target_bitrate(self, bitrate: int) -> None:
        # RTCP REMB is advisory. Allow graceful downshift on a poor link, while
        # keeping 6 Mbps as the configured ceiling / initial target.
        value = int(bitrate)
        self._exepilot_target_bitrate = max(
            WEBRTC_MIN_BITRATE,
            min(value, WEBRTC_TARGET_BITRATE),
        )

    def _encode_frame(self, frame: av.VideoFrame, force_keyframe: bool):
        if self.codec and (
            frame.width != self.codec.width
            or frame.height != self.codec.height
            or abs(self.target_bitrate - self.codec.bit_rate)
            / max(1, self.codec.bit_rate)
            > 0.1
        ):
            self.buffer_data = b""
            self.buffer_pts = None
            self.codec = None

        if force_keyframe:
            frame.pict_type = av.video.frame.PictureType.I
        else:
            frame.pict_type = av.video.frame.PictureType.NONE

        if self.codec is None:
            codec = av.CodecContext.create("libx264", "w")
            codec.width = frame.width
            codec.height = frame.height
            codec.bit_rate = self.target_bitrate
            codec.pix_fmt = "yuv420p"
            codec.framerate = Fraction(WEBRTC_FPS, 1)
            codec.time_base = Fraction(1, WEBRTC_FPS)
            codec.options = {
                "level": WEBRTC_H264_LEVEL_OPTION,
                "preset": "veryfast",
                "tune": "zerolatency",
            }
            codec.profile = "Baseline"
            self.codec = codec

        data_to_send = b""
        for packet in self.codec.encode(frame):
            data_to_send += bytes(packet)

        if data_to_send:
            yield from self._split_bitstream(data_to_send)


def _configure_aiortc_h264() -> None:
    """Install the custom encoder and advertise H.264 Level 4.0.

    aiortc's codec-compatibility check compares H.264 profile and
    packetization mode, but deliberately allows asymmetric levels. Updating
    the registered H.264 capability here makes both getCapabilities() and the
    generated SDP answer advertise level_idc 0x28 (Level 4.0).
    """
    aiortc_codecs.H264Encoder = ExePilotH264Encoder

    for codec in aiortc_codecs.CODECS.get("video", []):
        if codec.mimeType.lower() != "video/h264":
            continue
        profile_level_id = str(codec.parameters.get("profile-level-id", "42e01f"))
        if len(profile_level_id) == 6:
            codec.parameters["profile-level-id"] = profile_level_id[:4] + WEBRTC_H264_LEVEL_IDC
        codec.parameters["level-asymmetry-allowed"] = "1"


_configure_aiortc_h264()


class DesktopVideoTrack(VideoStreamTrack):
    """Continuously capture the Windows virtual desktop for WebRTC delivery."""

    kind = "video"

    def __init__(self, fps: int = WEBRTC_FPS, max_width: int = WEBRTC_MAX_WIDTH) -> None:
        super().__init__()
        self.fps = max(5, min(30, int(fps)))
        self.max_width = max(640, min(1920, int(max_width)))
        self._frame_interval = 1.0 / self.fps
        self._timestamp_step = max(1, round(VIDEO_CLOCK_RATE / self.fps))
        self._timestamp = 0
        self._next_frame_at: Optional[float] = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="exepilot-capture")
        self._mss = None
        self._mss_disabled = False
        self.capture_method = "initializing"
        self._last_error_log_at = 0.0

    def _capture_frame(self) -> VideoFrame:
        errors: list[str] = []

        if mss_factory is not None and not self._mss_disabled:
            try:
                if self._mss is None:
                    self._mss = mss_factory()
                monitor = self._mss.monitors[0]
                shot = self._mss.grab(monitor)
                # MSS exposes BGRA pixels through the numpy array protocol.
                pixels = np.array(shot, dtype=np.uint8, copy=True)
                frame = VideoFrame.from_ndarray(pixels, format="bgra")
                self.capture_method = "mss"
                return self._resize_frame(frame)
            except Exception as exc:
                errors.append(f"MSS: {exc!r}")
                self._mss_disabled = True
                try:
                    if self._mss is not None:
                        self._mss.close()
                except Exception:
                    pass
                self._mss = None

        try:
            image = ImageGrab.grab(all_screens=True).convert("RGB")
            pixels = np.array(image, dtype=np.uint8, copy=True)
            frame = VideoFrame.from_ndarray(pixels, format="rgb24")
            self.capture_method = "pillow"
            return self._resize_frame(frame)
        except Exception as exc:
            errors.append(f"Pillow ImageGrab: {exc!r}")

        raise RuntimeError("；".join(errors) or "没有可用的屏幕捕获后端")

    def _resize_frame(self, frame: VideoFrame) -> VideoFrame:
        source_width = frame.width
        source_height = frame.height
        if source_width <= 0 or source_height <= 0:
            raise RuntimeError("捕获到无效的屏幕尺寸")

        target_width = min(source_width, self.max_width)
        target_width = max(2, target_width - (target_width % 2))
        target_height = max(2, round(source_height * target_width / source_width))
        target_height -= target_height % 2

        # H.264 Level 4.0 allows up to 8192 macroblocks per frame. A
        # 1920x1080 frame occupies 120x68 = 8160 macroblocks.
        max_macroblocks = 8192
        while math.ceil(target_width / 16) * math.ceil(target_height / 16) > max_macroblocks:
            scale = math.sqrt(
                max_macroblocks
                / (math.ceil(target_width / 16) * math.ceil(target_height / 16))
            ) * 0.99
            target_width = max(2, int(target_width * scale))
            target_width -= target_width % 2
            target_height = max(2, round(source_height * target_width / source_width))
            target_height -= target_height % 2

        # Reformat through FFmpeg's swscale implementation. yuv420p is the
        # pixel format expected by the H.264 encoder and avoids extra copies.
        return frame.reformat(
            width=target_width,
            height=target_height,
            format="yuv420p",
        )

    def _close_capture(self) -> None:
        try:
            if self._mss is not None:
                self._mss.close()
        finally:
            self._mss = None

    async def recv(self) -> VideoFrame:
        if self.readyState != "live":
            from aiortc.mediastreams import MediaStreamError
            raise MediaStreamError

        now = time.monotonic()
        if self._next_frame_at is None:
            self._next_frame_at = now
        delay = self._next_frame_at - now
        if delay > 0:
            await asyncio.sleep(delay)
        now = time.monotonic()
        self._next_frame_at = max(self._next_frame_at + self._frame_interval, now)

        loop = asyncio.get_running_loop()
        try:
            frame = await loop.run_in_executor(self._executor, self._capture_frame)
        except Exception as exc:
            # Keep the WebRTC session alive with a black frame and retry on the
            # next frame. Throttle the log to avoid writing dozens of lines/sec.
            if now - self._last_error_log_at >= 5.0:
                self._last_error_log_at = now
                session_id = _get_process_session_id(os.getpid())
                _log(
                    f"WEBRTC_CAPTURE_FAILED server_session={session_id!r} error={exc!r}"
                )
            frame = VideoFrame(width=1920, height=1080, format="yuv420p")
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            self.capture_method = "error"

        frame.pts = self._timestamp
        frame.time_base = VIDEO_TIME_BASE
        self._timestamp += self._timestamp_step
        return frame

    def stop(self) -> None:
        if self.readyState == "ended":
            return
        super().stop()
        try:
            self._executor.submit(self._close_capture)
        except Exception:
            pass
        self._executor.shutdown(wait=False)



class DesktopAudioTrack(AudioStreamTrack):
    """Capture the default Windows playback device through WASAPI loopback.

    WebRTC audio is emitted as 48 kHz stereo PCM frames and aiortc encodes it
    as Opus.  The capture stream is opened lazily on the executor thread so
    PortAudio / WASAPI never blocks FastAPI's event loop.
    """

    kind = "audio"

    def __init__(self) -> None:
        super().__init__()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="exepilot-audio")
        self._pa = None
        self._stream = None
        self._device_name = "initializing"
        self._source_rate = AUDIO_SAMPLE_RATE
        self._source_channels = AUDIO_CHANNELS
        self._source_frames = AUDIO_SAMPLES_PER_FRAME
        self._timestamp = 0
        self._last_error_log_at = 0.0
        self._next_reopen_at = 0.0

    @property
    def device_name(self) -> str:
        return self._device_name

    def _find_default_loopback_device(self, pa: Any) -> dict[str, Any]:
        # Prefer the helper provided by PyAudioWPatch when available.
        helper = getattr(pa, "get_default_wasapi_loopback", None)
        if callable(helper):
            device = helper()
            if device:
                return dict(device)

        wasapi_info = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
        speakers = dict(pa.get_device_info_by_index(wasapi_info["defaultOutputDevice"]))
        if speakers.get("isLoopbackDevice"):
            return speakers

        speaker_name = str(speakers.get("name", ""))
        for loopback in pa.get_loopback_device_info_generator():
            item = dict(loopback)
            if speaker_name and speaker_name in str(item.get("name", "")):
                return item

        raise RuntimeError(
            "没有找到默认扬声器对应的 WASAPI Loopback 设备；"
            "可运行 `.venv\\Scripts\\python.exe -m pyaudiowpatch` 查看设备。"
        )

    def _open_capture(self) -> None:
        if pyaudio is None:
            raise RuntimeError(f"PyAudioWPatch 未安装或加载失败：{_pyaudio_import_error!r}")

        self._close_capture()
        pa = pyaudio.PyAudio()
        try:
            device = self._find_default_loopback_device(pa)
            source_rate = max(8000, int(round(float(device.get("defaultSampleRate", AUDIO_SAMPLE_RATE)))))
            source_channels = max(1, min(AUDIO_CHANNELS, int(device.get("maxInputChannels") or AUDIO_CHANNELS)))
            source_frames = max(1, round(source_rate * AUDIO_PTIME_MS / 1000))

            stream = pa.open(
                format=pyaudio.paInt16,
                channels=source_channels,
                rate=source_rate,
                frames_per_buffer=source_frames,
                input=True,
                input_device_index=int(device["index"]),
            )
        except Exception:
            pa.terminate()
            raise

        self._pa = pa
        self._stream = stream
        self._source_rate = source_rate
        self._source_channels = source_channels
        self._source_frames = source_frames
        self._device_name = str(device.get("name") or "WASAPI Loopback")
        _log(
            f"WEBRTC_AUDIO_OPEN device={self._device_name!r} "
            f"source_rate={source_rate} source_channels={source_channels}"
        )

    @staticmethod
    def _resample_to_webrtc(samples: np.ndarray) -> np.ndarray:
        """Return exactly 20 ms of 48 kHz stereo samples as planar int16."""
        if samples.ndim != 2 or samples.shape[0] == 0:
            return np.zeros((AUDIO_CHANNELS, AUDIO_SAMPLES_PER_FRAME), dtype=np.int16)

        if samples.shape[1] == 1:
            samples = np.repeat(samples, AUDIO_CHANNELS, axis=1)
        elif samples.shape[1] > AUDIO_CHANNELS:
            samples = samples[:, :AUDIO_CHANNELS]

        source_count = samples.shape[0]
        if source_count == AUDIO_SAMPLES_PER_FRAME:
            return np.ascontiguousarray(samples.T, dtype=np.int16)

        source_x = np.linspace(0.0, 1.0, source_count, endpoint=False)
        target_x = np.linspace(0.0, 1.0, AUDIO_SAMPLES_PER_FRAME, endpoint=False)
        channels = [
            np.interp(target_x, source_x, samples[:, channel]).round().clip(-32768, 32767)
            for channel in range(AUDIO_CHANNELS)
        ]
        return np.ascontiguousarray(np.vstack(channels), dtype=np.int16)

    def _read_audio_frame(self) -> AudioFrame:
        if self._stream is None:
            self._open_capture()

        raw = self._stream.read(self._source_frames, exception_on_overflow=False)
        interleaved = np.frombuffer(raw, dtype=np.int16)
        expected = self._source_frames * self._source_channels
        if interleaved.size < expected:
            interleaved = np.pad(interleaved, (0, expected - interleaved.size))
        elif interleaved.size > expected:
            interleaved = interleaved[:expected]
        samples = interleaved.reshape(self._source_frames, self._source_channels)
        planar = self._resample_to_webrtc(samples)

        frame = AudioFrame.from_ndarray(planar, format="s16p", layout="stereo")
        frame.sample_rate = AUDIO_SAMPLE_RATE
        return frame

    @staticmethod
    def _silence_frame() -> AudioFrame:
        planar = np.zeros((AUDIO_CHANNELS, AUDIO_SAMPLES_PER_FRAME), dtype=np.int16)
        frame = AudioFrame.from_ndarray(planar, format="s16p", layout="stereo")
        frame.sample_rate = AUDIO_SAMPLE_RATE
        return frame

    def _close_capture(self) -> None:
        stream, pa = self._stream, self._pa
        self._stream = None
        self._pa = None
        if stream is not None:
            try:
                stream.stop_stream()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
        if pa is not None:
            try:
                pa.terminate()
            except Exception:
                pass

    def _read_or_silence(self) -> AudioFrame:
        now = time.monotonic()
        try:
            if self._stream is None and now < self._next_reopen_at:
                time.sleep(AUDIO_PTIME_MS / 1000)
                return self._silence_frame()
            return self._read_audio_frame()
        except Exception as exc:
            self._close_capture()
            self._next_reopen_at = now + 2.0
            if now - self._last_error_log_at >= 5.0:
                self._last_error_log_at = now
                _log(
                    f"WEBRTC_AUDIO_FAILED session={_get_process_session_id(os.getpid())!r} "
                    f"error={exc!r}"
                )
            time.sleep(AUDIO_PTIME_MS / 1000)
            return self._silence_frame()

    async def recv(self) -> AudioFrame:
        if self.readyState != "live":
            from aiortc.mediastreams import MediaStreamError
            raise MediaStreamError

        loop = asyncio.get_running_loop()
        frame = await loop.run_in_executor(self._executor, self._read_or_silence)
        frame.pts = self._timestamp
        frame.time_base = AUDIO_TIME_BASE
        self._timestamp += AUDIO_SAMPLES_PER_FRAME
        return frame

    def stop(self) -> None:
        if self.readyState == "ended":
            return
        super().stop()
        try:
            self._executor.submit(self._close_capture)
        except Exception:
            pass
        self._executor.shutdown(wait=False)


def _opus_capabilities() -> list[Any]:
    return [
        codec
        for codec in RTCRtpSender.getCapabilities("audio").codecs
        if codec.mimeType.lower() == "audio/opus"
    ]

def _h264_capabilities() -> list[Any]:
    return [
        codec
        for codec in RTCRtpSender.getCapabilities("video").codecs
        if codec.mimeType.lower() == "video/h264"
    ]


@app.post("/api/webrtc/offer")
async def webrtc_offer(req: WebRTCOfferRequest) -> JSONResponse:
    """Exchange a one-shot SDP offer/answer and stream the desktop as H.264."""
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="WebRTC 屏幕推流目前仅支持 Windows。")

    h264_codecs = _h264_capabilities()
    if not h264_codecs:
        raise HTTPException(
            status_code=500,
            detail="当前 aiortc / PyAV 环境没有可用的 H.264 编码器。",
        )
    opus_codecs = _opus_capabilities()
    if not opus_codecs:
        raise HTTPException(
            status_code=500,
            detail="当前 aiortc / PyAV 环境没有可用的 Opus 音频编码器。",
        )
    if pyaudio is None:
        raise HTTPException(
            status_code=500,
            detail=f"PyAudioWPatch 未安装或加载失败：{_pyaudio_import_error!r}",
        )

    pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
    connection_id = uuid.uuid4().hex
    _peer_connections.add(pc)
    _peer_connections_by_id[connection_id] = pc
    video_track = DesktopVideoTrack()
    audio_track = DesktopAudioTrack()

    @pc.on("connectionstatechange")
    async def on_connectionstatechange() -> None:
        state = pc.connectionState
        _log(f"WEBRTC_STATE state={state!r} pc={id(pc)}")
        if state in {"failed", "closed"}:
            await pc.close()
            _peer_connections.discard(pc)
            _peer_connections_by_id.pop(connection_id, None)
        elif state == "disconnected":
            await asyncio.sleep(10)
            if pc.connectionState == "disconnected":
                await pc.close()
                _peer_connections.discard(pc)
                _peer_connections_by_id.pop(connection_id, None)

    try:
        offer = RTCSessionDescription(sdp=req.sdp, type=req.type)
        await pc.setRemoteDescription(offer)
        video_sender = pc.addTrack(video_track)
        audio_sender = pc.addTrack(audio_track)

        video_transceiver = next(
            (item for item in pc.getTransceivers() if item.sender is video_sender),
            None,
        )
        audio_transceiver = next(
            (item for item in pc.getTransceivers() if item.sender is audio_sender),
            None,
        )
        if video_transceiver is None:
            raise RuntimeError("无法创建 WebRTC 视频发送通道。")
        if audio_transceiver is None:
            raise RuntimeError("无法创建 WebRTC 音频发送通道。")
        # Force H.264 for desktop video and Opus for loopback audio.
        video_transceiver.setCodecPreferences(h264_codecs)
        audio_transceiver.setCodecPreferences(opus_codecs)

        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        if pc.localDescription is None:
            raise RuntimeError("WebRTC 未生成本地 SDP answer。")

        _log(
            f"WEBRTC_OFFER_OK pc={id(pc)} fps={WEBRTC_FPS} "
            f"max_width={WEBRTC_MAX_WIDTH} target_bitrate={WEBRTC_TARGET_BITRATE} "
            f"h264_level={WEBRTC_H264_LEVEL!r} audio='Opus/WASAPI-loopback' "
            f"session={_get_process_session_id(os.getpid())!r}"
        )
        return JSONResponse(
            content={
                "sdp": pc.localDescription.sdp,
                "type": pc.localDescription.type,
                "connection_id": connection_id,
                "codec": "H.264",
                "fps": WEBRTC_FPS,
                "max_width": WEBRTC_MAX_WIDTH,
                "target_bitrate": WEBRTC_TARGET_BITRATE,
                "h264_level": WEBRTC_H264_LEVEL,
                "audio_codec": "Opus",
                "audio_sample_rate": AUDIO_SAMPLE_RATE,
                "audio_channels": AUDIO_CHANNELS,
            },
            headers={"Cache-Control": "no-store"},
        )
    except Exception as exc:
        video_track.stop()
        audio_track.stop()
        await pc.close()
        _peer_connections.discard(pc)
        _peer_connections_by_id.pop(connection_id, None)
        _log(f"WEBRTC_OFFER_FAILED error={exc!r}")
        raise HTTPException(status_code=500, detail=f"WebRTC 建连失败：{exc}") from exc


@app.post("/api/webrtc/disconnect/{connection_id}")
async def webrtc_disconnect(connection_id: str) -> JSONResponse:
    """Close one browser peer only; ExePilot and other clients keep running."""
    pc = _peer_connections_by_id.pop(connection_id, None)
    if pc is None:
        return JSONResponse(content={"ok": True, "closed": False})

    _peer_connections.discard(pc)
    await pc.close()
    _log(f"WEBRTC_CLIENT_DISCONNECT connection_id={connection_id!r} pc={id(pc)}")
    return JSONResponse(content={"ok": True, "closed": True})


@app.on_event("shutdown")
async def close_webrtc_connections() -> None:
    peers = list(_peer_connections)
    _peer_connections.clear()
    _peer_connections_by_id.clear()
    if peers:
        await asyncio.gather(*(pc.close() for pc in peers), return_exceptions=True)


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
        "instance_id": SERVER_INSTANCE_ID,
        "started_at": SERVER_STARTED_AT,
        "pid": os.getpid(),
    }


def _normalize_remote_text_path(path_text: str) -> Path:
    value = (path_text or "").strip().strip('"')
    if not value:
        raise HTTPException(status_code=400, detail="远程文件路径不能为空。")
    if "\x00" in value:
        raise HTTPException(status_code=400, detail="远程文件路径包含非法空字符。")

    expanded = os.path.expandvars(os.path.expanduser(value))
    path = Path(expanded)
    if not path.is_absolute():
        raise HTTPException(status_code=400, detail="请输入远程服务器上的绝对路径，例如 D:\\Data\\config.txt。")
    return path


def _detect_newline(text: str) -> str:
    crlf = text.count("\r\n")
    without_crlf = text.replace("\r\n", "")
    lf = without_crlf.count("\n")
    cr = without_crlf.count("\r")
    kinds = sum(value > 0 for value in (crlf, lf, cr))
    if kinds > 1:
        return "mixed"
    if crlf:
        return "crlf"
    if lf:
        return "lf"
    if cr:
        return "cr"
    return "crlf" if os.name == "nt" else "lf"


def _decode_remote_text(payload: bytes) -> tuple[str, str]:
    if payload.startswith(codecs.BOM_UTF8):
        return payload.decode("utf-8-sig"), "utf-8-sig"
    if payload.startswith(codecs.BOM_UTF16_LE):
        return payload[len(codecs.BOM_UTF16_LE):].decode("utf-16-le"), "utf-16-le-bom"
    if payload.startswith(codecs.BOM_UTF16_BE):
        return payload[len(codecs.BOM_UTF16_BE):].decode("utf-16-be"), "utf-16-be-bom"

    candidates: list[str] = ["utf-8", "gb18030"]
    preferred = locale.getpreferredencoding(False) or ""
    if preferred and preferred.lower() not in {item.lower() for item in candidates}:
        candidates.append(preferred)

    for encoding in candidates:
        try:
            text = payload.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
        # A text file without a UTF-16 BOM should not contain many NUL bytes.
        if text.count("\x00") > max(2, len(text) // 100):
            continue
        return text, encoding.lower()

    raise HTTPException(
        status_code=415,
        detail="无法识别文本编码，或该文件可能是二进制文件。目前支持 UTF-8、UTF-8 BOM、UTF-16 BOM 和 GB18030。",
    )


def _apply_remote_text_newline(text: str, newline: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if newline == "crlf":
        return normalized.replace("\n", "\r\n")
    if newline == "cr":
        return normalized.replace("\n", "\r")
    # "mixed" cannot be reconstructed after browser textarea normalization.
    return normalized


def _encode_remote_text(text: str, encoding: str, newline: str) -> bytes:
    value = _apply_remote_text_newline(text, newline)
    normalized_encoding = (encoding or "utf-8").strip().lower()
    try:
        if normalized_encoding == "utf-16-le-bom":
            return codecs.BOM_UTF16_LE + value.encode("utf-16-le")
        if normalized_encoding == "utf-16-be-bom":
            return codecs.BOM_UTF16_BE + value.encode("utf-16-be")
        if normalized_encoding in {"utf-8", "utf-8-sig", "gb18030"}:
            return value.encode(normalized_encoding)
        # Allow the exact encoding returned by locale.getpreferredencoding().
        preferred = (locale.getpreferredencoding(False) or "").lower()
        if preferred and normalized_encoding == preferred:
            return value.encode(normalized_encoding)
    except (LookupError, UnicodeEncodeError) as exc:
        raise HTTPException(status_code=400, detail=f"文本无法使用 {encoding} 编码保存：{exc}") from exc

    raise HTTPException(status_code=400, detail=f"不支持的保存编码：{encoding}")


def _remote_text_file_payload(path: Path, content: str, encoding: str) -> dict[str, Any]:
    stat_info = path.stat()
    return {
        "ok": True,
        "name": path.name,
        "path": str(path),
        "content": content,
        "encoding": encoding,
        "newline": _detect_newline(content),
        "size": stat_info.st_size,
        "modified_at": datetime.fromtimestamp(stat_info.st_mtime).isoformat(timespec="seconds"),
        "mtime_ns": stat_info.st_mtime_ns,
    }


@app.post("/api/files/text/open")
def open_remote_text_file(req: RemoteTextFileOpenRequest) -> JSONResponse:
    path = _normalize_remote_text_path(req.path)
    try:
        with _remote_text_file_lock:
            if not path.exists():
                raise HTTPException(status_code=404, detail=f"远程文件不存在：{path}")
            if not path.is_file():
                raise HTTPException(status_code=400, detail=f"该路径不是文件：{path}")
            size = path.stat().st_size
            if size > REMOTE_TEXT_MAX_BYTES:
                raise HTTPException(status_code=413, detail="文本文件超过 10 MB，在线编辑器拒绝打开。")
            payload = path.read_bytes()
            content, encoding = _decode_remote_text(payload)
            result = _remote_text_file_payload(path, content, encoding)
    except HTTPException:
        raise
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=f"没有权限读取远程文件：{path}") from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"读取远程文件失败：{exc}") from exc

    _log(f"REMOTE_TEXT_OPEN path={str(path)!r} bytes={len(payload)} encoding={encoding!r}")
    return JSONResponse(content=result, headers={"Cache-Control": "no-store"})


@app.put("/api/files/text/save")
def save_remote_text_file(req: RemoteTextFileSaveRequest) -> JSONResponse:
    path = _normalize_remote_text_path(req.path)
    try:
        encoded = _encode_remote_text(req.content, req.encoding, req.newline)
        if len(encoded) > REMOTE_TEXT_MAX_BYTES:
            raise HTTPException(status_code=413, detail="保存后的文本超过 10 MB 限制。")

        with _remote_text_file_lock:
            parent = path.parent
            if not parent.exists() or not parent.is_dir():
                raise HTTPException(status_code=404, detail=f"远程目录不存在：{parent}")
            if path.exists() and not path.is_file():
                raise HTTPException(status_code=400, detail=f"目标路径不是文件：{path}")

            if path.exists() and req.expected_mtime_ns is not None and not req.force:
                current_mtime_ns = path.stat().st_mtime_ns
                if req.expected_mtime_ns == -1:
                    raise HTTPException(
                        status_code=409,
                        detail=f"目标文件已存在：{path}",
                    )
                if current_mtime_ns != req.expected_mtime_ns:
                    raise HTTPException(
                        status_code=409,
                        detail="远程文件已被其他程序修改。请重新加载，或确认后强制覆盖。",
                    )

            temp_path = parent / f".{path.name}.exepilot-{uuid.uuid4().hex}.tmp"
            try:
                with temp_path.open("wb") as output:
                    output.write(encoded)
                    output.flush()
                    os.fsync(output.fileno())
                if path.exists():
                    try:
                        shutil.copymode(path, temp_path)
                    except OSError:
                        pass
                os.replace(temp_path, path)
            finally:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

            content, detected_encoding = _decode_remote_text(path.read_bytes())
            result = _remote_text_file_payload(path, content, detected_encoding)
    except HTTPException:
        raise
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=f"没有权限保存远程文件：{path}") from exc
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"保存远程文件失败：{exc}") from exc

    _log(f"REMOTE_TEXT_SAVE path={str(path)!r} bytes={len(encoded)} encoding={detected_encoding!r}")
    return JSONResponse(content=result, headers={"Cache-Control": "no-store"})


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


@app.post("/api/screen/drag")
def screen_drag(req: ScreenDragRequest) -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程拖拽目前仅支持 Windows。")

    try:
        with _screen_input_lock:
            start_screen_x, start_screen_y, end_screen_x, end_screen_y = _perform_drag_action(
                float(req.start_x),
                float(req.start_y),
                float(req.end_x),
                float(req.end_y),
                int(req.duration_ms),
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(
            f"SCREEN_DRAG_FAILED start=({req.start_x!r},{req.start_y!r}) "
            f"end=({req.end_x!r},{req.end_y!r}) duration_ms={req.duration_ms!r} "
            f"session={session_id!r} error={exc!r}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"框选/拖拽失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {
        "ok": True,
        "start_screen_x": start_screen_x,
        "start_screen_y": start_screen_y,
        "end_screen_x": end_screen_x,
        "end_screen_y": end_screen_y,
    }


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
            text_input_focused: Optional[bool] = None
            if req.action.strip().lower() in {"click", "double_click"}:
                # Give the target application a brief moment to move keyboard focus, then query UI Automation.
                time.sleep(0.10)
                text_input_focused = _detect_focused_text_input(screen_x, screen_y)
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
            # Clipboard paste is the most reliable path for Chinese / Unicode
            # text across WPF, WinForms, Chromium, and native edit controls.
            _paste_text_via_clipboard(req.text)
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(f"SCREEN_TEXT_FAILED length={len(req.text)} session={session_id!r} error={exc!r}")
        raise HTTPException(
            status_code=500,
            detail=f"文本输入失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {"ok": True, "length": len(req.text), "mode": "clipboard_paste"}


@app.post("/api/screen/key")
def screen_key(req: ScreenKeyRequest) -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程键盘控制目前仅支持 Windows。")

    try:
        vk_code = _resolve_virtual_key("", req.key)
        with _screen_input_lock:
            _send_key_chord(vk_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(f"SCREEN_KEY_FAILED key={req.key!r} session={session_id!r} error={exc!r}")
        raise HTTPException(
            status_code=500,
            detail=f"按键发送失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {"ok": True, "key": req.key}


@app.post("/api/screen/keyboard")
def screen_keyboard(req: ScreenKeyboardRequest) -> dict[str, Any]:
    """Send a physical keyboard event or a complete shortcut.

    event_type=down/up preserves Ctrl and Shift while the user clicks the remote
    screen, enabling Explorer multi-selection. event_type=press remains useful
    for shortcut buttons such as Ctrl+C and Enter.
    """
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程键盘控制目前仅支持 Windows。")

    event_type = (req.event_type or "press").strip().lower()
    if event_type not in {"down", "up", "press"}:
        raise HTTPException(status_code=400, detail=f"不支持的键盘事件类型：{event_type}")

    try:
        vk_code = _resolve_virtual_key(req.code, req.key)
        with _screen_input_lock:
            if event_type == "down":
                _send_key_state(vk_code, code=req.code, is_down=True)
                mode = "physical_down"
            elif event_type == "up":
                _send_key_state(vk_code, code=req.code, is_down=False)
                mode = "physical_up"
            else:
                _send_key_chord(
                    vk_code,
                    code=req.code,
                    ctrl=req.ctrl,
                    alt=req.alt,
                    shift=req.shift,
                    meta=req.meta,
                )
                mode = "physical_press"
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        session_id = _get_process_session_id(os.getpid())
        _log(
            "SCREEN_KEYBOARD_FAILED "
            f"event_type={event_type!r} key={req.key!r} code={req.code!r} "
            f"ctrl={req.ctrl} alt={req.alt} shift={req.shift} meta={req.meta} "
            f"session={session_id!r} error={exc!r}"
        )
        raise HTTPException(
            status_code=500,
            detail=f"键盘发送失败：{exc}。当前服务 Session={session_id}",
        ) from exc

    return {
        "ok": True,
        "mode": mode,
        "event_type": event_type,
        "key": req.key,
        "code": req.code,
        "modifiers": {
            "ctrl": req.ctrl,
            "alt": req.alt,
            "shift": req.shift,
            "meta": req.meta,
        },
    }


@app.post("/api/screen/keyboard/release-all")
def screen_keyboard_release_all() -> dict[str, Any]:
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="远程键盘控制目前仅支持 Windows。")
    try:
        with _screen_input_lock:
            released = _release_all_remote_keys()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"释放远程按键失败：{exc}") from exc
    return {"ok": True, "released": released}


@app.get("/api/clipboard/text")
def clipboard_get_text() -> dict[str, Any]:
    try:
        text_value = _read_clipboard_text()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取远程剪贴板失败：{exc}") from exc
    return {"ok": True, "text": text_value}


@app.put("/api/clipboard/text")
def clipboard_set_text(req: ClipboardTextRequest) -> dict[str, Any]:
    try:
        _write_clipboard_text(req.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"写入远程剪贴板失败：{exc}") from exc
    return {"ok": True, "length": len(req.text)}


@app.post("/api/clipboard/text/paste")
def clipboard_set_and_paste_text(req: ClipboardTextRequest) -> dict[str, Any]:
    try:
        with _screen_input_lock:
            _paste_text_via_clipboard(req.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"远程剪贴板粘贴失败：{exc}") from exc
    return {"ok": True, "length": len(req.text)}


@app.get("/api/clipboard/files")
def clipboard_get_files() -> dict[str, Any]:
    try:
        paths = _read_clipboard_files()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取远程文件剪贴板失败：{exc}") from exc

    items = []
    for path in paths:
        exists = path.exists()
        items.append({
            "name": path.name,
            "path": str(path),
            "exists": exists,
            "is_dir": path.is_dir() if exists else False,
            "size": path.stat().st_size if exists and path.is_file() else None,
        })
    return {"ok": True, "files": items}


@app.post("/api/clipboard/files/upload")
async def clipboard_upload_files(
    files: list[UploadFile] = File(...),
    paste: bool = False,
) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="请选择至少一个文件。")

    target_dir = TRANSFER_ROOT / "incoming" / f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}"
    target_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    try:
        for index, upload in enumerate(files, start=1):
            filename = _safe_upload_name(upload.filename or "", index)
            target = _unique_path(target_dir, filename)
            with target.open("wb") as output:
                while True:
                    chunk = await upload.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
            await upload.close()
            saved_paths.append(target)

        with _screen_input_lock:
            _write_clipboard_files(saved_paths)
            if paste:
                time.sleep(0.15)
                _paste_files_from_clipboard()
    except Exception as exc:
        shutil.rmtree(target_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"上传文件到远程剪贴板失败：{exc}") from exc

    return {
        "ok": True,
        "paste_sent": paste,
        "files": [{"name": path.name, "path": str(path), "size": path.stat().st_size} for path in saved_paths],
    }


@app.get("/api/clipboard/files/download")
def clipboard_download_files() -> FileResponse:
    try:
        paths = [path for path in _read_clipboard_files() if path.exists()]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取远程文件剪贴板失败：{exc}") from exc
    if not paths:
        raise HTTPException(status_code=404, detail="远程剪贴板中没有可下载的文件。")

    if len(paths) == 1 and paths[0].is_file():
        return FileResponse(
            paths[0],
            filename=paths[0].name,
            media_type="application/octet-stream",
        )

    try:
        zip_path = _zip_clipboard_paths(paths)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"打包远程文件失败：{exc}") from exc
    return FileResponse(
        zip_path,
        filename=zip_path.name,
        media_type="application/zip",
        background=BackgroundTask(lambda: zip_path.unlink(missing_ok=True)),
    )


@app.get("/api/system/update/log")
def get_system_update_log(update_id: Optional[str] = None, lines: int = 300) -> dict[str, Any]:
    """Return the tail of the combined or per-update diagnostic log."""
    lines = max(20, min(int(lines), 2000))
    target = UPDATE_TARGET_DIR
    if update_id:
        if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-fA-F]{8}", update_id):
            raise HTTPException(status_code=400, detail="更新任务编号格式无效。")
        log_path = target / "updates" / "logs" / f"update-{update_id}.log"
    else:
        log_path = target / "update.log"
    if not log_path.exists():
        raise HTTPException(status_code=404, detail=f"更新日志不存在：{log_path}")
    try:
        all_lines = log_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"读取更新日志失败：{exc}") from exc
    selected = all_lines[-lines:]
    return {
        "ok": True,
        "update_id": update_id,
        "path": str(log_path),
        "line_count": len(all_lines),
        "returned_lines": len(selected),
        "content": "\n".join(selected),
    }


@app.post("/api/system/update")
async def update_exepilot_system(package: UploadFile = File(...)) -> JSONResponse:
    """Upload, validate, overlay, stop, install dependencies, and restart ExePilot."""
    if os.name != "nt":
        raise HTTPException(status_code=400, detail="一键更新目前仅支持 Windows。")
    if not _system_update_lock.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="已有更新任务正在执行，请勿重复提交。")

    success = False
    update_id = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}"
    target = UPDATE_TARGET_DIR
    update_root = target / "updates"
    package_dir = update_root / "packages"
    staging_dir = update_root / "staging" / update_id
    package_path = package_dir / f"ExePilot-update-{update_id}.zip"

    try:
        filename = (package.filename or "").strip()
        if not filename.lower().endswith(".zip"):
            raise HTTPException(status_code=400, detail="请选择 .zip 格式的 ExePilot 更新包。")

        target.mkdir(parents=True, exist_ok=True)
        package_dir.mkdir(parents=True, exist_ok=True)
        staging_dir.mkdir(parents=True, exist_ok=True)
        _append_update_log(
            target,
            update_id,
            f"UPDATE_REQUEST_RECEIVED filename={filename!r} target={target!s} package={package_path!s} "
            f"staging={staging_dir!s} server_instance={SERVER_INSTANCE_ID} user={getpass.getuser()!r} "
            f"server_session={_get_process_session_id(os.getpid())!r}",
        )

        written = 0
        with package_path.open("wb") as output:
            while True:
                chunk = await package.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > UPDATE_MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="更新包超过 512 MB 限制。")
                output.write(chunk)
        await package.close()

        if written == 0 or not zipfile.is_zipfile(package_path):
            raise HTTPException(status_code=400, detail="上传的文件不是有效 ZIP 压缩包。")

        package_sha256 = await asyncio.to_thread(_sha256_file, package_path)
        _append_update_log(
            target,
            update_id,
            f"PACKAGE_SAVED bytes={written} sha256={package_sha256} path={package_path!s}",
        )

        extract_root = staging_dir / "extracted"
        try:
            payload_root = await asyncio.to_thread(_safe_extract_update_zip, package_path, extract_root)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            raise HTTPException(status_code=400, detail=f"更新包校验失败：{exc}") from exc

        payload_items = sorted(item.name for item in payload_root.iterdir())
        _append_update_log(
            target,
            update_id,
            f"PACKAGE_EXTRACTED payload_root={payload_root!s} top_level_items={payload_items!r}",
        )
        runner_info = _launch_detached_update_runner(target, payload_root, update_id)
        _log(
            f"SYSTEM_UPDATE_ACCEPTED id={update_id!r} file={filename!r} size={written} "
            f"target={str(target)!r} payload={str(payload_root)!r} "
            f"runner={str(runner_info['runner_path'])!r} runner_pid={runner_info['pid']!r}"
        )
        success = True
        return JSONResponse(
            status_code=202,
            content={
                "ok": True,
                "update_id": update_id,
                "filename": filename,
                "size": written,
                "target": str(target),
                "message": "更新包已验证，后台即将覆盖文件、停止服务、安装依赖并重新启动。",
                "instance_id": SERVER_INSTANCE_ID,
                "detail_log": str(runner_info["detail_log"]),
                "runner_pid": runner_info["pid"],
            },
            headers={"Cache-Control": "no-store"},
        )
    except HTTPException as exc:
        _append_update_log(target, update_id, f"UPDATE_PREPARE_HTTP_ERROR status={exc.status_code} detail={exc.detail!r}", "ERROR")
        raise
    except Exception as exc:
        _append_update_log(target, update_id, f"UPDATE_PREPARE_FAILED type={type(exc).__name__} error={exc!r}", "ERROR")
        _log(f"SYSTEM_UPDATE_PREPARE_FAILED id={update_id!r} error={exc!r}")
        raise HTTPException(status_code=500, detail=f"准备系统更新失败：{exc}") from exc
    finally:
        try:
            await package.close()
        except Exception:
            pass
        if not success:
            shutil.rmtree(staging_dir, ignore_errors=True)
            try:
                package_path.unlink(missing_ok=True)
            except Exception:
                pass
            _system_update_lock.release()
        else:
            # The process normally stops within seconds. If the detached updater
            # fails before stopping it, allow another attempt after two minutes.
            def release_update_lock_later() -> None:
                try:
                    if _system_update_lock.locked():
                        _system_update_lock.release()
                except RuntimeError:
                    pass
            timer = threading.Timer(120.0, release_update_lock_later)
            timer.daemon = True
            timer.start()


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


_HTTP_URL_PATTERN = re.compile(
    r"https?://[^\s<>\"'`，。；：、！？）》】」』,;!)}\]]+",
    re.IGNORECASE,
)
_HTTP_URL_TRAILING_CHARS = ".:>]"



def _extract_first_http_url(value: str) -> Optional[str]:
    """Extract the first HTTP(S) URL from arbitrary pasted text."""
    match = _HTTP_URL_PATTERN.search(value or "")
    if match is None:
        return None

    url = match.group(0).rstrip(_HTTP_URL_TRAILING_CHARS)
    return url or None


@app.post("/api/custom/douyin-live-url")
def add_douyin_live_url(req: AddLiveUrlRequest) -> dict[str, Any]:
    source_text = req.url.strip()
    if not source_text:
        raise HTTPException(status_code=400, detail="请输入直播地址或包含直播链接的文本。")

    value = _extract_first_http_url(source_text)
    if not value:
        raise HTTPException(
            status_code=400,
            detail="没有找到以 http:// 或 https:// 开头的链接。",
        )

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
            "extracted": value != source_text,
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
