import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { SettingsTab } from '../sidepanel/tabs/SettingsTab';
import { apiClient } from '../api/client';
import { mockStorage } from './setup';
import { ExtensionSettings } from '../api/types';

describe('Stage 13A.3: Integration Settings and Account Management', () => {
  const defaultSettings: ExtensionSettings = {
    backendUrl: 'http://localhost:8000',
    agentApiKey: 'test-key',
    preferredLanguage: 'python',
    autoSyncEnabled: true,
    notificationsEnabled: true,
  };

  const mockOnSaveSettings = vi.fn().mockResolvedValue(undefined);
  const mockOnTestConnection = vi.fn().mockResolvedValue(true);

  beforeEach(() => {
    vi.restoreAllMocks();
    mockStorage._reset();

    // Default mock API responses
    vi.spyOn(apiClient, 'getGitHubStatus').mockResolvedValue({
      configured: true,
      connected: true,
      auth_type: 'oauth',
      user: { login: 'octocat', name: 'Mona Lisa', avatar_url: 'https://github.com/avatar.png' },
      repository: 'octocat/leetcode-solutions',
      branch: 'main',
      auto_sync: true,
      last_sync: {
        run_id: 'two-sum-1',
        problem_title: 'Two Sum',
        status: 'synced',
        timestamp: '2026-11-13T00:00:00Z',
        commit_sha: 'a1b2c3d',
      },
      reconnect_required: false,
    });

    vi.spyOn(apiClient, 'getLeetCodeStatus').mockResolvedValue({
      configured: true,
      connected: true,
      username: 'algo_master',
      user_slug: 'algo_master',
      is_premium: true,
      last_verified_at: '2026-11-13T00:10:00Z',
      session_valid: true,
      auto_submit: false,
      reconnect_required: false,
    });

    vi.spyOn(apiClient, 'getHealth').mockResolvedValue({
      status: 'ok',
      service: 'codepilot-backend',
      version: '1.0.0',
      storage: 'Local State',
      docker_available: true,
      github_configured: true,
      github_connected: true,
      leetcode_configured: true,
      leetcode_connected: true,
      leetcode_auto_submit: false,
      time: '2026-11-13T00:00:00Z',
    });

    vi.spyOn(apiClient, 'getJobs').mockResolvedValue({
      jobs: [
        {
          id: 'job-1',
          run_id: 'two-sum-run-1',
          integration_type: 'github_sync',
          status: 'failed',
          idempotency_key: 'two-sum-run-1:github_sync',
          payload: { force: false },
          attempts: 2,
          max_attempts: 3,
          created_at: '2026-11-13T00:05:00Z',
          updated_at: '2026-11-13T00:06:00Z',
          error: 'GitHub export failed: token expired',
        },
        {
          id: 'job-2',
          run_id: 'two-sum-run-2',
          integration_type: 'leetcode_submit',
          status: 'blocked',
          idempotency_key: 'two-sum-run-2:leetcode_submit',
          payload: {},
          attempts: 1,
          max_attempts: 3,
          created_at: '2026-11-13T00:07:00Z',
          updated_at: '2026-11-13T00:08:00Z',
          error: 'LeetCode Cloudflare edge closed connection (HTTP 499)',
          result: { verdict: 'delivery_failed' },
        },
      ],
      count: 2,
      pending_count: 0,
    });
  });

  it('renders GitHub connected state with username, repo, and connected badge', async () => {
    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getAllByText('CONNECTED').length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText('octocat')).toBeInTheDocument();
      expect(screen.getByDisplayValue('octocat/leetcode-solutions')).toBeInTheDocument();
      expect(screen.getByDisplayValue('main')).toBeInTheDocument();
    });
  });

  it('renders GitHub expired-token state with reconnect_required badge and banner', async () => {
    vi.spyOn(apiClient, 'getGitHubStatus').mockResolvedValue({
      configured: true,
      connected: true,
      auth_type: 'oauth',
      user: { login: 'octocat' },
      repository: 'octocat/leetcode-solutions',
      branch: 'main',
      reconnect_required: true,
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getAllByText('RECONNECT REQUIRED').length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText(/GitHub Authentication Expired/i)).toBeInTheDocument();
      expect(screen.getAllByRole('button', { name: /Reconnect GitHub/i }).length).toBeGreaterThanOrEqual(1);
    });
  });

  it('triggers GitHub OAuth authorize flow on Reconnect GitHub click', async () => {
    vi.spyOn(apiClient, 'getGitHubStatus').mockResolvedValue({
      configured: true,
      connected: true,
      auth_type: 'oauth',
      user: { login: 'octocat' },
      repository: 'octocat/leetcode-solutions',
      branch: 'main',
      reconnect_required: true,
    });

    const authorizeSpy = vi.spyOn(apiClient, 'getGitHubAuthorizeUrl').mockResolvedValue({
      authorization_url: 'https://github.com/login/oauth/authorize?client_id=123',
      state: 'mock-state',
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    const reconnectBtns = await screen.findAllByRole('button', { name: /Reconnect GitHub/i });
    fireEvent.click(reconnectBtns[0]);

    await waitFor(() => {
      expect(authorizeSpy).toHaveBeenCalled();
    });
  });

  it('renders LeetCode connected state with verified session badge and username', async () => {
    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getAllByText(/algo_master/).length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText('PREMIUM')).toBeInTheDocument();
      expect(screen.getAllByText('Verified Session').length).toBeGreaterThanOrEqual(1);
    });
  });

  it('renders LeetCode session expired state on HTTP 401/499 and prompts reconnect', async () => {
    vi.spyOn(apiClient, 'getLeetCodeStatus').mockResolvedValue({
      configured: true,
      connected: false,
      username: 'algo_master',
      session_valid: false,
      reconnect_required: true,
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getByText('SESSION EXPIRED / RECONNECT REQUIRED')).toBeInTheDocument();
      expect(screen.getByText(/LeetCode Session Expired/i)).toBeInTheDocument();
      expect(screen.getAllByRole('button', { name: /Reconnect Session/i }).length).toBeGreaterThanOrEqual(1);
    });
  });

  it('opens session cookie drawer with instructions and connects LeetCode without storing secrets in browser storage', async () => {
    const connectSpy = vi.spyOn(apiClient, 'connectLeetCode').mockResolvedValue({
      configured: true,
      connected: true,
      username: 'new_coder',
      session_valid: true,
      reconnect_required: false,
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    const reconnectBtns = await screen.findAllByRole('button', { name: /Reconnect Session/i });
    fireEvent.click(reconnectBtns[0]);

    // Verify step-by-step instructions are displayed
    expect(screen.getByText(/How to copy your session cookie/i)).toBeInTheDocument();
    expect(screen.getAllByText(/LEETCODE_SESSION/i).length).toBeGreaterThanOrEqual(1);

    const input = screen.getByPlaceholderText(/e\.g\. eyJ0eXAiOiJKV1Qi/i);
    fireEvent.change(input, { target: { value: 'secret_raw_cookie_xyz' } });

    const submitBtn = screen.getByRole('button', { name: /Verify & Save Session/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(connectSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          leetcode_session: 'secret_raw_cookie_xyz',
          auto_submit: false,
        })
      );
    });

    // Ensure raw cookie was never written to mockStorage
    const stored = await mockStorage.get(null);
    expect(JSON.stringify(stored)).not.toContain('secret_raw_cookie_xyz');
  });

  it('requires confirmation before disconnecting GitHub and calls disconnect API', async () => {
    const disconnectSpy = vi.spyOn(apiClient, 'disconnectGitHub').mockResolvedValue({
      status: 'disconnected',
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    const disconnectBtns = await screen.findAllByRole('button', { name: /Disconnect/i });
    // First disconnect button is GitHub
    fireEvent.click(disconnectBtns[0]);

    // Confirmation prompt appears
    expect(screen.getByText(/Confirm disconnect\?/i)).toBeInTheDocument();
    const confirmBtn = screen.getByRole('button', { name: /Confirm Disconnect/i });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(disconnectSpy).toHaveBeenCalled();
    });
  });

  it('displays diagnostics metrics, queue stats, and permits selective job retry with guard', async () => {
    const retrySpy = vi.spyOn(apiClient, 'retryJob').mockResolvedValue({
      status: 'queued',
      job: {
        id: 'job-1',
        run_id: 'two-sum-run-1',
        integration_type: 'github_sync',
        status: 'queued',
        idempotency_key: 'two-sum-run-1:github_sync',
        payload: {},
        attempts: 2,
        max_attempts: 3,
        created_at: '2026-11-13T00:05:00Z',
        updated_at: '2026-11-13T00:06:00Z',
      },
    });

    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getByText('GitHub Export')).toBeInTheDocument();
      expect(screen.getByText('LeetCode Submission')).toBeInTheDocument();
      expect(screen.getAllByText('GitHub export failed: token expired').length).toBeGreaterThanOrEqual(1);
    });

    // Retry the failed GitHub job
    const retryButtons = screen.getAllByRole('button', { name: /Retry Job/i });
    fireEvent.click(retryButtons[0]);

    await waitFor(() => {
      expect(retrySpy).toHaveBeenCalledWith('job-1');
    });
  });

  it('warns user before retrying LeetCode submission with uncertain delivery', async () => {
    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    await waitFor(() => {
      expect(screen.getByText('LeetCode Submission')).toBeInTheDocument();
    });

    // Retry the uncertain LeetCode job (job-2)
    const retryButtons = screen.getAllByRole('button', { name: /Retry Job/i });
    fireEvent.click(retryButtons[1]);

    // Warning confirmation prompt appears preventing blind duplicate submission
    await waitFor(() => {
      expect(screen.getByText(/Uncertain delivery! Retry\?/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Force Retry/i })).toBeInTheDocument();
    });
  });

  it('clarifies that auto-sync applies strictly to GitHub and preserves settings updates', async () => {
    render(
      <SettingsTab
        settings={defaultSettings}
        onSaveSettings={mockOnSaveSettings}
        onTestConnection={mockOnTestConnection}
        testStatus="connected"
      />
    );

    // Verify auto-sync label explicitly clarifies GitHub only
    expect(
      screen.getByText(/Auto-Sync to GitHub on Approval \(Validated Code Only\)/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Does NOT automatically submit to LeetCode\./i)
    ).toBeInTheDocument();

    // Change language and save
    const langSelect = screen.getByRole('combobox');
    fireEvent.change(langSelect, { target: { value: 'typescript' } });

    const saveBtn = screen.getByRole('button', { name: /Save Settings/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(mockOnSaveSettings).toHaveBeenCalledWith(
        expect.objectContaining({
          preferredLanguage: 'typescript',
        })
      );
    });
  });
});
