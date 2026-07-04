# ExePilot
一键唤醒，随处掌控。

这是一个运行在 Win11 上的 Python/FastAPI 小服务。
你可以通过 Tailscale IP 访问网页，然后启动 `apps.json` 白名单里的 exe，并传入参数。
网页保留彩色毛玻璃风格，并支持浅色 / 深色两套明暗主题。主题和背景设置保存在浏览器里。本版已优化浅色模式蒙层、修复深色模式背景图显示，并增加手机端适配。

> 设计原则：不提供任意命令执行，只允许启动配置列表里的 `.exe`。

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

## 截图
![](Light.jpg)

![](Dark.jpg)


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
