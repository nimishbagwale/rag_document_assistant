import { app, BrowserWindow } from 'electron';
import path from 'path';
import { fileURLToPath } from 'url';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

let mainWindow;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    title: 'RAG Document Assistant',
    backgroundColor: '#ffffff',
    icon: path.join(__dirname, 'public', 'ai-technology.ico'),
    webPreferences: {
      contextIsolation: false,
      nodeIntegration: true,
    },
  });

  const startURL =
    process.env.ELECTRON_START_URL ||
    `file://${path.join(__dirname, 'dist', 'index.html')}`;

  mainWindow.loadURL(startURL);

  // Only open DevTools in dev
  if (process.env.NODE_ENV === 'development') {
    mainWindow.webContents.openDevTools();
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// Avoid cache issues
app.setPath('userData', path.join(os.tmpdir(), 'rag-electron-cache'));

if (process.env.NODE_ENV === 'development') {
  process.env.ELECTRON_START_URL = 'http://localhost:5173';
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});