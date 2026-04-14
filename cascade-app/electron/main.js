const { app, BrowserWindow } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const http = require('http');

let pythonProcess = null;
const BACKEND_PORT = 8765;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;
const HEALTH_ENDPOINT = `${BACKEND_URL}/api/health`;
const MAX_WAIT_MS = 30000;
const POLL_INTERVAL_MS = 500;

function getPythonExe() {
  if (process.platform === 'win32') {
    return path.join(__dirname, '..', '.venv', 'Scripts', 'python.exe');
  }
  return path.join(__dirname, '..', '.venv', 'bin', 'python');
}

function startPython() {
  const pythonExe = getPythonExe();
  const cwd = path.join(__dirname, '..');
  pythonProcess = spawn(
    pythonExe,
    ['-m', 'uvicorn', 'backend.main:app', '--port', String(BACKEND_PORT),
      '--no-access-log', '--workers', '1'],
    { cwd, stdio: 'pipe', shell: false }
  );
  pythonProcess.stdout.on('data', d => console.log('[python]', d.toString().trim()));
  pythonProcess.stderr.on('data', d => console.log('[python]', d.toString().trim()));
  pythonProcess.on('error', err => console.error('[python] Failed to start:', err.message));
}

function waitForBackend(resolve, reject, elapsed = 0) {
  http.get(HEALTH_ENDPOINT, res => {
    if (res.statusCode === 200) return resolve();
    scheduleRetry(resolve, reject, elapsed);
  }).on('error', () => {
    scheduleRetry(resolve, reject, elapsed);
  });
}

function scheduleRetry(resolve, reject, elapsed) {
  if (elapsed + POLL_INTERVAL_MS >= MAX_WAIT_MS) {
    return reject(new Error('Backend did not start within timeout'));
  }
  setTimeout(() => waitForBackend(resolve, reject, elapsed + POLL_INTERVAL_MS), POLL_INTERVAL_MS);
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1400,
    height: 900,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true }
  });
  const isDev = process.env.NODE_ENV === 'development';
  win.loadURL(
    isDev
      ? 'http://localhost:5173'
      : `file://${path.join(__dirname, '../frontend/dist/index.html')}`
  );
}

app.whenReady().then(() => {
  startPython();
  new Promise((resolve, reject) => waitForBackend(resolve, reject))
    .then(() => createWindow())
    .catch(err => {
      console.error(err.message);
      createWindow(); // open anyway; UI will show connection error
    });
});

app.on('window-all-closed', () => {
  if (pythonProcess) pythonProcess.kill();
  app.quit();
});
