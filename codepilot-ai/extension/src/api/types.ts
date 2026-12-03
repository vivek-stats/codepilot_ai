/**
 * Stage 13A: CodePilot AI Extension - Strongly Typed Backend Models
 * Directly aligned with FastAPI backend endpoints and store representations.
 */

export type SupportedLanguage = 'python' | 'java' | 'cpp' | 'typescript';

export type ProblemDifficulty = 'Easy' | 'Medium' | 'Hard';

export type RunStatus =
  | 'started'
  | 'running'
  | 'generating'
  | 'validating'
  | 'repairing'
  | 'pending_review'
  | 'approved'
  | 'rejected'
  | 'accepted'
  | 'partial'
  | 'failed'
  | 'generation_unavailable'
  | 'unsupported';

export type ValidationStatus =
  | 'not_run'
  | 'in_progress'
  | 'pending'
  | 'started'
  | 'passed'
  | 'failed'
  | 'partial'
  | 'unsupported';

export type SubmissionStatus =
  | 'not_submitted'
  | 'submitting'
  | 'submitted'
  | 'accepted'
  | 'wrong_answer'
  | 'time_limit_exceeded'
  | 'memory_limit_exceeded'
  | 'compile_error'
  | 'runtime_error'
  | 'session_expired'
  | 'rate_limited'
  | 'pending_verdict'
  | 'rejected'
  | 'failed';

export type GitHubStatus =
  | 'not_attempted'
  | 'syncing'
  | 'synced'
  | 'skipped'
  | 'failed'
  | 'rate_limited'
  | 'conflict';

export interface Problem {
  id: string;
  title: string;
  difficulty: ProblemDifficulty;
  topics: string[];
  description?: string;
  slug?: string;
  function_name?: string;
}

export interface SolutionItem {
  code: string;
  approach?: string;
  time_complexity?: string;
  space_complexity?: string;
  repair_attempts?: number;
  repair_history?: Array<{
    attempt: number;
    error_type: string;
    patch_summary: string;
    passed_tests: number;
    total_tests: number;
  }>;
}

export interface LanguageValidationResult {
  status: ValidationStatus;
  tests_passed: number;
  tests_total: number;
  duration_ms: number;
  stdout?: string;
  stderr?: string;
  error_detail?: string;
  timed_out?: boolean;
}

export interface ValidationResult {
  status: ValidationStatus;
  languages?: Record<string, LanguageValidationResult>;
  summary?: string;
}

export interface Run {
  id: string;
  trigger: 'manual' | 'scheduled' | 'scheduled_catchup';
  problem: Problem;
  target_language: SupportedLanguage;
  status: RunStatus;
  step?: string;
  validation_status: ValidationStatus;
  validation_result?: ValidationResult;
  solutions?: Record<string, SolutionItem>;
  submission_status: SubmissionStatus;
  submission_result?: Record<string, any>;
  submission_error?: string;
  github_status: GitHubStatus;
  github_result?: Record<string, any>;
  github_error?: string;
  review_status: 'pending' | 'approved' | 'rejected' | 'not_eligible';
  selection_rationale?: {
    selected_id?: string;
    score?: number;
    target_difficulty?: string;
    reasons?: string[];
    top_candidates?: Array<{
      problem_id: string;
      title: string;
      difficulty: string;
      score: number;
    }>;
  };
  attempt_count?: number;
  days_since_last_attempt?: number | null;
  repair_attempts?: number;
  repair_history?: any[];
  created_at: string;
  generation_provenance?: {
    model: string;
    timestamp: string;
  };
}

export interface HealthResponse {
  status: 'ok' | 'error' | string;
  service?: string;
  version?: string;
  stage?: number;
  env?: string;
  app?: string;
  storage: string;
  docker_available: boolean;
  github_configured: boolean;
  github_connected: boolean;
  leetcode_configured: boolean;
  leetcode_connected: boolean;
  leetcode_auto_submit: boolean;
  time: string;
}

export interface GitHubStatusResponse {
  configured: boolean;
  connected: boolean;
  auth_type?: 'oauth' | 'pat' | null;
  oauth_configured?: boolean;
  user?: {
    login: string;
    name?: string;
    avatar_url?: string;
  } | null;
  repository?: string;
  branch?: string;
  auto_sync?: boolean;
  last_sync?: {
    run_id?: string;
    problem_title?: string;
    status?: string;
    timestamp?: string;
    repository?: string;
    commit_sha?: string;
  } | null;
  reconnect_required?: boolean;
}

export interface LeetCodeStatusResponse {
  configured: boolean;
  connected: boolean;
  username?: string;
  user_slug?: string;
  is_premium?: boolean;
  last_verified_at?: string | null;
  session_valid?: boolean;
  auto_submit?: boolean;
  preferred_language?: string;
  reconnect_required?: boolean;
  last_submission?: {
    id?: string;
    run_id?: string;
    problem_title?: string;
    status?: string;
    verdict?: string;
    timestamp?: string;
    runtime?: string;
    memory?: string;
  } | null;
}

export interface BackgroundJob {
  id: string;
  run_id: string;
  integration_type: 'github_sync' | 'leetcode_submit' | string;
  status: 'queued' | 'running' | 'succeeded' | 'failed' | 'blocked' | string;
  idempotency_key: string;
  payload: Record<string, any>;
  attempts: number;
  max_attempts: number;
  created_at: string;
  updated_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  next_retry_at?: string | null;
  error?: string | null;
  result?: Record<string, any> | null;
}

export interface JobsResponse {
  jobs: BackgroundJob[];
  count: number;
  pending_count: number;
}

export interface DiagnosticsSummary {
  backendHealthy: boolean;
  backendVersion?: string;
  dockerAvailable: boolean;
  githubOAuthHealthy: boolean;
  githubConnected: boolean;
  githubReconnectRequired: boolean;
  leetcodeSessionHealthy: boolean;
  leetcodeConnected: boolean;
  leetcodeReconnectRequired: boolean;
  lastGitHubExport?: {
    status?: string;
    timestamp?: string;
    repository?: string;
    commit_sha?: string;
    problem_title?: string;
  } | null;
  lastLeetCodeDelivery?: {
    status?: string;
    verdict?: string;
    timestamp?: string;
    problem_title?: string;
  } | null;
  pendingJobCount: number;
  failedJobCount: number;
  queuedLeetCodeCount: number;
  failedLeetCodeCount: number;
  outcomeUnknownCount: number;
  lastSanitizedError?: string | null;
  retryAvailable: boolean;
}

export interface SchedulerStatusResponse {
  status: 'running' | 'paused' | 'idle';
  enabled: boolean;
  running: boolean;
  paused: boolean;
  timezone: string;
  hour: number;
  minute: number;
  scheduled_time: string;
  next_run_at: string | null;
  last_run_at: string | null;
  last_run_id: string | null;
  last_run_status: string | null;
  catchup_policy: 'run_immediately' | 'skip_and_notify';
  missed_runs_count: number;
}

export interface EmpiricalCompatibilityItem {
  problem_id: string;
  language: string;
  verified: boolean;
  status: 'verified' | 'unverified_adapter_only';
  warning?: string | null;
}

export interface ProblemCompatibilityMatrix {
  problem_id: string;
  languages: Record<SupportedLanguage, EmpiricalCompatibilityItem>;
}

export interface AgentStatusResponse {
  locked: boolean;
  is_busy: boolean;
  lock?: {
    locked: boolean;
    owner_id?: string | null;
    acquired_at?: string | null;
    expires_at?: number | null;
    ttl_seconds?: number;
  };
  active_run?: Run | null;
}

export interface DashboardResponse {
  status: string;
  todays_problem?: Problem;
  latest_run?: Run | null;
  active_run?: Run | null;
  pipeline_busy?: boolean;
  agent_status?: AgentStatusResponse;
  pending_approvals_count?: number;
  system: {
    data_dir: string;
    runs_count: number;
    submissions_count: number;
  };
  docker_sandbox: {
    available: boolean;
    timeout_seconds: number;
    memory_limit: string;
    supported_languages: string[];
  };
  github: GitHubStatusResponse;
  leetcode: LeetCodeStatusResponse;
  scheduler: SchedulerStatusResponse;
  stage: number;
  preferences: Record<string, any>;
  analytics?: {
    streaks?: {
      current_streak: number;
      longest_streak: number;
      activity_by_date: Record<string, number>;
      timezone: string;
    };
    summary?: {
      total_runs: number;
      docker_passed: number;
      docker_pass_rate: number;
      leetcode_accepted: number;
    };
  };
}

export interface LeetCodeDetectedProblem {
  slug: string;
  title: string;
  difficulty?: ProblemDifficulty;
  topics?: string[];
  language?: SupportedLanguage;
  url: string;
  timestamp: string;
  detectedReliably: boolean;
}

export interface ExtensionSettings {
  backendUrl: string;
  agentApiKey?: string;
  preferredLanguage: SupportedLanguage;
  autoSyncEnabled: boolean;
  notificationsEnabled: boolean;
}

// Stage 13B: Intelligent Editor Integration Models
export interface EditorState {
  available: boolean;
  language?: SupportedLanguage;
  problemSlug?: string;
  editorId?: string;
  isCleanEmpty?: boolean;
  contentHash?: string;
  lineCount?: number;
  lastUpdated?: string;
  detectionMode?: 'monaco' | 'dom' | 'manual';
}

export interface ReadEditorContentResponse {
  success: boolean;
  content: string;
  contentHash: string;
  language?: SupportedLanguage;
  problemSlug?: string;
  editorId?: string;
  isEmpty: boolean;
  lineCount: number;
  error?: string;
}

export interface InsertCodeRequest {
  code: string;
  language: SupportedLanguage;
  expectedSlug?: string;
  expectedContentHash?: string;
  allowReplace?: boolean;
  editorId?: string;
}

export interface InsertCodeResponse {
  success: boolean;
  error?:
    | 'LANGUAGE_MISMATCH'
    | 'SLUG_MISMATCH'
    | 'CONTENT_CHANGED'
    | 'REPLACEMENT_NOT_CONFIRMED'
    | 'NO_CODE'
    | 'EDITOR_NOT_FOUND';
  message: string;
  newContentHash?: string;
  currentContent?: string;
}

