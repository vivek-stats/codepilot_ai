// CodePilot AI Frontend API Client
import { Dashboard, Problem, Run, GitHubStatus, LeetCodeStatus } from './types';

export const getApiBase = (): string => {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/+$/, '');
  }
  return 'http://localhost:8000';
};

class ApiError extends Error {
  status: number;
  data: any;
  constructor(message: string, status: number, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const base = getApiBase();
  const url = `${base}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
  const headers: Record<string, string> = {
    'Accept': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (options.body && typeof options.body === 'string' && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  let res: Response;
  try {
    res = await fetch(url, { ...options, headers });
  } catch (err: any) {
    throw new ApiError(
      `Failed to connect to CodePilot AI backend at ${base}. Ensure server is running.`,
      0
    );
  }

  let data: any;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    try {
      data = await res.json();
    } catch {
      data = null;
    }
  } else {
    data = await res.text();
  }

  if (!res.ok) {
    const detail = data?.detail || (typeof data === 'string' ? data : res.statusText);
    throw new ApiError(detail || `Request failed with status ${res.status}`, res.status, data);
  }

  return data as T;
}

export const api = {
  checkHealth: () => request<{ status: string }>('/health'),
  getDashboard: () => request<Dashboard>('/api/dashboard'),
  getProblems: () => request<Problem[]>('/api/problems'),
  getRuns: (limit: number = 25) => request<Run[]>(`/api/runs?limit=${limit}`),
  getRun: (runId: string) => request<Run>(`/api/runs/${encodeURIComponent(runId)}`),
  triggerRun: (problemId?: string, language?: string) =>
    request<Run>('/api/run', {
      method: 'POST',
      body: JSON.stringify({ problem_id: problemId, language }),
    }),
  approveRun: (runId: string, submit: boolean = false, sync: boolean = false, language?: string) =>
    request<{ status: string; run: Run }>(`/api/runs/${encodeURIComponent(runId)}/approve`, {
      method: 'POST',
      body: JSON.stringify({ submit, sync, language }),
    }),
  rejectRun: (runId: string, reason?: string) =>
    request<{ status: string; run_id: string }>(`/api/runs/${encodeURIComponent(runId)}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
  syncRun: (runId: string, force: boolean = false) =>
    request<any>(`/api/runs/${encodeURIComponent(runId)}/sync`, {
      method: 'POST',
      body: JSON.stringify({ force }),
    }),
  submitRun: (runId: string, language?: string, force: boolean = false) =>
    request<any>(`/api/runs/${encodeURIComponent(runId)}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, force, approve: true }),
    }),
  reconcileRun: (runId: string) =>
    request<any>(`/api/runs/${encodeURIComponent(runId)}/reconcile`, {
      method: 'POST',
    }),
  savePreferences: (preferences: any) =>
    request<any>('/api/preferences', {
      method: 'POST',
      body: JSON.stringify(preferences),
    }),
  getGitHubStatus: () => request<GitHubStatus>('/api/github/status'),
  connectGitHub: (token: string, repo?: string, branch: string = 'main', auto_sync: boolean = true) =>
    request<any>('/api/github/connect', {
      method: 'POST',
      body: JSON.stringify({ token, repository: repo, branch, auto_sync }),
    }),
  disconnectGitHub: () =>
    request<any>('/api/github/disconnect', {
      method: 'POST',
    }),
  getLeetCodeStatus: () => request<LeetCodeStatus>('/api/leetcode/status'),
  connectLeetCode: (payload: { session?: string; csrftoken?: string; raw_cookie?: string; auto_submit?: boolean; preferred_language?: string }) =>
    request<any>('/api/leetcode/connect', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  verifyLeetCode: () =>
    request<any>('/api/leetcode/verify', {
      method: 'POST',
    }),
  disconnectLeetCode: () =>
    request<any>('/api/leetcode/disconnect', {
      method: 'POST',
    }),
  pauseScheduler: () =>
    request<any>('/api/scheduler/pause', {
      method: 'POST',
    }),
  resumeScheduler: () =>
    request<any>('/api/scheduler/resume', {
      method: 'POST',
    }),
  triggerScheduler: () =>
    request<any>('/api/scheduler/trigger', {
      method: 'POST',
    }),
  configureScheduler: (cfg: { hour?: number; minute?: number; timezone?: string; catchup_policy?: string }) =>
    request<any>('/api/scheduler/config', {
      method: 'POST',
      body: JSON.stringify(cfg),
    }),
  recoverAgentLock: () =>
    request<any>('/api/agent/recover', {
      method: 'POST',
    }),
  getCompatibility: () => request<{ catalog_size: number; verified_counts: Record<string, number>; verified_problems: Record<string, string[]> }>('/api/compatibility'),
  getProblemCompatibility: (id: string) => request<{ problem_id: string; languages: Record<string, boolean> }>(`/api/compatibility/${encodeURIComponent(id)}`),
};

