import React, { useEffect, useState, useCallback, useRef } from 'react';
import {
  Code,
  CheckSquare,
  ShieldCheck,
  History,
  BarChart3,
  Settings,
  RefreshCw,
  BookOpen,
  GitCompare,
} from 'lucide-react';
import { apiClient, ApiError } from '../api/client';
import {
  getSettings,
  saveSettings,
  getCurrentProblem,
  saveCurrentProblem,
  getLastRunId,
  saveLastRunId,
  DEFAULT_SETTINGS,
} from '../api/storage';
import {
  DashboardResponse,
  ExtensionSettings,
  LeetCodeDetectedProblem,
  Problem,
  Run,
  SupportedLanguage,
} from '../api/types';
import { ProblemTab } from './tabs/ProblemTab';
import { GenerateTab } from './tabs/GenerateTab';
import { EditorTab } from './tabs/EditorTab';
import { ValidationTab } from './tabs/ValidationTab';
import { ReviewTab } from './tabs/ReviewTab';
import { HistoryTab } from './tabs/HistoryTab';
import { AnalyticsTab } from './tabs/AnalyticsTab';
import { SettingsTab } from './tabs/SettingsTab';

export type TabId = 'problem' | 'generate' | 'editor' | 'validation' | 'review' | 'history' | 'analytics' | 'settings';

export const SidePanel: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabId>('problem');
  const [settings, setSettings] = useState<ExtensionSettings>(DEFAULT_SETTINGS);
  const [backendStatus, setBackendStatus] = useState<'connected' | 'disconnected' | 'checking'>('checking');
  const [testConnStatus, setTestConnStatus] = useState<'idle' | 'testing' | 'connected' | 'error'>('idle');
  const sidePollingRef = useRef<number | null>(null);

  const stopSidePolling = useCallback(() => {
    if (sidePollingRef.current !== null) {
      clearInterval(sidePollingRef.current);
      sidePollingRef.current = null;
    }
  }, []);

  const startPollingRun = useCallback((runId: string) => {
    if (sidePollingRef.current !== null) return;
    sidePollingRef.current = window.setInterval(async () => {
      try {
        const run = await apiClient.getRun(runId);
        setActiveRun(run);
        const activeStatuses = ['running', 'generating', 'validating', 'repairing'];
        const isExternalActive =
          ['queued', 'syncing'].includes(run.github_status) ||
          ['queued', 'submitting', 'polling', 'pending_verdict'].includes(run.submission_status);
        if (!activeStatuses.includes(run.status) && !isExternalActive) {
          stopSidePolling();
          const [runs, dash] = await Promise.all([
            apiClient.listRuns(15),
            apiClient.getDashboard(),
          ]);
          setRunsHistory(runs);
          setDashboard(dash);
          if (run.validation_status === 'passed') {
            setActiveTab('review');
          }
        }
      } catch {
        // Continue polling
      }
    }, 2500);
  }, [stopSidePolling]);

  useEffect(() => {
    return () => {
      stopSidePolling();
    };
  }, [stopSidePolling]);

  // State
  const [catalogProblems, setCatalogProblems] = useState<Problem[]>([]);
  const [selectedProblem, setSelectedProblem] = useState<Problem | null>(null);
  const [detectedProblem, setDetectedProblem] = useState<LeetCodeDetectedProblem | null>(null);
  const [selectedLanguage, setSelectedLanguage] = useState<SupportedLanguage>('python');
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [runsHistory, setRunsHistory] = useState<Run[]>([]);
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);

  const [loading, setLoading] = useState<boolean>(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  // Initialize and load persisted data
  const loadInitialData = useCallback(async () => {
    try {
      const savedSettings = await getSettings();
      setSettings(savedSettings);
      setSelectedLanguage(savedSettings.preferredLanguage);
      apiClient.updateConfig(savedSettings.backendUrl, savedSettings.agentApiKey);

      // Check backend health
      const isUp = await apiClient.checkHealth();
      setBackendStatus(isUp ? 'connected' : 'disconnected');

      // Fetch dashboard
      if (isUp) {
        const dash = await apiClient.getDashboard();
        setDashboard(dash);

        // Fetch catalog
        const problems = await apiClient.listProblems();
        setCatalogProblems(problems);

        // Check if there's a detected problem saved
        const detected = await getCurrentProblem();
        if (detected) {
          setDetectedProblem(detected);
          // Try to match detected problem in catalog
          const matched = problems.find((p) => p.id === detected.slug);
          if (matched) {
            setSelectedProblem(matched);
          } else if (problems.length > 0) {
            setSelectedProblem(problems[0]);
          }
          if (detected.language && ['python', 'java', 'cpp', 'typescript'].includes(detected.language)) {
            setSelectedLanguage(detected.language as SupportedLanguage);
          }
        } else if (problems.length > 0) {
          setSelectedProblem(problems[0]);
        }

        // Fetch runs history
        const runs = await apiClient.listRuns(15);
        setRunsHistory(runs);

        const activeStatuses = ['running', 'generating', 'validating', 'repairing'];
        const activeRunItem = runs.find((r) => activeStatuses.includes(r.status));
        if (activeRunItem) {
          setActiveRun(activeRunItem);
          startPollingRun(activeRunItem.id);
        } else {
          const lastId = await getLastRunId();
          if (lastId) {
            const run = await apiClient.getRun(lastId);
            setActiveRun(run);
          } else if (runs.length > 0) {
            setActiveRun(runs[0]);
          }
        }
      }
    } catch (err: any) {
      console.warn('[CodePilot AI SidePanel] Load error:', err);
      setBackendStatus('disconnected');
    }
  }, [startPollingRun]);

  useEffect(() => {
    loadInitialData();

    // Listen to background / content script messages
    const messageListener = (message: any) => {
      if (message?.type === 'LEETCODE_PROBLEM_DETECTED' && message.payload) {
        const detected: LeetCodeDetectedProblem = message.payload;
        setDetectedProblem(detected);
        saveCurrentProblem(detected);

        // Auto-match problem in catalog if available
        setCatalogProblems((prev) => {
          const matched = prev.find((p) => p.id === detected.slug);
          if (matched) {
            setSelectedProblem(matched);
          }
          return prev;
        });

        if (detected.language && ['python', 'java', 'cpp', 'typescript'].includes(detected.language)) {
          setSelectedLanguage(detected.language as SupportedLanguage);
        }
      }
    };

    if (typeof chrome !== 'undefined' && chrome?.runtime?.onMessage) {
      chrome.runtime.onMessage.addListener(messageListener);
      return () => {
        chrome.runtime.onMessage.removeListener(messageListener);
      };
    }
  }, [loadInitialData]);

  // Handle problem trigger/generate
  const handleTriggerGenerate = async () => {
    if (!selectedProblem) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const run = await apiClient.triggerRun(selectedProblem.id, selectedLanguage);
      setActiveRun(run);
      await saveLastRunId(run.id);

      // Refresh runs list and dashboard
      const [runs, dash] = await Promise.all([
        apiClient.listRuns(15),
        apiClient.getDashboard(),
      ]);
      setRunsHistory(runs);
      setDashboard(dash);

      // Auto-navigate to validation or review tab
      if (run.validation_status === 'passed') {
        setActiveTab('review');
      } else {
        setActiveTab('validation');
      }
    } catch (err: any) {
      if (err instanceof ApiError && err.status === 409) {
        const active = err.data?.active_run;
        if (active) {
          setActiveRun(active);
          await saveLastRunId(active.id);
          setActiveTab('validation');
          startPollingRun(active.id);
          setErrorBanner(null);
          return;
        }
        const latestRuns = await apiClient.listRuns(1);
        const activeStatuses = ['running', 'generating', 'validating', 'repairing'];
        if (latestRuns.length > 0 && activeStatuses.includes(latestRuns[0].status)) {
          setActiveRun(latestRuns[0]);
          await saveLastRunId(latestRuns[0].id);
          setActiveTab('validation');
          startPollingRun(latestRuns[0].id);
          setErrorBanner(null);
          return;
        }
      }
      setErrorBanner(err.message || 'Failed to trigger AI generation and validation');
    } finally {
      setLoading(false);
    }
  };

  // Review actions
  const handleApprove = async (submit: boolean, sync: boolean) => {
    if (!activeRun) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const updated = await apiClient.approveRun(activeRun.id, {
        submit_to_leetcode: submit,
        sync_to_github: sync,
        language: selectedLanguage,
        notes: 'Approved via CodePilot Chrome Extension',
      });
      setActiveRun(updated);

      if (submit || sync) {
        startPollingRun(activeRun.id);
      }

      // Refresh history & analytics
      const [runs, dash] = await Promise.all([
        apiClient.listRuns(15),
        apiClient.getDashboard(),
      ]);
      setRunsHistory(runs);
      setDashboard(dash);
    } catch (err: any) {
      setErrorBanner(err.message || 'Approval action failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async (reason: string) => {
    if (!activeRun) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const updated = await apiClient.rejectRun(activeRun.id, reason);
      setActiveRun(updated);

      const [runs, dash] = await Promise.all([
        apiClient.listRuns(15),
        apiClient.getDashboard(),
      ]);
      setRunsHistory(runs);
      setDashboard(dash);
    } catch (err: any) {
      setErrorBanner(err.message || 'Reject action failed');
    } finally {
      setLoading(false);
    }
  };

  const handleRetrySubmit = async () => {
    if (!activeRun) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const updated = await apiClient.submitLeetCode(activeRun.id, selectedLanguage);
      setActiveRun(updated);
      startPollingRun(activeRun.id);
    } catch (err: any) {
      setErrorBanner(err.message || 'LeetCode submission retry failed');
    } finally {
      setLoading(false);
    }
  };

  const handleRetrySync = async () => {
    if (!activeRun) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const updated = await apiClient.syncGitHub(activeRun.id, true);
      setActiveRun(updated);
      startPollingRun(activeRun.id);
    } catch (err: any) {
      setErrorBanner(err.message || 'GitHub sync retry failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReconcileSubmit = async () => {
    if (!activeRun) return;
    setLoading(true);
    setErrorBanner(null);
    try {
      const res = await apiClient.reconcileSubmission(activeRun.id);
      if (res && res.run) {
        setActiveRun(res.run);
      } else {
        const refreshed = await apiClient.getRun(activeRun.id);
        setActiveRun(refreshed);
      }
    } catch (err: any) {
      setErrorBanner(err.message || 'Verdict reconciliation failed');
    } finally {
      setLoading(false);
    }
  };

  // Settings update
  const handleSaveSettings = async (updated: Partial<ExtensionSettings>) => {
    const saved = await saveSettings(updated);
    setSettings(saved);
    apiClient.updateConfig(saved.backendUrl, saved.agentApiKey);
  };

  // Test connection
  const handleTestConnection = async (): Promise<boolean> => {
    setTestConnStatus('testing');
    const isUp = await apiClient.checkHealth();
    setTestConnStatus(isUp ? 'connected' : 'error');
    setBackendStatus(isUp ? 'connected' : 'disconnected');
    return isUp;
  };

  // Pending count for Review Tab badge
  const pendingReviewsCount = dashboard?.pending_approvals_count ?? (activeRun?.review_status === 'pending' ? 1 : 0);

  return (
    <div className="w-full min-h-screen bg-[#F1E9E7] text-black font-sans flex flex-col">
      {/* Top Header */}
      <header className="border-b border-[#C1BBB9] bg-[#EAE2E0] px-3 py-2.5 flex items-center justify-between sticky top-0 z-20 shadow-sm">
        <div className="flex items-center gap-2">
          <div className="w-6 h-6 rounded bg-black flex items-center justify-center text-white font-bold text-xs">
            CP
          </div>
          <div className="flex flex-col">
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-bold tracking-tight">CodePilot AI</span>
              <span className="text-[10px] text-[#6E6866] font-mono">v1.0.0</span>
            </div>
            <div className="flex items-center gap-1">
              {backendStatus === 'connected' ? (
                <>
                  <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
                  <span className="text-[10px] text-[#2E6B47] font-medium">FastAPI Ready</span>
                </>
              ) : backendStatus === 'checking' ? (
                <>
                  <span className="w-1.5 h-1.5 rounded-full bg-[#B8860B] animate-pulse" />
                  <span className="text-[10px] text-[#6E6866]">Connecting...</span>
                </>
              ) : (
                <>
                  <span className="w-1.5 h-1.5 rounded-full bg-[#C93B2B]" />
                  <span className="text-[10px] text-[#C93B2B] font-medium">Backend Offline</span>
                </>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={() => loadInitialData()}
            title="Refresh All"
            className="p-1.5 hover:bg-[#DDD4D2] rounded text-[#6E6866] hover:text-black transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${backendStatus === 'checking' ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={() => setActiveTab('settings')}
            title="Extension Settings"
            className={`p-1.5 rounded transition ${activeTab === 'settings' ? 'bg-black text-white' : 'hover:bg-[#DDD4D2] text-[#6E6866] hover:text-black'}`}
          >
            <Settings className="w-3.5 h-3.5" />
          </button>
        </div>
      </header>

      {/* Error Banner */}
      {errorBanner && (
        <div className="bg-[#F8E7E5] border-b border-[#E0A8A2] px-3 py-2 text-xs text-[#C93B2B] flex items-center justify-between">
          <span className="truncate pr-2">{errorBanner}</span>
          <button onClick={() => setErrorBanner(null)} className="font-bold text-xs hover:opacity-75">
            ✕
          </button>
        </div>
      )}

      {/* Tab Navigation */}
      <nav className="flex items-center border-b border-[#C1BBB9] bg-[#EAE2E0] px-2 overflow-x-auto no-scrollbar text-xs">
        <button
          onClick={() => setActiveTab('problem')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'problem'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <BookOpen className="w-3.5 h-3.5" />
          <span>Problem</span>
        </button>

        <button
          onClick={() => setActiveTab('generate')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'generate'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <Code className="w-3.5 h-3.5" />
          <span>Generate</span>
        </button>

        <button
          onClick={() => setActiveTab('editor')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'editor'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <GitCompare className="w-3.5 h-3.5" />
          <span>Editor</span>
        </button>

        <button
          onClick={() => setActiveTab('validation')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'validation'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Validation</span>
        </button>

        <button
          onClick={() => setActiveTab('review')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition relative ${
            activeTab === 'review'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <CheckSquare className="w-3.5 h-3.5" />
          <span>Review</span>
          {pendingReviewsCount > 0 && (
            <span className="ml-0.5 bg-[#C93B2B] text-white text-[9px] font-bold px-1 rounded-full">
              {pendingReviewsCount}
            </span>
          )}
        </button>

        <button
          onClick={() => setActiveTab('history')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'history'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <History className="w-3.5 h-3.5" />
          <span>History</span>
        </button>

        <button
          onClick={() => setActiveTab('analytics')}
          className={`flex items-center gap-1 py-2 px-2.5 border-b-2 font-medium whitespace-nowrap transition ${
            activeTab === 'analytics'
              ? 'border-black text-black'
              : 'border-transparent text-[#6E6866] hover:text-black'
          }`}
        >
          <BarChart3 className="w-3.5 h-3.5" />
          <span>Analytics</span>
        </button>
      </nav>

      {/* Main Content Area */}
      <main className="flex-1 p-3 overflow-y-auto">
        {activeTab === 'problem' && (
          <ProblemTab
            currentProblem={detectedProblem}
            catalogProblems={catalogProblems}
            selectedProblem={selectedProblem}
            selectedLanguage={selectedLanguage}
            onSelectProblem={(p) => setSelectedProblem(p)}
            onSelectLanguage={(l) => setSelectedLanguage(l)}
            onTriggerGenerate={handleTriggerGenerate}
            loading={loading}
          />
        )}

        {activeTab === 'generate' && (
          <GenerateTab
            activeRun={activeRun}
            selectedLanguage={selectedLanguage}
            detectedLanguage={detectedProblem?.language}
            onSelectLanguage={(l) => setSelectedLanguage(l)}
            onTriggerGenerate={handleTriggerGenerate}
            onOpenEditor={() => setActiveTab('editor')}
            loading={loading}
          />
        )}

        {activeTab === 'editor' && (
          <EditorTab
            activeRun={activeRun}
            selectedLanguage={selectedLanguage}
            detectedProblem={detectedProblem}
            onSelectLanguage={(l) => setSelectedLanguage(l)}
            onOpenSettings={() => setActiveTab('settings')}
          />
        )}

        {activeTab === 'validation' && (
          <ValidationTab
            activeRun={activeRun}
            selectedLanguage={selectedLanguage}
          />
        )}

        {activeTab === 'review' && (
          <ReviewTab
            activeRun={activeRun}
            onApprove={handleApprove}
            onReject={handleReject}
            onRetrySubmit={handleRetrySubmit}
            onRetrySync={handleRetrySync}
            onReconcileSubmit={handleReconcileSubmit}
            onOpenSettings={() => setActiveTab('settings')}
            onOpenEditor={() => setActiveTab('editor')}
            loading={loading}
          />
        )}

        {activeTab === 'history' && (
          <HistoryTab
            runs={runsHistory}
            activeRunId={activeRun?.id || null}
            onSelectRun={(run) => {
              setActiveRun(run);
              saveLastRunId(run.id);
            }}
            loading={loading}
          />
        )}

        {activeTab === 'analytics' && (
          <AnalyticsTab dashboard={dashboard} />
        )}

        {activeTab === 'settings' && (
          <SettingsTab
            settings={settings}
            onSaveSettings={handleSaveSettings}
            onTestConnection={handleTestConnection}
            testStatus={testConnStatus}
            initialGitHubStatus={dashboard?.github}
            initialLeetCodeStatus={dashboard?.leetcode}
          />
        )}
      </main>

      {/* Footer Status Bar */}
      <footer className="border-t border-[#C1BBB9] bg-[#EAE2E0] px-3 py-1.5 text-[10px] text-[#6E6866] flex items-center justify-between">
        <div className="flex items-center gap-1.5 truncate">
          <span>Active: {selectedProblem ? selectedProblem.title : 'None selected'}</span>
          <span className="font-mono">({selectedLanguage})</span>
        </div>
        <div className="flex items-center gap-1 flex-shrink-0">
          <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" />
          <span>09:00 IST Scheduler</span>
        </div>
      </footer>
    </div>
  );
};
