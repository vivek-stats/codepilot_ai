'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  Code2,
  BookOpen,
  History,
  ShieldCheck,
  BarChart3,
  GitBranch,
  Settings as SettingsIcon,
  Menu,
  X,
  Play,
  RotateCw,
  ExternalLink,
  Cpu,
  Boxes,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
} from 'lucide-react';
import { useDashboard } from '../context/DashboardContext';

interface AppShellProps {
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  const pathname = usePathname();
  const { data, catalog, loading, running, error, notice, setNotice, runNow, recoverAgentLock } =
    useDashboard();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const pendingCount = data?.pending_reviews?.length || 0;
  const isLocked = Boolean(data?.sandbox?.pipeline_locked || (data as any)?.pipeline_busy);

  const navItems = [
    { label: 'Dashboard', href: '/dashboard', matchHref: ['/dashboard', '/'], icon: LayoutDashboard },
    { label: 'Practice Workspace', href: '/practice', matchHref: ['/practice'], icon: Code2 },
    { label: 'Problem Catalog', href: '/problems', matchHref: ['/problems'], icon: BookOpen },
    { label: 'Execution History', href: '/runs', matchHref: ['/runs'], icon: History },
    {
      label: 'Review Queue',
      href: '/reviews',
      matchHref: ['/reviews'],
      icon: ShieldCheck,
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
    { label: 'Learning Intelligence', href: '/analytics', matchHref: ['/analytics'], icon: BarChart3 },
    { label: 'Integrations', href: '/integrations', matchHref: ['/integrations'], icon: GitBranch },
    { label: 'Settings', href: '/settings', matchHref: ['/settings'], icon: SettingsIcon },
  ];

  return (
    <div className="app-shell flex min-h-screen bg-[#F1E9E7] text-black">
      {/* Sidebar Navigation */}
      <aside
        className={`sidebar fixed inset-y-0 left-0 z-50 w-64 border-r border-[#C1BBB9] bg-[#ECE5E3] p-4 transition-transform duration-200 md:static md:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between pb-4 border-b border-[#C1BBB9]">
          <Link href="/dashboard" className="flex items-center gap-2.5 text-black no-underline">
            <div className="w-8 h-8 rounded-lg bg-black text-[#F1E9E7] flex items-center justify-center font-bold font-mono text-sm shadow-sm">
              CP
            </div>
            <div className="flex flex-col">
              <span className="font-bold font-serif text-base tracking-tight leading-none">
                CodePilot AI
              </span>
              <span className="text-[10px] text-[#6E6866] font-mono tracking-wider uppercase mt-0.5">
                Universal Runtime
              </span>
            </div>
          </Link>
          <button
            onClick={() => setMobileMenuOpen(false)}
            className="md:hidden p-1 rounded text-[#6E6866] hover:text-black"
            aria-label="Close Navigation"
          >
            <X size={18} />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="mt-4 flex flex-col gap-1">
          {navItems.map((item) => {
            const isActive = item.matchHref.includes(pathname);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center justify-between px-3 py-2 rounded-md text-xs font-medium transition-colors no-underline ${
                  isActive
                    ? 'bg-black text-white font-semibold shadow-sm'
                    : 'text-[#2C2C2C] hover:bg-[#DDD4D2] hover:text-black'
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <Icon size={16} className={isActive ? 'text-white' : 'text-[#6E6866]'} />
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && (
                  <span
                    className={`px-1.5 py-0.2 rounded-full text-[10px] font-bold ${
                      isActive ? 'bg-[#2E6B47] text-white' : 'bg-[#A6342E] text-white'
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Runtime Status Pill */}
        <div className="mt-8 pt-4 border-t border-[#C1BBB9] text-[11px] text-[#6E6866] flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-medium">
              <Cpu size={13} className="text-[#2E6B47]" />
              <span>Ollama LLM</span>
            </span>
            <span className="font-mono text-[10px] bg-white px-1.5 py-0.5 rounded border border-[#C1BBB9]">
              qwen2.5-coder:3b
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-medium">
              <Boxes size={13} className="text-[#2E6B47]" />
              <span>Docker Sandbox</span>
            </span>
            <span className="font-mono text-[10px] bg-[#E1ECE5] text-[#2E6B47] px-1.5 py-0.5 rounded font-semibold border border-[#A3C9B2]">
              Isolated
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-medium">
              <ShieldCheck size={13} className="text-[#2B5784]" />
              <span>09:00 IST Schedule</span>
            </span>
            <span className="font-mono text-[10px] bg-[#E3ECF5] text-[#2B5784] px-1.5 py-0.5 rounded font-semibold border border-[#A9C6E2]">
              Active
            </span>
          </div>
        </div>

        {/* Footer Meta */}
        <div className="mt-auto pt-6 text-[10px] text-[#8E8886] flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <Link href="/privacy" className="hover:text-black underline">
              Privacy
            </Link>
            <span>•</span>
            <Link href="/terms" className="hover:text-black underline">
              Terms
            </Link>
            <span>•</span>
            <a
              href="https://github.com"
              target="_blank"
              rel="noreferrer"
              className="hover:text-black underline flex items-center gap-0.5"
            >
              GitHub <ExternalLink size={9} />
            </a>
          </div>
          <span>CodePilot AI v1.0.0 (Production)</span>
        </div>
      </aside>

      {/* Main Container */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Header */}
        <header className="h-14 border-b border-[#C1BBB9] bg-[#EAE2E0] px-4 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden p-1.5 rounded bg-white border border-[#C1BBB9] text-black"
              aria-label="Open Navigation"
            >
              <Menu size={18} />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-[#6E6866]">
              <span className="font-semibold text-black">Autonomous LeetCode Agent</span>
              <span>/</span>
              <span className="capitalize">{pathname.replace('/', '') || 'dashboard'}</span>
            </div>
          </div>

          {/* Quick Actions Header */}
          <div className="flex items-center gap-2">
            {isLocked && (
              <div className="flex items-center gap-1.5 bg-[#FAECD9] border border-[#E8C899] text-[#9A5808] px-2 py-1 rounded text-xs">
                <span className="w-1.5 h-1.5 rounded-full bg-[#9A5808] animate-pulse" />
                <span>Pipeline Busy</span>
                <button
                  onClick={recoverAgentLock}
                  className="ml-1 underline font-semibold text-[10px] hover:text-black"
                  title="Clear orphan pipeline lock"
                >
                  Recover
                </button>
              </div>
            )}

            <button
              onClick={() => runNow()}
              disabled={running}
              className="btn btn-primary px-3 py-1.5 text-xs flex items-center gap-1.5 bg-black text-white rounded hover:bg-[#222222] transition-colors"
            >
              <Play size={12} className={running ? 'animate-spin' : ''} />
              <span>{running ? 'Executing Agent...' : "Run Today's Target"}</span>
            </button>
          </div>
        </header>

        {/* Global Notices & Alerts */}
        {error && (
          <div className="mx-4 mt-3 p-3 bg-[#FBE6E5] border border-[#E8A8A5] text-[#A6342E] rounded text-xs flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle size={15} className="shrink-0" />
              <span>{error}</span>
            </div>
            <button onClick={() => setNotice(null)} className="underline text-[11px] font-semibold">
              Dismiss
            </button>
          </div>
        )}

        {notice && (
          <div
            className={`mx-4 mt-3 p-3 rounded text-xs flex items-center justify-between border ${
              notice.type === 'success'
                ? 'bg-[#E1ECE5] border-[#A3C9B2] text-[#2E6B47]'
                : 'bg-[#FBE6E5] border-[#E8A8A5] text-[#A6342E]'
            }`}
          >
            <div className="flex items-center gap-2">
              <CheckCircle2 size={15} className="shrink-0" />
              <span>{notice.message}</span>
            </div>
            <button onClick={() => setNotice(null)} className="underline text-[11px] font-semibold">
              Dismiss
            </button>
          </div>
        )}

        {/* Page Content */}
        <main className="flex-1 p-4 md:p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
};
