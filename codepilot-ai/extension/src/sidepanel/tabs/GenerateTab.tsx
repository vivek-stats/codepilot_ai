import React, { useState } from 'react';
import { Copy, Check, Cpu, Clock, Layers, Sparkles, AlertTriangle, ArrowDownToLine, GitCompare } from 'lucide-react';
import { Run, SupportedLanguage } from '../../api/types';
import { Badge } from '../../components/Badge';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';

export interface GenerateTabProps {
  activeRun: Run | null;
  selectedLanguage: SupportedLanguage;
  detectedLanguage?: SupportedLanguage;
  onSelectLanguage?: (lang: SupportedLanguage) => void;
  onTriggerGenerate: () => void;
  onOpenEditor?: () => void;
  loading: boolean;
}

const SUPPORTED_LANGUAGES: SupportedLanguage[] = ['python', 'java', 'cpp', 'typescript'];

export const GenerateTab: React.FC<GenerateTabProps> = ({
  activeRun,
  selectedLanguage,
  detectedLanguage,
  onSelectLanguage,
  onTriggerGenerate,
  onOpenEditor,
  loading,
}) => {
  const [copied, setCopied] = useState<boolean>(false);
  const [insertStatus, setInsertStatus] = useState<string | null>(null);
  const [copyWarning, setCopyWarning] = useState<string | null>(null);

  const solution = activeRun?.solutions?.[selectedLanguage];
  const provenance = activeRun?.generation_provenance;
  const isMismatch = Boolean(detectedLanguage && detectedLanguage !== selectedLanguage);

  const handleInsert = () => {
    if (!solution?.code) return;
    if (isMismatch && detectedLanguage) {
      setCopyWarning(
        `Safety Block: Cannot insert ${selectedLanguage.toUpperCase()} code into editor set to ${detectedLanguage.toUpperCase()}! Switch the editor language first.`
      );
      setTimeout(() => setCopyWarning(null), 5000);
      return;
    }

    if (typeof chrome !== 'undefined' && chrome.tabs) {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const activeTab = tabs[0];
        if (activeTab?.id) {
          chrome.tabs.sendMessage(
            activeTab.id,
            {
              type: 'INSERT_CODE_TO_EDITOR',
              payload: { code: solution.code, language: selectedLanguage },
            },
            (response) => {
              if (response?.success) {
                setInsertStatus('Inserted!');
                setTimeout(() => setInsertStatus(null), 2500);
              } else if (response?.error === 'LANGUAGE_MISMATCH') {
                setCopyWarning(response.message);
                setTimeout(() => setCopyWarning(null), 5000);
              }
            }
          );
        }
      });
    }
  };

  const handleCopy = () => {
    if (solution?.code) {
      navigator.clipboard.writeText(solution.code);
      setCopied(true);
      if (isMismatch && detectedLanguage) {
        setCopyWarning(`Copied ${selectedLanguage.toUpperCase()} code! Note: LeetCode editor is currently set to ${detectedLanguage.toUpperCase()}.`);
        setTimeout(() => setCopyWarning(null), 5000);
      }
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="flex flex-col gap-3">
      {/* Language Mismatch Warning Banner */}
      {isMismatch && detectedLanguage && (
        <div className="p-2.5 bg-[#FFF8E6] border border-[#F3C465] rounded text-xs text-[#8A5B00] flex flex-col gap-1.5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="font-semibold flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-[#8A5B00]" />
              <span>Language Mismatch Detected</span>
            </span>
            {onSelectLanguage && (
              <button
                onClick={() => onSelectLanguage(detectedLanguage)}
                className="px-2 py-0.5 bg-[#8A5B00] text-white rounded text-[10px] font-semibold hover:opacity-90 transition-opacity"
              >
                Switch to {detectedLanguage.toUpperCase()}
              </button>
            )}
          </div>
          <p className="text-[11px] leading-relaxed">
            The active LeetCode editor displays <strong>{detectedLanguage.toUpperCase()}</strong>, but you are viewing/copying <strong>{selectedLanguage.toUpperCase()}</strong>.
            Do not paste different-language code into the editor.
          </p>
        </div>
      )}

      {/* Copy Warning Notification */}
      {copyWarning && (
        <div className="p-2 bg-[#FDF2F2] border border-[#F5C2C0] rounded text-xs text-[#A6342E] flex items-center gap-1.5">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>{copyWarning}</span>
        </div>
      )}

      {/* Language Switcher Bar */}
      {activeRun?.solutions && Object.keys(activeRun.solutions).length > 0 && onSelectLanguage && (
        <div className="flex items-center gap-1 bg-[#EAE2E0] p-1 rounded border border-[#C1BBB9]">
          {SUPPORTED_LANGUAGES.map((lang) => {
            const hasCode = Boolean(activeRun.solutions?.[lang]?.code);
            const isSelected = selectedLanguage === lang;
            const isEditorLang = detectedLanguage === lang;
            return (
              <button
                key={lang}
                onClick={() => onSelectLanguage(lang)}
                disabled={!hasCode}
                className={`flex-1 py-1 px-1.5 rounded text-[11px] font-medium uppercase tracking-wider transition-colors flex items-center justify-center gap-1 ${
                  isSelected
                    ? 'bg-white text-black shadow-sm font-bold'
                    : hasCode
                    ? 'text-[#6E6866] hover:text-black hover:bg-[#DDD4D2]'
                    : 'text-[#B0ABA9] cursor-not-allowed'
                }`}
              >
                <span>{lang}</span>
                {isEditorLang && (
                  <span className="w-1.5 h-1.5 rounded-full bg-[#2E6B47]" title="Active in LeetCode Editor" />
                )}
              </button>
            );
          })}
        </div>
      )}

      {/* Generation Status & Model Info */}
      <Card className="flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Cpu className="w-3.5 h-3.5 text-black" />
            <span className="text-xs font-semibold">Ollama Local LLM</span>
          </div>
          <Badge variant="outline" size="sm">
            {provenance?.model || 'qwen2.5-coder:3b'}
          </Badge>
        </div>

        {solution && (
          <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[#C1BBB9] text-xs">
            <div className="flex items-center gap-1.5 text-[#2C2C2C]">
              <Clock className="w-3 h-3 text-[#6E6866]" />
              <span>Time: <strong>{solution.time_complexity || 'O(n)'}</strong></span>
            </div>
            <div className="flex items-center gap-1.5 text-[#2C2C2C]">
              <Layers className="w-3 h-3 text-[#6E6866]" />
              <span>Space: <strong>{solution.space_complexity || 'O(1)'}</strong></span>
            </div>
          </div>
        )}

        {solution?.approach && (
          <p className="text-xs text-[#2C2C2C] bg-[#F2EBEA] p-2 rounded border border-[#C1BBB9]">
            <strong>Approach:</strong> {solution.approach}
          </p>
        )}
      </Card>

      {/* Code Viewer */}
      {solution?.code ? (
        <Card className="flex flex-col gap-2 p-0 overflow-hidden">
          <div className="flex items-center justify-between px-3 py-2 bg-[#E2D9D7] border-b border-[#C1BBB9]">
            <div className="flex items-center gap-1.5">
              <span className="text-xs font-mono font-bold capitalize">
                {selectedLanguage} Implementation
              </span>
              {detectedLanguage === selectedLanguage && (
                <span className="text-[9px] bg-[#2E6B47] text-white px-1 py-0.2 rounded font-medium">
                  Matches Editor
                </span>
              )}
            </div>
            <div className="flex items-center gap-1.5">
              <button
                onClick={handleInsert}
                disabled={Boolean(isMismatch && detectedLanguage)}
                className={`flex items-center gap-1 text-xs py-0.5 px-1.5 rounded transition-colors ${
                  isMismatch && detectedLanguage
                    ? 'text-[#8E8886] cursor-not-allowed opacity-60'
                    : 'text-[#2C2C2C] hover:text-black hover:bg-[#DDD4D2]'
                }`}
                title={
                  isMismatch && detectedLanguage
                    ? `Safety Guard: Editor set to ${detectedLanguage.toUpperCase()}. Switch language to insert.`
                    : 'Insert solution into LeetCode editor'
                }
              >
                {insertStatus ? (
                  <>
                    <Check className="w-3 h-3 text-[#2E6B47]" />
                    <span>{insertStatus}</span>
                  </>
                ) : (
                  <>
                    <ArrowDownToLine className="w-3 h-3" />
                    <span>Insert to Editor</span>
                  </>
                )}
              </button>
              <button
                onClick={handleCopy}
                className="flex items-center gap-1 text-xs text-[#2C2C2C] hover:text-black py-0.5 px-1.5 rounded hover:bg-[#DDD4D2] transition-colors"
              >
                {copied ? (
                  <>
                    <Check className="w-3 h-3 text-[#2E6B47]" />
                    <span>Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3 h-3" />
                    <span>Copy Code</span>
                  </>
                )}
              </button>
            </div>
          </div>

          <pre className="p-3 text-xs font-mono overflow-x-auto bg-[#F5EFEB] text-black max-h-[320px] select-text">
            <code>{solution.code}</code>
          </pre>

          {onOpenEditor && (
            <div className="px-3 py-2 bg-[#EAE2E0] border-t border-[#C1BBB9] flex items-center justify-between">
              <span className="text-[11px] text-[#6E6866]">Inspect side-by-side diff with LeetCode editor</span>
              <Button
                variant="secondary"
                size="sm"
                onClick={onOpenEditor}
                className="flex items-center gap-1 text-[11px]"
              >
                <GitCompare className="w-3 h-3" />
                <span>Compare with Editor</span>
              </Button>
            </div>
          )}
        </Card>
      ) : (
        <Card className="flex flex-col items-center justify-center p-8 text-center gap-2">
          <Sparkles className="w-6 h-6 text-[#6E6866]" />
          <p className="text-xs font-medium text-black">No {selectedLanguage} solution generated yet</p>
          <p className="text-[11px] text-[#6E6866] max-w-[240px]">
            Trigger AI code generation to formulate optimal algorithmic code using local Ollama model.
          </p>
          <Button
            variant="primary"
            size="sm"
            onClick={onTriggerGenerate}
            loading={loading}
            className="mt-2"
          >
            Generate Now
          </Button>
        </Card>
      )}

      {/* Action Footer */}
      {solution?.code && (
        <Button
          variant="secondary"
          size="md"
          onClick={onTriggerGenerate}
          loading={loading}
          className="w-full"
        >
          Regenerate Solution
        </Button>
      )}
    </div>
  );
};
