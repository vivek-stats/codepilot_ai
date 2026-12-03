/**
 * Stage 13A: CodePilot AI Extension - Backend API Client
 * Connects extension UI and service worker to local FastAPI backend.
 */
import { getSettings } from './storage';
import {
  AgentStatusResponse,
  BackgroundJob,
  DashboardResponse,
  GitHubStatusResponse,
  HealthResponse,
  JobsResponse,
  LeetCodeStatusResponse,
  Problem,
  ProblemCompatibilityMatrix,
  Run,
  SchedulerStatusResponse,
  SupportedLanguage,
} from './types';

export class ApiError extends Error {
  status: number;
  detail: string;
  data?: any;

  constructor(status: number, detail: string, data?: any) {
    super(`API Error ${status}: ${detail}`);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    this.data = data;
  }
}

export class CodePilotClient {
  private customBaseUrl?: string;
  private customApiKey?: string;

  constructor(options?: { baseUrl?: string; apiKey?: string }) {
    this.customBaseUrl = options?.baseUrl;
    this.customApiKey = options?.apiKey;
  }

  updateConfig(baseUrl?: string, apiKey?: string): void {
    if (baseUrl !== undefined) this.customBaseUrl = baseUrl;
    if (apiKey !== undefined) this.customApiKey = apiKey;
  }

  private async getBaseUrl(): Promise<string> {
    if (this.customBaseUrl) return this.customBaseUrl.replace(/\/+$/, '');
    const settings = await getSettings();
    return (settings.backendUrl || 'http://localhost:8000').replace(/\/+$/, '');
  }

  private async getHeaders(): Promise<HeadersInit> {
    const settings = await getSettings();
    const apiKey = this.customApiKey || settings.agentApiKey;
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    };
    if (apiKey) {
      headers['X-Agent-Key'] = apiKey;
    }
    return headers;
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const baseUrl = await this.getBaseUrl();
    const url = `${baseUrl}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;
    const defaultHeaders = await this.getHeaders();

    const mergedHeaders = {
      ...defaultHeaders,
      ...(options.headers || {}),
    };

    try {
      const response = await fetch(url, {
        ...options,
        headers: mergedHeaders,
      });

      if (!response.ok) {
        let detail = `Request failed with HTTP ${response.status}`;
        let errorData: any = null;
        try {
          const errorJson = await response.json();
          errorData = errorJson;
          detail = errorJson.detail || errorJson.message || detail;
        } catch {
          // Response body is not JSON
        }
        throw new ApiError(response.status, detail, errorData);
      }

      return (await response.json()) as T;
    } catch (err) {
      if (err instanceof ApiError) throw err;
      throw new ApiError(0, `Cannot reach CodePilot backend at ${baseUrl}: ${(err as Error).message}`);
    }
  }

  // Health and System Diagnostics
  async getHealth(): Promise<HealthResponse> {
    return this.request<HealthResponse>('/health');
  }

  async checkHealth(): Promise<boolean> {
    try {
      const res = await this.getHealth();
      return Boolean(res && (res.status === 'ok' || res.status === 'healthy' || res.app));
    } catch {
      return false;
    }
  }

  async getAgentStatus(): Promise<AgentStatusResponse> {
    return this.request<AgentStatusResponse>('/api/agent/status');
  }

  async recoverAgentLock(): Promise<{ status: string; released: boolean; cleaned_runs: string[] }> {
    return this.request('/api/agent/recover', { method: 'POST' });
  }

  async getReadiness(): Promise<{ status: string; storage: any; docker: any }> {
    return this.request('/ready');
  }

  async getDashboard(): Promise<DashboardResponse> {
    return this.request<DashboardResponse>('/api/dashboard');
  }

  // Catalog & Problems
  async getProblems(): Promise<{ items: Problem[]; count: number }> {
    return this.request<{ items: Problem[]; count: number }>('/api/problems');
  }

  async listProblems(): Promise<Problem[]> {
    const res = await this.getProblems();
    return res.items || [];
  }

  // Runs & Generation Pipeline
  async getRuns(limit: number = 20): Promise<{ items: Run[] }> {
    return this.request<{ items: Run[] }>(`/api/runs?limit=${limit}`);
  }

  async listRuns(limit: number = 20): Promise<Run[]> {
    const res = await this.getRuns(limit);
    return res.items || [];
  }

  async getRun(runId: string): Promise<Run> {
    return this.request<Run>(`/api/runs/${encodeURIComponent(runId)}`);
  }

  async triggerRun(
    paramsOrProblemId?:
      | string
      | {
          problemId?: string;
          language?: SupportedLanguage;
          autoApprove?: boolean;
        },
    language?: SupportedLanguage
  ): Promise<Run> {
    let pId: string | undefined;
    let lang: SupportedLanguage | undefined = language;
    let autoApprove = false;

    if (typeof paramsOrProblemId === 'string') {
      pId = paramsOrProblemId;
    } else if (paramsOrProblemId && typeof paramsOrProblemId === 'object') {
      pId = paramsOrProblemId.problemId;
      lang = paramsOrProblemId.language || lang;
      autoApprove = Boolean(paramsOrProblemId.autoApprove);
    }

    return this.request<Run>('/api/run', {
      method: 'POST',
      body: JSON.stringify({
        problem_id: pId,
        language: lang,
        auto_approve: autoApprove,
      }),
    });
  }

  // Approval & Review Workflow
  async approveRun(
    runId: string,
    options?: {
      submit?: boolean;
      sync?: boolean;
      force?: boolean;
      language?: SupportedLanguage;
      submit_to_leetcode?: boolean;
      sync_to_github?: boolean;
      notes?: string;
    }
  ): Promise<Run> {
    const submit = options?.submit ?? options?.submit_to_leetcode ?? false;
    const sync = options?.sync ?? options?.sync_to_github ?? false;
    const force = Boolean(options?.force);
    const language = options?.language;

    const res = await this.request<{ status: string; run_id: string; run: Run }>(
      `/api/runs/${encodeURIComponent(runId)}/approve`,
      {
        method: 'POST',
        body: JSON.stringify({
          submit,
          sync,
          force,
          language,
        }),
      }
    );
    return res.run || (await this.getRun(runId));
  }

  async rejectRun(
    runId: string,
    reason?: string
  ): Promise<Run> {
    await this.request<{ status: string; run_id: string; reason?: string }>(
      `/api/runs/${encodeURIComponent(runId)}/reject`,
      {
        method: 'POST',
        body: JSON.stringify({
          reason: reason || 'Rejected via Chrome Extension',
        }),
      }
    );
    return this.getRun(runId);
  }

  // Gated External Actions
  async syncRun(runId: string, force: boolean = false): Promise<Run> {
    await this.request(`/api/runs/${encodeURIComponent(runId)}/sync`, {
      method: 'POST',
      body: JSON.stringify({ force }),
    });
    return this.getRun(runId);
  }

  async syncGitHub(runId: string, force: boolean = false): Promise<Run> {
    return this.syncRun(runId, force);
  }

  async submitRun(
    runId: string,
    params?: { language?: SupportedLanguage; force?: boolean; approve?: boolean }
  ): Promise<Run> {
    await this.request(`/api/runs/${encodeURIComponent(runId)}/submit`, {
      method: 'POST',
      body: JSON.stringify({
        language: params?.language,
        force: Boolean(params?.force),
        approve: Boolean(params?.approve),
      }),
    });
    return this.getRun(runId);
  }

  async submitLeetCode(runId: string, language?: SupportedLanguage): Promise<Run> {
    return this.submitRun(runId, { approve: true, language });
  }

  async reconcileSubmission(runId: string): Promise<any> {
    return this.request(`/api/runs/${encodeURIComponent(runId)}/reconcile`, {
      method: 'POST',
    });
  }

  // Cross-Language Compatibility
  async getCompatibility(problemId: string): Promise<ProblemCompatibilityMatrix> {
    return this.request<ProblemCompatibilityMatrix>(`/api/compatibility/${encodeURIComponent(problemId)}`);
  }

  async getAllCompatibility(): Promise<any> {
    return this.request('/api/compatibility');
  }

  // Scheduler Management
  async getSchedulerStatus(): Promise<SchedulerStatusResponse> {
    return this.request<SchedulerStatusResponse>('/api/scheduler/status');
  }

  // Analytics & Streaks
  async getStreaks(): Promise<{ current_streak: number; longest_streak: number; timezone: string }> {
    return this.request('/api/analytics/streaks');
  }

  async getAnalyticsSummary(): Promise<any> {
    return this.request('/api/analytics/summary');
  }

  // Stage 13A.3: GitHub Integration & Account Management
  async getGitHubStatus(): Promise<GitHubStatusResponse> {
    return this.request<GitHubStatusResponse>('/api/github/status');
  }

  async getGitHubAuthorizeUrl(redirectUrl?: string): Promise<{ authorization_url: string; state: string }> {
    const query = redirectUrl ? `?redirect_url=${encodeURIComponent(redirectUrl)}` : '';
    return this.request<{ authorization_url: string; state: string }>(`/api/github/oauth/authorize${query}`);
  }

  async configureGitHub(repository: string, branch: string = 'main', autoSync: boolean = true): Promise<GitHubStatusResponse> {
    return this.request<GitHubStatusResponse>('/api/github/config', {
      method: 'POST',
      body: JSON.stringify({
        repository,
        branch,
        auto_sync: autoSync,
      }),
    });
  }

  async disconnectGitHub(): Promise<{ status: string; revocation_guidance?: string }> {
    return this.request<{ status: string; revocation_guidance?: string }>('/api/github/disconnect', {
      method: 'POST',
    });
  }

  // Stage 13A.3: LeetCode Integration & Session Management
  async getLeetCodeStatus(): Promise<LeetCodeStatusResponse> {
    return this.request<LeetCodeStatusResponse>('/api/leetcode/status');
  }

  async connectLeetCode(payload: {
    raw_cookie?: string;
    session?: string;
    leetcode_session?: string;
    csrftoken?: string;
    auto_submit?: boolean;
    preferred_language?: string;
  }): Promise<LeetCodeStatusResponse> {
    return this.request<LeetCodeStatusResponse>('/api/leetcode/connect', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async verifyLeetCode(): Promise<{
    valid: boolean;
    username?: string;
    user_slug?: string;
    is_premium?: boolean;
    last_verified_at?: string;
    error?: string;
    status?: LeetCodeStatusResponse;
  }> {
    return this.request('/api/leetcode/verify', {
      method: 'POST',
    });
  }

  async configureLeetCode(payload: {
    auto_submit?: boolean;
    preferred_language?: string;
  }): Promise<LeetCodeStatusResponse> {
    return this.request<LeetCodeStatusResponse>('/api/leetcode/config', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async disconnectLeetCode(): Promise<{ status: string }> {
    return this.request<{ status: string }>('/api/leetcode/disconnect', {
      method: 'POST',
    });
  }

  // Stage 13A.3: Background Jobs Queue & Diagnostics
  async getJobs(limit: number = 50): Promise<JobsResponse> {
    return this.request<JobsResponse>(`/api/jobs?limit=${limit}`);
  }

  async getRunJobs(runId: string): Promise<{ run_id: string; jobs: BackgroundJob[]; count: number }> {
    return this.request<{ run_id: string; jobs: BackgroundJob[]; count: number }>(
      `/api/runs/${encodeURIComponent(runId)}/jobs`
    );
  }

  async retryJob(jobId: string): Promise<{ status: string; job: BackgroundJob }> {
    return this.request<{ status: string; job: BackgroundJob }>(
      `/api/jobs/${encodeURIComponent(jobId)}/retry`,
      { method: 'POST' }
    );
  }
}

// Global default singleton
export const apiClient = new CodePilotClient();
