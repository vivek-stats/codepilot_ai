import React, { useEffect, useRef, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  PanelRight,
  Play,
  RotateCw,
  Settings as SettingsIcon,
  XCircle,
  AlertCircle,
  Zap,
} from 'lucide-react';
import { Github } from '../components/Icons';
import { apiClient, ApiError } from '../api/client';
import { getCurrentProblem, getSettings, saveSettings } from '../api/storage';
import {
  DashboardResponse,
  ExtensionSettings,
  HealthResponse,
  LeetCodeDetectedProblem,
  Run,
  SupportedLanguage,
} from '../api/types';
import { Badge } from '../components/Badge';
import { Button } from '../components/Button';
import { Card } from '../components/Card';

export const Popup: React.FC = () => {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [detectedProblem, setDetectedProblem] = useState<LeetCodeDetectedProblem | null>(null);
  const [latestRun, setLatestRun] = useState<Run | null>(null);
  const [settings, setSettings] = useState<ExtensionSettings | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [showSettings, setShowSettings] = useState<boolean>(false);
  const [backendUrlInput, setBackendUrlInput] = useState<string>('');
  const [apiKeyInput, setApiKeyInput] = useState<string>('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [inProgressNotice, setInProgressNotice] = useState<string | null>(null);
  const pollingRef = useRef<number | null>(null);

  const stopPolling = () => {
    if (pollingRef.current !== null) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  };

  const startPolling = (_runId?: string) => {
    if (pollingRef.current !== null) return;
    pollingRef.current = window.setInterval(async () => {
      try {
        const runsData = await apiClient.getRuns(1);
        if (runsData.items.length > 0) {
          const latest = runsData.items[0];
          setLatestRun(latest);
          const activeStatuses = ['running', 'generating', 'validating', 'repairing'];
          if (!activeStatuses.includes(latest.status)) {
            // Execution completed!
            stopPolling();
            setInProgressNotice(null);
            setActionLoading(false);
            try {
              const dash = await apiClient.getDashboard();
              setDashboard(dash);
            } catch {}
          } else {
            const probTitle = latest.problem?.title || 'LeetCode Problem';
            const stepName = latest.step || latest.status;
            setInProgressNotice(`Executing: ${probTitle} (${stepName})...`);
          }
        }
      } catch {
        // Continue polling despite temporary network error
      }
    }, 2500);
  };

  const fetchData = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const cfg = await getSettings();
      setSettings(cfg);
      setBackendUrlInput(cfg.backendUrl);
      setApiKeyInput(cfg.agentApiKey || '');

      const [healthData, dashData, activeProblem, runsData] = await Promise.allSettled([
        apiClient.getHealth(),
        apiClient.getDashboard(),
        getCurrentProblem(),
        apiClient.getRuns(1),
      ]);

      if (healthData.status === 'fulfilled') {
        setHealth(healthData.value);
      } else {
        setHealth(null);
      }

      if (dashData.status === 'fulfilled') {
        setDashboard(dashData.value);
      }

      if (activeProblem.status === 'fulfilled') {
        setDetectedProblem(activeProblem.value);
      }

      if (runsData.status === 'fulfilled' && runsData.value.items.length > 0) {
        const latest = runsData.value.items[0];
        setLatestRun(latest);
        const activeStatuses = ['running', 'generating', 'validating', 'repairing'];
        if (activeStatuses.includes(latest.status)) {
          const probTitle = latest.problem?.title || 'LeetCode Problem';
          const stepName = latest.step || latest.status;
          setInProgressNotice(`Executing: ${probTitle} (${stepName})...`);
          setActionLoading(true);
          startPolling(latest.id);
        } else {
          setInProgressNotice(null);
        }
      }
    } catch (err) {
      setErrorMsg((err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    return () => {
      stopPolling();
    };
  }, []);

  const handleOpenSidePanel = () => {
    if (typeof chrome !== 'undefined' && chrome.tabs && chrome.sidePanel) {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const tab = tabs[0];
        if (tab?.id) {
          chrome.sidePanel.open({ tabId: tab.id }).then(() => {
            window.close();
          }).catch(() => {
            // Fallback: send message to background
            chrome.runtime.sendMessage({ type: 'OPEN_SIDE_PANEL' });
            window.close();
          });
        }
      });
    }
  };

  const handleTriggerRun = async () => {
    setActionLoading(true);
    setErrorMsg(null);
    try {
      const problemId = detectedProblem?.slug;
      const targetLang = (detectedProblem?.language && ['python', 'java', 'cpp', 'typescript'].includes(detectedProblem.language))
        ? (detectedProblem.language as SupportedLanguage)
        : (settings?.preferredLanguage || 'python');
      const res = await apiClient.triggerRun({
        problemId,
        language: targetLang,
      });
      setLatestRun(res);
      setInProgressNotice(null);
      stopPolling();
      await fetchData();
    } catch (err: any) {
      if (err instanceof ApiError && err.status === 409) {
        // Backend pipeline lock held: active execution in progress
        const active = err.data?.active_run || latestRun;
        const probTitle = active?.problem?.title || detectedProblem?.title || 'LeetCode Problem';
        const stepName = active?.step || 'generating';
        setInProgressNotice(`Execution already in progress for ${probTitle} (${stepName}). Tracking progress...`);
        startPolling(active?.id);
      } else {
        setErrorMsg((err as Error).message);
      }
    } finally {
      if (pollingRef.current === null) {
        setActionLoading(false);
      }
    }
  };

  const handleSaveSettings = async () => {
    try {
      const updated = await saveSettings({
        backendUrl: backendUrlInput.trim(),
        agentApiKey: apiKeyInput.trim(),
      });
      setSettings(updated);
      setShowSettings(false);
      fetchData();
    } catch (err) {
      setErrorMsg('Failed to save settings');
    }
  };

  const isConnected = health?.status === 'ok';
  const todayProblem = (dashboard as any)?.selection_preview?.candidate || latestRun?.problem;
  const streak = dashboard?.analytics?.streaks?.current_streak ?? 0;
  const pendingCount = (dashboard as any)?.pending_reviews?.length ?? (latestRun?.review_status === 'pending' ? 1 : 0);

  return (
    <div className="w-[380px] bg-[#F1E9E7] text-[#000000] p-4 flex flex-col gap-3 min-h-[480px]">
      {/* Top Header */}
      <div className="flex items-center justify-between pb-2.5 border-b border-[#C1BBB9]">
        <div className="flex items-center gap-2">
          <div
            className={`w-2.5 h-2.5 rounded-full ${
              isConnected ? 'bg-[#2E6B47]' : 'bg-[#A6342E]'
            }`}
            title={isConnected ? 'Backend connected' : 'Backend offline'}
          />
          <h1 className="text-sm font-semibold tracking-tight">CodePilot AI</h1>
          <span className="text-[10px] text-[#6E6866] border border-[#C1BBB9] rounded px-1">
            v1.0
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => fetchData()}
            disabled={loading}
            className="p-1 hover:bg-[#EAE2E0] rounded text-[#2C2C2C] transition-colors"
            title="Refresh Status"
          >
            <RotateCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-1 hover:bg-[#EAE2E0] rounded text-[#2C2C2C] transition-colors"
            title="Settings"
          >
            <SettingsIcon className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Settings Modal Drawer */}
      {showSettings ? (
        <Card className="flex flex-col gap-2.5 bg-[#EAE2E0]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold">Backend Connection Settings</span>
            <button
              onClick={() => setShowSettings(false)}
              className="text-xs text-[#6E6866] hover:text-black"
            >
              Close
            </button>
          </div>
          <div>
            <label className="text-[11px] text-[#2C2C2C] block mb-1">FastAPI Backend URL</label>
            <input
              type="text"
              value={backendUrlInput}
              onChange={(e) => setBackendUrlInput(e.target.value)}
              className="w-full text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
              placeholder="http://localhost:8000"
            />
          </div>
          <div>
            <label className="text-[11px] text-[#2C2C2C] block mb-1">Agent API Key (Optional)</label>
            <input
              type="password"
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
              className="w-full text-xs p-1.5 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
              placeholder="API Key"
            />
          </div>
          <div className="flex gap-2">
            <Button variant="primary" size="sm" onClick={handleSaveSettings} className="flex-1">
              Save Settings
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={async () => {
                try {
                  await apiClient.recoverAgentLock();
                  stopPolling();
                  setInProgressNotice(null);
                  setActionLoading(false);
                  fetchData();
                } catch {
                  setErrorMsg('Failed to recover lock');
                }
              }}
              title="Force release lingering agent lock"
            >
              Recover Lock
            </Button>
          </div>
        </Card>
      ) : null}

      {/* Backend Offline Warning Banner */}
      {!isConnected && !loading && (
        <div className="bg-[#FBE6E5] border border-[#E8A8A5] text-[#A6342E] rounded p-2 text-xs flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <div>
            <p className="font-medium">Backend Disconnected</p>
            <p className="text-[11px] text-[#6E6866]">
              Ensure FastAPI backend is running at <code className="text-black">{settings?.backendUrl}</code>
            </p>
          </div>
        </div>
      )}

      {/* In-Flight Pipeline Notice Banner */}
      {inProgressNotice && (
        <div className="bg-[#EBF2F8] border border-[#A6C4DE] text-[#1E4E79] rounded p-2 text-xs flex items-center justify-between">
          <div className="flex items-center gap-1.5 truncate">
            <RotateCw className="w-3.5 h-3.5 shrink-0 animate-spin text-[#1E4E79]" />
            <span className="truncate font-medium">{inProgressNotice}</span>
          </div>
        </div>
      )}

      {/* Detected LeetCode Problem Banner */}
      {detectedProblem && (
        <div className="bg-[#E1ECE5] border border-[#A3C9B2] text-[#2E6B47] rounded p-2 text-xs flex items-center justify-between">
          <div className="flex items-center gap-1.5 truncate">
            <Zap className="w-3.5 h-3.5 shrink-0" />
            <span className="truncate">Active LeetCode: <strong>{detectedProblem.title}</strong></span>
          </div>
          <div className="flex items-center gap-1 shrink-0">
            {detectedProblem.language && (
              <span className="text-[10px] font-mono uppercase bg-[#2E6B47] text-white px-1.5 py-0.5 rounded">
                {detectedProblem.language}
              </span>
            )}
            <span className="text-[10px] bg-white text-[#2E6B47] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
              {detectedProblem.difficulty || 'LeetCode'}
            </span>
          </div>
        </div>
      )}

      {/* Today's Problem Card */}
      <Card className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
            Daily Practice Target
          </span>
          {todayProblem?.difficulty && (
            <Badge
              variant={
                todayProblem.difficulty === 'Easy'
                  ? 'success'
                  : todayProblem.difficulty === 'Medium'
                  ? 'warning'
                  : 'error'
              }
              size="sm"
            >
              {todayProblem.difficulty}
            </Badge>
          )}
        </div>

        <div>
          <h2 className="text-sm font-semibold leading-tight">
            {todayProblem?.title || 'Autonomous Problem Selection'}
          </h2>
          <p className="text-[11px] text-[#6E6866] mt-0.5">
            Topics: {todayProblem?.topics?.join(', ') || 'Dynamic algorithms'}
          </p>
        </div>

        <div className="pt-2 border-t border-[#C1BBB9] flex gap-2">
          <Button
            variant="primary"
            size="sm"
            className="flex-1 gap-1.5"
            onClick={handleTriggerRun}
            loading={actionLoading || Boolean(inProgressNotice)}
            disabled={!isConnected || actionLoading || Boolean(inProgressNotice)}
          >
            <Play className="w-3 h-3 fill-current" />
            <span>{inProgressNotice ? 'In Progress...' : 'Generate & Validate'}</span>
          </Button>

          <Button
            variant="secondary"
            size="sm"
            onClick={handleOpenSidePanel}
            className="gap-1.5"
            title="Open LeetCode Side Panel"
          >
            <PanelRight className="w-3.5 h-3.5" />
            <span>Workspace</span>
          </Button>
        </div>
      </Card>

      {/* Metrics & Integration Summary Grid */}
      <div className="grid grid-cols-2 gap-2">
        {/* Validation Status */}
        <Card className="p-2.5 flex flex-col justify-between">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider">
            Docker Validation
          </span>
          <div className="flex items-center gap-1.5 mt-1">
            {latestRun?.validation_status === 'passed' ? (
              <CheckCircle2 className="w-4 h-4 text-[#2E6B47]" />
            ) : latestRun?.validation_status === 'failed' ? (
              <XCircle className="w-4 h-4 text-[#A6342E]" />
            ) : (
              <Activity className="w-4 h-4 text-[#6E6866]" />
            )}
            <span className="text-xs font-semibold capitalize">
              {latestRun?.validation_status || 'Not Run'}
            </span>
          </div>
        </Card>

        {/* Daily Practice Streak */}
        <Card className="p-2.5 flex flex-col justify-between">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider">
            Practice Streak
          </span>
          <div className="flex items-center gap-1.5 mt-1">
            <span className="text-sm font-bold">{streak}</span>
            <span className="text-xs text-[#6E6866]">Days Active</span>
          </div>
        </Card>

        {/* Pending Reviews */}
        <Card className="p-2.5 flex flex-col justify-between">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider">
            Pending Reviews
          </span>
          <div className="flex items-center gap-1.5 mt-1">
            <span
              className={`text-sm font-bold ${
                pendingCount > 0 ? 'text-[#9A5808]' : 'text-black'
              }`}
            >
              {pendingCount}
            </span>
            <span className="text-xs text-[#6E6866]">Awaiting</span>
          </div>
        </Card>

        {/* Integrations */}
        <Card className="p-2.5 flex flex-col justify-between">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider">
            Integrations
          </span>
          <div className="flex items-center gap-3 mt-1 text-xs">
            <div className="flex items-center gap-1" title="GitHub Sync">
              <Github className="w-3.5 h-3.5" />
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  dashboard?.github?.connected ? 'bg-[#2E6B47]' : 'bg-[#C1BBB9]'
                }`}
              />
            </div>
            <div className="flex items-center gap-1" title="LeetCode Session">
              <span className="text-[10px] font-bold">LC</span>
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  dashboard?.leetcode?.connected ? 'bg-[#2E6B47]' : 'bg-[#C1BBB9]'
                }`}
              />
            </div>
          </div>
        </Card>
      </div>

      {/* Main Full-Width Open Side Panel Action */}
      <Button
        variant="primary"
        size="md"
        className="w-full gap-2 mt-auto"
        onClick={handleOpenSidePanel}
      >
        <PanelRight className="w-4 h-4" />
        <span>Open LeetCode Side Panel</span>
      </Button>

      {/* Error Notice */}
      {errorMsg && (
        <p className="text-[11px] text-[#A6342E] truncate" title={errorMsg}>
          {errorMsg}
        </p>
      )}
    </div>
  );
};
