'use strict';

const { app, BrowserWindow, session, ipcMain } = require('electron');
const path = require('path');

let mainWindow = null;
let pendingPortId = null;
let pendingSelectCallback = null;
let cachedPortList = [];

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1420,
    height: 880,
    minWidth: 960,
    minHeight: 600,
    backgroundColor: '#0d0221',
    title: 'JSSerial Studio',
    icon: path.join(__dirname, 'icon.png'),
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
      backgroundThrottling: false,
    },
  });

  mainWindow.setMenuBarVisibility(false);

  const ses = mainWindow.webContents.session;

  ses.setPermissionCheckHandler((webContents, permission) => {
    if (permission === 'serial') return true;
    return true;
  });

  ses.setDevicePermissionHandler((details) => {
    if (details.deviceType === 'serial') return true;
    return false;
  });

  ses.on('select-serial-port', (event, portList, webContents, callback) => {
    event.preventDefault();
    cachedPortList = (portList || []).map((p) => ({
      portId: p.portId,
      portName: p.portName || '',
      displayName: p.displayName || '',
      vendorId: p.vendorId || '',
      productId: p.productId || '',
      serialNumber: p.serialNumber || '',
    }));

    // If renderer explicitly asked for a specific portId, grant immediately!
    if (pendingPortId) {
      const target = cachedPortList.find((p) => p.portId === pendingPortId);
      const chosen = target ? target.portId : '';
      pendingPortId = null;
      callback(chosen);
      return;
    }

    // Cancel any stale pending dialog callback first
    if (pendingSelectCallback) {
      try { pendingSelectCallback(''); } catch (e) {}
      pendingSelectCallback = null;
    }

    pendingSelectCallback = callback;
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('serial:select-port', cachedPortList);
    } else {
      pendingSelectCallback = null;
      callback('');
    }
  });

  ses.on('serial-port-added', (event, port) => {
    const info = {
      portId: port.portId,
      portName: port.portName || '',
      displayName: port.displayName || '',
      vendorId: port.vendorId || '',
      productId: port.productId || '',
      serialNumber: port.serialNumber || '',
    };
    if (!cachedPortList.some((p) => p.portId === info.portId)) {
      cachedPortList.push(info);
    }
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('serial:ports-changed', cachedPortList);
    }
  });

  ses.on('serial-port-removed', (event, port) => {
    cachedPortList = cachedPortList.filter((p) => p.portId !== port.portId);
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('serial:ports-changed', cachedPortList);
    }
  });

  mainWindow.loadFile(path.join(__dirname, 'index.html'));
  mainWindow.on('closed', () => { mainWindow = null; });
}

ipcMain.handle('serial:list-ports', async () => cachedPortList);

ipcMain.handle('serial:select-next-port', async (event, portId) => {
  pendingPortId = portId || null;
  return true;
});

ipcMain.on('serial:choose-result', (event, portId) => {
  if (pendingSelectCallback) {
    const cb = pendingSelectCallback;
    pendingSelectCallback = null;
    cb(portId || '');
  }
});

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
