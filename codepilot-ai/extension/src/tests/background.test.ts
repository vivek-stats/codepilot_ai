import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mockRuntime, mockStorage, mockSidePanel, mockNotifications } from './setup';
import '../background/index';

describe('Background Service Worker', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockStorage._reset();
  });

  it('handles LEETCODE_PROBLEM_DETECTED message and persists problem', async () => {
    const sendResponse = vi.fn();
    const problemPayload = {
      slug: 'reverse-linked-list',
      title: 'Reverse Linked List',
      difficulty: 'Easy' as const,
      url: 'https://leetcode.com/problems/reverse-linked-list/',
      timestamp: new Date().toISOString(),
      detectedReliably: true,
    };

    mockRuntime.onMessage._dispatch(
      { type: 'LEETCODE_PROBLEM_DETECTED', payload: problemPayload },
      {},
      sendResponse
    );

    // Wait for async storage write
    await vi.waitFor(() => {
      expect(mockStorage.set).toHaveBeenCalled();
    });
  });

  it('handles OPEN_SIDE_PANEL message with sender tab ID', async () => {
    const sendResponse = vi.fn();
    mockRuntime.onMessage._dispatch(
      { type: 'OPEN_SIDE_PANEL' },
      { tab: { id: 42, windowId: 1 } },
      sendResponse
    );

    expect(mockSidePanel.open).toHaveBeenCalledWith({ tabId: 42 });
  });

  it('handles SHOW_NOTIFICATION message', () => {
    const sendResponse = vi.fn();
    mockRuntime.onMessage._dispatch(
      {
        type: 'SHOW_NOTIFICATION',
        payload: { title: 'Practice Reminder', message: 'Time for today\'s LeetCode problem!' },
      },
      {},
      sendResponse
    );

    expect(mockNotifications.create).toHaveBeenCalledWith(
      expect.objectContaining({
        title: 'Practice Reminder',
        message: 'Time for today\'s LeetCode problem!',
      })
    );
  });
});
