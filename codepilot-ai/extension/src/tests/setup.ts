import '@testing-library/jest-dom/vitest';
import { vi, beforeEach } from 'vitest';

// Mock in-memory storage backing chrome.storage.local
let storageData: Record<string, any> = {};

export const mockStorage = {
  get: vi.fn((keys: string | string[] | Record<string, any> | null, callback?: (items: any) => void) => {
    let result: Record<string, any> = {};
    if (keys === null) {
      result = { ...storageData };
    } else if (typeof keys === 'string') {
      result = { [keys]: storageData[keys] };
    } else if (Array.isArray(keys)) {
      keys.forEach((k) => {
        result[k] = storageData[k];
      });
    } else if (typeof keys === 'object') {
      Object.keys(keys).forEach((k) => {
        result[k] = storageData[k] !== undefined ? storageData[k] : keys[k];
      });
    }
    if (callback) {
      callback(result);
    }
    return Promise.resolve(result);
  }),
  set: vi.fn((items: Record<string, any>, callback?: () => void) => {
    Object.assign(storageData, items);
    if (callback) {
      callback();
    }
    return Promise.resolve();
  }),
  remove: vi.fn((keys: string | string[], callback?: () => void) => {
    const keyList = Array.isArray(keys) ? keys : [keys];
    keyList.forEach((k) => delete storageData[k]);
    if (callback) {
      callback();
    }
    return Promise.resolve();
  }),
  clear: vi.fn((callback?: () => void) => {
    storageData = {};
    if (callback) {
      callback();
    }
    return Promise.resolve();
  }),
  _getData: () => storageData,
  _reset: () => {
    storageData = {};
  },
};

// Listeners collection
const runtimeListeners: Function[] = [];

export const mockRuntime = {
  sendMessage: vi.fn((_message: any, callback?: (response: any) => void) => {
    if (callback) {
      callback({ success: true });
    }
    return Promise.resolve({ success: true });
  }),
  onInstalled: {
    addListener: vi.fn(),
    removeListener: vi.fn(),
  },
  onMessage: {
    addListener: vi.fn((fn: Function) => {
      runtimeListeners.push(fn);
    }),
    removeListener: vi.fn((fn: Function) => {
      const idx = runtimeListeners.indexOf(fn);
      if (idx !== -1) runtimeListeners.splice(idx, 1);
    }),
    hasListener: vi.fn((fn: Function) => runtimeListeners.includes(fn)),
    _dispatch: (message: any, sender: any = {}, sendResponse: any = vi.fn()) => {
      runtimeListeners.forEach((fn) => fn(message, sender, sendResponse));
    },
    _reset: () => {
      runtimeListeners.length = 0;
    },
  },
  getURL: vi.fn((path: string) => `chrome-extension://mock-id/${path}`),
  lastError: null,
};

export const mockTabs = {
  query: vi.fn((_queryInfo: any, callback?: (tabs: any[]) => void) => {
    const tabs = [{ id: 1, url: 'https://leetcode.com/problems/two-sum/', active: true }];
    if (callback) callback(tabs);
    return Promise.resolve(tabs);
  }),
  sendMessage: vi.fn((_tabId: number, _message: any, callback?: (response: any) => void) => {
    if (callback) callback({ success: true });
    return Promise.resolve({ success: true });
  }),
  create: vi.fn((createProperties: any) => Promise.resolve({ id: 2, ...createProperties })),
};

export const mockSidePanel = {
  open: vi.fn((_options: any) => Promise.resolve()),
  setOptions: vi.fn((_options: any) => Promise.resolve()),
  setPanelBehavior: vi.fn((_options: any) => Promise.resolve()),
};

export const mockNotifications = {
  create: vi.fn((notificationIdOrOptions: any, optionsOrCallback?: any, callback?: (id: string) => void) => {
    let cb = typeof optionsOrCallback === 'function' ? optionsOrCallback : callback;
    const id = typeof notificationIdOrOptions === 'string' ? notificationIdOrOptions : 'mock-id';
    if (cb) cb(id);
    return Promise.resolve(id);
  }),
  clear: vi.fn((_notificationId: string) => Promise.resolve(true)),
};

// Global Chrome Mock Object
(globalThis as any).chrome = {
  storage: {
    local: mockStorage,
  },
  runtime: mockRuntime,
  tabs: mockTabs,
  sidePanel: mockSidePanel,
  notifications: mockNotifications,
};

// Reset mocks before each test
beforeEach(() => {
  mockStorage._reset();
  vi.clearAllMocks();
});
