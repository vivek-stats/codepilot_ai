import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { SidePanel } from '../sidepanel/SidePanel';
import { mockStorage } from './setup';

describe('CodePilot SidePanel Workspace', () => {
  beforeEach(() => {
    mockStorage._reset();
    vi.restoreAllMocks();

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
              pending_approvals_count: 1,
              github: { connected: true, username: 'vivek-stats' },
              leetcode: { connected: false },
              scheduler: { next_run_time: '2026-11-06T09:00:00+05:30' },
              analytics: { streaks: { current_streak: 7, longest_streak: 14 } },
            }),
        });
      }
      if (url.endsWith('/api/problems')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              items: [
                { id: 'two-sum', title: 'Two Sum', difficulty: 'Easy' },
                { id: 'coin-change', title: 'Coin Change', difficulty: 'Medium' },
              ],
              count: 2,
            }),
        });
      }
      if (url.includes('/api/runs')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ items: [] }),
        });
      }
      if (url.includes('/api/compatibility')) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              problem_id: 'two-sum',
              languages: {
                python: { verified: true, status: 'supported' },
                java: { verified: true, status: 'supported' },
                cpp: { verified: true, status: 'supported' },
                typescript: { verified: true, status: 'supported' },
              },
            }),
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    });
  });

  it('renders side panel header, tabs, and status bar', async () => {
    render(<SidePanel />);

    // Header title
    expect(screen.getByText('CodePilot AI')).toBeInTheDocument();
    expect(screen.getByText('v1.0.0')).toBeInTheDocument();

    // Nav tabs
    expect(screen.getByRole('button', { name: /^Problem$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Generate$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Validation$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Review/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^History$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^Analytics$/i })).toBeInTheDocument();

    // Wait for initial async state updates to settle cleanly
    await waitFor(() => {
      expect(screen.getByText(/09:00 IST Scheduler/i)).toBeInTheDocument();
      expect(screen.getByText(/Target Problem/i)).toBeInTheDocument();
    });
  });

  it('allows switching between tabs', async () => {
    render(<SidePanel />);

    await waitFor(() => {
      expect(screen.getByText(/Target Problem/i)).toBeInTheDocument();
    });

    // Switch to Analytics tab
    const analyticsTabBtn = screen.getByRole('button', { name: /Analytics/i });
    fireEvent.click(analyticsTabBtn);

    await waitFor(() => {
      expect(screen.getByText(/Practice Streak/i)).toBeInTheDocument();
      expect(screen.getByText('7')).toBeInTheDocument();
    });

    // Switch to Settings tab via gear icon
    const settingsBtn = screen.getByTitle('Extension Settings');
    fireEvent.click(settingsBtn);

    await waitFor(() => {
      expect(screen.getByText(/Extension Configuration/i)).toBeInTheDocument();
      expect(screen.getByDisplayValue('http://localhost:8000')).toBeInTheDocument();
    });
  });
});
