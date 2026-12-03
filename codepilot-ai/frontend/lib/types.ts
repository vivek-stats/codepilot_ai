// CodePilot AI Frontend Domain Types

export type TestDetail = {
  index: number;
  status: string;
  detail?: string;
};

export type LanguageResult = {
  language: string;
  status: string;
  output?: string;
  stdout?: string;
  stderr?: string;
  compile_output?: string;
  duration_ms?: number;
  timed_out?: boolean;
  tests_passed?: number;
  tests_total?: number;
  test_details?: TestDetail[];
  error_detail?: string;
};

export type ValidationResult = {
  status?: string;
  languages?: Record<string, LanguageResult>;
};

export type Provenance = {
  generation_source?: string;
  model_name?: string;
  problem_slug?: string;
  language?: string;
  generation_timestamp?: string;
  prompt_version?: string;
  generation_attempts?: number;
  validation_status?: string;
};

export type Solution = {
  code?: string;
  approach?: string;
  time_complexity?: string;
  space_complexity?: string;
  provenance?: Provenance;
};

export type Problem = {
  id: string;
  title: string;
  difficulty: string;
  topics: string[];
  topic?: string;
  description?: string;
  structure?: string;
  comparison_strategy?: string;
  order_agnostic?: boolean;
  float_tolerance?: number;
};

export type GitHubUser = {
  login: string;
  name?: string;
  avatar_url?: string;
};

export type GitHubStatus = {
  configured: boolean;
  connected: boolean;
  auth_type?: "oauth" | "pat" | null;
  oauth_configured?: boolean;
  user?: GitHubUser | null;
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
};

export type SyncFile = {
  path: string;
  status: string;
  sha?: string;
  commit_sha?: string;
  html_url?: string;
  detail?: string;
};

export type GitHubResult = {
  status: string;
  repository?: string;
  branch?: string;
  synced_at?: string;
  commit_sha?: string;
  commit_url?: string;
  files?: SyncFile[];
  reason?: string;
  eligible_languages?: string[];
};

export type LeetCodeStatus = {
  configured: boolean;
  connected: boolean;
  username?: string;
  user_slug?: string;
  is_premium?: boolean;
  last_verified_at?: string | null;
  session_valid?: boolean;
  auto_submit?: boolean;
  preferred_language?: string;
  last_submission?: {
    id?: string;
    problem_id?: string;
    problem_title?: string;
    language?: string;
    verdict?: string;
    runtime?: string;
    memory?: string;
    timestamp?: string;
  } | null;
};

export type SubmissionRecord = {
  id?: string;
  run_id?: string;
  problem_id?: string;
  leetcode_slug?: string;
  language?: string;
  status?: string;
  verdict?: string;
  runtime?: string;
  runtime_percentile?: number;
  memory?: string;
  memory_percentile?: number;
  total_correct?: number;
  total_testcases?: number;
  timestamp?: string;
  submission_url?: string;
  error_detail?: string;
};

export type SelectionFactors = {
  weak_topic?: number;
  novelty?: number;
  revision?: number;
  difficulty?: number;
  focus_bonus?: number;
  recency_penalty?: number;
};

export type SelectionRationale = {
  strategy?: string;
  mode?: string;
  target_difficulty?: string;
  chosen_problem_id?: string;
  chosen_problem_title?: string;
  score?: number;
  factors?: SelectionFactors;
  primary_reason?: string;
  all_reasons?: string[];
  selected_at?: string;
  top_candidates?: Array<{
    problem_id: string;
    title: string;
    difficulty: string;
    score: number;
    primary_reason: string;
  }>;
};

export type Run = {
  id: string;
  problem_id?: string;
  language?: string;
  code?: string;
  duration_ms?: number;
  timestamp?: string;
  result?: any;
  github?: any;
  leetcode?: any;
  leetcode_verdict?: string;
  status?: string;
  created_at?: string;
  trigger?: string;
  problem?: Problem;
  generation_status?: string;
  validation_status?: string;
  validation_result?: ValidationResult;
  submission_status?: string;
  submission_id?: string;
  submission_result?: SubmissionRecord;
  submission_error?: string;
  solutions?: Record<string, Solution>;
  github_status?: string;
  github_result?: GitHubResult;
  github_error?: string;
  generation_message?: string;
  error?: string;
  selection_rationale?: SelectionRationale;
  attempt_count?: number;
  days_since_last_attempt?: number;
  generation_provenance?: Provenance;
  review_status?: "pending" | "approved" | "rejected" | "not_eligible";
  reviewed_at?: string;
  rejection_reason?: string;
  repair_history?: any[];
  repair_attempts?: number;
};

export type SandboxInfo = {
  enabled: boolean;
  stage: number;
  docker_available: boolean;
  timeout_seconds: number;
  memory_limit: string;
  supported_languages?: string[];
  pipeline_locked?: boolean;
  cpus_limit?: string;
  pids_limit?: number;
  temp_dir?: string;
};

export type UserPreferences = {
  target_difficulty: string;
  selection_mode: string;
  revision_interval_days: number;
  focus_topics: string[];
  daily_goal: number;
};

export type TopicAnalytic = {
  topic: string;
  status: string;
  attempts: number;
  unique_problems_attempted: number;
  total_problems_in_topic: number;
  passed_count: number;
  leetcode_accepted: number;
  pass_rate_pct: number;
  last_practiced?: string | null;
};

export type LanguageAnalytic = {
  language: string;
  runs_evaluated: number;
  runs_passed: number;
  runs_failed: number;
  pass_rate_pct: number;
  tests_passed: number;
  tests_total: number;
  compile_errors: number;
  runtime_errors: number;
  timeouts: number;
  avg_duration_ms: number;
};

export type StreakInfo = {
  current_streak: number;
  best_streak: number;
  last_active_date?: string | null;
  active_days_count: number;
  timezone: string;
  recent_activity: Array<{ date: string; active: boolean; runs_count: number }>;
};

export type RevisionItem = {
  problem_id: string;
  title: string;
  difficulty: string;
  topics: string[];
  priority: string;
  reason: string;
  last_run_status: string;
  attempts: number;
  passed_count: number;
  days_since_last: number;
};

export type WeakTopicRecommendation = {
  topic: string;
  pass_rate_pct: number;
  attempts: number;
  status: string;
  suggested_problems: Array<{ id: string; title: string; difficulty: string }>;
};

export type AnalyticsData = {
  summary: {
    total_runs: number;
    completed_runs: number;
    unique_problems_catalog: number;
    unique_problems_attempted: number;
    unique_problems_validated: number;
    unique_problems_accepted: number;
    docker_validation: {
      attempts: number;
      passed: number;
      pass_rate_pct: number;
    };
    leetcode_submissions: {
      evaluated_count: number;
      accepted_count: number;
      acceptance_rate_pct: number;
    };
    difficulty_distribution: Record<string, { catalog: number; attempted: number; validated: number; accepted: number }>;
  };
  topics: TopicAnalytic[];
  languages: Record<string, LanguageAnalytic>;
  streaks: StreakInfo;
  weak_recommendations: WeakTopicRecommendation[];
  revision_queue: RevisionItem[];
};

export type CandidatePreview = {
  problem_id: string;
  title: string;
  difficulty: string;
  topics: string[];
  final_score: number;
  factors: SelectionFactors;
  days_since_last?: number | null;
  attempts: number;
  reasons: string[];
};

export type SelectionPreview = {
  mode: string;
  target_difficulty: string;
  weak_topics: string[];
  top_pick?: CandidatePreview;
  candidates?: CandidatePreview[];
};

export type Dashboard = {
  total_runs: number;
  generated: number;
  validated: number;
  accepted: number;
  topic_counts: Record<string, number>;
  recent_runs: Run[];
  schedule: string;
  sandbox?: SandboxInfo;
  github?: GitHubStatus;
  leetcode?: LeetCodeStatus;
  stage?: number;
  preferences?: UserPreferences;
  selection_preview?: SelectionPreview;
  analytics?: AnalyticsData;
  streaks?: StreakInfo;
  revision_queue?: RevisionItem[];
  scheduler?: {
    status: string;
    enabled: boolean;
    running: boolean;
    paused: boolean;
    is_paused?: boolean;
    timezone: string;
    hour: number;
    minute: number;
    scheduled_time: string;
    next_run_at: string | null;
    last_run_at: string | null;
    last_run_status: string | null;
    catchup_policy: string;
    missed_runs_count: number;
    server_time_ist: string;
  };
  pending_reviews?: Run[];
  target_problem?: Problem;
  streak?: {
    current_streak: number;
    total_solved: number;
    longest_streak?: number;
    last_active_date?: string;
  };
  runs?: Run[];
  pipeline_locked?: boolean;
  pipeline_busy?: boolean;
};

export type NavSection =
  | "dashboard"
  | "generate"
  | "runs"
  | "analytics"
  | "github"
  | "leetcode"
  | "settings";

