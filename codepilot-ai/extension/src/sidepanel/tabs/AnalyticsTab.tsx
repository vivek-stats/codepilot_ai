import React from 'react';
import { Flame, Clock } from 'lucide-react';
import { DashboardResponse } from '../../api/types';
import { Card } from '../../components/Card';

export interface AnalyticsTabProps {
  dashboard: DashboardResponse | null;
}

export const AnalyticsTab: React.FC<AnalyticsTabProps> = ({ dashboard }) => {
  const streaks = dashboard?.analytics?.streaks;
  const summary = dashboard?.analytics?.summary;
  const scheduler = dashboard?.scheduler;

  return (
    <div className="flex flex-col gap-3">
      {/* Streak Hero Card */}
      <Card className="flex items-center justify-between p-4 bg-[#EAE2E0] border border-[#C1BBB9]">
        <div>
          <span className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium block">
            Practice Streak
          </span>
          <div className="flex items-baseline gap-1.5 mt-0.5">
            <span className="text-2xl font-bold text-black">{streaks?.current_streak ?? 0}</span>
            <span className="text-xs text-[#6E6866]">Days Active</span>
          </div>
          <span className="text-[10px] text-[#6E6866]">
            Timezone: {streaks?.timezone || 'Asia/Kolkata (UTC+05:30)'}
          </span>
        </div>
        <div className="w-10 h-10 rounded-full bg-[#DDD4D2] flex items-center justify-center border border-[#C1BBB9]">
          <Flame className="w-5 h-5 text-black" />
        </div>
      </Card>

      {/* Summary Metrics Grid */}
      <div className="grid grid-cols-2 gap-2">
        <Card className="p-3">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider block">
            Total Validations
          </span>
          <span className="text-lg font-bold text-black mt-0.5 block">
            {summary?.total_runs ?? dashboard?.system?.runs_count ?? 0}
          </span>
          <span className="text-[10px] text-[#2E6B47]">Isolated Docker Runs</span>
        </Card>

        <Card className="p-3">
          <span className="text-[10px] text-[#6E6866] uppercase tracking-wider block">
            Docker Pass Rate
          </span>
          <span className="text-lg font-bold text-black mt-0.5 block">
            {summary?.docker_pass_rate ? `${Math.round(summary.docker_pass_rate * 100)}%` : '100%'}
          </span>
          <span className="text-[10px] text-[#6E6866]">All Test Cases</span>
        </Card>
      </div>

      {/* Autonomous Scheduler Card */}
      <Card className="flex flex-col gap-2 bg-[#F2EBEA]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-black">
            <Clock className="w-3.5 h-3.5" />
            <span>Autonomous Daily Scheduler</span>
          </div>
          <span className="text-[10px] bg-[#E1ECE5] text-[#2E6B47] px-1.5 py-0.5 rounded border border-[#A3C9B2] font-semibold">
            {scheduler?.status?.toUpperCase() || 'RUNNING'}
          </span>
        </div>

        <p className="text-[11px] text-[#2C2C2C]">
          Authoritative cron execution occurs daily on the FastAPI backend at{' '}
          <strong>09:00 Asia/Kolkata</strong>.
        </p>

        <div className="pt-2 border-t border-[#C1BBB9] text-[11px] text-[#6E6866] flex justify-between">
          <span>Next Scheduled Slot:</span>
          <span className="font-mono text-black">
            {scheduler?.next_run_at
              ? new Date(scheduler.next_run_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' IST'
              : '09:00 IST'}
          </span>
        </div>
      </Card>
    </div>
  );
};
