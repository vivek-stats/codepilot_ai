'use client';

import React, { useState } from 'react';
import {
  Clock,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  RotateCw,
  Cpu,
  Boxes,
  Database,
  Lock,
  Play,
} from 'lucide-react';
import { useDashboard } from '../../context/DashboardContext';

export const SettingsView: React.FC = () => {
  const {
    data,
    pauseScheduler,
    resumeScheduler,
    triggerScheduler,
    configureScheduler,
    recoverAgentLock,
    savePreferences,
    setNotice,
    refresh,
  } = useDashboard();

  const [catchupPolicy, setCatchupPolicy] = useState(
    data?.scheduler?.catchup_policy || 'run_immediately'
  );
  const [targetHour, setTargetHour] = useState(data?.scheduler?.hour ?? 9);
  const [targetMinute, setTargetMinute] = useState(data?.scheduler?.minute ?? 0);
  const [preferredLanguage, setPreferredLanguage] = useState('python');
  const [working, setWorking] = useState(false);

  const isSchedulerPaused = Boolean(data?.scheduler?.paused);
  const isLocked = Boolean(data?.sandbox?.pipeline_locked);

  const handleSaveSchedulerConfig = async () => {
    setWorking(true);
    try {
      await configureScheduler({
        hour: Number(targetHour),
        minute: Number(targetMinute),
        timezone: 'Asia/Kolkata',
        catchup_policy: catchupPolicy,
      });
      setNotice({ type: 'success', message: 'Scheduler configuration updated.' });
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'Failed to update scheduler.' });
    } finally {
      setWorking(false);
    }
  };

  const handleToggleScheduler = async () => {
    setWorking(true);
    try {
      if (isSchedulerPaused) {
        await resumeScheduler();
        setNotice({ type: 'success', message: 'Persistent scheduler resumed.' });
      } else {
        await pauseScheduler();
        setNotice({ type: 'success', message: 'Persistent scheduler paused.' });
      }
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'Scheduler action failed.' });
    } finally {
      setWorking(false);
    }
  };

  const handleTriggerNow = async () => {
    setWorking(true);
    try {
      await triggerScheduler();
      setNotice({ type: 'success', message: 'Manual scheduler execution triggered.' });
      await refresh();
    } catch (err: any) {
      setNotice({ type: 'error', message: err.message || 'Failed to trigger schedule.' });
    } finally {
      setWorking(false);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            System Configuration & Scheduler
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            Persistent APScheduler settings, practice preferences, and local sandbox health controls
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-mono bg-white px-2.5 py-1 rounded border border-[#C1BBB9] text-black">
            Timezone: <strong>Asia/Kolkata (UTC+05:30)</strong>
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Scheduler Configuration Card */}
        <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <Clock size={18} className="text-[#2B5784]" />
              <h2 className="text-base font-serif font-bold text-black m-0">
                Persistent Daily Scheduler
              </h2>
            </div>

            <span
              className={`pill text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                !isSchedulerPaused
                  ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                  : 'bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]'
              }`}
            >
              {!isSchedulerPaused ? 'Active (Running)' : 'Paused'}
            </span>
          </div>

          <p className="text-xs text-[#6E6866] leading-relaxed">
            CodePilot AI operates a background APScheduler that persists across process restarts and triggers daily algorithmic problem synthesis at the designated time.
          </p>

          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                Daily Hour (0-23)
              </label>
              <input
                type="number"
                min={0}
                max={23}
                value={targetHour}
                onChange={(e) => setTargetHour(Number(e.target.value))}
                className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
              />
            </div>

            <div className="flex flex-col gap-1">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                Daily Minute (0-59)
              </label>
              <input
                type="number"
                min={0}
                max={59}
                value={targetMinute}
                onChange={(e) => setTargetMinute(Number(e.target.value))}
                className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-col gap-1">
            <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
              Missed Execution Catch-Up Policy
            </label>
            <select
              value={catchupPolicy}
              onChange={(e) => setCatchupPolicy(e.target.value)}
              className="px-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black font-mono focus:outline-none"
            >
              <option value="run_immediately">run_immediately (Execute immediately upon boot if scheduled time was missed)</option>
              <option value="skip_and_notify">skip_and_notify (Record missed run and wait for next scheduled slot)</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[#C1BBB9]">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleToggleScheduler}
                disabled={working}
                className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
                  isSchedulerPaused
                    ? 'bg-[#2E6B47] text-white hover:bg-[#235337]'
                    : 'bg-white text-black border border-[#C1BBB9] hover:bg-[#DDD4D2]'
                }`}
              >
                {isSchedulerPaused ? 'Resume Scheduler' : 'Pause Scheduler'}
              </button>

              <button
                type="button"
                onClick={handleTriggerNow}
                disabled={working}
                className="px-3 py-1.5 bg-white text-black border border-[#C1BBB9] rounded text-xs font-medium hover:bg-[#DDD4D2] transition-colors flex items-center gap-1"
              >
                <Play size={11} />
                <span>Trigger Run Now</span>
              </button>
            </div>

            <button
              type="button"
              onClick={handleSaveSchedulerConfig}
              disabled={working}
              className="btn px-4 py-1.5 bg-black text-white rounded text-xs font-medium hover:bg-[#222222] transition-colors disabled:opacity-50"
            >
              Save Configuration
            </button>
          </div>
        </div>

        {/* Practice Preferences & System Diagnostics */}
        <div className="flex flex-col gap-6">
          {/* Preferences Card */}
          <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
            <h2 className="text-base font-serif font-bold text-black m-0 pb-3 border-b border-[#C1BBB9]">
              Practice & Curriculum Preferences
            </h2>

            <div className="flex flex-col gap-1.5">
              <label className="text-[11px] font-mono text-[#2C2C2C] font-semibold">
                Default Generation Language
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {['python', 'java', 'cpp', 'typescript'].map((lang) => (
                  <button
                    key={lang}
                    onClick={() => setPreferredLanguage(lang)}
                    className={`px-3 py-1.5 rounded text-xs font-mono uppercase transition-colors ${
                      preferredLanguage === lang
                        ? 'bg-black text-white font-bold'
                        : 'bg-white text-[#2C2C2C] border border-[#C1BBB9] hover:bg-[#DDD4D2]'
                    }`}
                  >
                    {lang}
                  </button>
                ))}
              </div>
            </div>

            <div className="p-3 bg-[#F2EBEA] border border-[#D5CECC] rounded text-xs flex flex-col gap-1">
              <span className="font-bold text-black">Curriculum Progression Engine:</span>
              <span className="text-[#6E6866]">
                Adaptive difficulty balancing: selects daily problems based on topic retention scores and spaced repetition weights across the 42-problem catalog.
              </span>
            </div>
          </div>

          {/* System Diagnostics & Lock Recovery */}
          <div className="card p-5 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-4">
            <div className="flex items-center justify-between pb-3 border-b border-[#C1BBB9]">
              <div className="flex items-center gap-2">
                <Cpu size={18} className="text-black" />
                <h2 className="text-base font-serif font-bold text-black m-0">
                  Runtime Diagnostics & Recovery
                </h2>
              </div>
            </div>

            <div className="flex flex-col gap-2.5 text-xs">
              <div className="flex items-center justify-between p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded">
                <div className="flex items-center gap-2">
                  <Cpu size={15} className="text-[#2E6B47]" />
                  <span className="font-medium text-black">Ollama LLM Engine</span>
                </div>
                <span className="font-mono text-[11px] text-[#2E6B47] font-semibold">
                  http://localhost:11434 (qwen2.5-coder:3b)
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded">
                <div className="flex items-center gap-2">
                  <Boxes size={15} className="text-[#2E6B47]" />
                  <span className="font-medium text-black">Docker Sandbox Container</span>
                </div>
                <span className="font-mono text-[11px] text-[#2E6B47] font-semibold">
                  Ephemeral / 512MB RAM / 15s Cap
                </span>
              </div>

              <div className="flex items-center justify-between p-2.5 bg-[#F2EBEA] border border-[#D5CECC] rounded">
                <div className="flex items-center gap-2">
                  <Database size={15} className="text-[#2B5784]" />
                  <span className="font-medium text-black">Storage Store</span>
                </div>
                <span className="font-mono text-[11px] text-black">
                  SQLite Database (data/codepilot.db)
                </span>
              </div>
            </div>

            {/* Lock Recovery Section */}
            <div className="pt-3 border-t border-[#C1BBB9] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="text-xs font-bold font-mono text-black">PIPELINE CONCURRENCY LOCK</div>
                <div className="text-[11px] text-[#6E6866]">
                  {isLocked
                    ? 'A lock is currently held. If orphan, recover pipeline to resume runs.'
                    : 'Pipeline lock is healthy and available.'}
                </div>
              </div>

              <button
                onClick={recoverAgentLock}
                className="px-3 py-1.5 bg-[#A6342E] text-white rounded text-xs font-medium hover:bg-[#882823] transition-colors shrink-0"
              >
                Force Unlock Pipeline
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
