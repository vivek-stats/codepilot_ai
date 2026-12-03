import React, { useState } from 'react';
import { Check, Send, ShieldCheck, RefreshCw, GitBranch, AlertCircle, ExternalLink } from 'lucide-react';
import { Github } from '../../components/Icons';
import { Run } from '../../api/types';
import { Badge } from '../../components/Badge';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';

export interface ReviewTabProps {
  activeRun: Run | null;
  onApprove: (submit: boolean, sync: boolean) => Promise<void>;
  onReject: (reason: string) => Promise<void>;
  onRetrySubmit: () => Promise<void>;
  onRetrySync: () => Promise<void>;
  onReconcileSubmit?: () => Promise<void>;
  onOpenSettings?: () => void;
  onOpenEditor?: () => void;
  loading: boolean;
}

export const ReviewTab: React.FC<ReviewTabProps> = ({
  activeRun,
  onApprove,
  onReject,
  onRetrySubmit,
  onRetrySync,
  onReconcileSubmit,
  onOpenSettings,
  onOpenEditor,
  loading,
}) => {
  const [rejectReason, setRejectReason] = useState<string>('');
  const [showRejectForm, setShowRejectForm] = useState<boolean>(false);
  const [pendingAction, setPendingAction] = useState<'submit' | 'sync' | 'both' | null>(null);

  if (!activeRun) {
    return (
      <Card className="p-8 text-center text-xs text-[#6E6866]">
        No active practice run loaded for review.
      </Card>
    );
  }

  const isPending = activeRun.review_status === 'pending';
  const isApproved = activeRun.review_status === 'approved';
  const isRejected = activeRun.review_status === 'rejected';
  const valPassed = activeRun.validation_status === 'passed';

  // GitHub integration statuses
  const ghStatus = (activeRun.github_status || 'not_attempted').toLowerCase();
  const isGhQueued = ghStatus === 'queued';
  const isGhSyncing = ghStatus === 'syncing';
  const isGhSynced = ghStatus === 'synced';
  const isGhReconnectRequired = ghStatus === 'blocked' || Boolean((activeRun.github_result as any)?.reconnect_required);
  const isGhFailed = ghStatus === 'failed' || isGhReconnectRequired;
  const ghReason =
    activeRun.github_result?.reason ||
    activeRun.github_result?.files?.find((f: any) => f.detail)?.detail ||
    activeRun.github_error;

  // LeetCode integration statuses
  const lcStatus = (activeRun.submission_status || 'not_submitted').toLowerCase();
  const isLcQueued = lcStatus === 'queued';
  const isLcSubmitting = lcStatus === 'submitting';
  const isLcSessionExpired = lcStatus === 'session_expired';
  const isLcOutcomeUnknown = lcStatus === 'outcome_unknown';
  const isLcDeliveryFailed = lcStatus === 'delivery_failed' || (lcStatus === 'failed' && !activeRun.submission_result?.verdict);

  const hasSubmissionResult = Boolean(activeRun.submission_result?.verdict || (activeRun as any).submission_id);
  const platformVerdict =
    activeRun.submission_result?.verdict ||
    (['accepted', 'wrong_answer', 'runtime_error', 'compile_error', 'time_limit_exceeded', 'memory_limit_exceeded', 'pending_verdict'].includes(lcStatus)
      ? lcStatus
      : null);

  const isDelivered = Boolean(hasSubmissionResult || (platformVerdict && !isLcDeliveryFailed));

  return (
    <div className="flex flex-col gap-3">
      {/* CARD 1: Local Human Approval Card */}
      <Card className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
            Local Approval Gate
          </span>
          <Badge
            variant={
              isApproved ? 'success' : isRejected ? 'error' : isPending ? 'warning' : 'default'
            }
          >
            {activeRun.review_status.toUpperCase()}
          </Badge>
        </div>

        <div>
          <h3 className="text-sm font-bold text-black">{activeRun.problem?.title}</h3>
          <p className="text-[11px] text-[#6E6866]">
            Run ID: <code className="text-black font-mono">{activeRun.id}</code>
          </p>
        </div>

        {/* Local Docker Sandbox Verification */}
        <div className="pt-2 border-t border-[#C1BBB9] flex items-center justify-between text-xs">
          <span className="text-[#6E6866]">Local Docker Verification:</span>
          <span
            className={`font-semibold ${
              valPassed ? 'text-[#2E6B47]' : 'text-[#A6342E]'
            }`}
          >
            {activeRun.validation_status.toUpperCase()}
          </span>
        </div>

        {isApproved && (
          <p className="text-[10px] text-[#6E6866] pt-1 border-t border-[#EAE2E0]">
            ✓ Solution approved locally. Outbound integration statuses (GitHub, LeetCode) are tracked independently below.
          </p>
        )}

        {onOpenEditor && (
          <div className="pt-1.5 border-t border-[#EAE2E0] flex justify-end">
            <button
              type="button"
              onClick={onOpenEditor}
              className="text-[11px] font-semibold text-black hover:underline flex items-center gap-1"
            >
              <span>Inspect Editor Workspace & Diff</span> →
            </button>
          </div>
        )}
      </Card>

      {/* Pending Approval Controls (4 Distinct Actions) */}
      {isPending && valPassed && (
        <Card className="flex flex-col gap-3 bg-[#F2EBEA]">
          <div>
            <h4 className="text-xs font-bold text-black flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-[#2E6B47]" />
              <span>Human-in-the-Loop Sign-Off</span>
            </h4>
            <p className="text-[11px] text-[#6E6866] mt-0.5">
              Docker sandbox tests passed. Each external integration requires explicit affirmative consent.
            </p>
          </div>

          <div className="flex flex-col gap-2">
            {/* ACTION 1: Approve Only (Zero outbound requests) */}
            <div className="flex flex-col gap-0.5">
              <Button
                variant="secondary"
                size="md"
                onClick={() => onApprove(false, false)}
                disabled={loading || Boolean(pendingAction)}
                className="w-full justify-between"
              >
                <span>1. Approve Only</span>
                <Check className="w-3.5 h-3.5 text-[#2E6B47]" />
              </Button>
              <p className="text-[10px] text-[#6E6866] px-1">
                Marks run approved locally. Zero outbound network actions.
              </p>
            </div>

            {/* ACTION 2: Approve & Sync GitHub */}
            {pendingAction !== 'sync' ? (
              <div className="flex flex-col gap-0.5 mt-1">
                <Button
                  variant="secondary"
                  size="md"
                  onClick={() => setPendingAction('sync')}
                  disabled={loading || Boolean(pendingAction)}
                  className="w-full justify-between"
                >
                  <span className="flex items-center gap-1.5">
                    <Github className="w-3.5 h-3.5" />
                    <span>2. Approve & Sync GitHub</span>
                  </span>
                  <GitBranch className="w-3.5 h-3.5 text-[#6E6866]" />
                </Button>
                <p className="text-[10px] text-[#6E6866] px-1">
                  Exports solutions to GitHub repository only (no LeetCode post).
                </p>
              </div>
            ) : (
              <div className="p-2.5 bg-white rounded border border-black flex flex-col gap-2 mt-1 shadow-sm">
                <p className="text-xs font-semibold text-black">
                  Confirm GitHub Export (Without LeetCode Submission)?
                </p>
                <div className="flex gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => {
                      setPendingAction(null);
                      onApprove(false, true);
                    }}
                    loading={loading}
                    className="flex-1"
                  >
                    Confirm & Sync
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setPendingAction(null)}
                    disabled={loading}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            {/* ACTION 3: Approve & Submit to LeetCode */}
            {pendingAction !== 'submit' ? (
              <div className="flex flex-col gap-0.5 mt-1">
                <Button
                  variant="secondary"
                  size="md"
                  onClick={() => setPendingAction('submit')}
                  disabled={loading || Boolean(pendingAction)}
                  className="w-full justify-between"
                >
                  <span className="flex items-center gap-1.5">
                    <span className="text-[9px] font-bold font-mono px-1 bg-black text-white rounded">LC</span>
                    <span>3. Approve & Submit to LeetCode</span>
                  </span>
                  <Send className="w-3.5 h-3.5 text-[#6E6866]" />
                </Button>
                <p className="text-[10px] text-[#6E6866] px-1">
                  Submits solution to LeetCode for official judge evaluation only.
                </p>
              </div>
            ) : (
              <div className="p-2.5 bg-white rounded border border-black flex flex-col gap-2 mt-1 shadow-sm">
                <p className="text-xs font-semibold text-black">
                  Confirm LeetCode Submission (Without GitHub Export)?
                </p>
                <div className="flex gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => {
                      setPendingAction(null);
                      onApprove(true, false);
                    }}
                    loading={loading}
                    className="flex-1"
                  >
                    Confirm & Submit
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setPendingAction(null)}
                    disabled={loading}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            {/* ACTION 4: Approve, Sync and Submit */}
            {pendingAction !== 'both' ? (
              <div className="flex flex-col gap-0.5 mt-1">
                <Button
                  variant="primary"
                  size="md"
                  onClick={() => setPendingAction('both')}
                  disabled={loading || Boolean(pendingAction)}
                  className="w-full justify-between"
                >
                  <span>4. Approve, Sync and Submit</span>
                  <Send className="w-3.5 h-3.5" />
                </Button>
                <p className="text-[10px] text-[#6E6866] px-1">
                  Queues both GitHub export and LeetCode submission asynchronously.
                </p>
              </div>
            ) : (
              <div className="p-2.5 bg-white rounded border border-black flex flex-col gap-2 mt-1 shadow-sm">
                <p className="text-xs font-semibold text-black">
                  Confirm Both GitHub Export and LeetCode Submission?
                </p>
                <div className="flex gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => {
                      setPendingAction(null);
                      onApprove(true, true);
                    }}
                    loading={loading}
                    className="flex-1"
                  >
                    Confirm All Actions
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setPendingAction(null)}
                    disabled={loading}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            {/* Rejection Option */}
            {!showRejectForm ? (
              <Button
                variant="danger"
                size="sm"
                onClick={() => setShowRejectForm(true)}
                disabled={loading || Boolean(pendingAction)}
                className="w-full mt-2"
              >
                Reject Solution
              </Button>
            ) : (
              <div className="flex flex-col gap-2 pt-2 border-t border-[#C1BBB9]">
                <textarea
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  placeholder="Enter rejection reason (e.g. Suboptimal complexity)..."
                  className="w-full text-xs p-2 border border-[#C1BBB9] rounded bg-white text-black resize-none h-16 font-mono"
                />
                <div className="flex gap-2">
                  <Button
                    variant="danger"
                    size="sm"
                    onClick={() => onReject(rejectReason)}
                    loading={loading}
                    className="flex-1"
                  >
                    Confirm Rejection
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowRejectForm(false)}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* CARD 2: GitHub Export Status Card */}
      {(isApproved || ghStatus !== 'not_attempted') && (
        <Card className="flex flex-col gap-2 bg-[#FBF9F8]">
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-1.5 font-semibold text-black">
              <Github className="w-4 h-4 text-black" />
              <span>GitHub Export</span>
            </div>
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  isGhSynced
                    ? 'success'
                    : isGhFailed
                    ? 'error'
                    : isGhSyncing || isGhQueued
                    ? 'default'
                    : 'default'
                }
                size="sm"
              >
                {isGhSyncing ? (
                  <span className="flex items-center gap-1">
                    <RefreshCw className="w-2.5 h-2.5 animate-spin" />
                    <span>SYNCING</span>
                  </span>
                ) : isGhReconnectRequired ? (
                  'RECONNECT REQUIRED'
                ) : (
                  ghStatus.toUpperCase()
                )}
              </Badge>
              {isGhFailed && (
                <button
                  onClick={onRetrySync}
                  disabled={loading}
                  className="text-xs underline text-black hover:opacity-75 font-medium"
                >
                  Retry
                </button>
              )}
            </div>
          </div>

          {/* Reconnect Required Banner */}
          {isGhReconnectRequired && (
            <div className="p-2 bg-[#FFF3CD] border border-[#FFEEBA] rounded text-xs text-[#856404] flex flex-col gap-1.5">
              <div className="flex items-center gap-1.5 font-semibold">
                <AlertCircle className="w-3.5 h-3.5 text-[#856404]" />
                <span>GitHub OAuth Token Expired or Revoked</span>
              </div>
              <p className="text-[11px] leading-tight text-[#6E6866]">
                Your repository and branch settings remain preserved. Reconnecting your account will immediately unblock pending export jobs.
              </p>
              {onOpenSettings && (
                <button
                  onClick={onOpenSettings}
                  className="self-start text-[11px] font-bold text-black underline hover:opacity-75"
                >
                  Open Settings to Reconnect →
                </button>
              )}
            </div>
          )}

          {/* Standard Failure Reason */}
          {isGhFailed && !isGhReconnectRequired && ghReason && (
            <div className="text-[11px] text-[#A6342E] bg-[#FDF2F2] p-2 rounded border border-[#F5C2C0] flex flex-col gap-0.5">
              <span className="font-semibold text-[10px] uppercase">Export Error:</span>
              <p className="break-words font-mono text-[10px] leading-tight">{ghReason}</p>
            </div>
          )}

          {/* Synced Success Details */}
          {isGhSynced && (
            <div className="text-[11px] text-[#2E6B47] flex items-center justify-between pt-1 border-t border-[#EAE2E0]">
              <span>Repository: <strong>{activeRun.github_result?.repository || 'GitHub'}</strong></span>
              {activeRun.github_result?.commit_url && (
                <a
                  href={activeRun.github_result.commit_url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline hover:opacity-80 flex items-center gap-1"
                >
                  <span>Commit {activeRun.github_result.commit_sha ? activeRun.github_result.commit_sha.slice(0, 7) : ''}</span>
                  <ExternalLink className="w-2.5 h-2.5" />
                </a>
              )}
            </div>
          )}
        </Card>
      )}

      {/* CARD 3: LeetCode Submission Card */}
      {(isApproved || lcStatus !== 'not_submitted') && (
        <Card className="flex flex-col gap-2 bg-[#FBF9F8]">
          <div className="flex items-center justify-between text-xs">
            <div className="flex items-center gap-1.5 font-semibold text-black">
              <span className="text-[10px] font-bold font-mono px-1 bg-black text-white rounded">LC</span>
              <span>LeetCode Submission Delivery</span>
            </div>
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  isLcDeliveryFailed || isLcSessionExpired
                    ? 'error'
                    : isLcOutcomeUnknown
                    ? 'warning'
                    : isDelivered
                    ? 'success'
                    : 'default'
                }
                size="sm"
              >
                {isLcSubmitting ? (
                  <span className="flex items-center gap-1">
                    <RefreshCw className="w-2.5 h-2.5 animate-spin" />
                    <span>SUBMITTING</span>
                  </span>
                ) : isLcQueued ? (
                  'QUEUED'
                ) : isLcSessionExpired ? (
                  'SESSION EXPIRED'
                ) : isLcOutcomeUnknown ? (
                  'OUTCOME UNKNOWN'
                ) : isLcDeliveryFailed ? (
                  'DELIVERY FAILED'
                ) : isDelivered ? (
                  'DELIVERED'
                ) : (
                  lcStatus.toUpperCase()
                )}
              </Badge>
              {isLcDeliveryFailed && (
                <button
                  onClick={onRetrySubmit}
                  disabled={loading}
                  className="text-xs underline text-black hover:opacity-75 font-medium"
                >
                  Retry
                </button>
              )}
              {isLcOutcomeUnknown && onReconcileSubmit && (
                <button
                  onClick={onReconcileSubmit}
                  disabled={loading}
                  className="text-xs underline text-black hover:opacity-75 font-medium"
                >
                  Reconcile
                </button>
              )}
            </div>
          </div>

          {/* Session Expired Banner */}
          {isLcSessionExpired && (
            <div className="p-2 bg-[#FFF3CD] border border-[#FFEEBA] rounded text-xs text-[#856404] flex flex-col gap-1">
              <div className="flex items-center gap-1.5 font-semibold">
                <AlertCircle className="w-3.5 h-3.5 text-[#856404]" />
                <span>LeetCode Session Cookie Expired or Cloudflare Blocked</span>
              </div>
              <p className="text-[11px] leading-tight text-[#6E6866]">
                Update your LEETCODE_SESSION cookie in extension settings to resume submissions.
              </p>
              {onOpenSettings && (
                <button
                  onClick={onOpenSettings}
                  className="self-start text-[11px] font-bold text-black underline hover:opacity-75"
                >
                  Open Settings →
                </button>
              )}
            </div>
          )}

          {/* Delivery Failed Diagnostics (e.g. HTTP 499) */}
          {isLcDeliveryFailed && (
            <div className="text-[11px] text-[#A6342E] bg-[#FDF2F2] p-2 rounded border border-[#F5C2C0] flex flex-col gap-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[10px] uppercase">Submission Delivery Diagnostic:</span>
              </div>
              <p className="break-words font-mono text-[10px] leading-tight">
                {activeRun.submission_error || 'LeetCode endpoint rejected submission before platform evaluation (HTTP 499).'}
              </p>
              <div className="pt-1 border-t border-[#F5C2C0] text-[10px] text-[#6E6866]">
                Docker PASS was not submitted to LeetCode. Your solution was not evaluated by LeetCode servers.
              </div>
            </div>
          )}

          {/* Platform Judge Verdict (Rendered when actually delivered) */}
          {isDelivered && (
            <div className="pt-2 border-t border-[#C1BBB9] flex flex-col gap-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="text-[#6E6866]">Platform Judge Verdict:</span>
                <div className="flex items-center gap-2">
                  <Badge
                    variant={
                      platformVerdict === 'accepted'
                        ? 'success'
                        : platformVerdict === 'pending_verdict'
                        ? 'warning'
                        : 'error'
                    }
                    size="sm"
                  >
                    {(platformVerdict || 'PENDING').toUpperCase().replace('_', ' ')}
                  </Badge>
                  {(platformVerdict === 'pending_verdict' || platformVerdict === 'unknown') && onReconcileSubmit && (
                    <button
                      onClick={onReconcileSubmit}
                      disabled={loading}
                      className="text-xs underline text-black hover:opacity-75 font-medium"
                    >
                      Poll Verdict
                    </button>
                  )}
                </div>
              </div>

              {activeRun.submission_result?.runtime && (
                <div className="text-[11px] text-[#2C2C2C] flex items-center justify-between">
                  <span>Runtime: <strong>{activeRun.submission_result.runtime}</strong></span>
                  {activeRun.submission_result.memory && (
                    <span>Memory: <strong>{activeRun.submission_result.memory}</strong></span>
                  )}
                </div>
              )}
            </div>
          )}
        </Card>
      )}
    </div>
  );
};
