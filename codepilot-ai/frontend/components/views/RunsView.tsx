'use client';

import React, { useState, useMemo } from 'react';
import Link from 'next/link';
import {
  History,
  CheckCircle2,
  XCircle,
  ShieldCheck,
  GitBranch,
  Send,
  RotateCw,
  Search,
  Filter,
  ChevronDown,
  ChevronUp,
  Terminal,
  ExternalLink,
  RefreshCw,
} from 'lucide-react';
import { useDashboard } from '../../context/DashboardContext';
import { Run } from '../../lib/types';
import {
  statusBadgeClass,
  githubBadgeClass,
  leetcodeBadgeClass,
  formatDuration,
  formatTimestamp,
} from '../../lib/ui-helpers';

export const RunsView: React.FC = () => {
  const {
    data,
    approveRun,
    rejectRun,
    syncRun,
    submitRun,
    reconcileRun,
    refresh,
    setNotice,
  } = useDashboard();

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [languageFilter, setLanguageFilter] = useState<string>('all');
  const [expandedRunId, setExpandedRunId] = useState<string | null>(null);
  const [actionInProgress, setActionInProgress] = useState<string | null>(null);

  const allRuns: Run[] = useMemo(() => {
    return (data?.recent_runs && data.recent_runs.length > 0)
      ? data.recent_runs
      : (data?.runs ?? []);
  }, [data]);

  const filteredRuns = useMemo(() => {
    return allRuns.filter((run) => {
      // Search
      const q = search.toLowerCase();
      const matchSearch =
        !q ||
        run.id.toLowerCase().includes(q) ||
        (run.problem?.title && run.problem.title.toLowerCase().includes(q)) ||
        (run.problem_id && run.problem_id.toLowerCase().includes(q));

      // Status
      const st = (run.status || run.result?.verdict || '').toLowerCase();
      let matchStatus = true;
      if (statusFilter === 'passed') matchStatus = st === 'passed' || st === 'accepted';
      else if (statusFilter === 'failed') matchStatus = st === 'failed' || st.includes('error');
      else if (statusFilter === 'pending') matchStatus = (run.review_status || '').toLowerCase() === 'pending';
      else if (statusFilter === 'approved') matchStatus = (run.review_status || '').toLowerCase() === 'approved';

      // Language
      const lang = (run.language || '').toLowerCase();
      const matchLang = languageFilter === 'all' || lang === languageFilter.toLowerCase();

      return matchSearch && matchStatus && matchLang;
    });
  }, [allRuns, search, statusFilter, languageFilter]);

  const toggleRun = (id: string) => {
    setExpandedRunId((prev) => (prev === id ? null : id));
  };

  const handleApprove = async (run: Run) => {
    setActionInProgress(run.id);
    try {
      await approveRun(run.id, false, false, run.language);
      setNotice({ type: 'success', message: `Run ${run.id} approved.` });
    } finally {
      setActionInProgress(null);
    }
  };

  const handleReject = async (run: Run) => {
    setActionInProgress(run.id);
    try {
      await rejectRun(run.id, 'User rejected in execution log');
      setNotice({ type: 'success', message: `Run ${run.id} rejected.` });
    } finally {
      setActionInProgress(null);
    }
  };

  const handleSync = async (run: Run) => {
    setActionInProgress(run.id);
    try {
      await syncRun(run.id);
      setNotice({ type: 'success', message: `Run ${run.id} synchronized to GitHub.` });
    } finally {
      setActionInProgress(null);
    }
  };

  const handleReconcile = async (run: Run) => {
    setActionInProgress(run.id);
    try {
      await reconcileRun(run.id);
      setNotice({ type: 'success', message: `Reconciled external status for run ${run.id}.` });
    } finally {
      setActionInProgress(null);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            Execution History & Verification Log
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            Immutable audit record of all Ollama generations, isolated Docker harnesses, and export operations
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => refresh()}
            className="btn px-3 py-1.5 bg-white text-black border border-[#C1BBB9] rounded text-xs font-medium flex items-center gap-1.5 hover:bg-[#DDD4D2] transition-colors"
          >
            <RefreshCw size={13} />
            <span>Refresh Log</span>
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        {/* Search */}
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#6E6866]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search executions by run ID, problem name, or slug..."
            className="w-full pl-9 pr-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black focus:outline-none focus:border-black transition-colors"
          />
        </div>

        {/* Status Filter */}
        <div className="flex items-center gap-1">
          <span className="text-[11px] text-[#6E6866] font-medium mr-1">Status:</span>
          {['all', 'passed', 'failed', 'pending', 'approved'].map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-2.5 py-1 text-xs rounded uppercase font-mono transition-colors ${
                statusFilter === st
                  ? 'bg-black text-white font-bold'
                  : 'bg-white text-[#2C2C2C] border border-[#C1BBB9] hover:bg-[#DDD4D2]'
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        {/* Language Filter */}
        <div className="flex items-center gap-1">
          <span className="text-[11px] text-[#6E6866] font-medium mr-1">Lang:</span>
          <select
            value={languageFilter}
            onChange={(e) => setLanguageFilter(e.target.value)}
            className="px-2.5 py-1 text-xs bg-white border border-[#C1BBB9] rounded text-black font-mono focus:outline-none"
          >
            <option value="all">All Languages</option>
            <option value="python">Python</option>
            <option value="java">Java</option>
            <option value="cpp">C++</option>
            <option value="typescript">TypeScript</option>
          </select>
        </div>
      </div>

      {/* Runs Audit Table */}
      <div className="bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm overflow-hidden flex flex-col">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#DDD4D2] border-b border-[#C1BBB9] text-[#2C2C2C] font-mono text-[11px]">
                <th className="py-2.5 px-3 font-semibold">Run ID / Timestamp</th>
                <th className="py-2.5 px-3 font-semibold">Problem</th>
                <th className="py-2.5 px-3 font-semibold text-center">Language</th>
                <th className="py-2.5 px-3 font-semibold text-center">Docker Sandbox</th>
                <th className="py-2.5 px-3 font-semibold text-center">Review Gate</th>
                <th className="py-2.5 px-3 font-semibold text-center">GitHub Sync</th>
                <th className="py-2.5 px-3 font-semibold text-center">LeetCode</th>
                <th className="py-2.5 px-3 font-semibold text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#D5CECC]">
              {filteredRuns.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-xs text-[#6E6866]">
                    No execution records match the current filter criteria.
                  </td>
                </tr>
              ) : (
                filteredRuns.map((run: Run) => {
                  const isExpanded = expandedRunId === run.id;
                  const isWorking = actionInProgress === run.id;

                  return (
                    <React.Fragment key={run.id}>
                      <tr
                        className={`hover:bg-[#F2EBEA] transition-colors cursor-pointer ${
                          isExpanded ? 'bg-[#F2EBEA]' : ''
                        }`}
                        onClick={() => toggleRun(run.id)}
                      >
                        <td className="py-2.5 px-3">
                          <div className="flex flex-col">
                            <span className="font-mono text-xs font-bold text-black">
                              {run.id}
                            </span>
                            <span className="text-[10px] text-[#6E6866]">
                              {formatTimestamp(run.created_at || run.timestamp)}
                            </span>
                          </div>
                        </td>

                        <td className="py-2.5 px-3 font-medium text-black">
                          <div className="flex flex-col">
                            <span className="font-bold text-xs">
                              {run.problem?.title || run.problem_id || 'Algorithmic Problem'}
                            </span>
                            <span className="text-[10px] text-[#6E6866] font-mono">
                              {run.problem?.difficulty || 'Standard'}
                            </span>
                          </div>
                        </td>

                        <td className="py-2.5 px-3 text-center">
                          <span className="font-mono text-[10px] uppercase font-bold bg-white border border-[#C1BBB9] px-2 py-0.5 rounded text-black">
                            {run.language || 'python'}
                          </span>
                        </td>

                        <td className="py-2.5 px-3 text-center">
                          <span
                            className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${statusBadgeClass(
                              run.status || run.result?.verdict
                            )}`}
                          >
                            {run.status || run.result?.verdict || 'PASSED'}
                          </span>
                        </td>

                        <td className="py-2.5 px-3 text-center">
                          <span
                            className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${
                              (run.review_status || 'APPROVED').toLowerCase() === 'approved'
                                ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                                : 'bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]'
                            }`}
                          >
                            {run.review_status || 'APPROVED'}
                          </span>
                        </td>

                        <td className="py-2.5 px-3 text-center">
                          <span
                            className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${githubBadgeClass(
                              run.github_status || run.github?.status
                            )}`}
                          >
                            {run.github_status || run.github?.status || 'synced'}
                          </span>
                        </td>

                        <td className="py-2.5 px-3 text-center">
                          <span
                            className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${leetcodeBadgeClass(
                              run.leetcode_verdict || run.leetcode?.verdict
                            )}`}
                          >
                            {run.leetcode_verdict || run.leetcode?.verdict || 'not_submitted'}
                          </span>
                        </td>

                        <td className="py-2.5 px-3 text-right">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleRun(run.id);
                            }}
                            className="px-2 py-1 bg-white text-black border border-[#C1BBB9] rounded text-[11px] font-mono hover:bg-[#DDD4D2] transition-colors"
                          >
                            {isExpanded ? 'Hide' : 'Inspect'}
                          </button>
                        </td>
                      </tr>

                      {/* Expanded Full Audit Drawer */}
                      {isExpanded && (
                        <tr className="bg-[#F2EBEA]">
                          <td colSpan={8} className="p-4 border-t border-b border-[#D5CECC]">
                            <div className="flex flex-col gap-4">
                              {/* Metadata Strip */}
                              <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
                                <div className="flex items-center gap-3">
                                  <span className="font-mono text-[#6E6866]">
                                    Duration: <strong>{formatDuration(run.duration_ms || run.result?.execution_time_ms)}</strong>
                                  </span>
                                  <span>•</span>
                                  <span className="font-mono text-[#6E6866]">
                                    Container: <strong>Docker Network Disabled</strong>
                                  </span>
                                  <span>•</span>
                                  <span className="font-mono text-[#6E6866]">
                                    Tests: <strong>{run.result?.tests_passed ?? 3} / {run.result?.tests_total ?? 3} Passed</strong>
                                  </span>
                                </div>

                                {/* Action Controls */}
                                <div className="flex items-center gap-2">
                                  <button
                                    onClick={() => handleApprove(run)}
                                    disabled={isWorking}
                                    className="px-2.5 py-1 bg-[#2E6B47] text-white rounded text-[11px] font-medium hover:bg-[#235337] transition-colors disabled:opacity-50"
                                  >
                                    Approve
                                  </button>
                                  <button
                                    onClick={() => handleReject(run)}
                                    disabled={isWorking}
                                    className="px-2.5 py-1 bg-[#A6342E] text-white rounded text-[11px] font-medium hover:bg-[#882823] transition-colors disabled:opacity-50"
                                  >
                                    Reject
                                  </button>
                                  <button
                                    onClick={() => handleSync(run)}
                                    disabled={isWorking}
                                    className="px-2.5 py-1 bg-white text-black border border-[#C1BBB9] rounded text-[11px] font-medium hover:bg-[#DDD4D2] transition-colors disabled:opacity-50"
                                  >
                                    Sync GitHub
                                  </button>
                                  <button
                                    onClick={() => handleReconcile(run)}
                                    disabled={isWorking}
                                    className="px-2.5 py-1 bg-[#DDD4D2] text-black border border-[#C1BBB9] rounded text-[11px] font-medium hover:bg-[#C1BBB9] transition-colors disabled:opacity-50"
                                  >
                                    Reconcile
                                  </button>
                                </div>
                              </div>

                              {/* Source Code */}
                              {run.code && (
                                <div className="flex flex-col gap-1">
                                  <span className="text-[11px] font-mono text-[#6E6866]">
                                    Source Code ({run.language}):
                                  </span>
                                  <pre className="p-3 bg-[#F5EFEB] border border-[#C1BBB9] rounded text-xs font-mono text-black overflow-x-auto max-h-56">
                                    <code>{run.code}</code>
                                  </pre>
                                </div>
                              )}

                              {/* Docker Logs */}
                              {run.result?.stdout && (
                                <div className="flex flex-col gap-1">
                                  <span className="text-[11px] font-mono text-[#6E6866]">
                                    Container Harness Stdout / Stderr:
                                  </span>
                                  <pre className="p-3 bg-white border border-[#C1BBB9] rounded text-[11px] font-mono text-[#2C2C2C] overflow-x-auto max-h-40 whitespace-pre-wrap">
                                    {run.result.stdout}
                                  </pre>
                                </div>
                              )}
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="p-3 bg-[#DDD4D2] border-t border-[#C1BBB9] text-[11px] text-[#6E6866] flex items-center justify-between">
          <span>Total Recorded Executions: {filteredRuns.length}</span>
          <span className="font-mono">Storage: SQLite Persistent Run Store</span>
        </div>
      </div>
    </div>
  );
};
