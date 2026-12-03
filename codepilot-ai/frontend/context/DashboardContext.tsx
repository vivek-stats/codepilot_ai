'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '../lib/api';
import { Dashboard, Problem, Run, GitHubStatus, LeetCodeStatus } from '../lib/types';

interface DashboardContextType {
  data: Dashboard | null;
  catalog: Problem[];
  loading: boolean;
  running: boolean;
  error: string | null;
  notice: { type: 'success' | 'error'; message: string } | null;
  setNotice: (notice: { type: 'success' | 'error'; message: string } | null) => void;
  refresh: () => Promise<void>;
  runNow: (overrideProblemId?: string, language?: string) => Promise<Run | null>;
  approveRun: (runId: string, submit?: boolean, sync?: boolean, language?: string) => Promise<void>;
  rejectRun: (runId: string, reason?: string) => Promise<void>;
  syncRun: (runId: string) => Promise<void>;
  submitRun: (runId: string, language?: string) => Promise<void>;
  reconcileRun: (runId: string) => Promise<void>;
  connectGitHub: (token: string, repo?: string, branch?: string, auto_sync?: boolean) => Promise<void>;
  disconnectGitHub: () => Promise<void>;
  connectLeetCode: (payload: any) => Promise<void>;
  verifyLeetCode: () => Promise<void>;
  disconnectLeetCode: () => Promise<void>;
  savePreferences: (prefs: any) => Promise<void>;
  pauseScheduler: () => Promise<void>;
  resumeScheduler: () => Promise<void>;
  triggerScheduler: () => Promise<void>;
  configureScheduler: (cfg: any) => Promise<void>;
  recoverAgentLock: () => Promise<void>;
}

const DashboardContext = createContext<DashboardContextType | null>(null);

export const DashboardProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [data, setData] = useState<Dashboard | null>(null);
  const [catalog, setCatalog] = useState<Problem[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [dash, probs] = await Promise.all([
        api.getDashboard().catch((e) => {
          console.warn('Dashboard fetch warning:', e.message);
          return null;
        }),
        api.getProblems().catch((e) => {
          console.warn('Catalog fetch warning:', e.message);
          return [];
        }),
      ]);

      if (dash) {
        setData(dash);
        setError(null);
      } else if (!data) {
        setError('Backend connection offline. Verify the FastAPI server is running on port 8000.');
      }
      if (probs && probs.length > 0) {
        setCatalog(probs);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to refresh data from server');
    } finally {
      setLoading(false);
    }
  }, [data]);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 10000);
    return () => clearInterval(interval);
  }, [refresh]);

  const runNow = async (overrideProblemId?: string, language?: string): Promise<Run | null> => {
    setRunning(true);
    setError(null);
    try {
      const res = await api.triggerRun(overrideProblemId, language);
      setNotice({ type: 'success', message: `Execution completed for ${res.problem?.title || 'problem'}!` });
      await refresh();
      return res;
    } catch (err: any) {
      setError(err.message || 'Execution failed');
      return null;
    } finally {
      setRunning(false);
    }
  };

  const approveRun = async (runId: string, submit: boolean = false, sync: boolean = false, language?: string) => {
    try {
      await api.approveRun(runId, submit, sync, language);
      setNotice({ type: 'success', message: 'Run successfully approved.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Approval action failed');
    }
  };

  const rejectRun = async (runId: string, reason?: string) => {
    try {
      await api.rejectRun(runId, reason);
      setNotice({ type: 'success', message: 'Run marked as rejected.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Rejection failed');
    }
  };

  const syncRun = async (runId: string) => {
    try {
      await api.syncRun(runId, true);
      setNotice({ type: 'success', message: 'GitHub export completed successfully.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'GitHub export failed');
    }
  };

  const submitRun = async (runId: string, language?: string) => {
    try {
      await api.submitRun(runId, language, true);
      setNotice({ type: 'success', message: 'Solution submitted to LeetCode.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'LeetCode submission failed');
    }
  };

  const reconcileRun = async (runId: string) => {
    try {
      const res = await api.reconcileRun(runId);
      if (res.reconciled) {
        setNotice({ type: 'success', message: `Verdict reconciled with LeetCode: ${res.verdict}` });
      } else {
        setNotice({ type: 'error', message: 'LeetCode verdict is still pending evaluation.' });
      }
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Verdict reconciliation failed');
    }
  };

  const connectGitHub = async (token: string, repo?: string, branch: string = 'main', auto_sync: boolean = true) => {
    try {
      await api.connectGitHub(token, repo, branch, auto_sync);
      setNotice({ type: 'success', message: 'GitHub account connected successfully.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'GitHub connection failed');
    }
  };

  const disconnectGitHub = async () => {
    try {
      await api.disconnectGitHub();
      setNotice({ type: 'success', message: 'GitHub disconnected.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'GitHub disconnect failed');
    }
  };

  const connectLeetCode = async (payload: any) => {
    try {
      await api.connectLeetCode(payload);
      setNotice({ type: 'success', message: 'LeetCode credentials saved.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'LeetCode connect failed');
    }
  };

  const verifyLeetCode = async () => {
    try {
      await api.verifyLeetCode();
      setNotice({ type: 'success', message: 'LeetCode session verified!' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'LeetCode verification failed');
    }
  };

  const disconnectLeetCode = async () => {
    try {
      await api.disconnectLeetCode();
      setNotice({ type: 'success', message: 'LeetCode credentials cleared.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'LeetCode disconnect failed');
    }
  };

  const savePreferences = async (prefs: any) => {
    try {
      await api.savePreferences(prefs);
      setNotice({ type: 'success', message: 'Practice preferences updated.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Preferences update failed');
    }
  };

  const pauseScheduler = async () => {
    try {
      await api.pauseScheduler();
      setNotice({ type: 'success', message: 'Autonomous daily scheduler paused.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Pause scheduler failed');
    }
  };

  const resumeScheduler = async () => {
    try {
      await api.resumeScheduler();
      setNotice({ type: 'success', message: 'Autonomous daily scheduler active.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Resume scheduler failed');
    }
  };

  const triggerScheduler = async () => {
    try {
      await api.triggerScheduler();
      setNotice({ type: 'success', message: 'Manual scheduler run triggered.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Scheduler trigger failed');
    }
  };

  const configureScheduler = async (cfg: any) => {
    try {
      await api.configureScheduler(cfg);
      setNotice({ type: 'success', message: 'Scheduler configuration saved.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Scheduler configuration failed');
    }
  };

  const recoverAgentLock = async () => {
    try {
      await api.recoverAgentLock();
      setNotice({ type: 'success', message: 'Pipeline lock recovered.' });
      await refresh();
    } catch (err: any) {
      setError(err.message || 'Lock recovery failed');
    }
  };

  return (
    <DashboardContext.Provider
      value={{
        data,
        catalog,
        loading,
        running,
        error,
        notice,
        setNotice,
        refresh,
        runNow,
        approveRun,
        rejectRun,
        syncRun,
        submitRun,
        reconcileRun,
        connectGitHub,
        disconnectGitHub,
        connectLeetCode,
        verifyLeetCode,
        disconnectLeetCode,
        savePreferences,
        pauseScheduler,
        resumeScheduler,
        triggerScheduler,
        configureScheduler,
        recoverAgentLock,
      }}
    >
      {children}
    </DashboardContext.Provider>
  );
};

export const useDashboard = () => {
  const context = useContext(DashboardContext);
  if (!context) {
    throw new Error('useDashboard must be used within a DashboardProvider');
  }
  return context;
};
