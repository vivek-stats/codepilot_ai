import React, { useEffect, useState } from 'react';
import {
  Settings as SettingsIcon,
  Server,
  Key,
  Globe,
  Bell,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  GitBranch,
  ShieldCheck,
  AlertCircle,
  RotateCcw,
  Trash2,
  Eye,
  EyeOff,
  Activity,
  Layers,
  FolderGit2,
} from 'lucide-react';
import {
  BackgroundJob,
  ExtensionSettings,
  GitHubStatusResponse,
  HealthResponse,
  LeetCodeStatusResponse,
  SupportedLanguage,
} from '../../api/types';
import { DEFAULT_SETTINGS } from '../../api/storage';
import { apiClient } from '../../api/client';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { Badge } from '../../components/Badge';
import { Github, LeetCode } from '../../components/Icons';

export interface SettingsTabProps {
  settings: ExtensionSettings;
  onSaveSettings: (updated: Partial<ExtensionSettings>) => Promise<void>;
  onTestConnection: () => Promise<boolean>;
  testStatus: 'idle' | 'testing' | 'connected' | 'error';
  initialGitHubStatus?: GitHubStatusResponse | null;
  initialLeetCodeStatus?: LeetCodeStatusResponse | null;
}

export const SettingsTab: React.FC<SettingsTabProps> = ({
  settings,
  onSaveSettings,
  onTestConnection,
  testStatus,
  initialGitHubStatus,
  initialLeetCodeStatus,
}) => {
  // General settings state
  const [form, setForm] = useState<ExtensionSettings>(settings);
  const [savedSuccess, setSavedSuccess] = useState<boolean>(false);
  const [saving, setSaving] = useState<boolean>(false);

  // GitHub integration state
  const [githubStatus, setGithubStatus] = useState<GitHubStatusResponse | null>(initialGitHubStatus || null);
  const [loadingGitHub, setLoadingGitHub] = useState<boolean>(false);
  const [githubRepo, setGithubRepo] = useState<string>('');
  const [githubBranch, setGithubBranch] = useState<string>('main');
  const [savingGitHubConfig, setSavingGitHubConfig] = useState<boolean>(false);
  const [confirmDisconnectGitHub, setConfirmDisconnectGitHub] = useState<boolean>(false);
  const [githubMessage, setGithubMessage] = useState<{ text: string; type: 'success' | 'error' | 'info' } | null>(null);

  // LeetCode integration state
  const [leetcodeStatus, setLeetCodeStatus] = useState<LeetCodeStatusResponse | null>(initialLeetCodeStatus || null);
  const [loadingLeetCode, setLoadingLeetCode] = useState<boolean>(false);
  const [showLeetCodeDrawer, setShowLeetCodeDrawer] = useState<boolean>(false);
  const [leetcodeSessionInput, setLeetCodeSessionInput] = useState<string>('');
  const [showSessionPassword, setShowSessionPassword] = useState<boolean>(false);
  const [connectingLeetCode, setConnectingLeetCode] = useState<boolean>(false);
  const [confirmDisconnectLeetCode, setConfirmDisconnectLeetCode] = useState<boolean>(false);
  const [leetcodeMessage, setLeetCodeMessage] = useState<{ text: string; type: 'success' | 'error' | 'info' } | null>(null);

  // Diagnostics & background jobs state
  const [healthData, setHealthData] = useState<HealthResponse | null>(null);
  const [jobs, setJobs] = useState<BackgroundJob[]>([]);
  const [loadingJobs, setLoadingJobs] = useState<boolean>(false);
  const [retryingJobId, setRetryingJobId] = useState<string | null>(null);
  const [confirmRetryUnknownId, setConfirmRetryUnknownId] = useState<string | null>(null);
  const [reconcilingRunId, setReconcilingRunId] = useState<string | null>(null);
  const [jobFilter, setJobFilter] = useState<'all' | 'queued' | 'running' | 'succeeded' | 'failed' | 'blocked'>('all');

  // Load integration statuses and jobs on mount
  const refreshAllIntegrations = async () => {
    setLoadingGitHub(true);
    setLoadingLeetCode(true);
    setLoadingJobs(true);

    try {
      const [gh, lc, health, jobsRes] = await Promise.allSettled([
        apiClient.getGitHubStatus(),
        apiClient.getLeetCodeStatus(),
        apiClient.getHealth(),
        apiClient.getJobs(20),
      ]);

      if (gh.status === 'fulfilled') {
        setGithubStatus(gh.value);
        if (gh.value.repository) setGithubRepo(gh.value.repository);
        if (gh.value.branch) setGithubBranch(gh.value.branch);
      }
      if (lc.status === 'fulfilled') {
        setLeetCodeStatus(lc.value);
      }
      if (health.status === 'fulfilled') {
        setHealthData(health.value);
      }
      if (jobsRes.status === 'fulfilled') {
        setJobs(jobsRes.value.jobs || []);
      }
    } finally {
      setLoadingGitHub(false);
      setLoadingLeetCode(false);
      setLoadingJobs(false);
    }
  };

  useEffect(() => {
    refreshAllIntegrations();
  }, []);

  // Update repo and branch when githubStatus loads
  useEffect(() => {
    if (githubStatus?.repository) setGithubRepo(githubStatus.repository);
    if (githubStatus?.branch) setGithubBranch(githubStatus.branch);
  }, [githubStatus]);

  // Keep form updated if settings prop changes
  useEffect(() => {
    setForm(settings);
  }, [settings]);

  // Handle general settings save
  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onSaveSettings(form);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  const handleResetSettings = async () => {
    setForm(DEFAULT_SETTINGS);
    setSaving(true);
    try {
      await onSaveSettings(DEFAULT_SETTINGS);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  // GitHub actions
  const handleConnectGitHub = async () => {
    setGithubMessage(null);
    setLoadingGitHub(true);
    try {
      const baseUrl = form.backendUrl.replace(/\/+$/, '');
      const authInfo = await apiClient.getGitHubAuthorizeUrl();
      if (authInfo?.authorization_url) {
        if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
          chrome.tabs.create({ url: authInfo.authorization_url });
        } else {
          window.open(authInfo.authorization_url, '_blank');
        }
        setGithubMessage({
          text: 'GitHub authorization page opened in a new tab. Complete authorization and click "Test Connection" below.',
          type: 'info',
        });
      } else {
        // Fallback directly to authorize redirect endpoint
        const directUrl = `${baseUrl}/api/github/oauth/authorize?redirect=true`;
        if (typeof chrome !== 'undefined' && chrome.tabs?.create) {
          chrome.tabs.create({ url: directUrl });
        } else {
          window.open(directUrl, '_blank');
        }
      }
    } catch (err: any) {
      setGithubMessage({
        text: err?.detail || err?.message || 'Failed to initiate GitHub OAuth flow.',
        type: 'error',
      });
    } finally {
      setLoadingGitHub(false);
    }
  };

  const handleTestGitHub = async () => {
    setGithubMessage(null);
    setLoadingGitHub(true);
    try {
      const status = await apiClient.getGitHubStatus();
      setGithubStatus(status);
      if (status.connected && !status.reconnect_required) {
        setGithubMessage({
          text: `GitHub connected successfully as @${status.user?.login || 'user'}.`,
          type: 'success',
        });
      } else if (status.reconnect_required) {
        setGithubMessage({
          text: 'GitHub authentication failed: OAuth token expired or revoked. Reconnection required.',
          type: 'error',
        });
      } else {
        setGithubMessage({
          text: 'GitHub is not connected. Click "Connect GitHub" to authorize.',
          type: 'info',
        });
      }
    } catch (err: any) {
      setGithubMessage({
        text: err?.detail || err?.message || 'Error reaching backend to check GitHub status.',
        type: 'error',
      });
    } finally {
      setLoadingGitHub(false);
    }
  };

  const handleSaveGitHubConfig = async () => {
    setGithubMessage(null);
    if (!githubRepo.trim()) {
      setGithubMessage({ text: 'Repository identifier is required (owner/repo).', type: 'error' });
      return;
    }
    setSavingGitHubConfig(true);
    try {
      const updated = await apiClient.configureGitHub(githubRepo.trim(), githubBranch.trim(), true);
      setGithubStatus(updated);
      setGithubMessage({ text: `Repository configured: ${updated.repository} (${updated.branch})`, type: 'success' });
    } catch (err: any) {
      setGithubMessage({
        text: err?.detail || err?.message || 'Failed to update GitHub repository configuration.',
        type: 'error',
      });
    } finally {
      setSavingGitHubConfig(false);
    }
  };

  const handleDisconnectGitHub = async () => {
    setGithubMessage(null);
    setLoadingGitHub(true);
    try {
      await apiClient.disconnectGitHub();
      const updated = await apiClient.getGitHubStatus();
      setGithubStatus(updated);
      setConfirmDisconnectGitHub(false);
      setGithubMessage({ text: 'GitHub disconnected and credentials cleared.', type: 'info' });
    } catch (err: any) {
      setGithubMessage({
        text: err?.detail || err?.message || 'Failed to disconnect GitHub.',
        type: 'error',
      });
    } finally {
      setLoadingGitHub(false);
    }
  };

  // LeetCode actions
  const handleSaveLeetCodeSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setLeetCodeMessage(null);
    const session = leetcodeSessionInput.trim();
    if (!session) {
      setLeetCodeMessage({ text: 'LEETCODE_SESSION cookie is required.', type: 'error' });
      return;
    }

    setConnectingLeetCode(true);
    try {
      const updated = await apiClient.connectLeetCode({
        leetcode_session: session,
        auto_submit: false,
      });
      setLeetCodeStatus(updated);
      setLeetCodeSessionInput('');
      setShowLeetCodeDrawer(false);
      setLeetCodeMessage({
        text: `LeetCode connected successfully as @${updated.username || 'user'}.`,
        type: 'success',
      });
    } catch (err: any) {
      setLeetCodeMessage({
        text: err?.detail || err?.message || 'Failed to verify LeetCode session.',
        type: 'error',
      });
    } finally {
      setConnectingLeetCode(false);
    }
  };

  const handleVerifyLeetCode = async () => {
    setLeetCodeMessage(null);
    setLoadingLeetCode(true);
    try {
      const res = await apiClient.verifyLeetCode();
      if (res.valid) {
        setLeetCodeMessage({
          text: `Session valid for @${res.username || 'user'} (verified).`,
          type: 'success',
        });
      } else {
        setLeetCodeMessage({
          text: res.error || 'LeetCode session expired or invalid.',
          type: 'error',
        });
      }
      const updated = await apiClient.getLeetCodeStatus();
      setLeetCodeStatus(updated);
    } catch (err: any) {
      setLeetCodeMessage({
        text: err?.detail || err?.message || 'LeetCode session verification failed.',
        type: 'error',
      });
      const updated = await apiClient.getLeetCodeStatus();
      setLeetCodeStatus(updated);
    } finally {
      setLoadingLeetCode(false);
    }
  };

  const handleDisconnectLeetCode = async () => {
    setLeetCodeMessage(null);
    setLoadingLeetCode(true);
    try {
      await apiClient.disconnectLeetCode();
      const updated = await apiClient.getLeetCodeStatus();
      setLeetCodeStatus(updated);
      setConfirmDisconnectLeetCode(false);
      setShowLeetCodeDrawer(false);
      setLeetCodeMessage({ text: 'LeetCode session disconnected and cleared.', type: 'info' });
    } catch (err: any) {
      setLeetCodeMessage({
        text: err?.detail || err?.message || 'Failed to disconnect LeetCode.',
        type: 'error',
      });
    } finally {
      setLoadingLeetCode(false);
    }
  };

  // Background Job actions
  const handleRetryJob = async (job: BackgroundJob) => {
    // Safety check for LeetCode submissions with uncertain delivery
    const isLc = job.integration_type === 'leetcode_submit';
    const isUncertain =
      job.status === 'blocked' ||
      job.result?.verdict === 'delivery_failed' ||
      job.result?.status === 'outcome_unknown' ||
      job.result?.status === 'delivery_failed';

    if (isLc && isUncertain && confirmRetryUnknownId !== job.id) {
      setConfirmRetryUnknownId(job.id);
      return;
    }

    setConfirmRetryUnknownId(null);
    setRetryingJobId(job.id);
    try {
      await apiClient.retryJob(job.id);
      const jobsRes = await apiClient.getJobs(20);
      setJobs(jobsRes.jobs || []);
    } catch (err: any) {
      console.error('Failed to retry job:', err);
    } finally {
      setRetryingJobId(null);
    }
  };

  const handleReconcileRun = async (runId: string) => {
    setReconcilingRunId(runId);
    try {
      await apiClient.reconcileSubmission(runId);
      const jobsRes = await apiClient.getJobs(20);
      setJobs(jobsRes.jobs || []);
    } catch (err: any) {
      console.error('Failed to reconcile run:', err);
    } finally {
      setReconcilingRunId(null);
    }
  };

  // Diagnostics computed stats
  const pendingJobsCount = jobs.filter((j) => j.status === 'queued' || j.status === 'running').length;
  const failedJobsCount = jobs.filter((j) => j.status === 'failed' || j.status === 'blocked').length;
  const queuedCount = jobs.filter((j) => j.status === 'queued').length;
  const runningCount = jobs.filter((j) => j.status === 'running').length;
  const succeededCount = jobs.filter((j) => j.status === 'succeeded').length;
  const failedOnlyCount = jobs.filter((j) => j.status === 'failed').length;
  const reconnectReqCount = jobs.filter((j) => j.status === 'blocked').length;

  const queuedLeetCodeCount = jobs.filter(
    (j) => j.integration_type === 'leetcode_submit' && (j.status === 'queued' || j.status === 'running')
  ).length;
  const failedLeetCodeCount = jobs.filter(
    (j) => j.integration_type === 'leetcode_submit' && (j.status === 'failed' || j.status === 'blocked')
  ).length;
  const outcomeUnknownCount = jobs.filter(
    (j) =>
      j.result?.verdict === 'delivery_failed' ||
      j.result?.status === 'outcome_unknown' ||
      j.result?.status === 'delivery_failed'
  ).length;

  const filteredJobs = jobs.filter((j) => {
    if (jobFilter === 'all') return true;
    return j.status === jobFilter;
  });

  const latestError = jobs.find((j) => j.error)?.error || null;

  return (
    <div className="flex flex-col gap-3 pb-4">
      {/* ---------------- 1. GITHUB INTEGRATION CARD ---------------- */}
      <Card className="flex flex-col gap-2.5 border border-[#C1BBB9]">
        <div className="flex items-center justify-between pb-1.5 border-b border-[#C1BBB9]">
          <div className="flex items-center gap-1.5">
            <Github className="w-4 h-4 text-black" />
            <span className="font-semibold text-xs text-black">GitHub Integration</span>
          </div>

          {/* Connection Status Badge */}
          {githubStatus?.reconnect_required ? (
            <Badge variant="error" size="sm" className="font-medium">
              RECONNECT REQUIRED
            </Badge>
          ) : githubStatus?.connected ? (
            <Badge variant="success" size="sm" className="font-medium">
              CONNECTED
            </Badge>
          ) : (
            <Badge variant="default" size="sm" className="font-medium">
              NOT CONNECTED
            </Badge>
          )}
        </div>

        {/* Reconnect Required Alert */}
        {githubStatus?.reconnect_required && (
          <div className="p-2 rounded bg-[#FBE6E5] border border-[#E8A8A5] flex flex-col gap-1 text-[11px] text-[#A6342E]">
            <div className="flex items-center gap-1 font-semibold">
              <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
              <span>GitHub Authentication Expired</span>
            </div>
            <span>
              Your GitHub OAuth token has expired or been revoked. Reconnect below to restore automatic repository
              synchronization. Your repository and branch settings will be preserved.
            </span>
          </div>
        )}

        {/* GitHub Message / Alert */}
        {githubMessage && (
          <div
            className={`p-2 rounded text-[11px] flex items-center justify-between ${
              githubMessage.type === 'success'
                ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                : githubMessage.type === 'error'
                ? 'bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5]'
                : 'bg-[#DDD4D2] text-[#2C2C2C] border border-[#C1BBB9]'
            }`}
          >
            <span>{githubMessage.text}</span>
            <button
              onClick={() => setGithubMessage(null)}
              className="text-xs font-bold px-1 hover:opacity-75 focus:outline-none"
            >
              &times;
            </button>
          </div>
        )}

        {/* Connected Profile Details */}
        {githubStatus?.connected ? (
          <div className="flex flex-col gap-2 text-xs">
            <div className="flex items-center justify-between p-2 rounded bg-[#EAE2E0]">
              <div className="flex items-center gap-2">
                {githubStatus.user?.avatar_url ? (
                  <img
                    src={githubStatus.user.avatar_url}
                    alt={githubStatus.user.login}
                    className="w-6 h-6 rounded-full border border-[#C1BBB9]"
                  />
                ) : (
                  <div className="w-6 h-6 rounded-full bg-[#DDD4D2] flex items-center justify-center font-bold text-[10px]">
                    GH
                  </div>
                )}
                <div className="flex flex-col">
                  <span className="font-semibold text-black">
                    {githubStatus.user?.login || 'github-user'}
                  </span>
                  {githubStatus.user?.name && (
                    <span className="text-[10px] text-[#6E6866]">{githubStatus.user.name}</span>
                  )}
                </div>
              </div>
              <span className="text-[10px] uppercase font-semibold text-[#6E6866] bg-[#DDD4D2] px-1.5 py-0.5 rounded">
                {githubStatus.auth_type === 'oauth' ? 'OAuth 2.0' : 'Personal Token'}
              </span>
            </div>

            {/* Target Repo & Branch Form */}
            <div className="grid grid-cols-2 gap-2 pt-1">
              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-medium text-[#2C2C2C] flex items-center gap-1">
                  <FolderGit2 className="w-3 h-3 text-[#6E6866]" />
                  Repository (owner/repo)
                </label>
                <input
                  type="text"
                  value={githubRepo}
                  onChange={(e) => setGithubRepo(e.target.value)}
                  placeholder="e.g. user/leetcode-solutions"
                  className="text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
                />
              </div>

              <div className="flex flex-col gap-1">
                <label className="text-[10px] font-medium text-[#2C2C2C] flex items-center gap-1">
                  <GitBranch className="w-3 h-3 text-[#6E6866]" />
                  Target Branch
                </label>
                <input
                  type="text"
                  value={githubBranch}
                  onChange={(e) => setGithubBranch(e.target.value)}
                  placeholder="main"
                  className="text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
                />
              </div>
            </div>

            {/* Last Sync Indicator */}
            <div className="text-[10px] text-[#6E6866] flex items-center justify-between">
              <span>Last Export:</span>
              <span className="font-medium text-[#2C2C2C]">
                {githubStatus.last_sync
                  ? `${githubStatus.last_sync.problem_title || githubStatus.last_sync.run_id} (${githubStatus.last_sync.status})`
                  : 'No export recorded yet'}
              </span>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              {githubStatus.reconnect_required ? (
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={handleConnectGitHub}
                  loading={loadingGitHub}
                  className="flex-1"
                >
                  <RotateCcw className="w-3 h-3 mr-1" />
                  Reconnect GitHub
                </Button>
              ) : (
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={handleSaveGitHubConfig}
                  loading={savingGitHubConfig}
                  className="flex-1"
                >
                  Save Repo
                </Button>
              )}

              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleTestGitHub}
                loading={loadingGitHub}
              >
                Test Connection
              </Button>

              {confirmDisconnectGitHub ? (
                <div className="flex items-center gap-1 w-full mt-1 p-1.5 rounded bg-[#FBE6E5] border border-[#E8A8A5]">
                  <span className="text-[10px] text-[#A6342E] flex-1">Confirm disconnect?</span>
                  <Button
                    type="button"
                    variant="danger"
                    size="sm"
                    onClick={handleDisconnectGitHub}
                    loading={loadingGitHub}
                  >
                    Confirm Disconnect
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setConfirmDisconnectGitHub(false)}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setConfirmDisconnectGitHub(true)}
                  className="text-[#A6342E] hover:bg-[#FBE6E5]"
                >
                  <Trash2 className="w-3 h-3 mr-1" />
                  Disconnect
                </Button>
              )}
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-2 text-xs">
            <span className="text-[11px] text-[#6E6866]">
              Authorize CodePilot AI via GitHub OAuth to export approved and Docker-validated solutions to your personal
              repository without manual copy-pasting.
            </span>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={handleConnectGitHub}
                loading={loadingGitHub}
                className="flex-1"
              >
                <Github className="w-3.5 h-3.5 mr-1.5" />
                Connect GitHub via OAuth
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleTestGitHub}
                loading={loadingGitHub}
              >
                Check Status
              </Button>
            </div>
          </div>
        )}

        <div className="pt-1 border-t border-[#EAE2E0] flex items-center justify-between text-[10px] text-[#6E6866]">
          <span className="flex items-center gap-1">
            <ShieldCheck className="w-3 h-3 text-[#2E6B47]" />
            Encrypted backend storage only. Secrets are never exposed.
          </span>
        </div>
      </Card>

      {/* ---------------- 2. LEETCODE INTEGRATION CARD ---------------- */}
      <Card className="flex flex-col gap-2.5 border border-[#C1BBB9]">
        <div className="flex items-center justify-between pb-1.5 border-b border-[#C1BBB9]">
          <div className="flex items-center gap-1.5">
            <LeetCode className="w-4 h-4 text-black" />
            <span className="font-semibold text-xs text-black">LeetCode Session</span>
          </div>

          {/* Connection Status Badge */}
          {leetcodeStatus?.reconnect_required || (leetcodeStatus?.configured && !leetcodeStatus?.session_valid) ? (
            <Badge variant="error" size="sm" className="font-medium">
              SESSION EXPIRED / RECONNECT REQUIRED
            </Badge>
          ) : leetcodeStatus?.connected ? (
            <Badge variant="success" size="sm" className="font-medium">
              CONNECTED
            </Badge>
          ) : (
            <Badge variant="default" size="sm" className="font-medium">
              NOT CONNECTED
            </Badge>
          )}
        </div>

        {/* Expired Session Alert */}
        {(leetcodeStatus?.reconnect_required || (leetcodeStatus?.configured && !leetcodeStatus?.session_valid)) && (
          <div className="p-2 rounded bg-[#FBE6E5] border border-[#E8A8A5] flex flex-col gap-1 text-[11px] text-[#A6342E]">
            <div className="flex items-center gap-1 font-semibold">
              <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
              <span>LeetCode Session Expired (HTTP 401/499)</span>
            </div>
            <span>
              Your session cookie is no longer valid or Cloudflare edge verification expired. Reconnect your
              LEETCODE_SESSION cookie below to re-enable verified submissions.
            </span>
          </div>
        )}

        {/* LeetCode Message / Alert */}
        {leetcodeMessage && (
          <div
            className={`p-2 rounded text-[11px] flex items-center justify-between ${
              leetcodeMessage.type === 'success'
                ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                : leetcodeMessage.type === 'error'
                ? 'bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5]'
                : 'bg-[#DDD4D2] text-[#2C2C2C] border border-[#C1BBB9]'
            }`}
          >
            <span>{leetcodeMessage.text}</span>
            <button
              onClick={() => setLeetCodeMessage(null)}
              className="text-xs font-bold px-1 hover:opacity-75 focus:outline-none"
            >
              &times;
            </button>
          </div>
        )}

        {/* Connected Profile Details */}
        {leetcodeStatus?.configured ? (
          <div className="flex flex-col gap-2 text-xs">
            <div className="flex items-center justify-between p-2 rounded bg-[#EAE2E0]">
              <div className="flex items-center gap-1.5">
                <span className="font-semibold text-black">
                  @{leetcodeStatus.username || leetcodeStatus.user_slug || 'leetcode-user'}
                </span>
                {leetcodeStatus.is_premium && (
                  <span className="text-[9px] font-bold text-[#9A5808] bg-[#FAECD9] border border-[#E8C899] px-1 py-0.2 rounded">
                    PREMIUM
                  </span>
                )}
              </div>
              <span
                className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                  leetcodeStatus.session_valid && !leetcodeStatus.reconnect_required
                    ? 'text-[#2E6B47] bg-[#E1ECE5]'
                    : 'text-[#A6342E] bg-[#FBE6E5]'
                }`}
              >
                {leetcodeStatus.session_valid && !leetcodeStatus.reconnect_required ? 'Verified Session' : 'Invalid / Expired'}
              </span>
            </div>

            <div className="flex items-center justify-between text-[10px] text-[#6E6866]">
              <span>Last Verified:</span>
              <span className="font-medium text-[#2C2C2C]">
                {leetcodeStatus.last_verified_at
                  ? new Date(leetcodeStatus.last_verified_at).toLocaleString()
                  : 'Never'}
              </span>
            </div>

            {/* Action buttons */}
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleVerifyLeetCode}
                loading={loadingLeetCode}
                className="flex-1"
              >
                <CheckCircle className="w-3 h-3 mr-1 text-[#2E6B47]" />
                Verify Session
              </Button>

              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => setShowLeetCodeDrawer(!showLeetCodeDrawer)}
              >
                <RotateCcw className="w-3 h-3 mr-1" />
                {showLeetCodeDrawer ? 'Close Drawer' : 'Reconnect Session'}
              </Button>

              {confirmDisconnectLeetCode ? (
                <div className="flex items-center gap-1 w-full mt-1 p-1.5 rounded bg-[#FBE6E5] border border-[#E8A8A5]">
                  <span className="text-[10px] text-[#A6342E] flex-1">Clear LeetCode credentials?</span>
                  <Button
                    type="button"
                    variant="danger"
                    size="sm"
                    onClick={handleDisconnectLeetCode}
                    loading={loadingLeetCode}
                  >
                    Confirm Disconnect
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setConfirmDisconnectLeetCode(false)}
                  >
                    Cancel
                  </Button>
                </div>
              ) : (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setConfirmDisconnectLeetCode(true)}
                  className="text-[#A6342E] hover:bg-[#FBE6E5]"
                >
                  <Trash2 className="w-3 h-3 mr-1" />
                  Disconnect
                </Button>
              )}
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-2 text-xs">
            <span className="text-[11px] text-[#6E6866]">
              Connect your LeetCode session cookie so approved solutions can be submitted to LeetCode under your
              explicit confirmation.
            </span>
            <Button
              type="button"
              variant="primary"
              size="sm"
              onClick={() => setShowLeetCodeDrawer(true)}
            >
              <LeetCode className="w-3.5 h-3.5 mr-1.5" />
              Connect LeetCode Session
            </Button>
          </div>
        )}

        {/* Collapsible Cookie Reconnection Drawer */}
        {showLeetCodeDrawer && (
          <form
            onSubmit={handleSaveLeetCodeSession}
            className="flex flex-col gap-2 p-2.5 rounded bg-[#EAE2E0] border border-[#C1BBB9] text-xs mt-1"
          >
            <div className="flex items-center justify-between font-semibold text-black text-[11px]">
              <span className="flex items-center gap-1">
                <Key className="w-3 h-3 text-[#6E6866]" />
                Update LEETCODE_SESSION Cookie
              </span>
              <button
                type="button"
                onClick={() => setShowLeetCodeDrawer(false)}
                className="text-xs font-bold text-[#6E6866] hover:text-black"
              >
                &times;
              </button>
            </div>

            <div className="p-2 rounded bg-[#F2EBEA] text-[10px] text-[#2C2C2C] flex flex-col gap-1 border border-[#DDD4D2]">
              <span className="font-semibold text-black">How to copy your session cookie:</span>
              <ol className="list-decimal pl-4 flex flex-col gap-0.5 text-[#6E6866]">
                <li>Open leetcode.com and ensure you are logged into your account.</li>
                <li>Press F12 (or Right-Click &rarr; Inspect) and select the <b>Application</b> tab.</li>
                <li>In the left sidebar, click <b>Storage &rarr; Cookies &rarr; https://leetcode.com</b>.</li>
                <li>Find the cookie named <b>LEETCODE_SESSION</b> and copy its value.</li>
                <li>Paste it below and click Verify & Save.</li>
              </ol>
            </div>

            <div className="flex flex-col gap-1">
              <label className="text-[10px] font-medium text-[#2C2C2C]">
                LEETCODE_SESSION Cookie Value
              </label>
              <div className="relative">
                <input
                  type={showSessionPassword ? 'text' : 'password'}
                  value={leetcodeSessionInput}
                  onChange={(e) => setLeetCodeSessionInput(e.target.value)}
                  placeholder="e.g. eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
                  className="w-full text-xs p-1.5 pr-8 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
                />
                <button
                  type="button"
                  onClick={() => setShowSessionPassword(!showSessionPassword)}
                  className="absolute right-2 top-2 text-[#6E6866] hover:text-black focus:outline-none"
                >
                  {showSessionPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                </button>
              </div>
            </div>

            <div className="flex items-center gap-2 pt-1">
              <Button
                type="submit"
                variant="primary"
                size="sm"
                loading={connectingLeetCode}
                className="flex-1"
              >
                Verify & Save Session
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => setShowLeetCodeDrawer(false)}
              >
                Cancel
              </Button>
            </div>
          </form>
        )}

        <div className="pt-1 border-t border-[#EAE2E0] flex flex-col gap-1 text-[10px] text-[#6E6866]">
          <span className="flex items-center gap-1">
            <ShieldCheck className="w-3 h-3 text-[#2E6B47]" />
            Cookies are encrypted at rest in local backend storage. Never saved in extension storage.
          </span>
          <span className="text-[9.5px] text-[#6E6866] italic">
            Auto-submit to LeetCode is strictly disabled. CodePilot AI never submits code without your explicit approval.
          </span>
        </div>
      </Card>

      {/* ---------------- 3. INTEGRATION DIAGNOSTICS & QUEUE ---------------- */}
      <Card className="flex flex-col gap-2.5 border border-[#C1BBB9]">
        <div className="flex items-center justify-between pb-1.5 border-b border-[#C1BBB9]">
          <div className="flex items-center gap-1.5">
            <Activity className="w-4 h-4 text-black" />
            <span className="font-semibold text-xs text-black">Integration Diagnostics & Jobs</span>
          </div>

          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={refreshAllIntegrations}
            loading={loadingJobs || loadingGitHub || loadingLeetCode}
            className="text-[10px] p-1 h-6"
          >
            <RefreshCw className="w-3 h-3 mr-1" />
            Refresh
          </Button>
        </div>

        {/* 4 Health Status Cards */}
        <div className="grid grid-cols-2 gap-2 text-[10px]">
          {/* Backend Health */}
          <div className="p-2 rounded bg-[#EAE2E0] border border-[#DDD4D2] flex flex-col gap-0.5">
            <span className="text-[#6E6866] font-medium flex items-center justify-between">
              Backend API
              {testStatus === 'connected' || healthData ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
              ) : (
                <span className="w-1.5 h-1.5 rounded-full bg-[#C93B2B]" />
              )}
            </span>
            <span className="font-semibold text-black">
              {testStatus === 'connected' || healthData ? 'Healthy (v1.0.0)' : 'Unreachable'}
            </span>
            <span className="text-[#6E6866] text-[9px]">
              Storage: {healthData?.storage || 'Local State'}
            </span>
          </div>

          {/* Docker Sandbox Health */}
          <div className="p-2 rounded bg-[#EAE2E0] border border-[#DDD4D2] flex flex-col gap-0.5">
            <span className="text-[#6E6866] font-medium flex items-center justify-between">
              Docker Sandbox
              {healthData?.docker_available ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
              ) : (
                <span className="w-1.5 h-1.5 rounded-full bg-[#9A5808]" />
              )}
            </span>
            <span className="font-semibold text-black">
              {healthData?.docker_available ? 'Available' : 'Unavailable (Check Docker)'}
            </span>
            <span className="text-[#6E6866] text-[9px]">Python, Java, C++, TypeScript</span>
          </div>

          {/* GitHub OAuth Health */}
          <div className="p-2 rounded bg-[#EAE2E0] border border-[#DDD4D2] flex flex-col gap-0.5">
            <span className="text-[#6E6866] font-medium flex items-center justify-between">
              GitHub Sync
              {githubStatus?.connected && !githubStatus?.reconnect_required ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
              ) : githubStatus?.reconnect_required ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#C93B2B]" />
              ) : (
                <span className="w-1.5 h-1.5 rounded-full bg-[#6E6866]" />
              )}
            </span>
            <span className="font-semibold text-black">
              {githubStatus?.reconnect_required
                ? 'Token Expired'
                : githubStatus?.connected
                ? 'Connected'
                : 'Not Configured'}
            </span>
            <span className="text-[#6E6866] text-[9px]">
              {githubStatus?.repository ? githubStatus.repository : 'No repo bound'}
            </span>
          </div>

          {/* LeetCode Session Health */}
          <div className="p-2 rounded bg-[#EAE2E0] border border-[#DDD4D2] flex flex-col gap-0.5">
            <span className="text-[#6E6866] font-medium flex items-center justify-between">
              LeetCode Delivery
              {leetcodeStatus?.connected && leetcodeStatus?.session_valid && !leetcodeStatus?.reconnect_required ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
              ) : leetcodeStatus?.reconnect_required ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#C93B2B]" />
              ) : (
                <span className="w-1.5 h-1.5 rounded-full bg-[#6E6866]" />
              )}
            </span>
            <span className="font-semibold text-black">
              {leetcodeStatus?.reconnect_required
                ? 'Session Expired'
                : leetcodeStatus?.connected
                ? 'Verified Session'
                : 'Not Connected'}
            </span>
            <span className="text-[#6E6866] text-[9px]">
              {leetcodeStatus?.username ? `@${leetcodeStatus.username}` : 'No session'}
            </span>
          </div>
        </div>

        {/* Queue Metrics Summary */}
        <div className="p-2 rounded bg-[#DDD4D2] flex items-center justify-around text-center text-xs">
          <div className="flex flex-col">
            <span className="font-bold text-black text-sm">{pendingJobsCount}</span>
            <span className="text-[9.5px] uppercase text-[#6E6866] font-semibold">Pending</span>
          </div>
          <div className="w-[1px] h-6 bg-[#C1BBB9]" />
          <div className="flex flex-col">
            <span className="font-bold text-[#A6342E] text-sm">{failedJobsCount}</span>
            <span className="text-[9.5px] uppercase text-[#6E6866] font-semibold">Failed</span>
          </div>
          <div className="w-[1px] h-6 bg-[#C1BBB9]" />
          <div className="flex flex-col">
            <span className="font-bold text-black text-sm">{queuedLeetCodeCount}</span>
            <span className="text-[9.5px] uppercase text-[#6E6866] font-semibold">LC Queued</span>
          </div>
          <div className="w-[1px] h-6 bg-[#C1BBB9]" />
          <div className="flex flex-col">
            <span className="font-bold text-[#A6342E] text-sm">{failedLeetCodeCount}</span>
            <span className="text-[9.5px] uppercase text-[#6E6866] font-semibold">LC Failed</span>
          </div>
          <div className="w-[1px] h-6 bg-[#C1BBB9]" />
          <div className="flex flex-col">
            <span className="font-bold text-[#9A5808] text-sm">{outcomeUnknownCount}</span>
            <span className="text-[9.5px] uppercase text-[#6E6866] font-semibold">Unknown Delivery</span>
          </div>
        </div>

        {/* Latest Sanitized Error Banner */}
        {latestError && (
          <div className="p-2 rounded bg-[#FBE6E5] border border-[#E8A8A5] text-[10.5px] text-[#A6342E] flex flex-col gap-0.5">
            <span className="font-semibold flex items-center gap-1">
              <AlertTriangle className="w-3 h-3 flex-shrink-0" />
              Recent Integration Error:
            </span>
            <span className="font-mono text-[9.5px] break-all">{latestError}</span>
          </div>
        )}

        {/* Background Jobs List */}
        <div className="flex flex-col gap-1.5 pt-1">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-[#6E6866] uppercase tracking-wider flex items-center gap-1">
              <Layers className="w-3 h-3" />
              Recent Background Jobs ({jobs.length})
            </span>
          </div>

          {/* Job Filter Pill Bar */}
          <div className="flex items-center gap-1 overflow-x-auto no-scrollbar py-0.5 text-[9px]">
            <button
              type="button"
              onClick={() => setJobFilter('all')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'all' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              All ({jobs.length})
            </button>
            <button
              type="button"
              onClick={() => setJobFilter('queued')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'queued' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              Queued ({queuedCount})
            </button>
            <button
              type="button"
              onClick={() => setJobFilter('running')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'running' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              Running ({runningCount})
            </button>
            <button
              type="button"
              onClick={() => setJobFilter('failed')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'failed' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              Failed ({failedOnlyCount})
            </button>
            <button
              type="button"
              onClick={() => setJobFilter('blocked')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'blocked' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              Reconnect Required ({reconnectReqCount})
            </button>
            <button
              type="button"
              onClick={() => setJobFilter('succeeded')}
              className={`px-1.5 py-0.5 rounded font-medium transition ${
                jobFilter === 'succeeded' ? 'bg-black text-white' : 'bg-[#DDD4D2] text-[#2C2C2C] hover:bg-[#C1BBB9]'
              }`}
            >
              Succeeded ({succeededCount})
            </button>
          </div>

          {filteredJobs.length === 0 ? (
            <div className="p-3 text-center text-[10px] text-[#6E6866] bg-[#EAE2E0] rounded">
              {jobs.length === 0
                ? 'No recent background jobs found in queue.'
                : `No jobs match the filter '${jobFilter}'.`}
            </div>
          ) : (
            <div className="flex flex-col gap-1.5 max-h-64 overflow-y-auto pr-1">
              {filteredJobs.map((job) => {
                const isFailed = job.status === 'failed' || job.status === 'blocked';
                const isRunning = job.status === 'running' || job.status === 'queued';
                const isBlockedReconnect = job.status === 'blocked';
                const isUncertainDelivery =
                  job.result?.verdict === 'delivery_failed' ||
                  job.result?.status === 'outcome_unknown' ||
                  job.result?.status === 'delivery_failed';

                return (
                  <div
                    key={job.id}
                    className="p-2 rounded bg-[#EAE2E0] border border-[#DDD4D2] flex flex-col gap-1.5 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-black text-[11px]">
                          {job.integration_type === 'github_sync' ? 'GitHub Export' : 'LeetCode Submission'}
                        </span>
                        <span className="text-[9px] text-[#6E6866] font-mono">
                          {job.run_id}
                        </span>
                      </div>

                      <Badge
                        variant={
                          job.status === 'succeeded'
                            ? 'success'
                            : isBlockedReconnect
                            ? 'error'
                            : isFailed
                            ? 'error'
                            : isRunning
                            ? 'warning'
                            : 'default'
                        }
                        size="sm"
                      >
                        {isBlockedReconnect ? 'RECONNECT REQUIRED' : job.status}
                      </Badge>
                    </div>

                    {/* LeetCode delivery status vs actual judge verdict separation */}
                    {job.integration_type === 'leetcode_submit' && (
                      <div className="flex flex-col gap-0.5 p-1.5 rounded bg-[#F2EBEA] border border-[#DDD4D2] text-[10px]">
                        <div className="flex items-center justify-between">
                          <span className="text-[#6E6866]">Delivery Status:</span>
                          <span
                            className={`font-semibold ${
                              isUncertainDelivery
                                ? 'text-[#A6342E]'
                                : job.status === 'succeeded'
                                ? 'text-[#2E6B47]'
                                : 'text-[#2C2C2C]'
                            }`}
                          >
                            {isUncertainDelivery
                              ? 'Delivery Failed (HTTP 499 - Unknown Status)'
                              : job.status === 'succeeded'
                              ? 'Delivered to Edge'
                              : job.status === 'running'
                              ? 'Delivering...'
                              : 'Queued for Delivery'}
                          </span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-[#6E6866]">Platform Verdict:</span>
                          <span
                            className={`font-semibold ${
                              job.result?.verdict === 'accepted'
                                ? 'text-[#2E6B47]'
                                : job.result?.verdict === 'wrong_answer'
                                ? 'text-[#A6342E]'
                                : 'text-[#9A5808]'
                            }`}
                          >
                            {job.result?.verdict
                              ? job.result.verdict.toUpperCase()
                              : isUncertainDelivery
                              ? 'UNKNOWN (Requires Reconciliation)'
                              : 'AWAITING VERDICT'}
                          </span>
                        </div>
                      </div>
                    )}

                    {job.error && (
                      <span className="text-[10px] text-[#A6342E] break-all line-clamp-2">
                        {job.error}
                      </span>
                    )}

                    <div className="flex flex-wrap items-center justify-between pt-1 border-t border-[#DDD4D2] text-[9px] text-[#6E6866] gap-1">
                      <span>
                        Attempts: {job.attempts}/{job.max_attempts} &bull;{' '}
                        {new Date(job.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>

                      <div className="flex items-center gap-1">
                        {/* LeetCode Reconciliation Button for uncertain outcome */}
                        {job.integration_type === 'leetcode_submit' && isUncertainDelivery && (
                          <Button
                            type="button"
                            variant="secondary"
                            size="sm"
                            onClick={() => handleReconcileRun(job.run_id)}
                            loading={reconcilingRunId === job.run_id}
                            className="h-5 px-1.5 text-[9px]"
                          >
                            Reconcile Status
                          </Button>
                        )}

                        {/* Direct Reconnect triggers when job is blocked */}
                        {isBlockedReconnect && job.integration_type === 'github_sync' && (
                          <Button
                            type="button"
                            variant="primary"
                            size="sm"
                            onClick={handleConnectGitHub}
                            className="h-5 px-1.5 text-[9px]"
                          >
                            Reconnect GitHub
                          </Button>
                        )}
                        {isBlockedReconnect && job.integration_type === 'leetcode_submit' && (
                          <Button
                            type="button"
                            variant="primary"
                            size="sm"
                            onClick={() => setShowLeetCodeDrawer(true)}
                            className="h-5 px-1.5 text-[9px]"
                          >
                            Reconnect Session
                          </Button>
                        )}

                        {/* Selective Retry Button */}
                        {isFailed && (
                          <div>
                            {confirmRetryUnknownId === job.id ? (
                              <div className="flex items-center gap-1">
                                <span className="text-[#9A5808] font-bold">Uncertain delivery! Retry?</span>
                                <Button
                                  type="button"
                                  variant="danger"
                                  size="sm"
                                  onClick={() => handleRetryJob(job)}
                                  loading={retryingJobId === job.id}
                                  className="h-5 px-1.5 text-[9px]"
                                >
                                  Force Retry
                                </Button>
                                <Button
                                  type="button"
                                  variant="secondary"
                                  size="sm"
                                  onClick={() => setConfirmRetryUnknownId(null)}
                                  className="h-5 px-1.5 text-[9px]"
                                >
                                  Cancel
                                </Button>
                              </div>
                            ) : (
                              <Button
                                type="button"
                                variant="outline"
                                size="sm"
                                onClick={() => handleRetryJob(job)}
                                loading={retryingJobId === job.id}
                                className="h-5 px-2 text-[9px]"
                              >
                                <RotateCcw className="w-2.5 h-2.5 mr-1" />
                                Retry Job
                              </Button>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </Card>

      {/* ---------------- 4. GENERAL EXTENSION PREFERENCES CARD ---------------- */}
      <Card className="flex flex-col gap-3 border border-[#C1BBB9]">
        <div className="flex items-center justify-between pb-1.5 border-b border-[#C1BBB9]">
          <div className="flex items-center gap-1.5 font-semibold text-xs text-black">
            <SettingsIcon className="w-3.5 h-3.5" />
            <span>Extension Configuration</span>
          </div>
          {savedSuccess && (
            <span className="text-[10px] text-[#2E6B47] flex items-center gap-1 font-medium">
              <CheckCircle className="w-3 h-3" />
              Settings Saved
            </span>
          )}
        </div>

        <form onSubmit={handleSaveSettings} className="flex flex-col gap-3 text-xs">
          {/* Backend URL */}
          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-medium text-[#2C2C2C] flex items-center gap-1">
              <Server className="w-3 h-3 text-[#6E6866]" />
              FastAPI Backend URL
            </label>
            <input
              type="text"
              value={form.backendUrl}
              onChange={(e) => setForm({ ...form, backendUrl: e.target.value })}
              placeholder="http://localhost:8000"
              className="text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
            />
            <span className="text-[10px] text-[#6E6866]">
              Local CodePilot AI backend address. Defaults to http://localhost:8000
            </span>
          </div>

          {/* Agent API Key */}
          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-medium text-[#2C2C2C] flex items-center gap-1">
              <Key className="w-3 h-3 text-[#6E6866]" />
              Agent API Key (Optional in Development)
            </label>
            <input
              type="password"
              value={form.agentApiKey || ''}
              onChange={(e) => setForm({ ...form, agentApiKey: e.target.value })}
              placeholder="Leave blank for local dev"
              className="text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
            />
            <span className="text-[10px] text-[#6E6866]">
              Configured on backend via AGENT_API_KEY for privileged operations.
            </span>
          </div>

          {/* Preferred Language */}
          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-medium text-[#2C2C2C] flex items-center gap-1">
              <Globe className="w-3 h-3 text-[#6E6866]" />
              Default Language
            </label>
            <select
              value={form.preferredLanguage}
              onChange={(e) => setForm({ ...form, preferredLanguage: e.target.value as SupportedLanguage })}
              className="text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
            >
              <option value="python">Python 3 (Universal)</option>
              <option value="java">Java 21 (Docker Sandbox)</option>
              <option value="cpp">C++ 20 (GCC Docker)</option>
              <option value="typescript">TypeScript 5 (Node 20 Sandbox)</option>
            </select>
          </div>

          {/* Auto-Sync Checkbox with clear distinction */}
          <div className="flex items-start justify-between p-2 rounded bg-[#DDD4D2]">
            <div className="flex flex-col pr-2">
              <span className="text-xs font-semibold text-black">
                Auto-Sync to GitHub on Approval (Validated Code Only)
              </span>
              <span className="text-[10px] text-[#6E6866]">
                Automatically exports Docker-validated solutions to your GitHub repository after human approval. Does
                NOT automatically submit to LeetCode.
              </span>
            </div>
            <input
              type="checkbox"
              checked={form.autoSyncEnabled}
              onChange={(e) => setForm({ ...form, autoSyncEnabled: e.target.checked })}
              className="mt-0.5 h-4 w-4 text-black rounded border-[#C1BBB9] focus:ring-0 cursor-pointer"
            />
          </div>

          {/* Notifications Checkbox */}
          <div className="flex items-center justify-between p-2 rounded bg-[#DDD4D2]">
            <div className="flex flex-col">
              <span className="text-xs font-semibold text-black flex items-center gap-1">
                <Bell className="w-3 h-3 text-[#6E6866]" />
                Daily Reminder Notifications
              </span>
              <span className="text-[10px] text-[#6E6866]">
                Browser notification on 09:00 IST practice schedule
              </span>
            </div>
            <input
              type="checkbox"
              checked={form.notificationsEnabled}
              onChange={(e) => setForm({ ...form, notificationsEnabled: e.target.checked })}
              className="h-4 w-4 text-black rounded border-[#C1BBB9] focus:ring-0 cursor-pointer"
            />
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-2 pt-2 border-t border-[#C1BBB9]">
            <Button
              type="submit"
              variant="primary"
              size="sm"
              loading={saving}
              className="flex-1"
            >
              Save Settings
            </Button>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={handleResetSettings}
            >
              Reset
            </Button>
          </div>
        </form>
      </Card>

      {/* Backend Connectivity Test Card */}
      <Card className="flex flex-col gap-2 border border-[#C1BBB9]">
        <span className="text-[10px] uppercase tracking-wider text-[#6E6866] font-bold">
          Backend Connectivity
        </span>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-xs">
            {testStatus === 'connected' ? (
              <>
                <CheckCircle className="w-3.5 h-3.5 text-[#2E6B47]" />
                <span className="text-[#2E6B47] font-semibold">Backend Connected</span>
              </>
            ) : testStatus === 'error' ? (
              <>
                <AlertTriangle className="w-3.5 h-3.5 text-[#C93B2B]" />
                <span className="text-[#C93B2B] font-semibold">Backend Unreachable</span>
              </>
            ) : testStatus === 'testing' ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 text-black animate-spin" />
                <span className="text-[#6E6866]">Testing connection...</span>
              </>
            ) : (
              <>
                <Server className="w-3.5 h-3.5 text-[#6E6866]" />
                <span className="text-[#6E6866]">Not tested recently</span>
              </>
            )}
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onTestConnection}
            loading={testStatus === 'testing'}
          >
            Test Connection
          </Button>
        </div>
      </Card>
    </div>
  );
};
