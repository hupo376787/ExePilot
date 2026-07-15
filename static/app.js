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
const toggleAdvancedSettingsBtn = $('toggleAdvancedSettingsBtn');
const advancedSettingsGrid = $('advancedSettingsGrid');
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
const serverScreenVideo = $('serverScreenVideo');
const webrtcStateBadge = $('webrtcStateBadge');
const toggleScreenConnectionBtn = $('toggleScreenConnectionBtn');
const fullscreenScreenBtn = $('fullscreenScreenBtn');
const toggleQualityStatsBtn = $('toggleQualityStatsBtn');
const toggleRemoteAudioBtn = $('toggleRemoteAudioBtn');
const toggleScreenControlsBtn = $('toggleScreenControlsBtn');
const screenMonitorPanel = document.querySelector('.screen-monitor-panel');
const screenMonitorPlaceholder = $('screenMonitorPlaceholder');
const screenMonitorStatus = $('screenMonitorStatus');
const qualityStatsOverlay = $('qualityStatsOverlay');
const qualityCodec = $('qualityCodec');
const qualityResolution = $('qualityResolution');
const qualityFps = $('qualityFps');
const qualityBitrate = $('qualityBitrate');
const qualityLatency = $('qualityLatency');
const qualityJitter = $('qualityJitter');
const qualityPacketLoss = $('qualityPacketLoss');
const remoteDragSelection = $('remoteDragSelection');
const remoteTextInput = $('remoteTextInput');
const sendRemoteTextBtn = $('sendRemoteTextBtn');
const remoteControlStatus = $('remoteControlStatus');
const mobileRemoteKeyboardInput = $('mobileRemoteKeyboardInput');
const remoteClipboardText = remoteTextInput;
const readRemoteClipboardBtn = $('readRemoteClipboardBtn');
const writeRemoteClipboardBtn = $('writeRemoteClipboardBtn');
const pasteRemoteClipboardBtn = $('pasteRemoteClipboardBtn');
const copyClipboardToLocalBtn = $('copyClipboardToLocalBtn');
const remoteFileInput = $('remoteFileInput');
const chooseRemoteFilesBtn = $('chooseRemoteFilesBtn');
const uploadRemoteFilesBtn = $('uploadRemoteFilesBtn');
const uploadAndPasteRemoteFilesBtn = $('uploadAndPasteRemoteFilesBtn');
const readRemoteFilesBtn = $('readRemoteFilesBtn');
const downloadRemoteFilesBtn = $('downloadRemoteFilesBtn');
const remoteFileList = $('remoteFileList');
const remoteClipboardStatus = $('remoteClipboardStatus');
const remoteComboButtons = Array.from(document.querySelectorAll('.remote-combo-btn'));
const openMobileKeyboardBtn = $('openMobileKeyboardBtn');
const systemUpdateBtn = $('systemUpdateBtn');
const systemUpdateZipInput = $('systemUpdateZipInput');
const systemUpdateFile = $('systemUpdateFile');
const systemUpdateStatus = $('systemUpdateStatus');
const systemUpdateLogBtn = $('systemUpdateLogBtn');
const systemUpdateLogPath = $('systemUpdateLogPath');
const systemUpdateLogPanel = $('systemUpdateLogPanel');
const onlineEditorOpenBtn = $('onlineEditorOpenBtn');
const onlineEditorSaveBtn = $('onlineEditorSaveBtn');
const onlineEditorSaveAsBtn = $('onlineEditorSaveAsBtn');
const onlineEditorReloadBtn = $('onlineEditorReloadBtn');
const onlineEditorNewBtn = $('onlineEditorNewBtn');
const onlineEditorClearRecentBtn = $('onlineEditorClearRecentBtn');
const onlineEditorRecentList = $('onlineEditorRecentList');
const onlineEditorText = $('onlineEditorText');
const onlineEditorCurrentName = $('onlineEditorCurrentName');
const onlineEditorCurrentPath = $('onlineEditorCurrentPath');
const onlineEditorDirtyBadge = $('onlineEditorDirtyBadge');
const onlineEditorStatus = $('onlineEditorStatus');
const onlineEditorEncoding = $('onlineEditorEncoding');
const onlineEditorNewline = $('onlineEditorNewline');
const onlineEditorSize = $('onlineEditorSize');
const remoteFileDialog = $('remoteFileDialog');
const remoteFileDialogTitle = $('remoteFileDialogTitle');
const remoteFileDialogHint = $('remoteFileDialogHint');
const remoteFilePathInput = $('remoteFilePathInput');
const remoteFileDialogMessage = $('remoteFileDialogMessage');
const remoteFileDialogCloseBtn = $('remoteFileDialogCloseBtn');
const remoteFileDialogCancelBtn = $('remoteFileDialogCancelBtn');
const remoteFileDialogConfirmBtn = $('remoteFileDialogConfirmBtn');

const BING_BG_URL = 'https://api.dujin.org/bing/1920.php';
const THEME_KEY = 'launcher-theme';
const SYSTEM_UPDATE_ID_KEY = 'exepilot:last-system-update-id';
const ONLINE_EDITOR_RECENT_KEY = 'exepilot:online-editor-recent-files';
const BG_MODE_KEY = 'launcher-bg-mode';
const BG_URL_KEY = 'launcher-bg-url';
const BG_LOCAL_DATA_KEY = 'launcher-bg-local-data-url';
const BG_LOCAL_NAME_KEY = 'launcher-bg-local-name';
const DB_NAME = 'win-remote-launcher-ui';
const DB_STORE = 'settings';
const DB_BG_KEY = 'background-image';
let activeObjectUrl = null;
let singleClickTimer = null;
let wheelTimer = null;
let wheelAccumulator = 0;
let wheelPoint = null;
let screenPeerConnection = null;
let screenRemoteStream = null;
let screenServerConnectionId = null;
let remoteAudioEnabled = false;
let screenConnectGeneration = 0;
let screenReconnectTimer = null;
let screenManuallyDisconnected = false;
let screenConnectionPhase = 'idle';
let screenStatsTimer = null;
let lastInboundBytes = null;
let lastInboundTimestamp = null;
let negotiatedScreenConfig = null;
let screenControlsVisible = false;
let qualityStatsVisible = false;
let screenFullscreenReturnScrollX = 0;
let screenFullscreenReturnScrollY = 0;
let screenFullscreenRestorePending = false;
let remoteTextTargetActive = false;
let remoteKeyboardSendChain = Promise.resolve();
const remoteHeldKeyCodes = new Set();
let mobileImeComposing = false;
let suppressMobileInputOnce = false;
let mobileTextBuffer = '';
let mobileTextTimer = null;
let remoteDragState = null;
let suppressRemoteClickUntil = 0;
const REMOTE_DRAG_THRESHOLD_PX = 8;

const ONLINE_EDITOR_MAX_RECENT = 20;
let onlineEditorFile = null;
let onlineEditorOriginalText = '';
let onlineEditorDirty = false;
let remoteFileDialogMode = 'open';


function isMobileBrowser() {
  // Do not use maxTouchPoints here: many Windows laptops have touch screens,
  // but they still need physical keyboard forwarding in fullscreen mode.
  if (navigator.userAgentData && typeof navigator.userAgentData.mobile === 'boolean') {
    return navigator.userAgentData.mobile;
  }
  return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || '');
}

function isScreenFullscreenActive() {
  return isNativeScreenFullscreen() || isPseudoScreenFullscreen();
}

function focusRemoteKeyboardSurface({ showMobileKeyboard = false } = {}) {
  if (!mobileRemoteKeyboardInput) return;
  mobileRemoteKeyboardInput.value = '';
  try {
    mobileRemoteKeyboardInput.focus({ preventScroll: true });
  } catch {
    mobileRemoteKeyboardInput.focus();
  }
  if (showMobileKeyboard && isMobileBrowser()) {
    try { navigator.virtualKeyboard?.show?.(); } catch {}
  }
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


function setAdvancedSettingsVisible(visible) {
  const isVisible = Boolean(visible);
  advancedSettingsGrid.hidden = !isVisible;
  toggleAdvancedSettingsBtn.setAttribute('aria-pressed', isVisible ? 'true' : 'false');
  toggleAdvancedSettingsBtn.textContent = isVisible ? '收起高级设置' : '高级设置';
}

function updateQualityStatsButton() {
  toggleQualityStatsBtn.textContent = qualityStatsVisible ? '隐藏质量监测' : '显示质量监测';
  toggleQualityStatsBtn.setAttribute('aria-pressed', qualityStatsVisible ? 'true' : 'false');
}

function setQualityStatsVisible(visible) {
  qualityStatsVisible = Boolean(visible);
  qualityStatsOverlay.hidden = !qualityStatsVisible;
  qualityStatsOverlay.setAttribute('aria-hidden', qualityStatsVisible ? 'false' : 'true');
  screenMonitorPanel.classList.toggle('quality-stats-visible', qualityStatsVisible);
  updateQualityStatsButton();
  if (qualityStatsVisible) void updateWebRTCStats();
}

function focusMobileRemoteKeyboard() {
  if (!isMobileBrowser() || !remoteTextTargetActive) return;
  focusRemoteKeyboardSurface({ showMobileKeyboard: true });
  window.setTimeout(() => {
    if (!remoteTextTargetActive) return;
    focusRemoteKeyboardSurface({ showMobileKeyboard: true });
  }, 60);
}

function updateMobileKeyboardButton() {
  if (!openMobileKeyboardBtn) return;
  openMobileKeyboardBtn.hidden = !(isMobileBrowser() && remoteTextTargetActive);
}

function setRemoteTextTargetActive(active, openMobileKeyboard = false) {
  remoteTextTargetActive = Boolean(active);
  screenMonitorPanel.classList.toggle('remote-text-target-active', remoteTextTargetActive);
  updateMobileKeyboardButton();

  if (remoteTextTargetActive) {
    setRemoteControlStatus(isMobileBrowser()
      ? '检测到远程文本输入框，请点击“打开键盘”。'
      : '检测到远程文本输入框，可以直接输入。');
    if (openMobileKeyboard) focusMobileRemoteKeyboard();
  } else {
    if (mobileRemoteKeyboardInput === document.activeElement) mobileRemoteKeyboardInput.blur();
    try { navigator.virtualKeyboard?.hide?.(); } catch {}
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


function setSystemUpdateStatus(message, isError = false) {
  if (!systemUpdateStatus) return;
  systemUpdateStatus.textContent = message;
  systemUpdateStatus.classList.toggle('error', Boolean(isError));
}

async function loadSystemUpdateLog({ forceOpen = true } = {}) {
  if (!systemUpdateLogPanel || !systemUpdateLogBtn) return;
  const updateId = localStorage.getItem(SYSTEM_UPDATE_ID_KEY) || '';
  const query = new URLSearchParams({ lines: '500' });
  if (updateId) query.set('update_id', updateId);
  systemUpdateLogBtn.disabled = true;
  systemUpdateLogBtn.textContent = '正在读取...';
  try {
    const data = await api(`/api/system/update/log?${query.toString()}`);
    systemUpdateLogPanel.textContent = data.content || '日志为空。';
    if (systemUpdateLogPath) systemUpdateLogPath.textContent = `日志：${data.path}`;
    if (forceOpen) systemUpdateLogPanel.hidden = false;
    systemUpdateLogBtn.textContent = systemUpdateLogPanel.hidden ? '查看更新日志' : '隐藏更新日志';
    if (!systemUpdateLogPanel.hidden) {
      systemUpdateLogPanel.scrollTop = systemUpdateLogPanel.scrollHeight;
    }
  } catch (err) {
    systemUpdateLogPanel.textContent = `读取更新日志失败：${err.message}`;
    if (forceOpen) systemUpdateLogPanel.hidden = false;
    systemUpdateLogBtn.textContent = systemUpdateLogPanel.hidden ? '查看更新日志' : '隐藏更新日志';
  } finally {
    systemUpdateLogBtn.disabled = false;
  }
}

function toggleSystemUpdateLog() {
  if (!systemUpdateLogPanel || !systemUpdateLogBtn) return;
  if (!systemUpdateLogPanel.hidden) {
    systemUpdateLogPanel.hidden = true;
    systemUpdateLogBtn.textContent = '查看更新日志';
    return;
  }
  void loadSystemUpdateLog({ forceOpen: true });
}

function formatFileSize(size) {
  const value = Number(size) || 0;
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`;
  return `${(value / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

async function waitForUpdatedServer(previousInstanceId) {
  let attempts = 0;
  let sawOffline = false;
  const maxAttempts = 300;
  while (attempts < maxAttempts) {
    attempts += 1;
    await new Promise(resolve => window.setTimeout(resolve, 2000));
    try {
      const response = await fetch(`/api/health?update_watch=${Date.now()}`, { cache: 'no-store' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (data.instance_id && data.instance_id !== previousInstanceId) {
        setSystemUpdateStatus('新版本已启动，正在刷新页面...');
        window.setTimeout(() => {
          const url = new URL(window.location.href);
          url.searchParams.set('updated', Date.now().toString());
          window.location.replace(url.toString());
        }, 800);
        return;
      }
      setSystemUpdateStatus(sawOffline ? '服务已恢复，等待新实例确认...' : '更新任务已启动，正在等待服务停止...');
    } catch {
      sawOffline = true;
      setSystemUpdateStatus('服务正在更新或安装依赖，请稍候...');
    }
  }
  systemUpdateBtn.disabled = false;
  setSystemUpdateStatus('等待服务重启超时，请到 D:\\Programs\\ExePilot\\update.log 查看详情。', true);
}

async function uploadSystemUpdatePackage(file) {
  if (!file) return;
  if (!file.name.toLowerCase().endsWith('.zip')) {
    setSystemUpdateStatus('请选择 ZIP 格式的完整 ExePilot 更新包。', true);
    return;
  }
  if (file.size > 512 * 1024 * 1024) {
    setSystemUpdateStatus('更新包不能超过 512 MB。', true);
    return;
  }
  systemUpdateFile.textContent = `${file.name} · ${formatFileSize(file.size)}`;
  const confirmed = window.confirm(`确认使用“${file.name}”更新 ExePilot？\n\n文件将覆盖 D:\\Programs\\ExePilot，随后服务会停止、安装依赖并自动重新启动。`);
  if (!confirmed) {
    setSystemUpdateStatus('已取消更新。');
    return;
  }
  systemUpdateBtn.disabled = true;
  setSystemUpdateStatus('正在上传并校验更新包，请勿关闭页面...');
  const formData = new FormData();
  formData.append('package', file, file.name);
  try {
    const data = await api('/api/system/update', { method: 'POST', body: formData });
    if (data.update_id) localStorage.setItem(SYSTEM_UPDATE_ID_KEY, data.update_id);
    if (systemUpdateLogPath && data.detail_log) systemUpdateLogPath.textContent = `日志：${data.detail_log}`;
    setSystemUpdateStatus(data.message || '更新任务已提交，等待服务重新启动...');
    window.setTimeout(() => void loadSystemUpdateLog({ forceOpen: false }), 700);
    void waitForUpdatedServer(data.instance_id || '');
  } catch (err) {
    systemUpdateBtn.disabled = false;
    setSystemUpdateStatus(`更新提交失败：${err.message}`, true);
  }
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


function normalizeOnlineEditorText(value) {
  return String(value ?? '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
}

function formatByteSize(value) {
  const bytes = Number(value || 0);
  if (!Number.isFinite(bytes) || bytes < 0) return '--';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
}

function newlineLabel(value) {
  return ({ crlf: 'CRLF', lf: 'LF', cr: 'CR', mixed: '混合' })[value] || '--';
}

function getOnlineEditorRecentFiles() {
  try {
    const value = JSON.parse(localStorage.getItem(ONLINE_EDITOR_RECENT_KEY) || '[]');
    return Array.isArray(value) ? value.filter(item => item && item.path).slice(0, ONLINE_EDITOR_MAX_RECENT) : [];
  } catch {
    return [];
  }
}

function saveOnlineEditorRecentFiles(items) {
  localStorage.setItem(ONLINE_EDITOR_RECENT_KEY, JSON.stringify(items.slice(0, ONLINE_EDITOR_MAX_RECENT)));
}

function addOnlineEditorRecentFile(file) {
  if (!file?.path) return;
  const normalized = file.path.toLocaleLowerCase();
  const items = getOnlineEditorRecentFiles().filter(item => String(item.path).toLocaleLowerCase() !== normalized);
  items.unshift({
    name: file.name || file.path.split(/[\\/]/).pop() || file.path,
    path: file.path,
    openedAt: Date.now(),
  });
  saveOnlineEditorRecentFiles(items);
  renderOnlineEditorRecentFiles();
}

function removeOnlineEditorRecentFile(path) {
  saveOnlineEditorRecentFiles(getOnlineEditorRecentFiles().filter(item => item.path !== path));
  renderOnlineEditorRecentFiles();
}

function renderOnlineEditorRecentFiles() {
  const items = getOnlineEditorRecentFiles();
  if (!items.length) {
    onlineEditorRecentList.className = 'online-editor-recent-list empty';
    onlineEditorRecentList.textContent = '暂无最近文件。';
    return;
  }

  onlineEditorRecentList.className = 'online-editor-recent-list';
  onlineEditorRecentList.innerHTML = items.map(item => `
    <article class="online-editor-recent-card" data-path="${escapeHtml(item.path)}" tabindex="0">
      <div>
        <strong title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</strong>
        <span title="${escapeHtml(item.path)}">${escapeHtml(item.path)}</span>
      </div>
      <button aria-label="从最近文件中移除" class="ghost online-editor-recent-remove" type="button">×</button>
    </article>
  `).join('');

  for (const card of onlineEditorRecentList.querySelectorAll('.online-editor-recent-card')) {
    const path = card.dataset.path;
    const open = () => void openRemoteTextFile(path);
    card.addEventListener('click', (event) => {
      if (event.target.closest('.online-editor-recent-remove')) return;
      open();
    });
    card.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        open();
      }
    });
    card.querySelector('.online-editor-recent-remove').addEventListener('click', (event) => {
      event.stopPropagation();
      removeOnlineEditorRecentFile(path);
    });
  }
}

function setOnlineEditorDirty(dirty) {
  onlineEditorDirty = Boolean(dirty);
  onlineEditorDirtyBadge.hidden = !onlineEditorDirty;
  onlineEditorDirtyBadge.textContent = onlineEditorDirty ? '未保存' : '';
  onlineEditorSaveBtn.disabled = Boolean(onlineEditorFile) && !onlineEditorDirty;
}

function updateOnlineEditorMetadata() {
  if (!onlineEditorFile) {
    onlineEditorCurrentName.textContent = '未打开文件';
    onlineEditorCurrentPath.textContent = '请点击“打开文件”并输入远程服务器文件路径';
    onlineEditorEncoding.textContent = '编码：--';
    onlineEditorNewline.textContent = '换行：--';
    onlineEditorSize.textContent = '大小：--';
    onlineEditorReloadBtn.disabled = true;
    onlineEditorSaveAsBtn.disabled = false;
    setOnlineEditorDirty(false);
    return;
  }

  onlineEditorCurrentName.textContent = onlineEditorFile.name || '未命名文本';
  onlineEditorCurrentPath.textContent = onlineEditorFile.path;
  onlineEditorEncoding.textContent = `编码：${onlineEditorFile.encoding || '--'}`;
  onlineEditorNewline.textContent = `换行：${newlineLabel(onlineEditorFile.newline)}`;
  onlineEditorSize.textContent = `大小：${formatByteSize(onlineEditorFile.size)}`;
  onlineEditorReloadBtn.disabled = false;
}

function confirmDiscardOnlineEditorChanges() {
  return !onlineEditorDirty || confirm('当前远程文件有未保存的修改，确认放弃这些修改吗？');
}

function showRemoteFileDialog(mode, initialPath = '') {
  remoteFileDialogMode = mode;
  const saving = mode === 'save-as';
  remoteFileDialogTitle.textContent = saving ? '另存为远程文件' : '打开远程文件';
  remoteFileDialogHint.textContent = saving
    ? '输入要保存到远程服务器的完整文件路径；目标目录必须已经存在。'
    : '输入远程服务器上的完整文本文件路径。';
  remoteFileDialogConfirmBtn.textContent = saving ? '保存' : '打开';
  remoteFileDialogMessage.textContent = '';
  remoteFilePathInput.value = initialPath || '';
  if (typeof remoteFileDialog.showModal === 'function') {
    remoteFileDialog.showModal();
    window.setTimeout(() => {
      remoteFilePathInput.focus();
      remoteFilePathInput.select();
    }, 0);
  } else {
    const path = prompt(remoteFileDialogTitle.textContent, initialPath || '');
    if (path) void executeRemoteFileDialog(path);
  }
}

function closeRemoteFileDialog() {
  if (remoteFileDialog.open) remoteFileDialog.close();
  remoteFileDialogMessage.textContent = '';
}

async function executeRemoteFileDialog(pathOverride = '') {
  const path = String(pathOverride || remoteFilePathInput.value || '').trim();
  if (!path) {
    remoteFileDialogMessage.textContent = '请输入远程服务器文件路径。';
    remoteFilePathInput.focus();
    return;
  }

  remoteFileDialogConfirmBtn.disabled = true;
  remoteFileDialogMessage.textContent = remoteFileDialogMode === 'save-as' ? '正在保存到远程服务器...' : '正在读取远程文件...';
  try {
    if (remoteFileDialogMode === 'save-as') {
      await saveRemoteTextFile({ path, force: false, saveAs: true });
    } else {
      await openRemoteTextFile(path, { skipDiscardConfirm: true });
    }
    closeRemoteFileDialog();
  } catch (err) {
    remoteFileDialogMessage.textContent = err.message;
  } finally {
    remoteFileDialogConfirmBtn.disabled = false;
  }
}

async function openRemoteTextFile(path, { skipDiscardConfirm = false } = {}) {
  if (!skipDiscardConfirm && !confirmDiscardOnlineEditorChanges()) return;
  onlineEditorStatus.textContent = `正在读取：${path}`;
  try {
    const data = await api('/api/files/text/open', {
      method: 'POST',
      body: JSON.stringify({ path }),
    });
    onlineEditorFile = data;
    onlineEditorOriginalText = normalizeOnlineEditorText(data.content || '');
    onlineEditorText.value = onlineEditorOriginalText;
    setOnlineEditorDirty(false);
    updateOnlineEditorMetadata();
    addOnlineEditorRecentFile(data);
    onlineEditorStatus.textContent = `已打开，远程修改时间：${data.modified_at || '--'}`;
    onlineEditorText.focus({ preventScroll: true });
  } catch (err) {
    onlineEditorStatus.textContent = `打开失败：${err.message}`;
    throw err;
  }
}

async function saveRemoteTextFile({ path = '', force = false, saveAs = false } = {}) {
  const targetPath = path || onlineEditorFile?.path || '';
  if (!targetPath) {
    showRemoteFileDialog('save-as');
    return;
  }

  const sourceFile = onlineEditorFile;
  const samePath = sourceFile && String(sourceFile.path).toLocaleLowerCase() === String(targetPath).toLocaleLowerCase();
  const payload = {
    path: targetPath,
    content: onlineEditorText.value,
    encoding: sourceFile?.encoding || 'utf-8',
    newline: sourceFile?.newline === 'mixed' ? 'lf' : (sourceFile?.newline || 'crlf'),
    expected_mtime_ns: samePath ? sourceFile?.mtime_ns ?? null : -1,
    force,
  };

  onlineEditorSaveBtn.disabled = true;
  onlineEditorStatus.textContent = `正在保存到远程服务器：${targetPath}`;
  try {
    const data = await api('/api/files/text/save', {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
    onlineEditorFile = data;
    onlineEditorOriginalText = normalizeOnlineEditorText(data.content || onlineEditorText.value);
    onlineEditorText.value = onlineEditorOriginalText;
    setOnlineEditorDirty(false);
    updateOnlineEditorMetadata();
    addOnlineEditorRecentFile(data);
    onlineEditorStatus.textContent = `${saveAs ? '已另存为' : '已保存'}：${data.path}，时间 ${data.modified_at || '--'}`;
    return data;
  } catch (err) {
    if (!force && /(已被其他程序修改|目标文件已存在)/.test(err.message) && confirm(`${err.message}\n\n仍然强制覆盖远程文件吗？`)) {
      return saveRemoteTextFile({ path: targetPath, force: true, saveAs });
    }
    onlineEditorStatus.textContent = `保存失败：${err.message}`;
    throw err;
  } finally {
    onlineEditorSaveBtn.disabled = Boolean(onlineEditorFile) && !onlineEditorDirty;
  }
}

function createBlankOnlineEditor() {
  if (!confirmDiscardOnlineEditorChanges()) return;
  onlineEditorFile = null;
  onlineEditorOriginalText = '';
  onlineEditorText.value = '';
  updateOnlineEditorMetadata();
  onlineEditorStatus.textContent = '已新建空白文本；点击“另存为”写入远程服务器。';
  onlineEditorText.focus({ preventScroll: true });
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
  const isFormData = options.body instanceof FormData;
  const headers = isFormData ? {} : { 'Content-Type': 'application/json' };
  const res = await fetch(path, {
    ...options,
    headers: {
      ...headers,
      ...(options.headers || {}),
    },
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

function updateScreenConnectionButton() {
  const connectionActive = !screenManuallyDisconnected && screenConnectionPhase === 'connected';

  toggleScreenConnectionBtn.textContent = connectionActive ? '断开连接' : '重新连接';
  toggleScreenConnectionBtn.dataset.mode = connectionActive ? 'disconnect' : 'reconnect';
  toggleScreenConnectionBtn.setAttribute('aria-label', connectionActive
    ? '仅断开当前浏览器的实时屏幕连接'
    : '重新连接实时屏幕');
}

function setScreenConnectionPhase(phase) {
  screenConnectionPhase = phase;
  updateScreenConnectionButton();
}

function setWebRTCState(text, state = 'connecting') {
  webrtcStateBadge.textContent = text;
  webrtcStateBadge.dataset.state = state;
}


async function setRemoteAudioEnabled(enabled, { announce = true } = {}) {
  remoteAudioEnabled = Boolean(enabled);
  serverScreenVideo.muted = !remoteAudioEnabled;
  serverScreenVideo.volume = 1;
  toggleRemoteAudioBtn.textContent = remoteAudioEnabled ? '关闭声音' : '开启声音';
  toggleRemoteAudioBtn.setAttribute('aria-pressed', remoteAudioEnabled ? 'true' : 'false');

  if (remoteAudioEnabled) {
    try {
      await serverScreenVideo.play();
      if (announce) screenMonitorStatus.textContent = '系统声音已开启（Opus）';
    } catch (err) {
      remoteAudioEnabled = false;
      serverScreenVideo.muted = true;
      toggleRemoteAudioBtn.textContent = '开启声音';
      toggleRemoteAudioBtn.setAttribute('aria-pressed', 'false');
      if (announce) {
        screenMonitorStatus.textContent = `浏览器阻止了有声播放：${err.message}`;
      }
    }
  } else if (announce) {
    screenMonitorStatus.textContent = '系统声音已关闭';
  }
}

function preferBrowserOpus(transceiver) {
  const receiver = window.RTCRtpReceiver;
  if (!transceiver?.setCodecPreferences || typeof receiver?.getCapabilities !== 'function') return;
  const capabilities = receiver.getCapabilities('audio');
  const codecs = capabilities?.codecs || [];
  const opus = codecs.filter(codec => String(codec.mimeType).toLowerCase() === 'audio/opus');
  if (!opus.length) throw new Error('当前浏览器没有可用的 Opus WebRTC 解码器。');
  transceiver.setCodecPreferences(opus);
}

function stopWebRTCStats() {
  if (screenStatsTimer !== null) {
    window.clearInterval(screenStatsTimer);
    screenStatsTimer = null;
  }
  lastInboundBytes = null;
  lastInboundTimestamp = null;
}

function notifyServerScreenPeerClosed(connectionId, { keepalive = false } = {}) {
  if (!connectionId) return;
  void fetch(`/api/webrtc/disconnect/${encodeURIComponent(connectionId)}`, {
    method: 'POST',
    cache: 'no-store',
    keepalive,
  }).catch(() => {
    // ICE consent timeout remains a fallback if explicit cleanup fails.
  });
}

function closeScreenPeerConnection({ keepPlaceholder = false, keepalive = false } = {}) {
  stopWebRTCStats();

  const serverConnectionId = screenServerConnectionId;
  screenServerConnectionId = null;
  if (serverConnectionId) {
    notifyServerScreenPeerClosed(serverConnectionId, { keepalive });
  }

  if (screenPeerConnection) {
    try {
      screenPeerConnection.ontrack = null;
      screenPeerConnection.onconnectionstatechange = null;
      screenPeerConnection.oniceconnectionstatechange = null;
      screenPeerConnection.close();
    } catch (_) {
      // Ignore cleanup failures.
    }
    screenPeerConnection = null;
  }

  const stream = screenRemoteStream || serverScreenVideo.srcObject;
  if (stream instanceof MediaStream) {
    for (const track of stream.getTracks()) track.stop();
  }
  screenRemoteStream = null;
  serverScreenVideo.srcObject = null;
  serverScreenVideo.classList.remove('loaded');

  if (!keepPlaceholder) {
    screenMonitorPlaceholder.hidden = false;
    screenMonitorPlaceholder.textContent = '正在建立 WebRTC H.264 连接...';
  }
}

function waitForIceGatheringComplete(pc, timeoutMs = 8000) {
  if (pc.iceGatheringState === 'complete') return Promise.resolve();

  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      pc.removeEventListener('icegatheringstatechange', checkState);
      window.clearTimeout(timer);
      resolve();
    };
    const checkState = () => {
      if (pc.iceGatheringState === 'complete') finish();
    };
    const timer = window.setTimeout(finish, timeoutMs);
    pc.addEventListener('icegatheringstatechange', checkState);
  });
}

function getRTCPeerConnectionConstructor() {
  // Always read constructors from window. This avoids accidental global-name
  // collisions and keeps compatibility with older prefixed browser builds.
  const candidates = [
    window.RTCPeerConnection,
    window.webkitRTCPeerConnection,
    window.mozRTCPeerConnection,
  ];
  return candidates.find(candidate => typeof candidate === 'function') || null;
}

function getWebRTCDiagnosticText() {
  return [
    `RTCPeerConnection=${typeof window.RTCPeerConnection}`,
    `webkitRTCPeerConnection=${typeof window.webkitRTCPeerConnection}`,
    `mozRTCPeerConnection=${typeof window.mozRTCPeerConnection}`,
    `secureContext=${String(window.isSecureContext)}`,
    `protocol=${window.location.protocol}`,
  ].join(', ');
}

function preferBrowserH264(transceiver) {
  const receiver = window.RTCRtpReceiver;
  if (!transceiver?.setCodecPreferences || typeof receiver?.getCapabilities !== 'function') return;
  const capabilities = receiver.getCapabilities('video');
  const codecs = capabilities?.codecs || [];
  const h264 = codecs.filter(codec => String(codec.mimeType).toLowerCase() === 'video/h264');
  if (!h264.length) throw new Error('当前浏览器没有可用的 H.264 WebRTC 解码器。');

  // Restrict the browser offer to H.264. The server also filters its side,
  // so VP8 / VP9 / AV1 cannot be selected during negotiation.
  transceiver.setCodecPreferences(h264);
}

function clearScreenReconnectTimer() {
  if (screenReconnectTimer !== null) {
    window.clearTimeout(screenReconnectTimer);
    screenReconnectTimer = null;
  }
}

function disconnectScreenWebRTC({ manual = true } = {}) {
  if (manual) screenManuallyDisconnected = true;

  // Invalidate every pending offer / answer callback before closing the old PC.
  screenConnectGeneration += 1;
  clearScreenReconnectTimer();
  negotiatedScreenConfig = null;
  closeScreenPeerConnection({ keepPlaceholder: true });
  setScreenConnectionPhase('disconnected');
  setWebRTCState('已断开', 'warning');

  screenMonitorPlaceholder.hidden = false;
  screenMonitorPlaceholder.textContent = '当前浏览器已断开实时屏幕，点击“重新连接”恢复。';
  screenMonitorStatus.textContent = manual
    ? '仅当前客户端连接已断开，ExePilot 服务器仍在正常运行'
    : 'WebRTC 连接已关闭';
}

function scheduleWebRTCReconnect(delay = 3000) {
  if (screenManuallyDisconnected) return;
  clearScreenReconnectTimer();
  screenReconnectTimer = window.setTimeout(() => {
    screenReconnectTimer = null;
    if (!screenManuallyDisconnected && document.visibilityState !== 'hidden') {
      void connectScreenWebRTC();
    }
  }, delay);
}

async function updateWebRTCStats() {
  const pc = screenPeerConnection;
  if (!pc || pc.connectionState !== 'connected') return;

  try {
    const reports = await pc.getStats();
    let inbound = null;
    let codec = null;
    let selectedCandidatePair = null;
    let fallbackCandidatePair = null;
    let fallbackRtt = null;

    reports.forEach((report) => {
      if (report.type === 'inbound-rtp' && !report.isRemote &&
          (report.kind === 'video' || report.mediaType === 'video')) {
        inbound = report;
      }

      if (report.type === 'transport' && report.selectedCandidatePairId) {
        const pair = reports.get(report.selectedCandidatePairId);
        if (pair) selectedCandidatePair = pair;
      }

      if (report.type === 'candidate-pair' && report.state === 'succeeded' && report.nominated) {
        fallbackCandidatePair = report;
      }

      if (report.type === 'remote-inbound-rtp' &&
          (report.kind === 'video' || report.mediaType === 'video') &&
          Number.isFinite(report.roundTripTime)) {
        fallbackRtt = report.roundTripTime;
      }
    });

    if (inbound?.codecId) codec = reports.get(inbound.codecId);
    const pair = selectedCandidatePair || fallbackCandidatePair;

    const now = performance.now();
    let bitrateKbps = null;
    if (Number.isFinite(inbound?.bytesReceived) && lastInboundBytes !== null && lastInboundTimestamp !== null) {
      const seconds = Math.max(0.001, (now - lastInboundTimestamp) / 1000);
      bitrateKbps = Math.max(
        0,
        Math.round((inbound.bytesReceived - lastInboundBytes) * 8 / seconds / 1000)
      );
    }
    if (Number.isFinite(inbound?.bytesReceived)) {
      lastInboundBytes = inbound.bytesReceived;
      lastInboundTimestamp = now;
    }

    const codecName = `${codec?.mimeType ? codec.mimeType.replace(/^video\//i, '') : 'H.264'} / Opus`;
    const width = serverScreenVideo.videoWidth || inbound?.frameWidth || 0;
    const height = serverScreenVideo.videoHeight || inbound?.frameHeight || 0;
    const fps = Math.round(inbound?.framesPerSecond || negotiatedScreenConfig?.fps || 0);

    const rttSeconds = Number.isFinite(pair?.currentRoundTripTime)
      ? pair.currentRoundTripTime
      : fallbackRtt;
    const latencyMs = Number.isFinite(rttSeconds) ? Math.round(rttSeconds * 1000) : null;
    const jitterMs = Number.isFinite(inbound?.jitter) ? Math.round(inbound.jitter * 1000) : null;

    const packetsReceived = Number(inbound?.packetsReceived || 0);
    const packetsLost = Number(inbound?.packetsLost || 0);
    const packetTotal = packetsReceived + Math.max(0, packetsLost);
    const lossPercent = packetTotal > 0
      ? Math.max(0, (Math.max(0, packetsLost) / packetTotal) * 100)
      : null;

    qualityCodec.textContent = codecName;
    qualityResolution.textContent = width && height ? `${width}×${height}` : '--';
    qualityFps.textContent = fps ? `${fps} FPS` : '--';
    qualityBitrate.textContent = bitrateKbps === null ? '--' : `${bitrateKbps} kbps`;
    qualityLatency.textContent = latencyMs === null ? '--' : `${latencyMs} ms`;
    qualityJitter.textContent = jitterMs === null ? '--' : `${jitterMs} ms`;
    qualityPacketLoss.textContent = lossPercent === null ? '--' : `${lossPercent.toFixed(2)}%`;
  } catch (_) {
    // Statistics are informational and must not interrupt the stream.
  }
}

function startWebRTCStats() {
  stopWebRTCStats();
  void updateWebRTCStats();
  screenStatsTimer = window.setInterval(() => void updateWebRTCStats(), 2000);
}

async function connectScreenWebRTC() {
  // Every reconnect is a hard restart: invalidate and close any existing or
  // half-negotiated PeerConnection first, then create a fresh one.
  screenManuallyDisconnected = false;
  const generation = ++screenConnectGeneration;
  clearScreenReconnectTimer();

  negotiatedScreenConfig = null;
  closeScreenPeerConnection();
  setScreenConnectionPhase('connecting');
  setWebRTCState('连接中', 'connecting');
  screenMonitorStatus.textContent = '正在协商 WebRTC / H.264...';

  let pc = null;

  try {
    const PeerConnection = getRTCPeerConnectionConstructor();
    if (!PeerConnection) {
      throw new Error(
        `当前浏览器未提供可用的 RTCPeerConnection 构造函数。${getWebRTCDiagnosticText()}`
      );
    }

    pc = new PeerConnection({ iceServers: [] });
    screenPeerConnection = pc;

    const videoTransceiver = pc.addTransceiver('video', { direction: 'recvonly' });
    const audioTransceiver = pc.addTransceiver('audio', { direction: 'recvonly' });
    preferBrowserH264(videoTransceiver);
    preferBrowserOpus(audioTransceiver);

    screenRemoteStream = new MediaStream();
    serverScreenVideo.srcObject = screenRemoteStream;
    serverScreenVideo.muted = !remoteAudioEnabled;
    serverScreenVideo.volume = 1;
    serverScreenVideo.playsInline = true;

    pc.addEventListener('track', (event) => {
      if (generation !== screenConnectGeneration) return;
      if (!screenRemoteStream) screenRemoteStream = new MediaStream();
      if (!screenRemoteStream.getTracks().some(track => track.id === event.track.id)) {
        screenRemoteStream.addTrack(event.track);
      }
      if (serverScreenVideo.srcObject !== screenRemoteStream) {
        serverScreenVideo.srcObject = screenRemoteStream;
      }

      event.track.addEventListener('ended', () => {
        screenRemoteStream?.removeTrack(event.track);
      });

      void serverScreenVideo.play().catch(() => {
        screenMonitorPlaceholder.hidden = false;
        screenMonitorPlaceholder.textContent = remoteAudioEnabled
          ? '浏览器阻止了有声播放，请点击“开启声音”后重试。'
          : '浏览器阻止了自动播放，请点击画面后重试。';
      });
    });

    pc.addEventListener('connectionstatechange', () => {
      if (generation !== screenConnectGeneration) return;
      const state = pc.connectionState;
      if (state === 'connected') {
        setScreenConnectionPhase('connected');
        setWebRTCState('已连接', 'connected');
        screenMonitorStatus.textContent = remoteAudioEnabled
          ? 'H.264 画面与 Opus 系统声音已连接'
          : 'H.264 画面已连接；点击“开启声音”收听系统音频';
        startWebRTCStats();
      } else if (state === 'connecting' || state === 'new') {
        setScreenConnectionPhase('connecting');
        setWebRTCState('连接中', 'connecting');
      } else if (state === 'disconnected') {
        setScreenConnectionPhase('disconnected');
        setWebRTCState('连接中断', 'warning');
        screenMonitorStatus.textContent = 'WebRTC 暂时断开，正在等待恢复...';
        window.setTimeout(() => {
          if (generation === screenConnectGeneration && pc.connectionState === 'disconnected') {
            scheduleWebRTCReconnect(500);
          }
        }, 2500);
      } else if (state === 'failed') {
        setScreenConnectionPhase('failed');
        setWebRTCState('连接失败', 'error');
        screenMonitorStatus.textContent = 'WebRTC 连接失败，将自动重连';
        scheduleWebRTCReconnect(2500);
      } else if (state === 'closed') {
        setScreenConnectionPhase('closed');
        setWebRTCState('已关闭', 'error');
        screenMonitorStatus.textContent = 'WebRTC 已关闭，将自动尝试重新连接';
        scheduleWebRTCReconnect(1000);
      }
    });

    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    await waitForIceGatheringComplete(pc);

    if (generation !== screenConnectGeneration || pc.localDescription === null) {
      pc.close();
      return;
    }

    const answer = await api('/api/webrtc/offer', {
      method: 'POST',
      body: JSON.stringify({
        sdp: pc.localDescription.sdp,
        type: pc.localDescription.type,
      }),
    });
    negotiatedScreenConfig = answer;

    if (generation !== screenConnectGeneration) {
      notifyServerScreenPeerClosed(answer.connection_id);
      pc.close();
      return;
    }

    screenServerConnectionId = answer.connection_id || null;
    await pc.setRemoteDescription({ type: answer.type, sdp: answer.sdp });
  } catch (err) {
    if (generation !== screenConnectGeneration) return;
    setScreenConnectionPhase('failed');
    setWebRTCState('连接失败', 'error');
    screenMonitorPlaceholder.hidden = false;
    screenMonitorPlaceholder.textContent = `WebRTC 连接失败：${err.message}`;
    const missingBrowserApi = !getRTCPeerConnectionConstructor();
    screenMonitorStatus.textContent = missingBrowserApi
      ? '浏览器 WebRTC API 不可用，请使用最新版 Chrome / Edge / Firefox 的普通网页标签页'
      : '请确认已安装 aiortc，并放行 Tailscale UDP 流量';
    writeTerminal(`WebRTC 实时屏幕连接失败：${err.message}`);
    closeScreenPeerConnection({ keepPlaceholder: true });
    // Browser API availability will not recover by retrying every few seconds.
    // Network/signalling errors can still be retried automatically.
    if (!missingBrowserApi) scheduleWebRTCReconnect(5000);
  }
}

// The screen is a continuous WebRTC stream, so input actions do not need to
// request another JPEG frame. Keep this helper for the existing control code.
function scheduleScreenshotRefresh() {}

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

function rememberFullscreenScrollPosition() {
  screenFullscreenReturnScrollX = window.scrollX || document.documentElement.scrollLeft || 0;
  screenFullscreenReturnScrollY = window.scrollY || document.documentElement.scrollTop || 0;
  screenFullscreenRestorePending = true;
}

function restoreFullscreenScrollPosition() {
  if (!screenFullscreenRestorePending) return;

  const left = screenFullscreenReturnScrollX;
  const top = screenFullscreenReturnScrollY;
  screenFullscreenRestorePending = false;

  const restore = () => {
    window.scrollTo({ left, top, behavior: 'auto' });
  };

  // Fullscreen exit and the focused fullscreen button can both trigger a later
  // browser scroll. Restore on two animation frames and once after layout settles.
  window.requestAnimationFrame(() => {
    restore();
    window.requestAnimationFrame(restore);
  });
  window.setTimeout(restore, 80);
}

function blurFullscreenTrigger() {
  const active = document.activeElement;
  if (active instanceof HTMLElement) active.blur();
}

function enterPseudoScreenFullscreen() {
  if (!screenMonitorPanel) return;
  screenMonitorPanel.classList.add('pseudo-fullscreen');
  document.body.classList.add('screen-pseudo-fullscreen');
  setScreenControlsVisible(false);
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
  window.requestAnimationFrame(focusRemoteKeyboardSurface);
}

function exitPseudoScreenFullscreen() {
  if (!screenMonitorPanel) return;
  blurFullscreenTrigger();
  screenMonitorPanel.classList.remove('pseudo-fullscreen');
  document.body.classList.remove('screen-pseudo-fullscreen');
  setScreenControlsVisible(false);
  setRemoteTextTargetActive(false);
  void releaseAllRemoteKeys({ keepalive: true });
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
  restoreFullscreenScrollPosition();
}

async function toggleScreenFullscreen() {
  if (!screenMonitorPanel) return;

  if (isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
    return;
  }

  if (isNativeScreenFullscreen()) {
    blurFullscreenTrigger();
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

  rememberFullscreenScrollPosition();
  blurFullscreenTrigger();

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
  if (isScreenFullscreenActive()) window.requestAnimationFrame(focusRemoteKeyboardSurface);
}

function handleFullscreenChange() {
  if (!isNativeScreenFullscreen() && isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
    return;
  }
  if (isNativeScreenFullscreen()) {
    setScreenControlsVisible(false);
    window.requestAnimationFrame(focusRemoteKeyboardSurface);
  } else if (!isPseudoScreenFullscreen()) {
    setScreenControlsVisible(false);
    setRemoteTextTargetActive(false);
    void releaseAllRemoteKeys({ keepalive: true });
    restoreFullscreenScrollPosition();
  }
  updateFullscreenButton();
  scheduleScreenshotRefresh(80);
}

function setRemoteControlStatus(message, isError = false) {
  remoteControlStatus.textContent = message;
  remoteControlStatus.classList.toggle('error', isError);
}

function getScreenshotContentRect() {
  const rect = serverScreenVideo.getBoundingClientRect();
  const naturalWidth = serverScreenVideo.videoWidth;
  const naturalHeight = serverScreenVideo.videoHeight;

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

function getClampedNormalizedScreenshotPoint(event) {
  const rect = getScreenshotContentRect();
  if (!rect.width || !rect.height) return null;

  const localX = Math.max(0, Math.min(rect.width, event.clientX - rect.left));
  const localY = Math.max(0, Math.min(rect.height, event.clientY - rect.top));
  return {
    x: Math.max(0, Math.min(1, localX / rect.width)),
    y: Math.max(0, Math.min(1, localY / rect.height)),
  };
}

function hideRemoteDragSelection() {
  if (!remoteDragSelection) return;
  remoteDragSelection.hidden = true;
  remoteDragSelection.style.left = '';
  remoteDragSelection.style.top = '';
  remoteDragSelection.style.width = '';
  remoteDragSelection.style.height = '';
}

function updateRemoteDragSelection(startClientX, startClientY, currentClientX, currentClientY) {
  if (!remoteDragSelection) return;
  const frame = serverScreenVideo.closest('.screen-monitor-frame');
  const contentRect = getScreenshotContentRect();
  const frameRect = frame?.getBoundingClientRect();
  if (!frameRect || !contentRect.width || !contentRect.height) return;

  const contentRight = contentRect.left + contentRect.width;
  const contentBottom = contentRect.top + contentRect.height;
  const startX = Math.max(contentRect.left, Math.min(contentRight, startClientX));
  const startY = Math.max(contentRect.top, Math.min(contentBottom, startClientY));
  const currentX = Math.max(contentRect.left, Math.min(contentRight, currentClientX));
  const currentY = Math.max(contentRect.top, Math.min(contentBottom, currentClientY));

  remoteDragSelection.style.left = `${Math.min(startX, currentX) - frameRect.left}px`;
  remoteDragSelection.style.top = `${Math.min(startY, currentY) - frameRect.top}px`;
  remoteDragSelection.style.width = `${Math.max(1, Math.abs(currentX - startX))}px`;
  remoteDragSelection.style.height = `${Math.max(1, Math.abs(currentY - startY))}px`;
  remoteDragSelection.hidden = false;
}

async function sendRemoteDrag(startPoint, endPoint) {
  if (!startPoint || !endPoint) return;
  try {
    setRemoteControlStatus('正在发送框选/拖拽操作...');
    const data = await api('/api/screen/drag', {
      method: 'POST',
      body: JSON.stringify({
        start_x: startPoint.x,
        start_y: startPoint.y,
        end_x: endPoint.x,
        end_y: endPoint.y,
        duration_ms: 220,
      }),
    });
    setRemoteTextTargetActive(false, false);
    setRemoteControlStatus(
      `框选/拖拽已发送 · (${data.start_screen_x}, ${data.start_screen_y}) → (${data.end_screen_x}, ${data.end_screen_y})`
    );
  } catch (err) {
    setRemoteControlStatus(`框选/拖拽失败：${err.message}`, true);
    writeTerminal(`远程框选/拖拽失败：${err.message}`);
  }
}

function handleRemoteDragPointerDown(event) {
  if (!serverScreenVideo.classList.contains('loaded')) return;
  if (event.pointerType === 'mouse' && event.button !== 0) return;

  const point = getNormalizedScreenshotPoint(event);
  if (!point) return;

  // Desktop browsers use this hidden focus surface for forwarding physical
  // keyboard events when the screen is not in fullscreen mode. On mobile we
  // defer focus until pointerup so a drag gesture does not pop up the IME.
  if (!isMobileBrowser()) focusRemoteKeyboardSurface();

  if (singleClickTimer) {
    window.clearTimeout(singleClickTimer);
    singleClickTimer = null;
  }

  remoteDragState = {
    pointerId: event.pointerId,
    startPoint: point,
    endPoint: point,
    startClientX: event.clientX,
    startClientY: event.clientY,
    dragging: false,
  };

  try {
    serverScreenVideo.setPointerCapture(event.pointerId);
  } catch {
    // Pointer capture is a convenience; dragging still works without it.
  }
}

function handleRemoteDragPointerMove(event) {
  const state = remoteDragState;
  if (!state || state.pointerId !== event.pointerId) return;

  const endPoint = getClampedNormalizedScreenshotPoint(event);
  if (!endPoint) return;
  state.endPoint = endPoint;

  const distance = Math.hypot(
    event.clientX - state.startClientX,
    event.clientY - state.startClientY,
  );
  if (!state.dragging && distance >= REMOTE_DRAG_THRESHOLD_PX) {
    state.dragging = true;
    setRemoteTextTargetActive(false, false);
    mobileRemoteKeyboardInput?.blur();
    screenMonitorPanel.classList.add('remote-dragging');
  }

  if (!state.dragging) return;
  event.preventDefault();
  updateRemoteDragSelection(
    state.startClientX,
    state.startClientY,
    event.clientX,
    event.clientY,
  );
}

function finishRemoteDragPointer(event, { cancelled = false } = {}) {
  const state = remoteDragState;
  if (!state || state.pointerId !== event.pointerId) return false;

  remoteDragState = null;
  screenMonitorPanel.classList.remove('remote-dragging');
  try {
    serverScreenVideo.releasePointerCapture(event.pointerId);
  } catch {
    // Ignore if the browser already released capture.
  }

  if (!state.dragging || cancelled) {
    hideRemoteDragSelection();
    return false;
  }

  event.preventDefault();
  event.stopPropagation();
  suppressRemoteClickUntil = performance.now() + 600;
  const endPoint = getClampedNormalizedScreenshotPoint(event) || state.endPoint;
  hideRemoteDragSelection();
  void enqueueRemoteKeyboardAction(() => sendRemoteDrag(state.startPoint, endPoint));
  return true;
}

function handleRemoteDragPointerUp(event) {
  finishRemoteDragPointer(event);
}

function handleRemoteDragPointerCancel(event) {
  finishRemoteDragPointer(event, { cancelled: true });
}

function scheduleScreenshotRefresh() {
  // WebRTC continuously updates the video; no manual frame refresh is needed.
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
      if (data.text_input_focused === true) {
        setRemoteTextTargetActive(true, false);
      } else {
        setRemoteTextTargetActive(false, false);
        if (data.text_input_focused == null && isMobileBrowser()) {
          setRemoteControlStatus('无法确认远程控件类型，未打开键盘。');
        }
      }
    }

    if (data.text_input_focused !== true && !isMobileBrowser()) {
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


async function sendRemoteKeyboardEvent({ key = '', code = '', eventType = 'press', ctrl = false, alt = false, shift = false, meta = false }, { announce = false } = {}) {
  const data = await api('/api/screen/keyboard', {
    method: 'POST',
    body: JSON.stringify({ key, code, event_type: eventType, ctrl, alt, shift, meta }),
  });
  if (announce) {
    const modifiers = [ctrl && 'Ctrl', alt && 'Alt', shift && 'Shift', meta && 'Win'].filter(Boolean);
    const label = [...modifiers, key || code].join('+');
    setRemoteControlStatus(`${label} 已发送。`);
  }
  return data;
}

async function releaseAllRemoteKeys({ keepalive = false } = {}) {
  remoteHeldKeyCodes.clear();
  try {
    await fetch('/api/screen/keyboard/release-all', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}',
      keepalive,
    });
  } catch {
    // Best effort during blur, navigation, and fullscreen exit.
  }
}

function setRemoteClipboardStatus(message, isError = false) {
  remoteClipboardStatus.textContent = message;
  remoteClipboardStatus.classList.toggle('error', isError);
}

function formatFileSize(size) {
  if (!Number.isFinite(size)) return '';
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  if (size < 1024 * 1024 * 1024) return `${(size / 1024 / 1024).toFixed(1)} MB`;
  return `${(size / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

function renderRemoteFileItems(items, prefix = '') {
  if (!items?.length) {
    remoteFileList.textContent = '没有文件。';
    return;
  }
  remoteFileList.innerHTML = items.map((item) => {
    const name = escapeHtml(item.name || item.path || '未命名');
    const meta = item.is_dir ? '文件夹' : formatFileSize(item.size);
    const existsText = item.exists === false ? ' · 文件不存在' : '';
    return `<div class="remote-file-item"><strong>${name}</strong><span>${escapeHtml(meta)}${existsText}</span></div>`;
  }).join('');
  if (prefix) setRemoteClipboardStatus(prefix);
}

async function readRemoteClipboardText() {
  readRemoteClipboardBtn.disabled = true;
  try {
    const data = await api('/api/clipboard/text');
    remoteClipboardText.value = data.text || '';
    setRemoteClipboardStatus(`已读取远程剪贴板，共 ${remoteClipboardText.value.length} 个字符。`);
  } catch (err) {
    setRemoteClipboardStatus(`读取远程剪贴板失败：${err.message}`, true);
  } finally {
    readRemoteClipboardBtn.disabled = false;
  }
}

async function writeRemoteClipboardText({ paste = false } = {}) {
  const text = remoteClipboardText.value;
  const button = paste ? pasteRemoteClipboardBtn : writeRemoteClipboardBtn;
  button.disabled = true;
  try {
    await api(paste ? '/api/clipboard/text/paste' : '/api/clipboard/text', {
      method: paste ? 'POST' : 'PUT',
      body: JSON.stringify({ text }),
    });
    setRemoteClipboardStatus(paste ? '文字已写入远程剪贴板并发送 Ctrl+V。' : '文字已写入远程剪贴板。');
  } catch (err) {
    setRemoteClipboardStatus(`写入远程剪贴板失败：${err.message}`, true);
  } finally {
    button.disabled = false;
  }
}

async function copyRemoteClipboardTextToLocal() {
  const text = remoteClipboardText.value;
  if (!text) {
    setRemoteClipboardStatus('没有可复制的文字。', true);
    return;
  }

  let copied = false;
  let lastError = null;
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
    } catch (err) {
      lastError = err;
    }
  }

  if (!copied) {
    try {
      remoteClipboardText.focus();
      remoteClipboardText.select();
      remoteClipboardText.setSelectionRange(0, remoteClipboardText.value.length);
      copied = document.execCommand('copy');
    } catch (err) {
      lastError = err;
    }
  }

  if (copied) {
    setRemoteClipboardStatus('文字已复制到本机剪贴板。');
  } else {
    remoteClipboardText.focus();
    remoteClipboardText.select();
    setRemoteClipboardStatus(`自动复制失败，请手动复制：${lastError?.message || '浏览器拒绝复制操作'}`, true);
  }
}

function updateSelectedLocalFiles() {
  const files = Array.from(remoteFileInput.files || []);
  if (!files.length) {
    remoteFileList.textContent = '尚未选择或读取文件。';
    return;
  }
  renderRemoteFileItems(files.map((file) => ({ name: file.name, size: file.size, exists: true, is_dir: false })));
  setRemoteClipboardStatus(`已选择 ${files.length} 个本机文件。`);
}

async function uploadRemoteFiles({ paste = false } = {}) {
  const files = Array.from(remoteFileInput.files || []);
  if (!files.length) {
    setRemoteClipboardStatus('请先选择本机文件。', true);
    remoteFileInput.click();
    return;
  }

  const button = paste ? uploadAndPasteRemoteFilesBtn : uploadRemoteFilesBtn;
  button.disabled = true;
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file, file.name));
  try {
    const data = await api(`/api/clipboard/files/upload?paste=${paste ? 'true' : 'false'}`, {
      method: 'POST',
      body: formData,
    });
    renderRemoteFileItems(data.files || []);
    setRemoteClipboardStatus(paste
      ? `已上传 ${data.files?.length || files.length} 个文件，并向远程窗口发送 Ctrl+V。`
      : `已上传 ${data.files?.length || files.length} 个文件到远程剪贴板。`);
  } catch (err) {
    setRemoteClipboardStatus(`上传文件失败：${err.message}`, true);
  } finally {
    button.disabled = false;
  }
}

async function readRemoteClipboardFiles() {
  readRemoteFilesBtn.disabled = true;
  try {
    const data = await api('/api/clipboard/files');
    renderRemoteFileItems(data.files || []);
    setRemoteClipboardStatus(data.files?.length
      ? `远程剪贴板中有 ${data.files.length} 个文件或文件夹。`
      : '远程剪贴板中没有文件。');
  } catch (err) {
    setRemoteClipboardStatus(`读取远程文件失败：${err.message}`, true);
  } finally {
    readRemoteFilesBtn.disabled = false;
  }
}

function downloadRemoteClipboardFiles() {
  setRemoteClipboardStatus('正在准备下载远程剪贴板文件...');
  const link = document.createElement('a');
  link.href = `/api/clipboard/files/download?t=${Date.now()}`;
  link.download = '';
  document.body.appendChild(link);
  link.click();
  link.remove();
}

function handleMobileScreenshotPointerUp(event) {
  // Do not focus the hidden input for every tap. A confirmed text field shows
  // a dedicated button, which supplies the direct gesture required by mobile browsers.
}

function handleScreenshotClick(event) {
  if (performance.now() < suppressRemoteClickUntil) return;
  if (!serverScreenVideo.classList.contains('loaded')) return;
  if (event.detail !== 1) return;

  const point = getNormalizedScreenshotPoint(event);
  if (!point) return;

  const modifierHeld = Array.from(remoteHeldKeyCodes).some((code) =>
    /^(Control|Shift|Alt|Meta)(Left|Right)$/.test(code)
  );
  if (modifierHeld) {
    // Do not wait for double-click detection while Ctrl/Shift is held. The
    // click must stay between the remote modifier keydown and keyup events.
    void enqueueRemoteKeyboardAction(() => sendPointerAction('click', point));
    return;
  }

  if (singleClickTimer) window.clearTimeout(singleClickTimer);
  singleClickTimer = window.setTimeout(() => {
    singleClickTimer = null;
    void enqueueRemoteKeyboardAction(() => sendPointerAction('click', point));
  }, 260);
}

function handleScreenshotDoubleClick(event) {
  if (performance.now() < suppressRemoteClickUntil) return;
  event.preventDefault();
  if (!serverScreenVideo.classList.contains('loaded')) return;

  if (singleClickTimer) {
    window.clearTimeout(singleClickTimer);
    singleClickTimer = null;
  }

  const point = getNormalizedScreenshotPoint(event);
  if (point) void enqueueRemoteKeyboardAction(() => sendPointerAction('double_click', point));
}

function handleScreenshotContextMenu(event) {
  if (performance.now() < suppressRemoteClickUntil) return;
  event.preventDefault();
  if (!serverScreenVideo.classList.contains('loaded')) return;

  if (singleClickTimer) {
    window.clearTimeout(singleClickTimer);
    singleClickTimer = null;
  }

  const point = getNormalizedScreenshotPoint(event);
  if (point) void enqueueRemoteKeyboardAction(() => sendPointerAction('right_click', point));
}

function handleScreenshotWheel(event) {
  if (!serverScreenVideo.classList.contains('loaded')) return;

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

    void enqueueRemoteKeyboardAction(() => sendPointerAction('scroll', pointToSend, delta));
  }, 80);
}

function shouldCaptureDesktopRemoteKeyboard(event) {
  if (isMobileBrowser()) return false;
  const keyboardSurfaceFocused = document.activeElement === mobileRemoteKeyboardInput;
  if (!isScreenFullscreenActive() && !keyboardSurfaceFocused) return false;
  if (isLocalEditableTarget(event.target) && event.target !== mobileRemoteKeyboardInput) return false;
  return Boolean(event.code && event.code !== 'Unidentified');
}

function stopLocalKeyboardEvent(event) {
  event.preventDefault();
  event.stopPropagation();
  event.stopImmediatePropagation();
}

function handleDesktopRemoteKeydown(event) {
  if (!shouldCaptureDesktopRemoteKeyboard(event)) return false;
  stopLocalKeyboardEvent(event);

  const code = event.code;
  // Browsers may emit repeated keydown events while a key is held. Forward the
  // repeats for normal keys, but send modifier-down only once.
  const isModifier = /^(Control|Shift|Alt|Meta)(Left|Right)$/.test(code);
  if (isModifier && remoteHeldKeyCodes.has(code)) return true;
  remoteHeldKeyCodes.add(code);

  void enqueueRemoteKeyboardAction(() => sendRemoteKeyboardEvent({
    key: event.key || '',
    code,
    eventType: 'down',
  }));
  return true;
}

function handleDesktopRemoteKeyup(event) {
  if (!shouldCaptureDesktopRemoteKeyboard(event)) return false;
  stopLocalKeyboardEvent(event);

  const code = event.code;
  remoteHeldKeyCodes.delete(code);
  void enqueueRemoteKeyboardAction(() => sendRemoteKeyboardEvent({
    key: event.key || '',
    code,
    eventType: 'up',
  }));
  return true;
}


function flushMobileTextBuffer() {
  if (mobileTextTimer) {
    window.clearTimeout(mobileTextTimer);
    mobileTextTimer = null;
  }
  const textValue = mobileTextBuffer;
  mobileTextBuffer = '';
  if (!textValue || !remoteTextTargetActive) return;
  void enqueueRemoteKeyboardAction(() =>
    sendRemoteTextPayload(textValue, { announce: false, refresh: true })
  );
}

function sendMobileTextChunk(textValue) {
  if (!textValue || !remoteTextTargetActive) return;
  mobileTextBuffer += textValue;
  if (mobileTextTimer) window.clearTimeout(mobileTextTimer);
  mobileTextTimer = window.setTimeout(flushMobileTextBuffer, 90);
}

function handleMobileKeyboardBeforeInput(event) {
  if (!isMobileBrowser()) {
    event.preventDefault();
    mobileRemoteKeyboardInput.value = '';
    return;
  }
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
  if (!isMobileBrowser()) {
    mobileRemoteKeyboardInput.value = '';
    return;
  }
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
  const sourceText = douyinLiveUrlInput.value.trim();
  if (!sourceText) {
    douyinLiveUrlMessage.textContent = '请输入直播地址或包含直播链接的文本。';
    douyinLiveUrlInput.focus();
    return;
  }

  addDouyinLiveUrlBtn.disabled = true;
  douyinLiveUrlMessage.textContent = '正在提取并写入...';

  try {
    const data = await api('/api/custom/douyin-live-url', {
      method: 'POST',
      body: JSON.stringify({ url: sourceText }),
    });
    douyinLiveUrlMessage.textContent = data.extracted
      ? `已提取并追加：${data.value}`
      : `已追加：${data.value}`;
    douyinLiveUrlInput.value = '';
    writeTerminal(`${data.extracted ? '已从文本提取并新增直播地址' : '已新增直播地址'}：${data.value}`);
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
toggleAdvancedSettingsBtn.addEventListener('click', () => {
  setAdvancedSettingsVisible(advancedSettingsGrid.hidden);
});
refreshLogBtn.addEventListener('click', loadLogs);
resetFormBtn.addEventListener('click', resetForm);
form.addEventListener('submit', saveApp);
addDouyinLiveUrlBtn.addEventListener('click', addDouyinLiveUrl);
douyinLiveUrlInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') addDouyinLiveUrl();
});
serverScreenVideo.addEventListener('loadedmetadata', () => {
  serverScreenVideo.classList.add('loaded');
  screenMonitorPlaceholder.hidden = true;
  void serverScreenVideo.play().catch(() => {});
});
serverScreenVideo.addEventListener('playing', () => {
  serverScreenVideo.classList.add('loaded');
  screenMonitorPlaceholder.hidden = true;
});
serverScreenVideo.addEventListener('error', () => {
  screenMonitorPlaceholder.hidden = false;
  screenMonitorPlaceholder.textContent = '实时视频播放失败，正在自动重连...';
});
serverScreenVideo.addEventListener('pointerdown', handleRemoteDragPointerDown);
serverScreenVideo.addEventListener('pointermove', handleRemoteDragPointerMove);
serverScreenVideo.addEventListener('pointerup', handleRemoteDragPointerUp);
serverScreenVideo.addEventListener('pointerup', handleMobileScreenshotPointerUp);
serverScreenVideo.addEventListener('pointercancel', handleRemoteDragPointerCancel);
serverScreenVideo.addEventListener('lostpointercapture', (event) => {
  if (remoteDragState?.pointerId === event.pointerId && remoteDragState.dragging) {
    finishRemoteDragPointer(event, { cancelled: true });
  }
});
serverScreenVideo.addEventListener('click', handleScreenshotClick);
serverScreenVideo.addEventListener('dblclick', handleScreenshotDoubleClick);
serverScreenVideo.addEventListener('contextmenu', handleScreenshotContextMenu);
serverScreenVideo.addEventListener('wheel', handleScreenshotWheel, { passive: false });
sendRemoteTextBtn.addEventListener('click', sendRemoteText);
remoteTextInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    void sendRemoteText();
  }
});

remoteComboButtons.forEach((button) => {
  button.addEventListener('click', () => {
    void enqueueRemoteKeyboardAction(() => sendRemoteKeyboardEvent({
      key: button.dataset.key || '',
      code: button.dataset.code || '',
      ctrl: button.dataset.ctrl === 'true',
      alt: button.dataset.alt === 'true',
      shift: button.dataset.shift === 'true',
      meta: button.dataset.meta === 'true',
    }, { announce: true }));
  });
});
readRemoteClipboardBtn.addEventListener('click', () => void readRemoteClipboardText());
writeRemoteClipboardBtn.addEventListener('click', () => void writeRemoteClipboardText());
pasteRemoteClipboardBtn.addEventListener('click', () => void writeRemoteClipboardText({ paste: true }));
copyClipboardToLocalBtn.addEventListener('click', () => void copyRemoteClipboardTextToLocal());
chooseRemoteFilesBtn.addEventListener('click', () => remoteFileInput.click());
remoteFileInput.addEventListener('change', updateSelectedLocalFiles);
uploadRemoteFilesBtn.addEventListener('click', () => void uploadRemoteFiles());
uploadAndPasteRemoteFilesBtn.addEventListener('click', () => void uploadRemoteFiles({ paste: true }));
readRemoteFilesBtn.addEventListener('click', () => void readRemoteClipboardFiles());
downloadRemoteFilesBtn.addEventListener('click', downloadRemoteClipboardFiles);

onlineEditorOpenBtn.addEventListener('click', () => {
  if (!confirmDiscardOnlineEditorChanges()) return;
  showRemoteFileDialog('open', onlineEditorFile?.path || '');
});
onlineEditorSaveBtn.addEventListener('click', () => void saveRemoteTextFile());
onlineEditorSaveAsBtn.addEventListener('click', () => showRemoteFileDialog('save-as', onlineEditorFile?.path || ''));
onlineEditorReloadBtn.addEventListener('click', () => {
  if (!onlineEditorFile || !confirmDiscardOnlineEditorChanges()) return;
  void openRemoteTextFile(onlineEditorFile.path, { skipDiscardConfirm: true });
});
onlineEditorNewBtn.addEventListener('click', createBlankOnlineEditor);
onlineEditorClearRecentBtn.addEventListener('click', () => {
  if (!getOnlineEditorRecentFiles().length || confirm('确认清空最近文件列表？这不会删除远程文件。')) {
    localStorage.removeItem(ONLINE_EDITOR_RECENT_KEY);
    renderOnlineEditorRecentFiles();
  }
});
onlineEditorText.addEventListener('input', () => {
  setOnlineEditorDirty(onlineEditorText.value !== onlineEditorOriginalText);
  onlineEditorStatus.textContent = onlineEditorDirty ? '内容已修改，尚未保存到远程服务器。' : '内容与远程文件一致。';
});
onlineEditorText.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
    event.preventDefault();
    void saveRemoteTextFile();
  }
});
remoteFileDialogCloseBtn.addEventListener('click', closeRemoteFileDialog);
remoteFileDialogCancelBtn.addEventListener('click', closeRemoteFileDialog);
remoteFileDialogConfirmBtn.addEventListener('click', () => void executeRemoteFileDialog());
remoteFilePathInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') {
    event.preventDefault();
    void executeRemoteFileDialog();
  }
});
remoteFileDialog.addEventListener('click', (event) => {
  if (event.target === remoteFileDialog) closeRemoteFileDialog();
});

systemUpdateBtn.addEventListener('click', () => {
  systemUpdateZipInput.value = '';
  systemUpdateZipInput.click();
});
systemUpdateLogBtn?.addEventListener('click', toggleSystemUpdateLog);
systemUpdateZipInput.addEventListener('change', () => {
  const file = systemUpdateZipInput.files?.[0] || null;
  if (file) void uploadSystemUpdatePackage(file);
});
openMobileKeyboardBtn.addEventListener('click', (event) => {
  event.preventDefault();
  event.stopPropagation();
  if (!remoteTextTargetActive) return;
  focusMobileRemoteKeyboard();
});

refreshSystemStatusBtn.addEventListener('click', loadSystemStatus);
toggleScreenConnectionBtn.addEventListener('click', () => {
  const active = !screenManuallyDisconnected && screenConnectionPhase === 'connected';

  if (active) {
    disconnectScreenWebRTC({ manual: true });
    return;
  }

  // connectScreenWebRTC() always closes an existing / half-open PC first, so
  // repeated clicks during negotiation perform a real disconnect + reconnect.
  void connectScreenWebRTC();
});
fullscreenScreenBtn.addEventListener('click', () => void toggleScreenFullscreen());
toggleScreenControlsBtn.addEventListener('click', () => {
  setScreenControlsVisible(!screenControlsVisible);
});
toggleQualityStatsBtn.addEventListener('click', () => {
  setQualityStatsVisible(!qualityStatsVisible);
});
toggleRemoteAudioBtn.addEventListener('click', () => {
  void setRemoteAudioEnabled(!remoteAudioEnabled);
});
restartComputerBtn.addEventListener('click', restartComputer);

mobileRemoteKeyboardInput.addEventListener('beforeinput', handleMobileKeyboardBeforeInput);
mobileRemoteKeyboardInput.addEventListener('input', handleMobileKeyboardInput);
mobileRemoteKeyboardInput.addEventListener('compositionstart', () => {
  if (!isMobileBrowser()) return;
  mobileImeComposing = true;
});
mobileRemoteKeyboardInput.addEventListener('compositionend', (event) => {
  if (!isMobileBrowser()) {
    mobileRemoteKeyboardInput.value = '';
    return;
  }
  mobileImeComposing = false;
  const value = event.data || mobileRemoteKeyboardInput.value;
  mobileRemoteKeyboardInput.value = '';
  if (value) {
    suppressMobileInputOnce = true;
    sendMobileTextChunk(value);
    window.setTimeout(() => { suppressMobileInputOnce = false; }, 0);
  }
});
mobileRemoteKeyboardInput.addEventListener('paste', (event) => {
  event.preventDefault();
  if (!isMobileBrowser() || !remoteTextTargetActive) return;
  const text = event.clipboardData?.getData('text/plain') || '';
  if (text) sendMobileTextChunk(text);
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
window.addEventListener('keydown', (event) => {
  if (handleDesktopRemoteKeydown(event)) return;
  if (event.key === 'Escape' && isPseudoScreenFullscreen()) {
    exitPseudoScreenFullscreen();
  }
}, true);
window.addEventListener('keyup', (event) => {
  handleDesktopRemoteKeyup(event);
}, true);
window.addEventListener('blur', () => {
  void releaseAllRemoteKeys({ keepalive: true });
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) void releaseAllRemoteKeys({ keepalive: true });
});
window.addEventListener('pagehide', () => {
  void releaseAllRemoteKeys({ keepalive: true });
});



window.addEventListener('beforeunload', (event) => {
  if (!onlineEditorDirty) return;
  event.preventDefault();
  event.returnValue = '';
});

renderOnlineEditorRecentFiles();
updateOnlineEditorMetadata();
setAdvancedSettingsVisible(false);
setScreenConnectionPhase('connecting');
setScreenControlsVisible(false);
setQualityStatsVisible(false);
updateFullscreenButton();
loadHealth();
loadApps();

// 系统状态：页面打开后立即读取，并每 5 秒刷新一次。
// URL 带时间戳，避免浏览器或代理缓存状态接口结果。
void loadSystemStatus();
window.setInterval(() => {
  void loadSystemStatus();
}, 5000);

// WebRTC 实时屏幕：页面打开后自动建连，不再轮询 JPEG 截图。
void connectScreenWebRTC();

document.addEventListener('visibilitychange', () => {
  if (!screenManuallyDisconnected && document.visibilityState === 'visible' &&
      (!screenPeerConnection || ['failed', 'closed', 'disconnected'].includes(screenPeerConnection.connectionState))) {
    void connectScreenWebRTC();
  }
});

window.addEventListener('pagehide', () => {
  screenConnectGeneration += 1;
  clearScreenReconnectTimer();
  closeScreenPeerConnection({ keepPlaceholder: true, keepalive: true });
});
