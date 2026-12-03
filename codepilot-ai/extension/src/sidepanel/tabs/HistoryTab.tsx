import React from 'react';
import { Clock, CheckCircle2, XCircle, AlertCircle } from 'lucide-react';
import { Run } from '../../api/types';
import { Badge } from '../../components/Badge';
import { Card } from '../../components/Card';

export interface HistoryTabProps {
  runs: Run[];
  activeRunId: string | null;
  onSelectRun: (run: Run) => void;
  loading: boolean;
}

export const HistoryTab: React.FC<HistoryTabProps> = ({
  runs,
  activeRunId,
  onSelectRun,
  loading,
}) => {
  if (loading && runs.length === 0) {
    return (
      <Card className="p-8 text-center text-xs text-[#6E6866]">
        Loading practice history...
      </Card>
    );
  }

  if (runs.length === 0) {
    return (
      <Card className="p-8 text-center text-xs text-[#6E6866]">
        No previous practice runs found.
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between px-1">
        <span className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
          Recent Execution Runs
        </span>
        <span className="text-[11px] text-[#6E6866]">{runs.length} Runs</span>
      </div>

      <div className="flex flex-col gap-2">
        {runs.map((r) => {
          const isSelected = r.id === activeRunId;
          const isPassed = r.validation_status === 'passed';
          const isFailed = r.validation_status === 'failed';

          // Format ISO timestamp
          let dateStr = r.created_at;
          try {
            dateStr = new Date(r.created_at).toLocaleDateString(undefined, {
              month: 'short',
              day: 'numeric',
              hour: '2-digit',
              minute: '2-digit',
            });
          } catch {
            // Keep original string
          }

          return (
            <Card
              key={r.id}
              onClick={() => onSelectRun(r)}
              className={`p-2.5 transition-all ${
                isSelected ? 'border-black ring-1 ring-black bg-[#E2D9D7]' : 'hover:bg-[#E2D9D7]'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  {isPassed ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#2E6B47]" />
                  ) : isFailed ? (
                    <XCircle className="w-3.5 h-3.5 text-[#A6342E]" />
                  ) : (
                    <AlertCircle className="w-3.5 h-3.5 text-[#9A5808]" />
                  )}
                  <h4 className="text-xs font-bold text-black">{r.problem?.title}</h4>
                </div>
                <Badge variant={isPassed ? 'success' : isFailed ? 'error' : 'default'} size="sm">
                  {r.target_language}
                </Badge>
              </div>

              <div className="flex items-center justify-between text-[11px] text-[#6E6866] mt-1.5 pt-1.5 border-t border-[#C1BBB9]">
                <div className="flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  <span>{dateStr}</span>
                </div>
                <span className="capitalize">{r.trigger}</span>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
