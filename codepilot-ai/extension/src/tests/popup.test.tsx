import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { Popup } from '../popup/Popup';
import { mockStorage } from './setup';

describe('CodePilot Popup View', () => {
  beforeEach(() => {
    mockStorage._reset();
    vi.restoreAllMocks();
  });

  it('renders extension title and side panel trigger button', async () => {
    globalThis.fetch = vi.fn().mockImplementation((url: string) => {
      if (url.endsWith('/health')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ status: 'ok', version: '1.0.0' }),
        });
      }
      if (url.endsWith('/api/dashboard')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              todays_problem: { id: 'two-sum', title: 'Two Sum', difficulty: 'Easy' },
              latest_run: null,
              pending_approvals_count: 0,
              github: { connected: true, username: 'testuser' },
              leetcode: { connected: false },
              scheduler: { next_run_time: '2026-11-06T09:00:00+05:30' },
              analytics: { streaks: { current_streak: 5, longest_streak: 10 } },
            }),
        });
      }
      if (url.includes('/api/runs')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ items: [] }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });

    render(<Popup />);

    // Check header title
    expect(screen.getByText('CodePilot AI')).toBeInTheDocument();

    // Wait for dashboard data to load
    await waitFor(() => {
      expect(screen.getByText(/Open LeetCode Side Panel/i)).toBeInTheDocument();
    });

    // Check Open Workspace button
    const openBtn = screen.getByText(/Open LeetCode Side Panel/i).closest('button');
    expect(openBtn).toBeInTheDocument();
  });

  it('toggles settings view when gear icon is clicked', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ status: 'ok' }),
    });

    render(<Popup />);

    await waitFor(() => {
      expect(screen.getByText('CodePilot AI')).toBeInTheDocument();
    });

    // Find and click the settings button
    const settingsBtn = screen.getByTitle('Settings');
    fireEvent.click(settingsBtn);

    // Verify Settings drawer inputs are visible
    expect(screen.getByText('FastAPI Backend URL')).toBeInTheDocument();
    expect(screen.getByText('Agent API Key (Optional)')).toBeInTheDocument();
  });
});
