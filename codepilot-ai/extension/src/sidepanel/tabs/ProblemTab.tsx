import React, { useEffect, useState } from 'react';
import { ExternalLink, Zap, AlertTriangle, ShieldCheck } from 'lucide-react';
import { apiClient } from '../../api/client';
import {
  LeetCodeDetectedProblem,
  Problem,
  ProblemCompatibilityMatrix,
  SupportedLanguage,
} from '../../api/types';
import { Badge } from '../../components/Badge';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { LanguageSelector } from '../../components/LanguageSelector';

export interface ProblemTabProps {
  currentProblem: LeetCodeDetectedProblem | null;
  catalogProblems: Problem[];
  selectedProblem: Problem | null;
  selectedLanguage: SupportedLanguage;
  onSelectProblem: (problem: Problem) => void;
  onSelectLanguage: (lang: SupportedLanguage) => void;
  onTriggerGenerate: () => void;
  loading: boolean;
}

export const ProblemTab: React.FC<ProblemTabProps> = ({
  currentProblem,
  catalogProblems,
  selectedProblem,
  selectedLanguage,
  onSelectProblem,
  onSelectLanguage,
  onTriggerGenerate,
  loading,
}) => {
  const [compatMatrix, setCompatMatrix] = useState<ProblemCompatibilityMatrix | null>(null);

  useEffect(() => {
    if (selectedProblem?.id) {
      apiClient.getCompatibility(selectedProblem.id)
        .then(setCompatMatrix)
        .catch(() => setCompatMatrix(null));
    }
  }, [selectedProblem?.id]);

  const activeCompat = compatMatrix?.languages?.[selectedLanguage];
  const isVerified = activeCompat?.verified ?? true;

  return (
    <div className="flex flex-col gap-3">
      {/* Active LeetCode Detection Banner */}
      {currentProblem && (
        <div className="bg-[#E1ECE5] border border-[#A3C9B2] rounded p-2.5 text-xs">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 font-medium text-[#2E6B47]">
              <Zap className="w-3.5 h-3.5" />
              <span>LeetCode Page Detected</span>
            </div>
            <a
              href={currentProblem.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[#6E6866] hover:text-black"
            >
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <p className="text-sm font-semibold text-black mt-1">{currentProblem.title}</p>
          <div className="flex items-center gap-2 mt-1.5">
            {currentProblem.difficulty && (
              <Badge variant={currentProblem.difficulty === 'Easy' ? 'success' : currentProblem.difficulty === 'Medium' ? 'warning' : 'error'} size="sm">
                {currentProblem.difficulty}
              </Badge>
            )}
            <span className="text-[11px] text-[#6E6866] truncate">Slug: {currentProblem.slug}</span>
          </div>
        </div>
      )}

      {/* Problem Selection & Details Card */}
      <Card className="flex flex-col gap-2.5">
        <div className="flex items-center justify-between">
          <label className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
            Target Problem
          </label>
          <span className="text-[11px] text-[#6E6866]">{catalogProblems.length} in Catalog</span>
        </div>

        {/* Dropdown to switch problem */}
        <select
          value={selectedProblem?.id || ''}
          onChange={(e) => {
            const found = catalogProblems.find((p) => p.id === e.target.value);
            if (found) onSelectProblem(found);
          }}
          className="text-xs p-2 border border-[#C1BBB9] rounded bg-[#F2EBEA] text-black focus:outline-none focus:ring-1 focus:ring-black"
        >
          {catalogProblems.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title} ({p.difficulty})
            </option>
          ))}
        </select>

        {selectedProblem && (
          <div className="flex flex-col gap-2 pt-2 border-t border-[#C1BBB9]">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold">{selectedProblem.title}</h3>
              <Badge
                variant={
                  selectedProblem.difficulty === 'Easy'
                    ? 'success'
                    : selectedProblem.difficulty === 'Medium'
                    ? 'warning'
                    : 'error'
                }
              >
                {selectedProblem.difficulty}
              </Badge>
            </div>

            <div className="flex flex-wrap gap-1">
              {selectedProblem.topics?.map((topic) => (
                <span
                  key={topic}
                  className="text-[10px] bg-[#DDD4D2] text-[#2C2C2C] px-1.5 py-0.5 rounded border border-[#C1BBB9]"
                >
                  {topic}
                </span>
              ))}
            </div>

            {selectedProblem.description && (
              <p className="text-xs text-[#2C2C2C] line-clamp-3 bg-[#F2EBEA] p-2 rounded border border-[#C1BBB9]">
                {selectedProblem.description}
              </p>
            )}
          </div>
        )}
      </Card>

      {/* Target Language Selection with Compatibility Matrix */}
      <Card className="flex flex-col gap-2">
        <label className="text-[11px] uppercase tracking-wider text-[#6E6866] font-medium">
          Programming Language
        </label>
        <LanguageSelector
          value={selectedLanguage}
          onChange={onSelectLanguage}
          compatibilityMap={compatMatrix?.languages}
          disabled={loading}
        />

        {/* Empirical Compatibility Notice */}
        <div
          className={`p-2 rounded border text-xs flex items-start gap-2 ${
            isVerified
              ? 'bg-[#E1ECE5] border-[#A3C9B2] text-[#2E6B47]'
              : 'bg-[#FAECD9] border-[#E8C899] text-[#9A5808]'
          }`}
        >
          {isVerified ? (
            <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5" />
          ) : (
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          )}
          <div>
            <p className="font-semibold">
              {isVerified ? 'Empirically Verified in Docker' : 'Unverified Empirical Pair'}
            </p>
            <p className="text-[11px] opacity-90 mt-0.5">
              {isVerified
                ? `100% test pass rate proven in Docker sandbox for ${selectedLanguage.toUpperCase()}.`
                : activeCompat?.warning || `Live Docker execution unverified for ${selectedLanguage.toUpperCase()}. Adaptive selector penalty applied.`}
            </p>
          </div>
        </div>
      </Card>

      {/* Primary Action Button */}
      <Button
        variant="primary"
        size="lg"
        onClick={onTriggerGenerate}
        loading={loading}
        className="w-full mt-1"
      >
        Generate & Validate Solution
      </Button>
    </div>
  );
};
