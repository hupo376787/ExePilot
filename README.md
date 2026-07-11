# ExePilot
一键唤醒，随处掌控。

这是一个运行在 Win11 上的 Python/FastAPI 小服务。
你可以通过 Tailscale IP 访问网页，然后启动 `apps.json` 白名单里的 exe，并传入参数。
网页保留彩色毛玻璃风格，并支持浅色 / 深色两套明暗主题。主题和背景设置保存在浏览器里。本版已优化浅色模式蒙层、修复深色模式背景图显示，并增加手机端适配。

> 设计原则：不提供任意命令执行，只允许启动配置列表里的 `.exe`。

# 预览
![](Light.jpg)

![](Dark.jpg)


## 目录

```text
ExePilot/
├─ main.py
├─ apps.json
├─ requirements.txt
├─ start.bat
├─ install_deps.bat
├─ install_task_admin.bat
├─ uninstall_task_admin.bat
├─ install_firewall_tailscale_admin.bat
├─ uninstall_firewall_tailscale_admin.bat
└─ static/
   ├─ index.html
   ├─ styles.css
   └─ app.js
   └─ ExePilot.ico 
```


## 0. 页面主题和背景

前端设置：

- 自由配置启动列表，保存在 `apps.json`；
- 保彩色毛玻璃视觉风格；
- 支持“浅色主题 / 深色主题”切换；
- 背景图片支持三种方式：
  - 输入任意 `http/https` 图片 URL；
  - 一键使用 `https://api.dujin.org/bing/1920.php`等脚本；
  - 选择本地图片作为背景；
- 手机端适配。

背景配置是纯前端设置，不会写入 `apps.json`。URL 和主题使用 `localStorage` 保存；本地图片优先保存在浏览器 IndexedDB 中。

## 1. 放到固定目录

选择一个固定目录，比如：

```text
C:\ExePilot
```

## 2. 安装依赖

双击运行：

```text
install_deps.bat
```

或者手动执行：

```powershell
cd C:\ExePilot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 3. 启动服务

双击运行：

```text
start.bat
```

默认监听：

```text
0.0.0.0:5201
```

本机访问：

```text
http://127.0.0.1:5201
```

远程访问：

```text
http://你的远程IP:5201
```

## 4. 放行防火墙，只允许 Tailscale 网段

管理员身份运行：

```text
install_firewall_tailscale_admin.bat
```

这会添加规则：

```text
TCP 5201，只允许 remoteip=100.64.0.0/10
```

## 5. 开机启动

管理员身份运行：

```text
install_task_admin.bat
```

它会创建一个计划任务：

```text
ExePilot
```

触发条件是当前用户登录时启动。


## 6. apps.json 示例

```json
{
  "apps": [
    {
      "name": "notepad",
      "path": "C:\\Windows\\System32\\notepad.exe",
      "args": "",
      "cwd": null,
      "description": "示例：启动记事本。可以删除或替换。",
      "enabled": true
    }
  ]
}
```

字段说明：

- `name`：网页命令行使用的名称，例如 `notepad`
- `path`：exe 完整路径
- `args`：默认参数
- `cwd`：工作目录，可空。为空时默认使用 exe 所在目录
- `description`：备注
- `enabled`：是否启用

## 7. 网页命令行用法

假设配置了：

```json
{
  "name": "demo",
  "path": "C:\\Program Files\\Demo\\demo.exe"
}
```

网页命令行输入：

```text
demo --mode test --name "hello world"
```

后端实际启动：

```text
C:\Program Files\Demo\demo.exe --mode test --name "hello world"
```

## 8. 安全说明

建议：

1. 不要把 5201 暴露到公网。
2. Windows 防火墙只允许 Tailscale 网段访问。
3. 只把可信 exe 写进 `apps.json`。
4. 不要改成 `shell=True`。
5. 不要允许网页输入任意 exe 路径直接启动。




> 关闭程序功能使用 Windows PowerShell 的 `Get-CimInstance Win32_Process` 按完整 `ExecutablePath` 匹配，不是简单按进程名杀进程，尽量避免误杀同名 exe。

## 实时屏幕

页面新增“实时屏幕”区域：桌面端跨两列显示，手机端单列显示；页面每 5 秒自动刷新截图，也可以手动刷新。后端使用 Pillow 截取当前 Windows 交互桌面，并压缩为 JPEG 返回。

升级旧环境后请重新运行 `1-install_deps.bat`，以安装新增的 Pillow 依赖。

## 实时屏幕远程控制

“实时屏幕”区域支持第一阶段的轻量远程控制：

- 在截图上单击：服务器桌面左键单击。
- 在截图上双击：服务器桌面左键双击。
- 在截图上右键：服务器桌面右键单击。
- 鼠标悬停在截图上滚轮：服务器桌面同步滚动。
- 文本输入框：将 Unicode 文本发送到服务器当前活动窗口。
- Enter / Esc：向服务器当前活动窗口发送对应按键。

坐标使用归一化坐标传输，并映射到 Windows 虚拟桌面，因此兼容网页缩放和多显示器虚拟桌面。

注意：ExePilot 必须运行在当前交互式 Windows 会话中；受 Windows UIPI 权限隔离影响，普通权限运行的 ExePilot 不能向更高完整性级别（例如“以管理员身份运行”）的窗口注入鼠标或键盘事件。

## Recent changes

- Remote mouse and keyboard control now consistently uses the Windows `SendInput` API.
- Added `stop.bat` to stop the running ExePilot scheduled task and its Python process.
- Fixed alignment of the screenshot refresh interval controls.
- Fixed mobile overflow in the custom actions section, including long file paths.


## 实时屏幕全屏控制

实时屏幕区域新增“全屏”按钮。支持浏览器原生 Fullscreen API，并在不支持任意元素全屏的移动浏览器上自动降级为页面内伪全屏。全屏状态下仍可使用截图单击、双击、右键、滚轮、文本输入、Enter 与 Esc。
