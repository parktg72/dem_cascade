const { app, BrowserWindow } = require('electron');
const { spawn } = require('child_process');
const path = require('path');

let pythonProcess = null;

function startPython() {
  const venv = path.join(__dirname, '..', '.venv', 'bin', 'python');
  pythonProcess = spawn(venv, ['-m', 'uvicorn', 'backend.main:app',
    '--port', '8765', '--no-access-log'], {
    cwd: path.join(__dirname, '..'),
    stdio: 'pipe'
  });
  pythonProcess.stderr.on('data', d => console.log('[python]', d.toString()));
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1400, height: 900,
    webPreferences: { preload: path.join(__dirname, 'preload.js') }
  });
  const isDev = process.env.NODE_ENV === 'development';
  win.loadURL(isDev ? 'http://localhost:5173' : `file://${path.join(__dirname, '../frontend/dist/index.html')}`);
}

app.whenReady().then(() => { startPython(); setTimeout(createWindow, 2000); });
app.on('window-all-closed', () => { pythonProcess?.kill(); app.quit(); });
