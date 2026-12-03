import { describe, it, expect, beforeEach } from 'vitest';
import {
  getSettings,
  saveSettings,
  getCurrentProblem,
  saveCurrentProblem,
  getLastRunId,
  saveLastRunId,
  DEFAULT_SETTINGS,
} from '../api/storage';
import { mockStorage } from './setup';

describe('Chrome Storage Coordinator', () => {
  beforeEach(() => {
    mockStorage._reset();
  });

  it('returns default settings when storage is empty', async () => {
    const settings = await getSettings();
    expect(settings).toEqual(DEFAULT_SETTINGS);
    expect(settings.backendUrl).toBe('http://localhost:8000');
    expect(settings.preferredLanguage).toBe('python');
    expect(settings.notificationsEnabled).toBe(true);
  });

  it('persists and updates settings properly', async () => {
    await saveSettings({ backendUrl: 'http://127.0.0.1:9000', preferredLanguage: 'cpp' });
    const updated = await getSettings();
    expect(updated.backendUrl).toBe('http://127.0.0.1:9000');
    expect(updated.preferredLanguage).toBe('cpp');
    expect(updated.notificationsEnabled).toBe(true); // preserved
  });

  it('persists and retrieves detected LeetCode problem', async () => {
    const detected = {
      slug: 'two-sum',
      title: 'Two Sum',
      difficulty: 'Easy' as const,
      language: 'python' as const,
      url: 'https://leetcode.com/problems/two-sum/',
      timestamp: new Date().toISOString(),
      detectedReliably: true,
    };

    await saveCurrentProblem(detected);
    const retrieved = await getCurrentProblem();
    expect(retrieved).toEqual(detected);
  });

  it('persists and retrieves last run id', async () => {
    await saveLastRunId('run-998877');
    const lastId = await getLastRunId();
    expect(lastId).toBe('run-998877');
  });
});
