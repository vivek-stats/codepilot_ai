/**
 * Stage 13A: CodePilot AI Extension - Chrome Storage Coordinator
 * Safely persists settings and detected LeetCode page state with fallbacks.
 */
import { ExtensionSettings, LeetCodeDetectedProblem } from './types';

export const DEFAULT_SETTINGS: ExtensionSettings = {
  backendUrl: 'http://localhost:8000',
  agentApiKey: '',
  preferredLanguage: 'python',
  autoSyncEnabled: true,
  notificationsEnabled: true,
};

const STORAGE_KEYS = {
  SETTINGS: 'codepilot_settings',
  CURRENT_PROBLEM: 'codepilot_current_problem',
  LAST_RUN_ID: 'codepilot_last_run_id',
} as const;

// In-memory fallback for testing outside Chrome extension runtime
const _memoryFallback = new Map<string, any>();

function isChromeStorageAvailable(): boolean {
  return typeof chrome !== 'undefined' && Boolean(chrome?.storage?.local);
}

export async function getSettings(): Promise<ExtensionSettings> {
  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.get([STORAGE_KEYS.SETTINGS], (result) => {
        const saved = result?.[STORAGE_KEYS.SETTINGS];
        resolve({ ...DEFAULT_SETTINGS, ...saved });
      });
    });
  }
  const saved = _memoryFallback.get(STORAGE_KEYS.SETTINGS);
  return { ...DEFAULT_SETTINGS, ...saved };
}

export async function saveSettings(settings: Partial<ExtensionSettings>): Promise<ExtensionSettings> {
  const current = await getSettings();
  const updated = { ...current, ...settings };

  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.set({ [STORAGE_KEYS.SETTINGS]: updated }, () => {
        resolve(updated);
      });
    });
  }
  _memoryFallback.set(STORAGE_KEYS.SETTINGS, updated);
  return updated;
}

export async function getCurrentProblem(): Promise<LeetCodeDetectedProblem | null> {
  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.get([STORAGE_KEYS.CURRENT_PROBLEM], (result) => {
        resolve(result?.[STORAGE_KEYS.CURRENT_PROBLEM] || null);
      });
    });
  }
  return _memoryFallback.get(STORAGE_KEYS.CURRENT_PROBLEM) || null;
}

export async function saveCurrentProblem(problem: LeetCodeDetectedProblem | null): Promise<void> {
  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.set({ [STORAGE_KEYS.CURRENT_PROBLEM]: problem }, () => {
        resolve();
      });
    });
  }
  _memoryFallback.set(STORAGE_KEYS.CURRENT_PROBLEM, problem);
}

export async function getLastRunId(): Promise<string | null> {
  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.get([STORAGE_KEYS.LAST_RUN_ID], (result) => {
        resolve(result?.[STORAGE_KEYS.LAST_RUN_ID] || null);
      });
    });
  }
  return _memoryFallback.get(STORAGE_KEYS.LAST_RUN_ID) || null;
}

export async function saveLastRunId(runId: string | null): Promise<void> {
  if (isChromeStorageAvailable()) {
    return new Promise((resolve) => {
      chrome.storage.local.set({ [STORAGE_KEYS.LAST_RUN_ID]: runId }, () => {
        resolve();
      });
    });
  }
  _memoryFallback.set(STORAGE_KEYS.LAST_RUN_ID, runId);
}

export function clearMemoryStorage(): void {
  _memoryFallback.clear();
}
