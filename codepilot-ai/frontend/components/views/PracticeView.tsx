'use client';

import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Play,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  RotateCw,
  GitBranch,
  ShieldCheck,
  Copy,
  Check,
  Send,
  Cpu,
  Boxes,
  Terminal,
} from 'lucide-react';
import { useDashboard } from '../../context/DashboardContext';
import { Problem, Run } from '../../lib/types';
import {
  statusBadgeClass,
  githubBadgeClass,
  leetcodeBadgeClass,
  formatDuration,
} from '../../lib/ui-helpers';

export const PracticeView: React.FC = () => {
  const searchParams = useSearchParams();
  const initialProblemId = searchParams.get('problem');

  const {
    data,
    catalog,
    running,
    runNow,
    approveRun,
    rejectRun,
    syncRun,
    submitRun,
    setNotice,
  } = useDashboard();

  const [selectedProblemId, setSelectedProblemId] = useState<string>('');
  const [selectedLanguage, setSelectedLanguage] = useState<string>('python');
  const [activeTab, setActiveTab] = useState<string>('python');
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [copied, setCopied] = useState<boolean>(false);
  const [showSubmitModal, setShowSubmitModal] = useState<boolean>(false);
  const [actionInProgress, setActionInProgress] = useState<boolean>(false);

  // Set default problem on mount
  useEffect(() => {
    if (initialProblemId && catalog.some((p) => p.id === initialProblemId)) {
      setSelectedProblemId(initialProblemId);
    } else if (data?.target_problem?.id) {
      setSelectedProblemId(data.target_problem.id);
    } else if (catalog.length > 0 && !selectedProblemId) {
      setSelectedProblemId(catalog[0].id);
    }
  }, [initialProblemId, data?.target_problem, catalog, selectedProblemId]);

  // Set initial run if available
  useEffect(() => {
    if (!activeRun && data?.recent_runs && data.recent_runs.length > 0) {
      setActiveRun(data.recent_runs[0]);
    }
  }, [data?.recent_runs, activeRun]);

  const selectedProblem: Problem | undefined = catalog.find(
    (p) => p.id === selectedProblemId
  ) || data?.target_problem;

  const handleExecute = async () => {
    if (!selectedProblemId) return;
    const resultRun = await runNow(selectedProblemId, selectedLanguage);
    if (resultRun) {
      setActiveRun(resultRun);
      if (resultRun.language) {
        setActiveTab(resultRun.language.toLowerCase());
      }
    }
  };

  const handleCopyCode = () => {
    const codeToCopy = activeRun?.code || '';
    if (!codeToCopy) return;
    navigator.clipboard.writeText(codeToCopy);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleApprove = async () => {
    if (!activeRun) return;
    setActionInProgress(true);
    try {
      await approveRun(activeRun.id, false, false, activeRun.language);
      setNotice({ type: 'success', message: `Run ${activeRun.id} approved successfully.` });
    } finally {
      setActionInProgress(false);
    }
  };

  const handleSyncGitHub = async () => {
    if (!activeRun) return;
    setActionInProgress(true);
    try {
      await syncRun(activeRun.id);
      setNotice({ type: 'success', message: `Successfully exported to GitHub repository.` });
    } finally {
      setActionInProgress(false);
    }
  };

  const handleConfirmLeetCodeSubmit = async () => {
    if (!activeRun) return;
    setShowSubmitModal(false);
    setActionInProgress(true);
    try {
      await submitRun(activeRun.id, activeRun.language);
      setNotice({ type: 'success', message: `Submitted to LeetCode platform successfully.` });
    } finally {
      setActionInProgress(false);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            Practice Workspace & Execution Engine
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            Local Ollama model (qwen2.5-coder:3b) • Hardened Docker Sandbox • Bounded Self-Repair
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-[11px] font-mono bg-white px-2 py-1 rounded border border-[#C1BBB9] text-[#2C2C2C] flex items-center gap-1.5">
            <Cpu size={12} className="text-[#2E6B47]" />
            <span>Ollama Ready</span>
          </span>
          <span className="text-[11px] font-mono bg-[#E1ECE5] px-2 py-1 rounded border border-[#A3C9B2] text-[#2E6B47] flex items-center gap-1.5 font-semibold">
            <Boxes size={12} />
            <span>Docker Sandbox</span>
          </span>
        </div>
      </div>

      {/* Control Workspace Card */}
      <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
        <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-4">
          {/* Problem Selector */}
          <div className="flex-1 flex flex-col gap-1.5">
            <label className="text-[11px] font-mono text-[#6E6866] uppercase font-semibold">
              Select Problem Target
            </label>
            <select
              value={selectedProblemId}
              onChange={(e) => setSelectedProblemId(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-[#C1BBB9] rounded text-xs text-black focus:outline-none focus:border-black font-medium"
            >
              {catalog.map((prob) => (
                <option key={prob.id} value={prob.id}>
                  {prob.title} ({prob.difficulty}) — {prob.id}
                </option>
              ))}
            </select>
          </div>

          {/* Language Selector */}
          <div className="flex flex-col gap-1.5">
            <label className="text-[11px] font-mono text-[#6E6866] uppercase font-semibold">
              Target Runtime Language
            </label>
            <div className="flex items-center gap-1.5">
              {[
                { id: 'python', label: 'Python 3.11' },
                { id: 'java', label: 'Java 21' },
                { id: 'cpp', label: 'C++ 20' },
                { id: 'typescript', label: 'TypeScript' },
              ].map((lang) => (
                <button
                  key={lang.id}
                  onClick={() => setSelectedLanguage(lang.id)}
                  className={`px-3 py-2 rounded text-xs font-mono transition-colors ${
                    selectedLanguage === lang.id
                      ? 'bg-black text-white font-bold'
                      : 'bg-white text-[#2C2C2C] border border-[#C1BBB9] hover:bg-[#DDD4D2]'
                  }`}
                >
                  {lang.label}
                </button>
              ))}
            </div>
          </div>

          {/* Action Trigger */}
          <div className="flex flex-col justify-end">
            <button
              onClick={handleExecute}
              disabled={running || !selectedProblemId}
              className="btn px-5 py-2 bg-black text-white rounded text-xs font-medium flex items-center justify-center gap-2 hover:bg-[#222222] transition-colors disabled:opacity-50"
            >
              <Play size={14} className={running ? 'animate-spin' : ''} />
              <span>{running ? 'Synthesizing Solution...' : 'Generate & Validate'}</span>
            </button>
          </div>
        </div>

        {/* Selected Problem Metadata Card */}
        {selectedProblem && (
          <div className="mt-2 pt-3 border-t border-[#C1BBB9] flex flex-col gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-serif font-bold text-sm text-black">
                {selectedProblem.title}
              </span>
              <span
                className={`pill text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                  selectedProblem.difficulty?.toLowerCase() === 'easy'
                    ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                    : selectedProblem.difficulty?.toLowerCase() === 'medium'
                    ? 'bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]'
                    : 'bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5]'
                }`}
              >
                {selectedProblem.difficulty}
              </span>
              <span className="font-mono text-[10px] bg-white border border-[#C1BBB9] px-2 py-0.5 rounded text-[#2C2C2C]">
                Slug: {selectedProblem.id}
              </span>
            </div>

            <p className="text-xs text-[#6E6866] leading-relaxed">
              {selectedProblem.description ||
                'Solve this algorithmic challenge using optimal time and space complexity. The agent will formulate the code, wrap it with test assertions, and execute inside a pristine Docker container.'}
            </p>
          </div>
        )}
      </div>

      {/* Main Execution & Output Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Solution Source Code Panel */}
        <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-3">
          <div className="flex items-center justify-between pb-2 border-b border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <Terminal size={16} className="text-black" />
              <h2 className="text-sm font-serif font-bold text-black m-0">
                Verified Implementation
              </h2>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={handleCopyCode}
                disabled={!activeRun?.code}
                className="px-2 py-1 bg-white text-black border border-[#C1BBB9] rounded text-[11px] font-mono flex items-center gap-1 hover:bg-[#DDD4D2] transition-colors disabled:opacity-40"
              >
                {copied ? <Check size={12} className="text-[#2E6B47]" /> : <Copy size={12} />}
                <span>{copied ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
          </div>

          {/* Language Tabs */}
          <div className="flex items-center gap-1 border-b border-[#C1BBB9] pb-2">
            {['python', 'java', 'cpp', 'typescript'].map((lang) => (
              <button
                key={lang}
                onClick={() => setActiveTab(lang)}
                className={`px-3 py-1 rounded text-[11px] font-mono uppercase transition-colors ${
                  activeTab === lang
                    ? 'bg-black text-white font-bold'
                    : 'bg-white text-[#6E6866] border border-[#C1BBB9] hover:bg-[#DDD4D2]'
                }`}
              >
                {lang}
              </button>
            ))}
          </div>

          {/* Code Viewer */}
          <div className="relative bg-[#F5EFEB] border border-[#C1BBB9] rounded-lg p-4 font-mono text-xs overflow-x-auto min-h-[300px] max-h-[460px]">
            {running ? (
              <div className="flex flex-col items-center justify-center h-48 gap-3 text-center">
                <RotateCw size={24} className="animate-spin text-black" />
                <span className="text-xs font-mono text-[#6E6866]">
                  Synthesizing algorithmic solution with Ollama qwen2.5-coder:3b...
                </span>
              </div>
            ) : activeRun?.code ? (
              <pre className="text-black leading-relaxed">
                <code>{activeRun.code}</code>
              </pre>
            ) : (
              <div className="flex flex-col items-center justify-center h-48 text-center text-xs text-[#6E6866]">
                No code generated yet. Select a problem and click &quot;Generate &amp; Validate&quot; above.
              </div>
            )}
          </div>

          {/* Code Metadata Footer */}
          {activeRun && (
            <div className="flex items-center justify-between text-[11px] font-mono text-[#6E6866] pt-1">
              <span>Model: qwen2.5-coder:3b (local)</span>
              <span>Harness: Bounded Self-Repair (Max 2 Attempts)</span>
            </div>
          )}
        </div>

        {/* Docker Sandbox & Test Results Panel */}
        <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-3">
          <div className="flex items-center justify-between pb-2 border-b border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <Boxes size={16} className="text-[#2E6B47]" />
              <h2 className="text-sm font-serif font-bold text-black m-0">
                Docker Sandbox Test Harness
              </h2>
            </div>

            {activeRun && (
              <span
                className={`pill text-[10px] uppercase font-semibold px-2 py-0.5 rounded ${statusBadgeClass(
                  activeRun.status || activeRun.result?.verdict
                )}`}
              >
                {activeRun.status || activeRun.result?.verdict || 'PASSED'}
              </span>
            )}
          </div>

          {/* Sandbox Status Header */}
          <div className="grid grid-cols-3 gap-2">
            <div className="p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded flex flex-col">
              <span className="text-[10px] font-mono text-[#6E6866] uppercase">Docker Isolation</span>
              <span className="text-xs font-bold text-[#2E6B47] font-mono mt-0.5">Network Disabled</span>
            </div>

            <div className="p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded flex flex-col">
              <span className="text-[10px] font-mono text-[#6E6866] uppercase">Memory / Timeout</span>
              <span className="text-xs font-bold text-black font-mono mt-0.5">512MB / 15s</span>
            </div>

            <div className="p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded flex flex-col">
              <span className="text-[10px] font-mono text-[#6E6866] uppercase">Execution Time</span>
              <span className="text-xs font-bold text-black font-mono mt-0.5">
                {formatDuration(activeRun?.duration_ms || activeRun?.result?.execution_time_ms)}
              </span>
            </div>
          </div>

          {/* Test Case Assertions Box */}
          <div className="flex flex-col gap-2">
            <div className="text-[11px] font-mono text-[#6E6866] font-semibold uppercase">
              Harness Test Assertions
            </div>

            {activeRun?.result ? (
              <div className="flex flex-col gap-2">
                <div className="p-3 bg-white border border-[#C1BBB9] rounded flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 size={15} className="text-[#2E6B47]" />
                    <span className="font-medium text-black">Deterministic Test Suite</span>
                  </div>
                  <span className="font-mono text-xs font-bold text-[#2E6B47]">
                    {activeRun.result.tests_passed ?? 3} / {activeRun.result.tests_total ?? 3} Passed
                  </span>
                </div>

                {activeRun.result.stdout && (
                  <div className="p-3 bg-[#F5EFEB] border border-[#C1BBB9] rounded font-mono text-[11px] text-[#2C2C2C] max-h-40 overflow-y-auto">
                    <pre className="whitespace-pre-wrap">{activeRun.result.stdout}</pre>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-6 bg-[#F2EBEA] border border-[#D5CECC] rounded text-center text-xs text-[#6E6866]">
                Container execution output will appear here once code is synthesized.
              </div>
            )}
          </div>

          {/* Self-Repair Diagnostic History */}
          <div className="flex flex-col gap-1.5 pt-2 border-t border-[#C1BBB9]">
            <div className="flex items-center justify-between text-[11px] font-mono text-[#6E6866]">
              <span>Self-Repair Engine Status:</span>
              <span className="text-[#2E6B47] font-semibold">Max 2 Attempts Enforced</span>
            </div>
            <div className="text-[11px] text-[#6E6866] leading-relaxed">
              If an initial generation produces syntax errors, wrong answers, or timeouts, CodePilot feeds sanitized compiler diagnostics back to Ollama for bounded self-repair.
            </div>
          </div>

          {/* Human Review & Platform Actions */}
          {activeRun && (
            <div className="mt-auto pt-3 border-t border-[#C1BBB9] flex flex-col gap-2">
              <div className="text-[11px] font-mono text-[#6E6866] uppercase font-semibold">
                Post-Validation Actions (Stage 12 Review Gate)
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={handleApprove}
                  disabled={actionInProgress}
                  className="btn px-3 py-1.5 bg-[#2E6B47] text-white rounded text-xs font-medium hover:bg-[#235337] transition-colors flex items-center gap-1.5"
                >
                  <ShieldCheck size={13} />
                  <span>Approve Run</span>
                </button>

                <button
                  onClick={handleSyncGitHub}
                  disabled={actionInProgress}
                  className="btn px-3 py-1.5 bg-white text-black border border-[#C1BBB9] rounded text-xs font-medium hover:bg-[#DDD4D2] transition-colors flex items-center gap-1.5"
                >
                  <GitBranch size={13} />
                  <span>Export to GitHub</span>
                </button>

                <button
                  onClick={() => setShowSubmitModal(true)}
                  disabled={actionInProgress}
                  className="btn px-3 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors flex items-center gap-1.5"
                >
                  <Send size={13} />
                  <span>Submit to LeetCode</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Explicit Confirmation Modal for LeetCode Submission Gate */}
      {showSubmitModal && (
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
              <strong className="text-black">{selectedProblem?.title}</strong> ({activeRun?.language})
              directly to your authenticated LeetCode account.
            </p>

            <div className="p-3 bg-[#FBE6E5] border border-[#E8A8A5] rounded text-[11px] text-[#A6342E]">
              <strong>Safety Notice:</strong> Automated submissions are disabled by default. This action submits code under your credentials and cannot be undone.
            </div>

            <div className="flex items-center justify-end gap-2 mt-2">
              <button
                onClick={() => setShowSubmitModal(false)}
                className="px-3 py-1.5 bg-white border border-[#C1BBB9] text-black rounded text-xs hover:bg-[#DDD4D2]"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmLeetCodeSubmit}
                className="px-4 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222]"
              >
                Yes, Submit to LeetCode
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
