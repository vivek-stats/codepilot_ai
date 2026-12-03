import React from 'react';
import { CheckCircle2, XCircle, AlertCircle, Wrench } from 'lucide-react';
import { Run, SupportedLanguage } from '../../api/types';
import { Badge } from '../../components/Badge';
import { Card } from '../../components/Card';

export interface ValidationTabProps {
  activeRun: Run | null;
  selectedLanguage: SupportedLanguage;
}

export const ValidationTab: React.FC<ValidationTabProps> = ({ activeRun, selectedLanguage }) => {
  const valResult = activeRun?.validation_result;
  const langResult = valResult?.languages?.[selectedLanguage];
  const repairHistory = activeRun?.solutions?.[selectedLanguage]?.repair_history || activeRun?.repair_history;
  const repairAttempts = activeRun?.solutions?.[selectedLanguage]?.repair_attempts ?? activeRun?.repair_attempts ?? 0;

  const isPassed = langResult?.status === 'passed';
  const isFailed = langResult?.status === 'failed';

  return (
    <div className="flex flex-col gap-3">
      {/* Sandbox Isolation Guarantees */}
      <Card className="flex flex-col gap-1.5 bg-[#EAE2E0]">
        <div className="flex items-center justify-between">
          <span className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
            Docker Sandbox Isolation
          </span>
          <span className="text-[10px] text-[#2E6B47] font-semibold bg-[#E1ECE5] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
            Air-Gapped
          </span>
        </div>
        <div className="flex flex-wrap gap-1.5 text-[10px] text-[#2C2C2C]">
          <span className="bg-[#DDD4D2] px-1.5 py-0.5 rounded">--network none</span>
          <span className="bg-[#DDD4D2] px-1.5 py-0.5 rounded">--user nobody</span>
          <span className="bg-[#DDD4D2] px-1.5 py-0.5 rounded">--read-only</span>
          <span className="bg-[#DDD4D2] px-1.5 py-0.5 rounded">256MB cap</span>
        </div>
      </Card>

      {/* Primary Validation Verdict Card */}
      {langResult ? (
        <Card className="flex flex-col gap-2.5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              {isPassed ? (
                <CheckCircle2 className="w-5 h-5 text-[#2E6B47]" />
              ) : isFailed ? (
                <XCircle className="w-5 h-5 text-[#A6342E]" />
              ) : (
                <AlertCircle className="w-5 h-5 text-[#9A5808]" />
              )}
              <div>
                <h3 className="text-sm font-bold capitalize">
                  {langResult.status.replace('_', ' ')}
                </h3>
                <span className="text-[11px] text-[#6E6866]">
                  {langResult.tests_passed} of {langResult.tests_total} test cases passed
                </span>
              </div>
            </div>

            <Badge variant={isPassed ? 'success' : isFailed ? 'error' : 'warning'}>
              {langResult.duration_ms} ms
            </Badge>
          </div>

          {/* Test Case Breakdown bar */}
          <div className="w-full bg-[#DDD4D2] rounded-full h-2 overflow-hidden flex">
            <div
              className="bg-[#2E6B47] h-full transition-all"
              style={{
                width: `${langResult.tests_total > 0 ? (langResult.tests_passed / langResult.tests_total) * 100 : 0}%`,
              }}
            />
          </div>

          {/* Error Detail Display */}
          {langResult.error_detail && (
            <div className="p-2.5 bg-[#FBE6E5] border border-[#E8A8A5] rounded text-xs text-[#A6342E]">
              <p className="font-semibold mb-0.5">Execution Error</p>
              <pre className="text-[11px] font-mono whitespace-pre-wrap max-h-[120px] overflow-y-auto">
                {langResult.error_detail}
              </pre>
            </div>
          )}

          {/* Stdout / Stderr logs if any */}
          {langResult.stdout && (
            <div className="pt-2 border-t border-[#C1BBB9]">
              <span className="text-[10px] uppercase tracking-wider text-[#6E6866] block mb-1">
                Harness Output
              </span>
              <pre className="text-[11px] font-mono p-2 bg-[#F5EFEB] rounded border border-[#C1BBB9] max-h-[120px] overflow-y-auto">
                {langResult.stdout}
              </pre>
            </div>
          )}
        </Card>
      ) : (
        <Card className="p-6 text-center text-xs text-[#6E6866]">
          No Docker validation results available for {selectedLanguage}.
        </Card>
      )}

      {/* Stage 11 Bounded Self-Repair Card */}
      {repairAttempts > 0 && (
        <Card className="flex flex-col gap-2 bg-[#F2EBEA]">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-black">
              <Wrench className="w-3.5 h-3.5 text-[#9A5808]" />
              <span>Bounded Self-Repair</span>
            </div>
            <Badge variant="warning" size="sm">
              {repairAttempts} / 2 Attempts
            </Badge>
          </div>

          <p className="text-[11px] text-[#2C2C2C]">
            Model diagnostic feedback loop was executed to patch algorithmic or syntax errors in Docker.
          </p>

          {repairHistory && repairHistory.length > 0 && (
            <div className="flex flex-col gap-1.5 mt-1">
              {repairHistory.map((rep: any, idx: number) => (
                <div
                  key={idx}
                  className="p-2 bg-white rounded border border-[#C1BBB9] text-[11px] flex items-center justify-between"
                >
                  <div>
                    <span className="font-semibold">Attempt #{rep.attempt || idx + 1}:</span>{' '}
                    <span className="text-[#6E6866]">{rep.error_type || 'Patch applied'}</span>
                  </div>
                  <span className="text-[#2E6B47] font-medium">
                    {rep.passed_tests !== undefined ? `${rep.passed_tests}/${rep.total_tests} passed` : 'Repaired'}
                  </span>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
};
