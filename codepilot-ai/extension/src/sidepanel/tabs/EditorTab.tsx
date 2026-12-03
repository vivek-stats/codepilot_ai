import React, { useState, useEffect, useMemo, useCallback } from 'react';
import {
  FileCode,
  Copy,
  Check,
  AlertTriangle,
  ArrowDownToLine,
  RefreshCw,
  ShieldCheck,
  ShieldAlert,
  GitCompare,
  Edit3,
  CheckCircle2,
} from 'lucide-react';
import {
  Run,
  SupportedLanguage,
  LeetCodeDetectedProblem,
  EditorState,
  InsertCodeResponse,
  ReadEditorContentResponse,
} from '../../api/types';
import { Badge } from '../../components/Badge';
import { Button } from '../../components/Button';
import { Card } from '../../components/Card';
import { computeLineDiff, hashContent } from '../../utils/diff';

export interface EditorTabProps {
  activeRun: Run | null;
  selectedLanguage: SupportedLanguage;
  detectedProblem: LeetCodeDetectedProblem | null;
  onSelectLanguage?: (lang: SupportedLanguage) => void;
  onOpenSettings?: () => void;
}

export const EditorTab: React.FC<EditorTabProps> = ({
  activeRun,
  selectedLanguage,
  detectedProblem,
  onSelectLanguage,
}) => {
  // Editor State
  const [editorState, setEditorState] = useState<EditorState | null>(null);
  const [editorContent, setEditorContent] = useState<string>('');
  const [contentHash, setContentHash] = useState<string>('');
  const [isEditorEmpty, setIsEditorEmpty] = useState<boolean>(true);
  const [readingEditor, setReadingEditor] = useState<boolean>(false);
  const [readError, setReadError] = useState<string | null>(null);

  // Manual fallback state
  const [manualFallbackActive, setManualFallbackActive] = useState<boolean>(false);
  const [manualCodeInput, setManualCodeInput] = useState<string>('');

  // Insertion & Confirmation State
  const [showReplaceConfirm, setShowReplaceConfirm] = useState<boolean>(false);
  const [inserting, setInserting] = useState<boolean>(false);
  const [insertSuccess, setInsertSuccess] = useState<string | null>(null);
  const [insertError, setInsertError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);

  // Active solution for selected language
  const solution = activeRun?.solutions?.[selectedLanguage];
  const solutionCode = solution?.code || '';

  // Language synchronization checks
  const editorLanguage = editorState?.language || detectedProblem?.language;
  const isLanguageMatch = Boolean(editorLanguage && editorLanguage === selectedLanguage);
  const isBackendLangMatch = Boolean(activeRun?.target_language ? activeRun.target_language === selectedLanguage : true);
  const isDockerValMatch = Boolean(activeRun?.validation_result?.languages?.[selectedLanguage]);

  const allLanguagesSynchronized = Boolean(
    isLanguageMatch && isBackendLangMatch && isDockerValMatch
  );

  // Validation details
  const valResult = activeRun?.validation_result?.languages?.[selectedLanguage];
  const isDockerPassed = valResult?.status === 'passed';
  const testsPassed = valResult?.tests_passed ?? 0;
  const testsTotal = valResult?.tests_total ?? 0;
  const repairAttempts = activeRun?.solutions?.[selectedLanguage]?.repair_attempts ?? activeRun?.repair_attempts ?? 0;

  // 1. Fetch Editor State & Content (User Authorized)
  const fetchEditorContent = useCallback(async () => {
    setReadingEditor(true);
    setReadError(null);
    setInsertError(null);
    setShowReplaceConfirm(false);

    if (manualFallbackActive) {
      setEditorContent(manualCodeInput);
      const hash = hashContent(manualCodeInput);
      setContentHash(hash);
      setIsEditorEmpty(manualCodeInput.trim().length === 0);
      setReadingEditor(false);
      return;
    }

    if (typeof chrome === 'undefined' || !chrome.tabs) {
      setReadError('Chrome Tabs API not available in this environment.');
      setReadingEditor(false);
      return;
    }

    try {
      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const activeTab = tabs[0];
        if (!activeTab?.id) {
          setReadError('No active tab found.');
          setReadingEditor(false);
          return;
        }

        chrome.tabs.sendMessage(
          activeTab.id,
          { type: 'READ_EDITOR_CONTENT' },
          (response: ReadEditorContentResponse) => {
            if (chrome.runtime?.lastError) {
              setReadError('Could not reach LeetCode page. Ensure problem page is active.');
              setReadingEditor(false);
              return;
            }

            if (response && response.success) {
              setEditorContent(response.content || '');
              setContentHash(response.contentHash || hashContent(response.content || ''));
              setIsEditorEmpty(response.isEmpty ?? (response.content || '').trim().length === 0);
              setEditorState({
                available: true,
                language: response.language,
                problemSlug: response.problemSlug,
                editorId: response.editorId,
                isCleanEmpty: response.isEmpty,
                contentHash: response.contentHash,
                lineCount: response.lineCount,
                detectionMode: 'monaco',
                lastUpdated: new Date().toISOString(),
              });
            } else {
              setReadError(response?.error || 'Failed to read editor content.');
            }
            setReadingEditor(false);
          }
        );
      });
    } catch (err: any) {
      setReadError(err?.message || 'Error communicating with editor.');
      setReadingEditor(false);
    }
  }, [manualFallbackActive, manualCodeInput]);

  // Initial read when tab mounts or problem changes
  useEffect(() => {
    fetchEditorContent();
  }, [fetchEditorContent, detectedProblem?.slug]);

  // Compute Diff
  const diffSummary = useMemo(() => {
    const currentCode = manualFallbackActive ? manualCodeInput : editorContent;
    return computeLineDiff(currentCode, solutionCode);
  }, [editorContent, solutionCode, manualFallbackActive, manualCodeInput]);

  // 2. Copy Code Handler
  const handleCopyCode = () => {
    if (!solutionCode) return;
    navigator.clipboard.writeText(solutionCode);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // 3. Insert Code Handler (with strict pre-flight safety)
  const executeInsert = async (allowReplace: boolean) => {
    if (!solutionCode) return;
    setInserting(true);
    setInsertError(null);
    setInsertSuccess(null);

    // Language Mismatch Block
    if (editorLanguage && editorLanguage !== selectedLanguage) {
      setInsertError(
        `Safety Block: Cannot insert ${selectedLanguage.toUpperCase()} code into editor set to ${editorLanguage.toUpperCase()}. Switch editor language first.`
      );
      setInserting(false);
      setShowReplaceConfirm(false);
      return;
    }

    if (typeof chrome === 'undefined' || !chrome.tabs) {
      setInsertError('Chrome Tabs API unavailable.');
      setInserting(false);
      return;
    }

    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const activeTab = tabs[0];
      if (!activeTab?.id) {
        setInsertError('No active tab found.');
        setInserting(false);
        return;
      }

      chrome.tabs.sendMessage(
        activeTab.id,
        {
          type: 'INSERT_CODE_TO_EDITOR',
          payload: {
            code: solutionCode,
            language: selectedLanguage,
            expectedSlug: detectedProblem?.slug,
            expectedContentHash: contentHash,
            allowReplace,
            editorId: editorState?.editorId,
          },
        },
        (res: InsertCodeResponse) => {
          setInserting(false);
          if (chrome.runtime?.lastError) {
            setInsertError('Failed to communicate with LeetCode editor.');
            return;
          }

          if (res?.success) {
            setInsertSuccess(res.message || 'Code inserted successfully into editor.');
            setShowReplaceConfirm(false);
            if (res.newContentHash) {
              setContentHash(res.newContentHash);
              setEditorContent(solutionCode);
              setIsEditorEmpty(false);
            }
            setTimeout(() => setInsertSuccess(null), 4000);
          } else if (res?.error === 'CONTENT_CHANGED') {
            // Content changed in LeetCode between diff generation and confirmation!
            setInsertError(res.message);
            setShowReplaceConfirm(false);
            if (res.currentContent !== undefined) {
              setEditorContent(res.currentContent);
              setContentHash(res.newContentHash || hashContent(res.currentContent));
              setIsEditorEmpty(res.currentContent.trim().length === 0);
            } else {
              fetchEditorContent();
            }
          } else if (res?.error === 'REPLACEMENT_NOT_CONFIRMED') {
            setShowReplaceConfirm(true);
          } else {
            setInsertError(res?.message || 'Insertion failed.');
            setShowReplaceConfirm(false);
          }
        }
      );
    });
  };

  const handleInsertClick = () => {
    // If editor has existing code, prompt for replacement confirmation
    if (!isEditorEmpty && !showReplaceConfirm) {
      setShowReplaceConfirm(true);
      return;
    }
    executeInsert(false);
  };

  const handleConfirmReplace = () => {
    executeInsert(true);
  };

  const handleCancelReplace = () => {
    setShowReplaceConfirm(false);
    setInsertError(null);
  };

  return (
    <div className="flex flex-col gap-3 pb-4">
      {/* ---------------- 1. STATUS & SYNCHRONIZATION HEADER ---------------- */}
      <Card className="flex flex-col gap-2 border border-[#C1BBB9]">
        <div className="flex items-center justify-between pb-1.5 border-b border-[#C1BBB9]">
          <div className="flex items-center gap-1.5">
            <FileCode className="w-4 h-4 text-black" />
            <span className="font-semibold text-xs text-black">LeetCode Monaco Workspace</span>
          </div>

          <div className="flex items-center gap-1">
            {manualFallbackActive ? (
              <Badge variant="warning">MANUAL INPUT</Badge>
            ) : editorState?.available ? (
              <Badge variant="success">MONACO ACTIVE</Badge>
            ) : (
              <Badge variant="warning">DETECTING...</Badge>
            )}
          </div>
        </div>

        {/* 4-Way Language Synchronization Grid */}
        <div className="p-2 rounded bg-[#EAE2E0] flex flex-col gap-1.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-[10px] uppercase font-bold text-[#6E6866] tracking-wider">
              Language Synchronization
            </span>
            {allLanguagesSynchronized ? (
              <span className="text-[10px] font-semibold text-[#2E6B47] flex items-center gap-1">
                <Check className="w-3 h-3" /> Synchronized ({selectedLanguage.toUpperCase()})
              </span>
            ) : (
              <span className="text-[10px] font-semibold text-[#A6342E] flex items-center gap-1">
                <AlertTriangle className="w-3 h-3" /> Synchronization Block
              </span>
            )}
          </div>

          <div className="grid grid-cols-2 gap-1.5 text-[11px] pt-1">
            <div className="flex items-center justify-between p-1 rounded bg-[#F2EBEA]">
              <span className="text-[#6E6866]">LeetCode Editor:</span>
              <span className={`font-mono font-bold ${isLanguageMatch ? 'text-black' : 'text-[#A6342E]'}`}>
                {editorLanguage?.toUpperCase() || 'UNKNOWN'}
              </span>
            </div>

            <div className="flex items-center justify-between p-1 rounded bg-[#F2EBEA]">
              <span className="text-[#6E6866]">Extension View:</span>
              <span className="font-mono font-bold text-black">
                {selectedLanguage.toUpperCase()}
              </span>
            </div>

            <div className="flex items-center justify-between p-1 rounded bg-[#F2EBEA]">
              <span className="text-[#6E6866]">AI Solution:</span>
              <span className={`font-mono font-bold ${solution ? 'text-[#2E6B47]' : 'text-[#6E6866]'}`}>
                {solution ? selectedLanguage.toUpperCase() : 'NONE'}
              </span>
            </div>

            <div className="flex items-center justify-between p-1 rounded bg-[#F2EBEA]">
              <span className="text-[#6E6866]">Docker Sandbox:</span>
              <span className={`font-mono font-bold ${isDockerPassed ? 'text-[#2E6B47]' : 'text-[#A6342E]'}`}>
                {valResult?.status?.toUpperCase() || 'NOT RUN'}
              </span>
            </div>
          </div>

          {/* Quick sync button if mismatch */}
          {!isLanguageMatch && editorLanguage && onSelectLanguage && (
            <div className="pt-1 flex items-center justify-between border-t border-[#C1BBB9]">
              <span className="text-[10px] text-[#A6342E]">
                Editor is set to {editorLanguage.toUpperCase()}. Insertion is blocked.
              </span>
              <button
                type="button"
                onClick={() => onSelectLanguage(editorLanguage)}
                className="text-[10px] font-semibold text-black bg-white px-2 py-0.5 rounded border border-[#C1BBB9] hover:bg-[#F2EBEA]"
              >
                Switch to {editorLanguage.toUpperCase()}
              </button>
            </div>
          )}
        </div>
      </Card>

      {/* ---------------- 2. VALIDATION INTEGRATION CARD ---------------- */}
      <Card className="flex flex-col gap-2 border border-[#C1BBB9]">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            {isDockerPassed ? (
              <ShieldCheck className="w-4 h-4 text-[#2E6B47]" />
            ) : (
              <ShieldAlert className="w-4 h-4 text-[#A6342E]" />
            )}
            <span className="text-xs font-bold text-black">Local Docker Validation</span>
          </div>

          <Badge variant={isDockerPassed ? 'success' : 'error'}>
            {valResult?.status?.toUpperCase() || 'NOT VALIDATED'}
          </Badge>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center text-xs py-1 bg-[#EAE2E0] rounded">
          <div className="flex flex-col">
            <span className="text-[10px] text-[#6E6866]">Tests Passed</span>
            <span className="font-bold text-black">{testsPassed} / {testsTotal}</span>
          </div>
          <div className="flex flex-col">
            <span className="text-[10px] text-[#6E6866]">Repairs</span>
            <span className="font-bold text-black">{repairAttempts} attempts</span>
          </div>
          <div className="flex flex-col">
            <span className="text-[10px] text-[#6E6866]">Language</span>
            <span className="font-bold font-mono text-black">{selectedLanguage.toUpperCase()}</span>
          </div>
        </div>

        {activeRun?.id && (
          <div className="text-[10px] text-[#6E6866] truncate">
            Run ID: <code className="font-mono text-black">{activeRun.id}</code>
          </div>
        )}

        {/* Safety Disclaimer */}
        <div className="p-2 bg-[#F2EBEA] rounded border border-[#C1BBB9] text-[10px] text-[#6E6866] flex items-start gap-1.5">
          <AlertTriangle className="w-3.5 h-3.5 text-[#9A5808] shrink-0 mt-0.5" />
          <span>
            <strong>Air-Gapped Local Verification:</strong> Docker PASS confirms solution correctness in sandbox test harness. It does not equate to LeetCode platform acceptance.
          </span>
        </div>
      </Card>

      {/* ---------------- 3. EDITOR INSPECTION & CONTROLS BAR ---------------- */}
      <div className="flex items-center justify-between px-1">
        <div className="flex items-center gap-2 text-xs">
          <span className="font-semibold text-black">Diff View</span>
          <span className="text-[10px] text-[#6E6866]">
            {isEditorEmpty ? '(Editor is currently empty)' : `(${diffSummary.lines.length} lines compared)`}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={fetchEditorContent}
            disabled={readingEditor}
            title="Refresh code from LeetCode editor"
            className="flex items-center gap-1 text-[11px] font-medium text-black bg-[#EAE2E0] hover:bg-[#DFD7D5] border border-[#C1BBB9] px-2 py-1 rounded transition"
          >
            <RefreshCw className={`w-3 h-3 ${readingEditor ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            type="button"
            onClick={() => setManualFallbackActive(!manualFallbackActive)}
            title="Toggle manual code comparison fallback"
            className={`flex items-center gap-1 text-[11px] font-medium px-2 py-1 rounded border transition ${
              manualFallbackActive
                ? 'bg-black text-white border-black'
                : 'bg-[#EAE2E0] text-black border-[#C1BBB9] hover:bg-[#DFD7D5]'
            }`}
          >
            <Edit3 className="w-3 h-3" />
            <span>Manual Fallback</span>
          </button>
        </div>
      </div>

      {readError && (
        <div className="p-2 bg-[#FBE6E5] border border-[#E8A8A5] rounded text-xs text-[#A6342E]">
          {readError}
        </div>
      )}

      {manualFallbackActive && (
        <Card className="flex flex-col gap-1.5 bg-[#FFFDFB] border border-[#C1BBB9]">
          <label className="text-[11px] font-semibold text-black">
            Manual Editor Code Fallback (Paste Current LeetCode Code):
          </label>
          <textarea
            value={manualCodeInput}
            onChange={(e) => setManualCodeInput(e.target.value)}
            placeholder="Paste your current LeetCode editor code here to compare..."
            rows={5}
            className="w-full text-xs font-mono p-2 border border-[#C1BBB9] rounded bg-[#F9F6F5] text-black focus:outline-none focus:ring-1 focus:ring-black"
          />
        </Card>
      )}

      {/* ---------------- 4. SIDE-BY-SIDE DIFF COMPARISON ---------------- */}
      <Card className="flex flex-col gap-2 p-0 overflow-hidden border border-[#C1BBB9]">
        {/* Diff Metrics Bar */}
        <div className="flex items-center justify-between px-3 py-1.5 bg-[#EAE2E0] border-b border-[#C1BBB9] text-xs">
          <div className="flex items-center gap-2">
            <GitCompare className="w-3.5 h-3.5 text-[#6E6866]" />
            <span className="font-semibold text-black">Side-by-Side Comparison</span>
          </div>

          <div className="flex items-center gap-2 text-[10px] font-mono">
            <span className="text-[#2E6B47] bg-[#E1ECE5] px-1.5 py-0.5 rounded font-semibold">
              +{diffSummary.addedCount} added
            </span>
            <span className="text-[#A6342E] bg-[#FBE6E5] px-1.5 py-0.5 rounded font-semibold">
              -{diffSummary.removedCount} removed
            </span>
            <span className="text-[#9A5808] bg-[#FFF8E6] px-1.5 py-0.5 rounded font-semibold">
              ~{diffSummary.modifiedCount} modified
            </span>
          </div>
        </div>

        {/* Diff Table Header */}
        <div className="grid grid-cols-2 bg-[#E5DDD9] text-[10px] font-semibold text-[#6E6866] border-b border-[#C1BBB9]">
          <div className="px-3 py-1 border-r border-[#C1BBB9]">
            CURRENT LEETCODE EDITOR
          </div>
          <div className="px-3 py-1">
            CODEPILOT AI SOLUTION ({selectedLanguage.toUpperCase()})
          </div>
        </div>

        {/* Diff Body */}
        <div className="max-h-[340px] overflow-y-auto text-xs font-mono bg-white">
          {diffSummary.lines.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#6E6866]">
              No code to compare. Generate a solution to inspect differences.
            </div>
          ) : (
            diffSummary.lines.map((line, idx) => {
              if (line.type === 'added') {
                return (
                  <div key={idx} className="grid grid-cols-2 border-b border-[#F0EBE9] bg-[#EAF5EE]">
                    <div className="px-2 py-0.5 text-[#C1BBB9] select-none border-r border-[#C1BBB9] bg-[#F9F6F5]">
                      &nbsp;
                    </div>
                    <div className="px-2 py-0.5 text-[#2E6B47] flex items-start gap-1">
                      <span className="text-[10px] text-[#2E6B47] select-none w-6 shrink-0">{line.newLineNumber}</span>
                      <span className="font-bold select-none text-[10px]">+</span>
                      <span className="break-all whitespace-pre-wrap">{line.newContent}</span>
                    </div>
                  </div>
                );
              }

              if (line.type === 'removed') {
                return (
                  <div key={idx} className="grid grid-cols-2 border-b border-[#F0EBE9] bg-[#FDF0EE]">
                    <div className="px-2 py-0.5 text-[#A6342E] flex items-start gap-1 border-r border-[#C1BBB9]">
                      <span className="text-[10px] text-[#A6342E] select-none w-6 shrink-0">{line.oldLineNumber}</span>
                      <span className="font-bold select-none text-[10px]">-</span>
                      <span className="break-all whitespace-pre-wrap line-through opacity-75">{line.oldContent}</span>
                    </div>
                    <div className="px-2 py-0.5 text-[#C1BBB9] select-none bg-[#F9F6F5]">
                      &nbsp;
                    </div>
                  </div>
                );
              }

              if (line.type === 'modified') {
                return (
                  <div key={idx} className="grid grid-cols-2 border-b border-[#F0EBE9] bg-[#FFFBF0]">
                    <div className="px-2 py-0.5 text-[#A6342E] flex items-start gap-1 border-r border-[#C1BBB9] bg-[#FDF0EE]">
                      <span className="text-[10px] text-[#A6342E] select-none w-6 shrink-0">{line.oldLineNumber}</span>
                      <span className="font-bold select-none text-[10px]">-</span>
                      <span className="break-all whitespace-pre-wrap line-through opacity-75">{line.oldContent}</span>
                    </div>
                    <div className="px-2 py-0.5 text-[#2E6B47] flex items-start gap-1 bg-[#EAF5EE]">
                      <span className="text-[10px] text-[#2E6B47] select-none w-6 shrink-0">{line.newLineNumber}</span>
                      <span className="font-bold select-none text-[10px]">+</span>
                      <span className="break-all whitespace-pre-wrap">{line.newContent}</span>
                    </div>
                  </div>
                );
              }

              // Unchanged
              return (
                <div key={idx} className="grid grid-cols-2 border-b border-[#F0EBE9] hover:bg-[#F9F6F5]">
                  <div className="px-2 py-0.5 text-[#6E6866] flex items-start gap-1 border-r border-[#C1BBB9]">
                    <span className="text-[10px] text-[#A8A2A0] select-none w-6 shrink-0">{line.oldLineNumber}</span>
                    <span className="select-none text-[10px]">&nbsp;</span>
                    <span className="break-all whitespace-pre-wrap">{line.oldContent}</span>
                  </div>
                  <div className="px-2 py-0.5 text-[#2C2C2C] flex items-start gap-1">
                    <span className="text-[10px] text-[#A8A2A0] select-none w-6 shrink-0">{line.newLineNumber}</span>
                    <span className="select-none text-[10px]">&nbsp;</span>
                    <span className="break-all whitespace-pre-wrap">{line.newContent}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </Card>

      {/* ---------------- 5. CONFIRMATION & INSERTION CONTROLS ---------------- */}
      {insertSuccess && (
        <div className="p-2.5 bg-[#E1ECE5] border border-[#A3C9B2] rounded text-xs text-[#2E6B47] flex items-center gap-1.5 font-medium">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{insertSuccess}</span>
        </div>
      )}

      {insertError && (
        <div className="p-2.5 bg-[#FBE6E5] border border-[#E8A8A5] rounded text-xs text-[#A6342E] flex items-start gap-1.5">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{insertError}</span>
        </div>
      )}

      {/* Non-empty Editor Replacement Confirmation Guard */}
      {showReplaceConfirm ? (
        <Card className="flex flex-col gap-2.5 bg-[#F8E7E5] border border-[#E0A8A2] p-3">
          <div className="flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-[#A6342E] shrink-0 mt-0.5" />
            <div>
              <h4 className="text-xs font-bold text-[#A6342E]">
                Confirm Overwrite of Existing Code?
              </h4>
              <p className="text-[11px] text-[#2C2C2C] mt-0.5">
                The LeetCode editor currently contains existing code. Overwriting will replace it with the AI solution.
              </p>
            </div>
          </div>

          <div className="flex gap-2 pt-1">
            <Button
              variant="danger"
              size="sm"
              onClick={handleConfirmReplace}
              loading={inserting}
              className="flex-1"
            >
              Confirm & Replace
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleCancelReplace}
              disabled={inserting}
            >
              Cancel
            </Button>
          </div>
        </Card>
      ) : (
        <div className="flex gap-2 pt-1">
          {/* Copy Solution Button */}
          <Button
            variant="secondary"
            size="md"
            onClick={handleCopyCode}
            disabled={!solutionCode}
            className="flex-1 flex items-center justify-center gap-1.5"
          >
            {copied ? <Check className="w-4 h-4 text-[#2E6B47]" /> : <Copy className="w-4 h-4" />}
            <span>{copied ? 'Copied!' : 'Copy Code'}</span>
          </Button>

          {/* Insert Solution Button */}
          <Button
            variant="primary"
            size="md"
            onClick={handleInsertClick}
            loading={inserting}
            disabled={!solutionCode || !isLanguageMatch}
            className="flex-1 flex items-center justify-center gap-1.5"
          >
            <ArrowDownToLine className="w-4 h-4" />
            <span>
              {!isLanguageMatch
                ? 'Blocked (Lang Mismatch)'
                : isEditorEmpty
                ? 'Insert into Editor'
                : 'Replace Editor Code'}
            </span>
          </Button>
        </div>
      )}
    </div>
  );
};
