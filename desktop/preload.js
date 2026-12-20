'use strict';

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronSerial', {
  listPorts: () => ipcRenderer.invoke('serial:list-ports'),
  selectNextPort: (portId) => ipcRenderer.invoke('serial:select-next-port', portId),
  sendPortChoice: (portId) => ipcRenderer.send('serial:choose-result', portId),
  onSelectPort: (handler) => {
    ipcRenderer.on('serial:select-port', (event, portList) => handler(portList));
  },
  onPortsChanged: (handler) => {
    ipcRenderer.on('serial:ports-changed', (event, portList) => handler(portList));
  },
});
