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

const BING_BG_URL = 'https://api.dujin.org/bing/1920.php';
const THEME_KEY = 'launcher-theme';
const BG_MODE_KEY = 'launcher-bg-mode';
const BG_URL_KEY = 'launcher-bg-url';
const BG_LOCAL_DATA_KEY = 'launcher-bg-local-data-url';
const BG_LOCAL_NAME_KEY = 'launcher-bg-local-name';
const DB_NAME = 'win-remote-launcher-ui';
const DB_STORE = 'settings';
const DB_BG_KEY = 'background-image';
let activeObjectUrl = null;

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
    const data = await api('/api/system/status');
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
refreshSystemStatusBtn.addEventListener('click', loadSystemStatus);
restartComputerBtn.addEventListener('click', restartComputer);

loadHealth();
loadApps();
loadSystemStatus();
setInterval(loadSystemStatus, 5000);
