'use client';

import React, { useState, useEffect } from 'react';
import {
  GitBranch,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Lock,
  Eye,
  EyeOff,
  RefreshCw,
  ExternalLink,
} from 'lucide-react';
import { useDashboard } from '../../context/DashboardContext';
import { api } from '../../lib/api';

export const IntegrationsView: React.FC = () => {
  const {
    data,
    connectGitHub,
    disconnectGitHub,
    connectLeetCode,
    verifyLeetCode,
    disconnectLeetCode,
    setNotice,
    refresh,
  } = useDashboard();

  // GitHub Form State
  const [githubToken, setGithubToken] = useState('');
  const [githubRepo, setGithubRepo] = useState(data?.github?.repository || '');
  const [githubBranch, setGithubBranch] = useState(data?.github?.branch || 'main');
  const [githubAutoSync, setGithubAutoSync] = useState(data?.github?.auto_sync ?? true);
  const [showGithubToken, setShowGithubToken] = useState(false);
  const [githubLoading, setGithubLoading] = useState(false);

  // LeetCode Form State
  const [leetcodeSession, setLeetcodeSession] = useState('');
  const [leetcodeCsrf, setLeetcodeCsrf] = useState('');
  const [leetcodeRawCookie, setLeetcodeRawCookie] = useState('');
  const [showLeetcodeCookie, setShowLeetcodeCookie] = useState(false);
  const [leetcodeLoading, setLeetcodeLoading] = useState(false);

  const isGithubConnected = Boolean(data?.github?.connected);
  const isLeetcodeConnected = Boolean(data?.leetcode?.connected);

  const handleSaveGithub = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!githubToken && !isGithubConnected) {
      setNotice({ type: 'error', message: 'GitHub Personal Access Token is required.' });
      return;
    }
    setGithubLoading(true);
    try {
      await connectGitHub(githubToken, githubRepo, githubBranch, githubAutoSync);
      setNotice({ type: 'success', message: 'GitHub integration configured successfully!' });
      setGithubToken('');
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'Failed to connect to GitHub.' });
    } finally {
      setGithubLoading(false);
    }
  };

  const handleDisconnectGithub = async () => {
    setGithubLoading(true);
    try {
      await disconnectGitHub();
      setNotice({ type: 'success', message: 'GitHub integration disconnected.' });
      await refresh();
    } finally {
      setGithubLoading(false);
    }
  };

  const handleSaveLeetcode = async (e: React.FormEvent) => {
    e.preventDefault();
    setLeetcodeLoading(true);
    try {
      await connectLeetCode({
        session: leetcodeSession || undefined,
        csrftoken: leetcodeCsrf || undefined,
        raw_cookie: leetcodeRawCookie || undefined,
        auto_submit: false,
      });
      setNotice({ type: 'success', message: 'LeetCode credentials stored successfully.' });
      setLeetcodeSession('');
      setLeetcodeCsrf('');
      setLeetcodeRawCookie('');
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'Failed to save LeetCode credentials.' });
    } finally {
      setLeetcodeLoading(false);
    }
  };

  const handleVerifyLeetcode = async () => {
    setLeetcodeLoading(true);
    try {
      await verifyLeetCode();
      setNotice({ type: 'success', message: 'LeetCode session verified successfully!' });
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'LeetCode session verification failed.' });
    } finally {
      setLeetcodeLoading(false);
    }
  };

  const handleDisconnectLeetcode = async () => {
    setLeetcodeLoading(true);
    try {
      await disconnectLeetCode();
      setNotice({ type: 'success', message: 'LeetCode credentials cleared.' });
      await refresh();
    } finally {
      setLeetcodeLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            Platform Integrations & Authentication
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            Connect and synchronize verified algorithmic solutions with GitHub and LeetCode
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono bg-white px-2.5 py-1 rounded border border-[#C1BBB9] text-black flex items-center gap-1.5">
            <Lock size={12} className="text-[#2E6B47]" />
            <span>Local Vault Enforced</span>
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* GitHub Integration Card */}
        <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <GitBranch size={18} className="text-black" />
              <h2 className="text-base font-serif font-bold text-black m-0">
                GitHub Repository Synchronization
              </h2>
            </div>

            <span
              className={`pill text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                isGithubConnected
                  ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                  : 'bg-[#DDD4D2] text-[#6E6866] border border-[#C1BBB9]'
              }`}
            >
              {isGithubConnected ? 'Connected' : 'Not Configured'}
            </span>
          </div>

          <p className="text-xs text-[#6E6866] leading-relaxed">
            Automatically or manually commit verified algorithmic solutions to your designated GitHub repository with clean problem documentation and unit tests.
          </p>

          <form onSubmit={handleSaveGithub} className="flex flex-col gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                GitHub Personal Access Token (PAT)
              </label>
              <div className="relative">
                <input
                  type={showGithubToken ? 'text' : 'password'}
                  value={githubToken}
                  onChange={(e) => setGithubToken(e.target.value)}
                  placeholder={isGithubConnected ? '•••••••••••••••••••••••• (Leave blank to keep existing)' : 'e.g. ghp_your_token_here'}
                  className="w-full px-3 py-1.5 pr-9 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowGithubToken(!showGithubToken)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#6E6866] hover:text-black"
                >
                  {showGithubToken ? <EyeOff size={14} /> : <Eye size={14} />}
                </button>
              </div>
              <span className="text-[10px] text-[#6E6866]">
                Requires <code className="bg-[#F2EBEA] px-1 py-0.2 rounded text-black font-mono">repo</code> scope permissions.
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="flex flex-col gap-1">
                <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                  Repository (owner/repo)
                </label>
                <input
                  type="text"
                  value={githubRepo}
                  onChange={(e) => setGithubRepo(e.target.value)}
                  placeholder="e.g. username/leetcode-solutions"
                  className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
                />
              </div>

              <div className="flex flex-col gap-1">
                <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                  Branch
                </label>
                <input
                  type="text"
                  value={githubBranch}
                  onChange={(e) => setGithubBranch(e.target.value)}
                  placeholder="main"
                  className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
                />
              </div>
            </div>

            <div className="flex items-center gap-2 pt-1">
              <input
                type="checkbox"
                id="autoSyncToggle"
                checked={githubAutoSync}
                onChange={(e) => setGithubAutoSync(e.target.checked)}
                className="rounded border-[#C1BBB9] text-black"
              />
              <label htmlFor="autoSyncToggle" className="text-xs text-[#2C2C2C]">
                Auto-sync newly approved solutions after Docker verification
              </label>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-[#C1BBB9]">
              {isGithubConnected ? (
                <button
                  type="button"
                  onClick={handleDisconnectGithub}
                  disabled={githubLoading}
                  className="px-3 py-1.5 bg-white text-[#A6342E] border border-[#E8A8A5] rounded text-xs font-medium hover:bg-[#FBE6E5] transition-colors"
                >
                  Disconnect
                </button>
              ) : (
                <div />
              )}

              <button
                type="submit"
                disabled={githubLoading}
                className="btn px-4 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors disabled:opacity-50"
              >
                {githubLoading ? 'Saving...' : 'Save GitHub Configuration'}
              </button>
            </div>
          </form>
        </div>

        {/* LeetCode Integration Card */}
        <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <ShieldCheck size={18} className="text-[#2B5784]" />
              <h2 className="text-base font-serif font-bold text-black m-0">
                LeetCode Session Authentication
              </h2>
            </div>

            <span
              className={`pill text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                isLeetcodeConnected
                  ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                  : 'bg-[#DDD4D2] text-[#6E6866] border border-[#C1BBB9]'
              }`}
            >
              {isLeetcodeConnected ? 'Session Active' : 'Not Connected'}
            </span>
          </div>

          {/* Safety Policy Box */}
          <div className="p-3 bg-[#FAECD9] border border-[#E8C899] text-[#9A5808] rounded text-xs flex flex-col gap-1">
            <span className="font-bold font-mono">AUTOMATED SUBMISSION SAFETY POLICY:</span>
            <span>
              Autonomous LeetCode submission is permanently disabled by default. Every submission requires explicit human review and affirmative confirmation to safeguard user standing.
            </span>
          </div>

          <form onSubmit={handleSaveLeetcode} className="flex flex-col gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                LEETCODE_SESSION Cookie
              </label>
              <div className="relative">
                <input
                  type={showLeetcodeCookie ? 'text' : 'password'}
                  value={leetcodeSession}
                  onChange={(e) => setLeetcodeSession(e.target.value)}
                  placeholder={isLeetcodeConnected ? '•••••••••••••••••••••••• (Leave blank to keep current)' : 'eyJ0eXAiOiJKV1QiLCJhbGciOi...'}
                  className="w-full px-3 py-1.5 pr-9 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowLeetcodeCookie(!showLeetcodeCookie)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#6E6866] hover:text-black"
                >
                  {showLeetcodeCookie ? <EyeOff size={14} /> : <Eye size={14} />}
                </button>
              </div>
            </div>

            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                csrftoken Cookie
              </label>
              <input
                type="text"
                value={leetcodeCsrf}
                onChange={(e) => setLeetcodeCsrf(e.target.value)}
                placeholder="e.g. 7f9b8c2d1e0a4f5..."
                className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
              />
            </div>

            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#6E6866]">
                Or Paste Raw Cookie Header String (Optional)
              </label>
              <textarea
                value={leetcodeRawCookie}
                onChange={(e) => setLeetcodeRawCookie(e.target.value)}
                placeholder="LEETCODE_SESSION=...; csrftoken=..."
                rows={2}
                className="p-2 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
              />
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-[#C1BBB9]">
              <div className="flex items-center gap-2">
                {isLeetcodeConnected && (
                  <>
                    <button
                      type="button"
                      onClick={handleVerifyLeetcode}
                      disabled={leetcodeLoading}
                      className="px-3 py-1.5 bg-[#DDD4D2] text-black border border-[#C1BBB9] rounded text-xs font-medium hover:bg-[#C1BBB9] transition-colors"
                    >
                      Verify Session
                    </button>
                    <button
                      type="button"
                      onClick={handleDisconnectLeetcode}
                      disabled={leetcodeLoading}
                      className="px-3 py-1.5 bg-white text-[#A6342E] border border-[#E8A8A5] rounded text-xs font-medium hover:bg-[#FBE6E5] transition-colors"
                    >
                      Disconnect
                    </button>
                  </>
                )}
              </div>

              <button
                type="submit"
                disabled={leetcodeLoading}
                className="btn px-4 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors disabled:opacity-50"
              >
                {leetcodeLoading ? 'Saving...' : 'Save LeetCode Session'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
