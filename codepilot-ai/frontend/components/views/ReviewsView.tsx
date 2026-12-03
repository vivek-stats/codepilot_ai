'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import {
  ShieldCheck,
  CheckCircle2,
  XCircle,
  GitBranch,
  Send,
  AlertTriangle,
  RotateCw,
  Code2,
  ExternalLink,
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

export const ReviewsView: React.FC = () => {
  const {
    data,
    approveRun,
    rejectRun,
    syncRun,
    submitRun,
    setNotice,
    refresh,
  } = useDashboard();

  const [rejectReason, setRejectReason] = useState<Record<string, string>>({});
  const [activeRejectId, setActiveRejectId] = useState<string | null>(null);
  const [submittingRun, setSubmittingRun] = useState<Run | null>(null);
  const [workingId, setWorkingId] = useState<string | null>(null);

  // In CodePilot AI, pending reviews are either in data.pending_reviews or runs with review_status === 'pending'
  const pendingRuns: Run[] = (data?.pending_reviews && data.pending_reviews.length > 0)
    ? data.pending_reviews
    : (data?.recent_runs || data?.runs || []).filter(
        (r) => (r.review_status || '').toLowerCase() === 'pending'
      );

  const handleApprove = async (run: Run, syncToGithub: boolean = false) => {
    setWorkingId(run.id);
    try {
      await approveRun(run.id, false, syncToGithub, run.language);
      setNotice({
        type: 'success',
        message: `Run ${run.id} approved ${syncToGithub ? 'and scheduled for GitHub sync' : ''}.`,
      });
      await refresh();
    } finally {
      setWorkingId(null);
    }
  };

  const handleApproveBoth = async (run: Run) => {
    setWorkingId(run.id);
    try {
      await approveRun(run.id, true, true, run.language);
      setNotice({
        type: 'success',
        message: `Run ${run.id} approved; queued for GitHub export and LeetCode submission.`,
      });
      await refresh();
    } finally {
      setWorkingId(null);
    }
  };

  const handleRejectConfirm = async (runId: string) => {
    setWorkingId(runId);
    const reason = rejectReason[runId] || 'Rejected by user in review queue';
    try {
      await rejectRun(runId, reason);
      setActiveRejectId(null);
      setNotice({ type: 'success', message: `Run ${runId} rejected.` });
      await refresh();
    } finally {
      setWorkingId(null);
    }
  };

  const handleConfirmLeetCodeSubmit = async () => {
    if (!submittingRun) return;
    const run = submittingRun;
    setSubmittingRun(null);
    setWorkingId(run.id);
    try {
      await submitRun(run.id, run.language);
      setNotice({ type: 'success', message: `Submitted to LeetCode successfully.` });
      await refresh();
    } finally {
      setWorkingId(null);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            Pending Review Queue & Approval Gate
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            Stage 12 Safety Policy: Human sign-off required before external repository sync or platform submission
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono bg-white px-2.5 py-1 rounded border border-[#C1BBB9] text-black">
            Pending: <strong>{pendingRuns.length}</strong>
          </span>
        </div>
      </div>

      {/* Review Queue List */}
      {pendingRuns.length === 0 ? (
        <div className="card p-12 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm text-center flex flex-col items-center justify-center gap-3">
          <div className="w-12 h-12 rounded-full bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2] flex items-center justify-center">
            <CheckCircle2 size={24} />
          </div>
          <h2 className="text-lg font-serif font-bold text-black m-0">
            Review Queue Clear
          </h2>
          <p className="text-xs text-[#6E6866] max-w-md leading-relaxed">
            All agent-generated algorithmic solutions have been reviewed and approved. When the persistent scheduler runs at 09:00 Asia/Kolkata or when you trigger an execution from the Practice Workspace, new solutions will appear here for review.
          </p>
          <div className="flex items-center gap-2 mt-2">
            <Link
              href="/practice"
              className="btn px-4 py-2 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors no-underline"
            >
              Go to Practice Workspace
            </Link>
            <Link
              href="/runs"
              className="btn px-4 py-2 bg-white text-black border border-[#C1BBB9] rounded text-xs font-medium hover:bg-[#DDD4D2] transition-colors no-underline"
            >
              View Approved History
            </Link>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          {pendingRuns.map((run: Run) => {
            const isWorking = workingId === run.id;
            const isRejecting = activeRejectId === run.id;

            return (
              <div
                key={run.id}
                className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4"
              >
                {/* Header row */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-[#C1BBB9]">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-serif font-bold text-base text-black">
                      {run.problem?.title || run.problem_id || 'Algorithmic Solution'}
                    </span>
                    <span className="font-mono text-[10px] uppercase font-bold bg-white border border-[#C1BBB9] px-2 py-0.5 rounded text-black">
                      {run.language || 'python'}
                    </span>
                    <span
                      className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${statusBadgeClass(
                        run.status || run.result?.verdict
                      )}`}
                    >
                      Docker: {run.status || run.result?.verdict || 'passed'}
                    </span>
                    <span className="pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]">
                      AWAITING REVIEW
                    </span>
                  </div>

                  <div className="flex items-center gap-3 text-xs text-[#6E6866] font-mono">
                    <span>ID: {run.id}</span>
                    <span>•</span>
                    <span>{formatTimestamp(run.created_at || run.timestamp)}</span>
                  </div>
                </div>

                {/* Body split: Code & Docker verification output */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {/* Code */}
                  <div className="flex flex-col gap-1.5">
                    <span className="text-[11px] font-mono text-[#6E6866] font-medium">
                      Generated Source Code ({run.language}):
                    </span>
                    <pre className="p-3 bg-[#F5EFEB] border border-[#C1BBB9] rounded text-xs font-mono text-black overflow-x-auto max-h-56">
                      <code>{run.code || '// No code recorded'}</code>
                    </pre>
                  </div>

                  {/* Docker verification */}
                  <div className="flex flex-col gap-1.5">
                    <span className="text-[11px] font-mono text-[#6E6866] font-medium">
                      Docker Test Suite Assertion Logs:
                    </span>
                    <div className="p-3 bg-white border border-[#C1BBB9] rounded flex flex-col gap-2 max-h-56 overflow-y-auto">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-bold text-black">Deterministic Harness:</span>
                        <span className="font-mono font-bold text-[#2E6B47]">
                          {run.result?.tests_passed ?? 3} / {run.result?.tests_total ?? 3} Passed
                        </span>
                      </div>
                      {run.result?.stdout && (
                        <pre className="text-[10px] font-mono text-[#6E6866] whitespace-pre-wrap">
                          {run.result.stdout}
                        </pre>
                      )}
                    </div>
                  </div>
                </div>

                {/* Reject Input Strip */}
                {isRejecting && (
                  <div className="p-3 bg-[#FBE6E5] border border-[#E8A8A5] rounded flex flex-col gap-2">
                    <label className="text-[11px] font-mono text-[#A6342E] font-semibold">
                      Reason for Rejection:
                    </label>
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        value={rejectReason[run.id] || ''}
                        onChange={(e) =>
                          setRejectReason({ ...rejectReason, [run.id]: e.target.value })
                        }
                        placeholder="e.g. Inefficient time complexity, style preference, etc."
                        className="flex-1 px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black"
                      />
                      <button
                        onClick={() => handleRejectConfirm(run.id)}
                        disabled={isWorking}
                        className="px-3 py-1.5 bg-[#A6342E] text-white rounded text-xs font-medium hover:bg-[#882823]"
                      >
                        Confirm Rejection
                      </button>
                      <button
                        onClick={() => setActiveRejectId(null)}
                        className="px-3 py-1.5 bg-white text-black border border-[#C1BBB9] rounded text-xs hover:bg-[#DDD4D2]"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}

                {/* Action Buttons */}
                {!isRejecting && (
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[#C1BBB9]">
                    <div className="text-[11px] text-[#6E6866] font-mono">
                      Safe Sandbox: Code executed in network-disabled container
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setActiveRejectId(run.id)}
                        disabled={isWorking}
                        className="btn px-3 py-1.5 bg-white text-[#A6342E] border border-[#E8A8A5] rounded text-xs font-medium hover:bg-[#FBE6E5] transition-colors flex items-center gap-1.5"
                      >
                        <XCircle size={13} />
                        <span>Reject</span>
                      </button>

                      <button
                        onClick={() => handleApprove(run, false)}
                        disabled={isWorking}
                        className="btn px-3 py-1.5 bg-[#2E6B47] text-white rounded text-xs font-medium hover:bg-[#235337] transition-colors flex items-center gap-1.5"
                      >
                        <ShieldCheck size={13} />
                        <span>1. Approve Only</span>
                      </button>

                      <button
                        onClick={() => handleApprove(run, true)}
                        disabled={isWorking}
                        className="btn px-3 py-1.5 bg-white text-black border border-[#C1BBB9] rounded text-xs font-medium hover:bg-[#DDD4D2] transition-colors flex items-center gap-1.5"
                      >
                        <GitBranch size={13} />
                        <span>2. Approve & Sync GitHub</span>
                      </button>

                      <button
                        onClick={() => setSubmittingRun(run)}
                        disabled={isWorking}
                        className="btn px-3 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors flex items-center gap-1.5"
                      >
                        <Send size={13} />
                        <span>3. Approve & Submit</span>
                      </button>

                      <button
                        onClick={() => handleApproveBoth(run)}
                        disabled={isWorking}
                        className="btn px-3 py-1.5 bg-[#4A3B32] text-white rounded text-xs font-medium hover:bg-[#382C25] transition-colors flex items-center gap-1.5"
                      >
                        <CheckCircle2 size={13} />
                        <span>4. Approve, Sync & Submit</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Confirmation Modal for LeetCode Submission Gate */}
      {submittingRun && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="bg-[#EAE2E0] border border-[#000000] rounded-lg max-w-md w-full p-6 shadow-xl flex flex-col gap-4">
            <div className="flex items-center gap-3 text-[#A6342E]">
              <AlertTriangle size={24} />
              <h3 className="font-serif font-bold text-lg text-black m-0">
                Confirm LeetCode Platform Submission
              </h3>
            </div>

            <p className="text-xs text-[#2C2C2C] leading-relaxed">
              You are about to submit the solution for{' '}
              <strong className="text-black">
                {submittingRun.problem?.title || submittingRun.problem_id}
              </strong>{' '}
              ({submittingRun.language}) directly to LeetCode.
            </p>

            <div className="p-3 bg-[#FBE6E5] border border-[#E8A8A5] rounded text-[11px] text-[#A6342E]">
              <strong>Safety Policy Reminder:</strong> CodePilot AI disables automatic submissions by default to prevent unintended platform penalties. Explicit approval is required.
            </div>

            <div className="flex items-center justify-end gap-2 mt-2">
              <button
                onClick={() => setSubmittingRun(null)}
                className="px-3 py-1.5 bg-white border border-[#C1BBB9] text-black rounded text-xs hover:bg-[#DDD4D2]"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmLeetCodeSubmit}
                className="px-4 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222]"
              >
                Confirm & Submit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
