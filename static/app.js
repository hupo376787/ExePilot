const $ = (id) => document.getElementById(id);

const terminal = $('terminalOutput');
const themeToggleBtn = $('themeToggleBtn');
const themeText = $('themeText');
const themeIcon = $('themeIcon');
const bgUrlInput = $('bgUrlInput');
const applyBgUrlBtn = $('applyBgUrlBtn');
const useBingBgBtn = $('useBingBgBtn');
const chooseLocalBgBtn = $('chooseLocalBgBtn');
const clearBgBtn = $('clearBgBtn');
const localBgInput = $('localBgInput');
const bgStatus = $('bgStatus');
const commandInput = $('commandInput');
const runCommandBtn = $('runCommandBtn');
const reloadBtn = $('reloadBtn');
const refreshLogBtn = $('refreshLogBtn');
const resetFormBtn = $('resetFormBtn');
const appList = $('appList');
const form = $('appForm');
const douyinLiveUrlInput = $('douyinLiveUrlInput');
const addDouyinLiveUrlBtn = $('addDouyinLiveUrlBtn');
const douyinLiveUrlMessage = $('douyinLiveUrlMessage');
const refreshSystemStatusBtn = $('refreshSystemStatusBtn');
const restartComputerBtn = $('restartComputerBtn');
const systemHostname = $('systemHostname');
const systemIpList = $('systemIpList');
const systemStatusText = $('systemStatusText');
const serverScreenshot = $('serverScreenshot');
const refreshScreenshotBtn = $('refreshScreenshotBtn');
const fullscreenScreenBtn = $('fullscreenScreenBtn');
const toggleScreenControlsBtn = $('toggleScreenControlsBtn');
const screenMonitorPanel = document.querySelector('.screen-monitor-panel');
const screenshotIntervalInput = $('screenshotIntervalInput');
const screenMonitorPlaceholder = $('screenMonitorPlaceholder');
const screenMonitorStatus = $('screenMonitorStatus');
const remoteTextInput = $('remoteTextInput');
const sendRemoteTextBtn = $('sendRemoteTextBtn');
const sendEnterBtn = $('sendEnterBtn');
const sendEscBtn = $('sendEscBtn');
const remoteControlStatus = $('remoteControlStatus');
const mobileRemoteKeyboardInput = $('mobileRemoteKeyboardInput');

const BING_BG_URL = 'https://api.dujin.org/bing/1920.php';
const THEME_KEY = 'launcher-theme';
const BG_MODE_KEY = 'launcher-bg-mode';
const BG_URL_KEY = 'launcher-bg-url';
const BG_LOCAL_DATA_KEY = 'launcher-bg-local-data-url';
const BG_LOCAL_NAME_KEY = 'launcher-bg-local-name';
const SCREENSHOT_INTERVAL_KEY = 'exepilot-screenshot-interval-ms';
const DB_NAME = 'win-remote-launcher-ui';
const DB_STORE = 'settings';
const DB_BG_KEY = 'background-image';
let activeObjectUrl = null;
let screenshotLoading = false;
let singleClickTimer = null;
let wheelTimer = null;
let wheelAccumulator = 0;
let wheelPoint = null;
let screenshotIntervalTimer = null;
let screenControlsVisible = true;
let remoteTextTargetActive = false;
let desktopTextBuffer = '';
let desktopTextTimer = null;
let remoteKeyboardSendChain = Promise.resolve();
let mobileImeComposing = false;
let suppressMobileInputOnce = false;

function getSavedScreenshotInterval() {
  const saved = Number.parseInt(localStorage.getItem(SCREENSHOT_INTERVAL_KEY) || '1000', 10);
  if (!Number.isFinite(saved)) return 1000;
  return Math.min(60000, Math.max(100, saved));
}

function startScreenshotAutoRefresh() {
  if (screenshotIntervalTimer !== null) {
    window.clearInterval(screenshotIntervalTimer);
  }

  const intervalMs = getSavedScreenshotInterval();
  screenshotIntervalInput.value = String(intervalMs);
  screenshotIntervalTimer = window.setInterval(() => {
    void loadServerScreenshot();
  }, intervalMs);
}

function applyScreenshotInterval() {
  let intervalMs = Number.parseInt(screenshotIntervalInput.value, 10);
  if (!Number.isFinite(intervalMs)) intervalMs = 1000;
  intervalMs = Math.min(60000, Math.max(100, intervalMs));

  screenshotIntervalInput.value = String(intervalMs);
  localStorage.setItem(SCREENSHOT_INTERVAL_KEY, String(intervalMs));
  startScreenshotAutoRefresh();
  screenMonitorStatus.textContent = `自动刷新间隔已设置为 ${intervalMs} ms`;
}

function isTouchKeyboardDevice() {
  return window.matchMedia?.('(pointer: coarse)').matches || navigator.maxTouchPoints > 0;
}

function isScreenFullscreenActive() {
  return isNativeScreenFullscreen() || isPseudoScreenFullscreen();
}

function updateScreenControlsButton() {
  toggleScreenControlsBtn.textContent = screenControlsVisible ? '隐藏控制栏' : '显示控制栏';
  toggleScreenControlsBtn.setAttribute('aria-pressed', screenControlsVisible ? 'true' : 'false');
}

function setScreenControlsVisible(visible) {
  screenControlsVisible = Boolean(visible);
  screenMonitorPanel.classList.toggle('screen-controls-hidden', !screenControlsVisible);
  updateScreenControlsButton();
}

function focusMobileRemoteKeyboard() {
  if (!isTouchKeyboardDevice() || !mobileRemoteKeyboardInput) return;
  mobileRemoteKeyboardInput.value = '';
  try {
    mobileRemoteKeyboardInput.focus({ preventScroll: true });
  } catch {
    mobileRemoteKeyboardInput.focus();
  }
  // Some Android browsers need a second focus after layout settles.
  window.setTimeout(() => {
    if (!remoteTextTargetActive) return;
    try {
      mobileRemoteKeyboardInput.focus({ preventScroll: true });
    } catch {
      mobileRemoteKeyboardInput.focus();
    }
  }, 60);
}

function setRemoteTextTargetActive(active, openMobileKeyboard = false) {
  remoteTextTargetActive = Boolean(active);
  screenMonitorPanel.classList.toggle('remote-text-target-active', remoteTextTargetActive);

  if (remoteTextTargetActive) {
    setRemoteControlStatus('检测到远程文本输入框，可以直接输入。');
    if (openMobileKeyboard) focusMobileRemoteKeyboard();
  } else if (mobileRemoteKeyboardInput === document.activeElement) {
    mobileRemoteKeyboardInput.blur();
  }
}

function enqueueRemoteKeyboardAction(action) {
  remoteKeyboardSendChain = remoteKeyboardSendChain
    .then(action)
    .catch((err) => {
      setRemoteControlStatus(`远程键盘发送失败：${err.message}`, true);
      writeTerminal(`远程键盘发送失败：${err.message}`);
    });
  return remoteKeyboardSendChain;
}

async function sendRemoteTextPayload(textValue, { announce = true, refresh = true } = {}) {
  if (!textValue) return;
  await api('/api/screen/text', {
    method: 'POST',
    body: JSON.stringify({ text: textValue }),
  });
  if (announce) setRemoteControlStatus(`文本已发送，共 ${textValue.length} 个字符。`);
  if (refresh) scheduleScreenshotRefresh(160);
}

function flushDesktopTextBuffer() {
  if (desktopTextTimer) {
    window.clearTimeout(desktopTextTimer);
    desktopTextTimer = null;
  }
  const textValue = desktopTextBuffer;
  desktopTextBuffer = '';
  if (!textValue) return Promise.resolve();
  return enqueueRemoteKeyboardAction(() => sendRemoteTextPayload(textValue, { announce: false, refresh: false }));
}

function queueDesktopRemoteText(textValue) {
  desktopTextBuffer += textValue;
  if (desktopTextTimer) window.clearTimeout(desktopTextTimer);
  desktopTextTimer = window.setTimeout(() => {
    desktopTextTimer = null;
    void flushDesktopTextBuffer().then(() => scheduleScreenshotRefresh(120));
  }, 45);
}

function isLocalEditableTarget(target) {
  return target instanceof HTMLInputElement ||
    target instanceof HTMLTextAreaElement ||
    target instanceof HTMLSelectElement ||
    target?.isContentEditable;
}

const fields = {
  name: $('nameInput'),
  path: $('pathInput'),
  args: $('argsInput'),
  cwd: $('cwdInput'),
  description: $('descInput'),
  enabled: $('enabledInput'),
};

function getSystemTheme() {
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
}

function getSavedTheme() {
  const saved = localStorage.getItem(THEME_KEY);
  return saved === 'light' || saved === 'dark' ? saved : getSystemTheme();
}

function applyTheme(theme) {
  const nextTheme = theme === 'light' ? 'light' : 'dark';
  document.body.dataset.theme = nextTheme;
  themeText.textContent = nextTheme === 'light' ? '浅色主题' : '深色主题';
  themeIcon.textContent = nextTheme === 'light' ? '☀' : '☾';
}

function toggleTheme() {
  const current = document.body.dataset.theme || getSavedTheme();
  const nextTheme = current === 'light' ? 'dark' : 'light';
  localStorage.setItem(THEME_KEY, nextTheme);
  applyTheme(nextTheme);
}

function escapeCssUrl(value) {
  return String(value).replaceAll('\\', '\\\\').replaceAll('"', '\\"').replaceAll('\n', '');
}

function setBackgroundImage(url, mode) {
  if (activeObjectUrl && activeObjectUrl !== url) {
    URL.revokeObjectURL(activeObjectUrl);
    activeObjectUrl = null;
  }
  if (!url) {
    document.documentElement.style.removeProperty('--bg-image');
    document.body.dataset.bg = 'default';
    bgStatus.textContent = '当前：彩色背景';
    return;
  }
  document.documentElement.style.setProperty('--bg-image', `url("${escapeCssUrl(url)}")`);
  document.body.dataset.bg = mode || 'url';
}

function normalizeImageUrl(value) {
  const text = String(value || '').trim();
  if (!text) throw new Error('请先输入图片 URL。');
  const url = new URL(text, window.location.href);
  if (url.protocol !== 'http:' && url.protocol !== 'https:') {
    throw new Error('图片 URL 只支持 http 或 https。');
  }
  return url.href;
}

function openDb() {
  if (!('indexedDB' in window)) return Promise.resolve(null);
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(DB_STORE)) {
        db.createObjectStore(DB_STORE);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function idbSet(key, value) {
  const db = await openDb();
  if (!db) return false;
  return new Promise((resolve, reject) => {
    const tx = db.transaction(DB_STORE, 'readwrite');
    tx.objectStore(DB_STORE).put(value, key);
    tx.oncomplete = () => resolve(true);
    tx.onerror = () => reject(tx.error);
  });
}

async function idbGet(key) {
  const db = await openDb();
  if (!db) return null;
  return new Promise((resolve, reject) => {
    const tx = db.transaction(DB_STORE, 'readonly');
    const req = tx.objectStore(DB_STORE).get(key);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
  });
}

async function idbDelete(key) {
  const db = await openDb();
  if (!db) return false;
  return new Promise((resolve, reject) => {
    const tx = db.transaction(DB_STORE, 'readwrite');
    tx.objectStore(DB_STORE).delete(key);
    tx.oncomplete = () => resolve(true);
    tx.onerror = () => reject(tx.error);
  });
}

function readFileAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

async function saveLocalBackground(file) {
  if (!file || !file.type.startsWith('image/')) {
    throw new Error('请选择图片文件。');
  }

  try {
    const savedToIdb = await idbSet(DB_BG_KEY, {
      blob: file,
      name: file.name,
      type: file.type,
      size: file.size,
      updatedAt: new Date().toISOString(),
    });
    if (savedToIdb) {
      localStorage.removeItem(BG_LOCAL_DATA_KEY);
      localStorage.setItem(BG_LOCAL_NAME_KEY, file.name);
      return;
    }
  } catch (err) {
    console.warn('IndexedDB 保存失败，尝试 localStorage：', err);
  }

  const dataUrl = await readFileAsDataUrl(file);
  localStorage.setItem(BG_LOCAL_DATA_KEY, dataUrl);
  localStorage.setItem(BG_LOCAL_NAME_KEY, file.name);
}

async function getLocalBackgroundUrl() {
  try {
    const record = await idbGet(DB_BG_KEY);
    if (record?.blob) {
      if (activeObjectUrl) URL.revokeObjectURL(activeObjectUrl);
      activeObjectUrl = URL.createObjectURL(record.blob);
      return activeObjectUrl;
    }
  } catch (err) {
    console.warn('读取本地背景失败：', err);
  }
  return localStorage.getItem(BG_LOCAL_DATA_KEY);
}

async function applyBackgroundFromStorage() {
  const mode = localStorage.getItem(BG_MODE_KEY) || 'default';
  bgUrlInput.value = localStorage.getItem(BG_URL_KEY) || '';

  if (mode === 'url') {
    const url = localStorage.getItem(BG_URL_KEY);
    if (url) {
      setBackgroundImage(url, 'url');
      bgStatus.textContent = '当前：URL 背景';
      return;
    }
  }

  if (mode === 'bing') {
    setBackgroundImage(BING_BG_URL, 'bing');
    bgUrlInput.value = BING_BG_URL;
    bgStatus.textContent = '当前：Bing 随机图';
    return;
  }

  if (mode === 'local') {
    const url = await getLocalBackgroundUrl();
    if (url) {
      setBackgroundImage(url, 'local');
      const name = localStorage.getItem(BG_LOCAL_NAME_KEY) || '本地图片';
      bgStatus.textContent = `当前：${name}`;
      return;
    }
  }

  setBackgroundImage(null, 'default');
}

function applyUrlBackground() {
  try {
    const url = normalizeImageUrl(bgUrlInput.value);
    localStorage.setItem(BG_MODE_KEY, 'url');
    localStorage.setItem(BG_URL_KEY, url);
    setBackgroundImage(url, 'url');
    bgStatus.textContent = '当前：URL 背景';
    writeTerminal(`背景已切换为 URL：${url}`);
  } catch (err) {
    writeTerminal(`背景 URL 设置失败：${err.message}`);
  }
}

function applyBingBackground() {
  localStorage.setItem(BG_MODE_KEY, 'bing');
  localStorage.setItem(BG_URL_KEY, BING_BG_URL);
  bgUrlInput.value = BING_BG_URL;
  setBackgroundImage(BING_BG_URL, 'bing');
  bgStatus.textContent = '当前：Bing 随机图';
  writeTerminal(`背景已切换为 Bing 随机图：${BING_BG_URL}`);
}

async function applyLocalBackground(file) {
  try {
    await saveLocalBackground(file);
    localStorage.setItem(BG_MODE_KEY, 'local');
    const url = await getLocalBackgroundUrl();
    setBackgroundImage(url, 'local');
    bgStatus.textContent = `当前：${file.name}`;
    writeTerminal(`背景已切换为本地图片：${file.name}`);
  } catch (err) {
    writeTerminal(`本地背景设置失败：${err.message}`);
  }
}

async function clearBackground() {
  localStorage.setItem(BG_MODE_KEY, 'default');
  localStorage.removeItem(BG_URL_KEY);
  localStorage.removeItem(BG_LOCAL_DATA_KEY);
  localStorage.removeItem(BG_LOCAL_NAME_KEY);
  bgUrlInput.value = '';
  try { await idbDelete(DB_BG_KEY); } catch { /* ignore */ }
  setBackgroundImage(null, 'default');
  writeTerminal('背景已恢复为默认彩色背景。');
}

function now() {
  return new Date().toLocaleTimeString();
}

function writeTerminal(message, data) {
  const payload = data === undefined ? '' : '\n' + JSON.stringify(data, null, 2);
  terminal.textContent += `\n[${now()}] ${message}${payload}\n`;
  terminal.scrollTop = terminal.scrollHeight;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  let data = null;
  const text = await res.text();
  if (text) {
    try { data = JSON.parse(text); } catch { data = { raw: text }; }
  }
  if (!res.ok) {
    const detail = data?.detail || `HTTP ${res.status}`;
    throw new Error(detail);
  }
  return data;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function resetForm() {
  fields.name.value = '';
  fields.path.value = '';
  fields.args.value = '';
  fields.cwd.value = '';
  fields.description.value = '';
  fields.enabled.checked = true;
  fields.name.disabled = false;
  fields.name.focus();
}

function fillForm(app) {
  fields.name.value = app.name || '';
  fields.path.value = app.path || '';
  fields.args.value = app.args || '';
  fields.cwd.value = app.cwd || '';
  fields.description.value = app.description || '';
  fields.enabled.checked = app.enabled !== false;
  fields.name.disabled = false;
  document.querySelector('.form-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

async function loadHealth() {
  try {
    const data = await api('/api/health');
    $('healthText').textContent = '服务在线';
    $('healthSub').textContent = data.time || 'FastAPI';
  } catch (err) {
    $('healthText').textContent = '服务异常';
    $('healthSub').textContent = err.message;
  }
}

async function loadApps() {
  appList.className = 'app-list empty';
  appList.textContent = '正在读取配置...';
  try {
    const data = await api('/api/apps');
    renderApps(data.apps || []);
  } catch (err) {
    appList.className = 'app-list empty';
    appList.textContent = `读取失败：${err.message}`;
  }
}

function renderApps(apps) {
  if (!apps.length) {
    appList.className = 'app-list empty';
    appList.textContent = '暂无配置。先在上方添加一个 exe 配置。';
    return;
  }
  appList.className = 'app-list';
  appList.innerHTML = apps.map(app => {
    const disabled = app.enabled === false;
    const descText = app.description || '无备注';
    return `
      <article class="app-card ${disabled ? 'disabled' : ''}" data-name="${escapeHtml(app.name)}">
        <div class="card-head">
          <div class="app-name">${escapeHtml(app.name)}</div>
          <span class="badge ${disabled ? 'off' : ''}">${disabled ? '禁用' : '启用'}</span>
        </div>

        <div class="path-info">
          <div class="meta-line">
            <strong>路径：</strong>
            <span class="path-value" title="${escapeHtml(app.path)}">${escapeHtml(app.path)}</span>
          </div>
        </div>

        <div class="card-actions">
          <div class="launch-row">
            <input class="row-args" value="${escapeHtml(app.args || '')}" placeholder="启动参数，可临时修改" />
            <button class="launch-btn">启动</button>
          </div>
          <div class="manage-row">
            <button class="stop stop-btn">关闭</button>
            <button class="ghost edit-btn">编辑</button>
            <button class="danger delete-btn">删除</button>
          </div>
        </div>

        <div class="description-line" title="${escapeHtml(descText)}">
          <strong>备注：</strong>${escapeHtml(descText)}
        </div>
      </article>
    `;
  }).join('');

  for (const card of appList.querySelectorAll('.app-card')) {
    const name = card.dataset.name;
    const app = apps.find(x => x.name === name);
    card.querySelector('.launch-btn').addEventListener('click', () => launchApp(name, card.querySelector('.row-args').value));
    card.querySelector('.stop-btn').addEventListener('click', () => closeApp(name));
    card.querySelector('.edit-btn').addEventListener('click', () => fillForm(app));
    card.querySelector('.delete-btn').addEventListener('click', () => deleteApp(name));
  }
}


async function launchApp(name, args) {
  try {
    const data = await api(`/api/launch/${encodeURIComponent(name)}`, {
      method: 'POST',
      body: JSON.stringify({ args }),
    });
    writeTerminal(`已启动：${name}，PID=${data.pid}`, data);
  } catch (err) {
    writeTerminal(`启动失败：${name}：${err.message}`);
  }
}

async function closeApp(name) {
  if (!confirm(`确认关闭“${name}”对应的 exe 进程？`)) return;
  try {
    const data = await api(`/api/close/${encodeURIComponent(name)}`, {
      method: 'POST',
      body: JSON.stringify({}),
    });
    if (data.closed > 0) {
      writeTerminal(`已关闭：${name}，数量=${data.closed}`, data);
    } else {
      writeTerminal(`没有找到正在运行的对应程序：${name}`, data);
    }
  } catch (err) {
    writeTerminal(`关闭失败：${name}：${err.message}`);
  }
}

async function runCommand() {
  const command = commandInput.value.trim();
  if (!command) return;
  try {
    const data = await api('/api/command', {
      method: 'POST',
      body: JSON.stringify({ command }),
    });
    writeTerminal(`$ ${command}\n已启动，PID=${data.pid}`, data);
  } catch (err) {
    writeTerminal(`$ ${command}\n失败：${err.message}`);
  }
}

async function saveApp(event) {
  event.preventDefault();
  const name = fields.name.value.trim();
  if (!name) return;
  const payload = {
    name,
    path: fields.path.value.trim(),
    args: fields.args.value,
    cwd: fields.cwd.value.trim() || null,
    description: fields.description.value,
    enabled: fields.enabled.checked,
  };
  try {
    const data = await api(`/api/apps/${encodeURIComponent(name)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
    writeTerminal(`配置已保存：${name}`, data.app);
    await loadApps();
  } catch (err) {
    writeTerminal(`保存失败：${err.message}`);
  }
}

async function deleteApp(name) {
  if (!confirm(`确认删除配置“${name}”？`)) return;
  try {
    await api(`/api/apps/${encodeURIComponent(name)}`, { method: 'DELETE' });
    writeTerminal(`配置已删除：${name}`);
    await loadApps();
  } catch (err) {
    writeTerminal(`删除失败：${err.message}`);
  }
}

async function loadLogs() {
  try {
    const data = await api('/api/logs?limit=80');
    terminal.textContent = data.lines?.length ? data.lines.join('\n') : '暂无日志。';
    terminal.scrollTop = terminal.scrollHeight;
  } catch (err) {
    writeTerminal(`日志读取失败：${err.message}`);
  }
}


async function loadSystemStatus() {
  try {
    const data = await api(`/api/system/status?_=${Date.now()}`);
    systemHostname.textContent = data.hostname || '未知';

    const addresses = Array.isArray(data.ip_addresses) ? data.ip_addresses : [];
    if (addresses.length) {
      systemIpList.innerHTML = addresses.map(item => {
        const label = item.kind === 'tailscale' ? 'Tailscale' : (item.kind === 'primary' ? '主要' : 'IPv4');
        return `<span class="system-ip-chip ${item.kind === 'tailscale' ? 'tailscale' : ''}">
          <b>${escapeHtml(label)}</b>
          <code>${escapeHtml(item.address)}</code>
        </span>`;
      }).join('');
    } else {
      systemIpList.innerHTML = '<span class="system-ip-placeholder">未检测到 IPv4 地址</span>';
    }

    systemStatusText.textContent = `最后更新：${new Date().toLocaleTimeString()}`;
  } catch (err) {
    systemHostname.textContent = '读取失败';
    systemIpList.innerHTML = `<span class="system-ip-placeholder">${escapeHtml(err.message)}</span>`;
    systemStatusText.textContent = '系统状态读取失败';
  }
}

async function loadServerScreenshot() {
  if (screenshotLoading) return;

  screenshotLoading = true;
  refreshScreenshotBtn.disabled = true;
  screenMonitorStatus.textContent = '正在刷新截图...';

  try {
    const response = await fetch(`/api/system/screenshot?_=${Date.now()}`, {
      cache: 'no-store',
      headers: { 'Cache-Control': 'no-cache' },
    });

    if (!response.ok) {
      let message = `HTTP ${response.status}`;
      try {
        const data = await response.json();
        message = data.detail || message;
      } catch (_) {
        // Ignore non-JSON error responses.
      }
      throw new Error(message);
    }

    const blob = await response.blob();
    if (!blob.type.startsWith('image/')) {
      throw new Error(`服务器返回的不是图片：${blob.type || 'unknown'}`);
    }

    const objectUrl = URL.createObjectURL(blob);
    const oldUrl = serverScreenshot.dataset.objectUrl;
    const captureMethod = response.headers.get('X-Capture-Method');

    await new Promise((resolve, reject) => {
      serverScreenshot.onload = resolve;
      serverScreenshot.onerror = () => reject(new Error('浏览器无法显示截图'));
      serverScreenshot.src = objectUrl;
    });

    serverScreenshot.classList.add('loaded');
    screenMonitorPlaceholder.hidden = true;
    serverScreenshot.dataset.objectUrl = objectUrl;

    if (oldUrl && oldUrl !== objectUrl) {
      URL.revokeObjectURL(oldUrl);
    }

    const methodText = captureMethod ? ` · ${captureMethod}` : '';
    screenMonitorStatus.textContent = `最后更新：${new Date().toLocaleTimeString()}${methodText}`;
  } catch (err) {
    screenMonitorPlaceholder.hidden = false;
    screenMonitorPlaceholder.textContent = `截图读取失败：${err.message}`;
    screenMonitorStatus.textContent = '实时屏幕读取失败';
  } finally {
    screenshotLoading = false;
    refreshScreenshotBtn.disabled = false;
  }
}



function isNativeScreenFullscreen() {
  const current = document.fullscreenElement || document.webkitFullscreenElement;
  return current === screenMonitorPanel;
}

function isPseudoScreenFullscreen() {
  return screenMonitorPanel?.classList.contains('pseudo-fullscreen') || false;
}

function updateFullscreenButton() {
  const active = isNativeScreenFullscreen() || isPseudoScreenFullscreen();
  fullscreenScreenBtn.textContent = active ? '退出全屏' : '全屏';
  fullscreenScreenBtn.setAttribute('aria-pressed', active ? 'true' : 'false');
}

function enterPseudoScreenFullscreen() {
  if (!screenMonitorPanel) return;
  screenMonitorPanel.classList.add('pseudo-fullscreen');
  document.body.classList.add('screen-pseudo-fullscreen');
  setScreenControlsVisible(false);
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
}

function exitPseudoScreenFullscreen() {
  if (!screenMonitorPanel) return;
  screenMonitorPanel.classList.remove('pseudo-fullscreen');
  document.body.classList.remove('screen-pseudo-fullscreen');
  setScreenControlsVisible(true);
  setRemoteTextTargetActive(false);
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
}

async function toggleScreenFullscreen() {
  if (!screenMonitorPanel) return;

  if (isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
    return;
  }

  if (isNativeScreenFullscreen()) {
    try {
      if (document.exitFullscreen) {
        await document.exitFullscreen();
      } else if (document.webkitExitFullscreen) {
        document.webkitExitFullscreen();
      }
    } catch (err) {
      setRemoteControlStatus(`退出全屏失败：${err.message}`, true);
    }
    return;
  }

  try {
    if (screenMonitorPanel.requestFullscreen) {
      await screenMonitorPanel.requestFullscreen({ navigationUI: 'hide' });
    } else if (screenMonitorPanel.webkitRequestFullscreen) {
      screenMonitorPanel.webkitRequestFullscreen();
    } else {
      enterPseudoScreenFullscreen();
      return;
    }
  } catch (err) {
    // 部分移动浏览器不允许任意元素进入原生全屏，降级到页面内伪全屏。
    enterPseudoScreenFullscreen();
  }

  if (isNativeScreenFullscreen()) setScreenControlsVisible(false);
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
}

function handleFullscreenChange() {
  if (!isNativeScreenFullscreen() && isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
    return;
  }
  if (isNativeScreenFullscreen()) {
    setScreenControlsVisible(false);
  } else if (!isPseudoScreenFullscreen()) {
    setScreenControlsVisible(true);
    setRemoteTextTargetActive(false);
  }
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
}

function setRemoteControlStatus(message, isError = false) {
  remoteControlStatus.textContent = message;
  remoteControlStatus.classList.toggle('error', isError);
}

function getScreenshotContentRect() {
  const rect = serverScreenshot.getBoundingClientRect();
  const naturalWidth = serverScreenshot.naturalWidth;
  const naturalHeight = serverScreenshot.naturalHeight;

  if (!naturalWidth || !naturalHeight || !rect.width || !rect.height) {
    return rect;
  }

  const imageRatio = naturalWidth / naturalHeight;
  const boxRatio = rect.width / rect.height;

  if (boxRatio > imageRatio) {
    const height = rect.height;
    const width = height * imageRatio;
    return {
      left: rect.left + (rect.width - width) / 2,
      top: rect.top,
      width,
      height,
    };
  }

  const width = rect.width;
  const height = width / imageRatio;
  return {
    left: rect.left,
    top: rect.top + (rect.height - height) / 2,
    width,
    height,
  };
}

function getNormalizedScreenshotPoint(event) {
  const rect = getScreenshotContentRect();
  if (!rect.width || !rect.height) return null;

  const localX = event.clientX - rect.left;
  const localY = event.clientY - rect.top;
  if (localX < 0 || localY < 0 || localX > rect.width || localY > rect.height) {
    return null;
  }

  return {
    x: Math.max(0, Math.min(1, localX / rect.width)),
    y: Math.max(0, Math.min(1, localY / rect.height)),
  };
}

function scheduleScreenshotRefresh(delay = 180) {
  window.setTimeout(() => {
    void loadServerScreenshot();
  }, delay);
}

async function sendPointerAction(action, point, delta = 0) {
  if (!point) return;

  const labels = {
    click: '单击',
    double_click: '双击',
    right_click: '右键',
    scroll: delta > 0 ? '向上滚动' : '向下滚动',
  };

  try {
    setRemoteControlStatus(`正在发送：${labels[action] || action}...`);
    const data = await api('/api/screen/pointer', {
      method: 'POST',
      body: JSON.stringify({
        x: point.x,
        y: point.y,
        action,
        delta,
      }),
    });
    if (action === 'click' || action === 'double_click') {
      setRemoteTextTargetActive(Boolean(data.text_input_focused), Boolean(data.text_input_focused));
    }

    if (!data.text_input_focused) {
      setRemoteControlStatus(`${labels[action] || action}已发送 · (${data.screen_x}, ${data.screen_y})`);
    }
    scheduleScreenshotRefresh(action === 'double_click' ? 260 : 180);
  } catch (err) {
    setRemoteControlStatus(`远程鼠标操作失败：${err.message}`, true);
    writeTerminal(`远程鼠标操作失败：${err.message}`);
  }
}

async function sendRemoteText() {
  const textValue = remoteTextInput.value;
  if (!textValue) {
    setRemoteControlStatus('请输入要发送的文本。', true);
    remoteTextInput.focus();
    return;
  }

  sendRemoteTextBtn.disabled = true;
  try {
    await sendRemoteTextPayload(textValue);
    remoteTextInput.value = '';
  } catch (err) {
    setRemoteControlStatus(`文本发送失败：${err.message}`, true);
    writeTerminal(`远程文本发送失败：${err.message}`);
  } finally {
    sendRemoteTextBtn.disabled = false;
  }
}

async function sendRemoteKey(key, { announce = true, refresh = true } = {}) {
  const labels = {
    enter: 'Enter',
    esc: 'Esc',
    escape: 'Esc',
    backspace: 'Backspace',
    tab: 'Tab',
    delete: 'Delete',
    arrow_left: '←',
    arrow_up: '↑',
    arrow_right: '→',
    arrow_down: '↓',
  };
  const label = labels[key] || key;
  try {
    await api('/api/screen/key', {
      method: 'POST',
      body: JSON.stringify({ key }),
    });
    if (announce) setRemoteControlStatus(`${label} 已发送。`);
    if (refresh) scheduleScreenshotRefresh(140);
  } catch (err) {
    setRemoteControlStatus(`${label} 发送失败：${err.message}`, true);
    writeTerminal(`${label} 发送失败：${err.message}`);
  }
}

function handleScreenshotClick(event) {
  if (!serverScreenshot.classList.contains('loaded')) return;
  if (event.detail !== 1) return;

  const point = getNormalizedScreenshotPoint(event);
  if (!point) return;

  if (singleClickTimer) window.clearTimeout(singleClickTimer);
  singleClickTimer = window.setTimeout(() => {
    singleClickTimer = null;
    void sendPointerAction('click', point);
  }, 260);
}

function handleScreenshotDoubleClick(event) {
  event.preventDefault();
  if (!serverScreenshot.classList.contains('loaded')) return;

  if (singleClickTimer) {
    window.clearTimeout(singleClickTimer);
    singleClickTimer = null;
  }

  const point = getNormalizedScreenshotPoint(event);
  if (point) void sendPointerAction('double_click', point);
}

function handleScreenshotContextMenu(event) {
  event.preventDefault();
  if (!serverScreenshot.classList.contains('loaded')) return;

  if (singleClickTimer) {
    window.clearTimeout(singleClickTimer);
    singleClickTimer = null;
  }

  const point = getNormalizedScreenshotPoint(event);
  if (point) void sendPointerAction('right_click', point);
}

function handleScreenshotWheel(event) {
  if (!serverScreenshot.classList.contains('loaded')) return;

  const point = getNormalizedScreenshotPoint(event);
  if (!point) return;

  event.preventDefault();
  wheelAccumulator += event.deltaY;
  wheelPoint = point;

  if (wheelTimer) window.clearTimeout(wheelTimer);
  wheelTimer = window.setTimeout(() => {
    const magnitude = Math.max(1, Math.min(6, Math.round(Math.abs(wheelAccumulator) / 100)));
    const delta = wheelAccumulator > 0 ? -120 * magnitude : 120 * magnitude;
    const pointToSend = wheelPoint;

    wheelAccumulator = 0;
    wheelPoint = null;
    wheelTimer = null;

    void sendPointerAction('scroll', pointToSend, delta);
  }, 80);
}

function handleDesktopRemoteKeydown(event) {
  if (!isScreenFullscreenActive()) return false;
  if (isTouchKeyboardDevice()) return false;
  if (!remoteTextTargetActive) return false;
  if (isLocalEditableTarget(event.target)) return false;
  if (event.ctrlKey || event.altKey || event.metaKey) return false;

  const specialKeyMap = {
    Enter: 'enter',
    Escape: 'esc',
    Backspace: 'backspace',
    Tab: 'tab',
    Delete: 'delete',
    ArrowLeft: 'arrow_left',
    ArrowUp: 'arrow_up',
    ArrowRight: 'arrow_right',
    ArrowDown: 'arrow_down',
  };

  if (event.key.length === 1) {
    event.preventDefault();
    event.stopPropagation();
    queueDesktopRemoteText(event.key);
    return true;
  }

  const remoteKey = specialKeyMap[event.key];
  if (remoteKey) {
    event.preventDefault();
    event.stopPropagation();
    void flushDesktopTextBuffer().then(() =>
      enqueueRemoteKeyboardAction(() => sendRemoteKey(remoteKey, { announce: false, refresh: true }))
    );
    return true;
  }

  return false;
}

function sendMobileTextChunk(textValue) {
  if (!textValue || !remoteTextTargetActive) return;
  void enqueueRemoteKeyboardAction(() =>
    sendRemoteTextPayload(textValue, { announce: false, refresh: true })
  );
}

function handleMobileKeyboardBeforeInput(event) {
  if (!remoteTextTargetActive) return;

  if (event.inputType === 'deleteContentBackward') {
    event.preventDefault();
    void enqueueRemoteKeyboardAction(() => sendRemoteKey('backspace', { announce: false, refresh: true }));
    mobileRemoteKeyboardInput.value = '';
    return;
  }

  if (event.inputType === 'insertLineBreak' || event.inputType === 'insertParagraph') {
    event.preventDefault();
    void enqueueRemoteKeyboardAction(() => sendRemoteKey('enter', { announce: false, refresh: true }));
    mobileRemoteKeyboardInput.value = '';
  }
}

function handleMobileKeyboardInput(event) {
  if (!remoteTextTargetActive || mobileImeComposing) return;
  if (suppressMobileInputOnce) {
    suppressMobileInputOnce = false;
    mobileRemoteKeyboardInput.value = '';
    return;
  }

  const value = event.data || mobileRemoteKeyboardInput.value;
  mobileRemoteKeyboardInput.value = '';
  if (value) sendMobileTextChunk(value);
}

async function restartComputer() {
  if (!confirm('确认重启这台电脑？\n\n确认后将在 5 秒后强制重启。')) return;

  restartComputerBtn.disabled = true;
  restartComputerBtn.textContent = '正在发送重启命令...';

  try {
    const data = await api('/api/system/restart', {
      method: 'POST',
      body: JSON.stringify({}),
    });
    systemStatusText.textContent = data.message || '重启命令已发送。';
    writeTerminal('已发送电脑重启命令，系统将在 5 秒后重启。');
    restartComputerBtn.textContent = '等待重启...';
  } catch (err) {
    systemStatusText.textContent = `重启失败：${err.message}`;
    writeTerminal(`电脑重启失败：${err.message}`);
    restartComputerBtn.disabled = false;
    restartComputerBtn.textContent = '重启电脑';
  }
}

async function addDouyinLiveUrl() {
  const url = douyinLiveUrlInput.value.trim();
  if (!url) {
    douyinLiveUrlMessage.textContent = '请输入直播地址。';
    douyinLiveUrlInput.focus();
    return;
  }

  addDouyinLiveUrlBtn.disabled = true;
  douyinLiveUrlMessage.textContent = '正在写入...';

  try {
    const data = await api('/api/custom/douyin-live-url', {
      method: 'POST',
      body: JSON.stringify({ url }),
    });
    douyinLiveUrlMessage.textContent = '已追加到 URL_config.ini。';
    douyinLiveUrlInput.value = '';
    writeTerminal(`已新增直播地址：${data.value}`);
  } catch (err) {
    douyinLiveUrlMessage.textContent = `写入失败：${err.message}`;
    writeTerminal(`新增直播地址失败：${err.message}`);
  } finally {
    addDouyinLiveUrlBtn.disabled = false;
  }
}

applyTheme(getSavedTheme());
applyBackgroundFromStorage();

themeToggleBtn.addEventListener('click', toggleTheme);
applyBgUrlBtn.addEventListener('click', applyUrlBackground);
useBingBgBtn.addEventListener('click', applyBingBackground);
chooseLocalBgBtn.addEventListener('click', () => localBgInput.click());
localBgInput.addEventListener('change', () => {
  const file = localBgInput.files?.[0];
  if (file) applyLocalBackground(file);
  localBgInput.value = '';
});
clearBgBtn.addEventListener('click', clearBackground);
bgUrlInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') applyUrlBackground();
});

runCommandBtn.addEventListener('click', runCommand);
commandInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') runCommand();
});
reloadBtn.addEventListener('click', loadApps);
refreshLogBtn.addEventListener('click', loadLogs);
resetFormBtn.addEventListener('click', resetForm);
form.addEventListener('submit', saveApp);
addDouyinLiveUrlBtn.addEventListener('click', addDouyinLiveUrl);
douyinLiveUrlInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') addDouyinLiveUrl();
});
serverScreenshot.addEventListener('click', handleScreenshotClick);
serverScreenshot.addEventListener('dblclick', handleScreenshotDoubleClick);
serverScreenshot.addEventListener('contextmenu', handleScreenshotContextMenu);
serverScreenshot.addEventListener('wheel', handleScreenshotWheel, { passive: false });
sendRemoteTextBtn.addEventListener('click', sendRemoteText);
remoteTextInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') {
    event.preventDefault();
    void sendRemoteText();
  }
});
sendEnterBtn.addEventListener('click', () => void sendRemoteKey('enter'));
sendEscBtn.addEventListener('click', () => void sendRemoteKey('esc'));

refreshSystemStatusBtn.addEventListener('click', loadSystemStatus);
fullscreenScreenBtn.addEventListener('click', () => void toggleScreenFullscreen());
toggleScreenControlsBtn.addEventListener('click', () => {
  setScreenControlsVisible(!screenControlsVisible);
});
refreshScreenshotBtn.addEventListener('click', loadServerScreenshot);
screenshotIntervalInput.addEventListener('change', applyScreenshotInterval);
screenshotIntervalInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') {
    event.preventDefault();
    applyScreenshotInterval();
    screenshotIntervalInput.blur();
  }
});
restartComputerBtn.addEventListener('click', restartComputer);

mobileRemoteKeyboardInput.addEventListener('beforeinput', handleMobileKeyboardBeforeInput);
mobileRemoteKeyboardInput.addEventListener('input', handleMobileKeyboardInput);
mobileRemoteKeyboardInput.addEventListener('compositionstart', () => {
  mobileImeComposing = true;
});
mobileRemoteKeyboardInput.addEventListener('compositionend', (event) => {
  mobileImeComposing = false;
  const value = event.data || mobileRemoteKeyboardInput.value;
  mobileRemoteKeyboardInput.value = '';
  if (value) {
    suppressMobileInputOnce = true;
    sendMobileTextChunk(value);
    window.setTimeout(() => { suppressMobileInputOnce = false; }, 0);
  }
});
mobileRemoteKeyboardInput.addEventListener('keydown', (event) => {
  if (!remoteTextTargetActive) return;
  if (event.key === 'Enter') {
    event.preventDefault();
    void enqueueRemoteKeyboardAction(() => sendRemoteKey('enter', { announce: false, refresh: true }));
  } else if (event.key === 'Escape') {
    event.preventDefault();
    void enqueueRemoteKeyboardAction(() => sendRemoteKey('esc', { announce: false, refresh: true }));
  }
});

document.addEventListener('fullscreenchange', handleFullscreenChange);
document.addEventListener('webkitfullscreenchange', handleFullscreenChange);
document.addEventListener('keydown', (event) => {
  if (handleDesktopRemoteKeydown(event)) return;
  if (event.key === 'Escape' && isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
  }
});

document.addEventListener('paste', (event) => {
  if (!isScreenFullscreenActive() || isTouchKeyboardDevice() || !remoteTextTargetActive) return;
  if (isLocalEditableTarget(event.target)) return;
  const textValue = event.clipboardData?.getData('text/plain') || '';
  if (!textValue) return;
  event.preventDefault();
  void flushDesktopTextBuffer().then(() =>
    enqueueRemoteKeyboardAction(() => sendRemoteTextPayload(textValue, { announce: false, refresh: true }))
  );
});

setScreenControlsVisible(true);
updateFullscreenButton();
loadHealth();
loadApps();

// 系统状态：页面打开后立即读取，并每 5 秒刷新一次。
// URL 带时间戳，避免浏览器或代理缓存状态接口结果。
void loadSystemStatus();
window.setInterval(() => {
  void loadSystemStatus();
}, 5000);

// 实时屏幕：页面打开后立即读取；自动刷新间隔由页面设置并保存在 localStorage。
screenshotIntervalInput.value = String(getSavedScreenshotInterval());
void loadServerScreenshot();
startScreenshotAutoRefresh();
