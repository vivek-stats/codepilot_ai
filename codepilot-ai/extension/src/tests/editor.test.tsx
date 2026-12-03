import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import {
  detectLanguageFromDom,
  readMonacoEditorContent,
  safeInsertCodeToEditor,
  detectProblemFromDom,
} from '../content/detector';
import { computeLineDiff, hashContent } from '../utils/diff';
import { EditorTab } from '../sidepanel/tabs/EditorTab';
import { Run, LeetCodeDetectedProblem } from '../api/types';

describe('Stage 13B: Intelligent LeetCode Editor Integration', () => {
  beforeEach(() => {
    document.body.innerHTML = '';
    delete (window as any).monaco;
    vi.clearAllMocks();
  });

  afterEach(() => {
    document.body.innerHTML = '';
  });

  // -------------------------------------------------------------
  // 1. Language Detection: Python, Java, C++, TypeScript
  // -------------------------------------------------------------
  describe('Language Detection', () => {
    it('detects Python from Monaco container attribute and dropdown buttons', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="python">
          <div class="view-lines">
            <div class="view-line"><span>def twoSum(): pass</span></div>
          </div>
        </div>
      `;
      expect(detectLanguageFromDom(document)).toBe('python');
    });

    it('detects Java from button text', () => {
      document.body.innerHTML = `
        <button data-cy="lang-select">Java</button>
        <div class="monaco-editor">
          <div class="view-lines">
            <div class="view-line"><span>class Solution {}</span></div>
          </div>
        </div>
      `;
      expect(detectLanguageFromDom(document)).toBe('java');
    });

    it('detects C++ from dropdown button and mode id', () => {
      document.body.innerHTML = `
        <div class="select-language">
          <button>C++</button>
        </div>
      `;
      expect(detectLanguageFromDom(document)).toBe('cpp');
    });

    it('detects TypeScript from localStorage or button', () => {
      document.body.innerHTML = `
        <button id="headlessui-listbox-button-1">TypeScript</button>
      `;
      expect(detectLanguageFromDom(document)).toBe('typescript');
    });
  });

  // -------------------------------------------------------------
  // 2. Editor Recreation & Content Reading
  // -------------------------------------------------------------
  describe('Editor Recreation & Content Inspection', () => {
    it('reads editor content from DOM view-lines when monaco API is not directly attached', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-keybinding-context="editor-101">
          <div class="view-lines">
            <div class="view-line"><span>// My current draft</span></div>
            <div class="view-line"><span>function solve() { return true; }</span></div>
          </div>
        </div>
      `;
      const result = readMonacoEditorContent(document);
      expect(result.isEmpty).toBe(false);
      expect(result.lineCount).toBe(2);
      expect(result.content).toContain('// My current draft');
      expect(result.content).toContain('function solve()');
      expect(result.detectionMode).toBe('dom');
    });

    it('detects editor recreation when editor DOM node is replaced', () => {
      document.body.innerHTML = `
        <div id="editor-container">
          <div class="monaco-editor" data-keybinding-context="instance-A">
            <div class="view-lines"><div class="view-line"><span>line 1</span></div></div>
          </div>
        </div>
      `;
      const initial = readMonacoEditorContent(document);
      expect(initial.editorId).toBe('instance-A');

      // Simulate LeetCode recreating editor instance
      const container = document.getElementById('editor-container')!;
      container.innerHTML = `
        <div class="monaco-editor" data-keybinding-context="instance-B">
          <div class="view-lines"><div class="view-line"><span>new code</span></div></div>
        </div>
      `;
      const recreated = readMonacoEditorContent(document);
      expect(recreated.editorId).toBe('instance-B');
      expect(recreated.content).toBe('new code');
    });
  });

  // -------------------------------------------------------------
  // 3. Diff Engine: Added, Removed, Modified, and Unchanged Lines
  // -------------------------------------------------------------
  describe('Code Comparison Diff Engine', () => {
    it('accurately identifies added, removed, modified, and unchanged lines', () => {
      const oldCode = [
        'def twoSum(nums, target):',
        '    # Old slow O(n^2) approach',
        '    for i in range(len(nums)):',
        '        for j in range(i+1, len(nums)):',
        '            if nums[i] + nums[j] == target:',
        '                return [i, j]',
      ].join('\n');

      const newCode = [
        'def twoSum(nums, target):',
        '    # Fast hash map approach',
        '    lookup = {}',
        '    for i, num in enumerate(nums):',
        '        if target - num in lookup:',
        '            return [lookup[target - num], i]',
        '        lookup[num] = i',
      ].join('\n');

      const diff = computeLineDiff(oldCode, newCode);
      expect(diff.hasDifferences).toBe(true);
      expect(diff.unchangedCount).toBeGreaterThanOrEqual(1); // def twoSum(...)
      expect(diff.lines.length).toBeGreaterThan(0);
      expect(diff.addedCount + diff.modifiedCount).toBeGreaterThanOrEqual(1);
    });

    it('handles empty old code (all added lines)', () => {
      const newCode = 'line 1\nline 2\nline 3';
      const diff = computeLineDiff('', newCode);
      expect(diff.addedCount).toBe(3);
      expect(diff.removedCount).toBe(0);
      expect(diff.modifiedCount).toBe(0);
      expect(diff.lines.every((l) => l.type === 'added')).toBe(true);
    });

    it('computes consistent hashes for content equality checks', () => {
      const textA = 'class Solution:\n    pass';
      const textB = 'class Solution:\n    pass';
      const textC = 'class Solution:\n    return True';
      expect(hashContent(textA)).toBe(hashContent(textB));
      expect(hashContent(textA)).not.toBe(hashContent(textC));
    });
  });

  // -------------------------------------------------------------
  // 4. Safe Insertion: Pre-flight Verification
  // -------------------------------------------------------------
  describe('Pre-flight Safe Code Insertion', () => {
    it('inserts into an empty editor without requiring replacement confirmation', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="python">
          <div class="view-lines"></div>
        </div>
      `;

      // Mock monaco API on window
      const mockSetValue = vi.fn();
      (window as any).monaco = {
        editor: {
          getModels: () => [
            {
              getValue: () => '',
              setValue: mockSetValue,
              getLanguageId: () => 'python',
            },
          ],
        },
      };

      const result = safeInsertCodeToEditor(
        {
          code: 'print("hello")',
          language: 'python',
          expectedSlug: 'two-sum',
          allowReplace: false,
        },
        document,
        'https://leetcode.com/problems/two-sum/'
      );

      expect(result.success).toBe(true);
      expect(mockSetValue).toHaveBeenCalledWith('print("hello")');
    });

    it('rejects insertion when editor language mismatches generated language', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="java">
          <div class="view-lines"><div class="view-line"><span>public class Solution {}</span></div></div>
        </div>
      `;

      const result = safeInsertCodeToEditor(
        {
          code: 'def twoSum(): pass',
          language: 'python', // mismatch with Java editor!
          expectedSlug: 'two-sum',
          allowReplace: true,
        },
        document,
        'https://leetcode.com/problems/two-sum/'
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('LANGUAGE_MISMATCH');
      expect(result.message).toContain('Safety Block');
      expect(result.message).toContain('JAVA');
    });

    it('rejects insertion when active page slug mismatches expected problem slug', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="python">
          <div class="view-lines"><div class="view-line"><span></span></div></div>
        </div>
      `;

      const result = safeInsertCodeToEditor(
        {
          code: 'def twoSum(): pass',
          language: 'python',
          expectedSlug: 'two-sum',
          allowReplace: true,
        },
        document,
        'https://leetcode.com/problems/3sum/' // Slug mismatch!
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('SLUG_MISMATCH');
      expect(result.message).toContain('two-sum');
      expect(result.message).toContain('3sum');
    });

    it('demands explicit confirmation before replacing non-empty editor code', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="python">
          <div class="view-lines">
            <div class="view-line"><span># My valuable code draft</span></div>
            <div class="view-line"><span>x = 42</span></div>
          </div>
        </div>
      `;

      const result = safeInsertCodeToEditor(
        {
          code: 'class Solution:\n    pass',
          language: 'python',
          expectedSlug: 'two-sum',
          allowReplace: false, // NOT confirmed!
        },
        document,
        'https://leetcode.com/problems/two-sum/'
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('REPLACEMENT_NOT_CONFIRMED');
      expect(result.message).toContain('Safety Confirmation Required');
    });

    it('rejects replacement when editor content changed since comparison was generated', () => {
      document.body.innerHTML = `
        <div class="monaco-editor" data-mode-id="python">
          <div class="view-lines">
            <div class="view-line"><span>x = 999  # Modified by user!</span></div>
          </div>
        </div>
      `;

      const staleHash = hashContent('x = 42  # Original code');

      const result = safeInsertCodeToEditor(
        {
          code: 'class Solution:\n    pass',
          language: 'python',
          expectedSlug: 'two-sum',
          expectedContentHash: staleHash, // STALE!
          allowReplace: true,
        },
        document,
        'https://leetcode.com/problems/two-sum/'
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('CONTENT_CHANGED');
      expect(result.message).toContain('Editor content has changed');
    });
  });

  // -------------------------------------------------------------
  // 5. User Interface (EditorTab) Integration
  // -------------------------------------------------------------
  describe('EditorTab Workspace Component', () => {
    const mockProblem: LeetCodeDetectedProblem = {
      slug: 'two-sum',
      title: 'Two Sum',
      difficulty: 'Easy',
      language: 'python',
      url: 'https://leetcode.com/problems/two-sum/',
      timestamp: new Date().toISOString(),
      detectedReliably: true,
    };

    const mockRun: Run = {
      id: 'two-sum-20261112T191944Z',
      trigger: 'manual',
      problem: { id: 'two-sum', title: 'Two Sum', difficulty: 'Easy', topics: ['Array', 'Hash Table'] },
      status: 'approved',
      review_status: 'approved',
      validation_status: 'passed',
      target_language: 'python',
      solutions: {
        python: {
          code: 'class Solution:\n    def twoSum(self, nums, target):\n        return []',
          approach: 'Hash Map',
          repair_attempts: 0,
        },
      },
      validation_result: {
        status: 'passed',
        languages: {
          python: {
            status: 'passed',
            tests_passed: 3,
            tests_total: 3,
            duration_ms: 85,
            timed_out: false,
          },
        },
      },
      created_at: new Date().toISOString(),
      github_status: 'not_attempted',
      submission_status: 'not_submitted',
    };

    it('renders 4-way language synchronization badges and Docker validation stats', async () => {
      // Mock chrome.tabs.query & sendMessage
      (globalThis as any).chrome = {
        tabs: {
          query: (_opts: any, cb: any) => cb([{ id: 123 }]),
          sendMessage: (_tabId: any, msg: any, cb: any) => {
            if (msg.type === 'READ_EDITOR_CONTENT') {
              cb({
                success: true,
                content: 'class Solution:\n    pass',
                contentHash: 'hash123',
                language: 'python',
                problemSlug: 'two-sum',
                isEmpty: false,
                lineCount: 2,
              });
            }
          },
        },
        runtime: {
          lastError: null,
        },
      };

      render(
        <EditorTab
          activeRun={mockRun}
          selectedLanguage="python"
          detectedProblem={mockProblem}
        />
      );

      // Verify header and sync
      expect(screen.getByText('LeetCode Monaco Workspace')).toBeInTheDocument();
      expect(screen.getByText(/Synchronized \(PYTHON\)/i)).toBeInTheDocument();

      // Verify validation stats
      expect(screen.getByText('3 / 3')).toBeInTheDocument();
      expect(screen.getByText('0 attempts')).toBeInTheDocument();
      expect(screen.getByText(/Docker PASS confirms solution correctness in sandbox test harness/i)).toBeInTheDocument();

      // Verify diff comparison view is visible
      await waitFor(() => {
        expect(screen.getByText('Side-by-Side Comparison')).toBeInTheDocument();
      });
    });

    it('prompts for confirmation when replacing non-empty code and supports cancellation', async () => {
      (globalThis as any).chrome = {
        tabs: {
          query: (_opts: any, cb: any) => cb([{ id: 123 }]),
          sendMessage: (_tabId: any, msg: any, cb: any) => {
            if (msg.type === 'READ_EDITOR_CONTENT') {
              cb({
                success: true,
                content: '# My existing code\nclass Solution:\n    pass',
                contentHash: 'existing_hash_456',
                language: 'python',
                problemSlug: 'two-sum',
                isEmpty: false,
                lineCount: 3,
              });
            }
          },
        },
        runtime: { lastError: null },
      };

      render(
        <EditorTab
          activeRun={mockRun}
          selectedLanguage="python"
          detectedProblem={mockProblem}
        />
      );

      // Click "Replace Editor Code"
      const replaceBtn = await screen.findByRole('button', { name: /Replace Editor Code/i });
      fireEvent.click(replaceBtn);

      // Verify confirmation card appears
      expect(await screen.findByText('Confirm Overwrite of Existing Code?')).toBeInTheDocument();
      expect(screen.getByText(/Overwriting will replace it with the AI solution/i)).toBeInTheDocument();

      // Click Cancel
      const cancelBtn = screen.getByRole('button', { name: /Cancel/i });
      fireEvent.click(cancelBtn);

      // Verify confirmation dismissed
      expect(screen.queryByText('Confirm Overwrite of Existing Code?')).not.toBeInTheDocument();
    });

    it('allows copy solution code to clipboard with visual feedback', async () => {
      const writeTextMock = vi.fn().mockResolvedValue(undefined);
      Object.assign(navigator, {
        clipboard: {
          writeText: writeTextMock,
        },
      });

      render(
        <EditorTab
          activeRun={mockRun}
          selectedLanguage="python"
          detectedProblem={mockProblem}
        />
      );

      const copyBtn = screen.getByRole('button', { name: /Copy Code/i });
      fireEvent.click(copyBtn);

      expect(writeTextMock).toHaveBeenCalledWith(mockRun.solutions!.python!.code);
      expect(await screen.findByText('Copied!')).toBeInTheDocument();
    });

    it('blocks insertion and displays clear error message when languages mismatch', async () => {
      const javaProblem: LeetCodeDetectedProblem = {
        ...mockProblem,
        language: 'java', // LeetCode editor is in Java!
      };

      (globalThis as any).chrome = {
        tabs: {
          query: (_opts: any, cb: any) => cb([{ id: 123 }]),
          sendMessage: (_tabId: any, msg: any, cb: any) => {
            if (msg.type === 'READ_EDITOR_CONTENT') {
              cb({
                success: true,
                content: 'class Solution {}',
                language: 'java',
                isEmpty: false,
              });
            }
          },
        },
        runtime: { lastError: null },
      };

      render(
        <EditorTab
          activeRun={mockRun}
          selectedLanguage="python" // Solution is in Python!
          detectedProblem={javaProblem}
        />
      );

      // Verify blocked badge / button
      expect(screen.getByText(/Synchronization Block/i)).toBeInTheDocument();
      const insertBtn = screen.getByRole('button', { name: /Blocked \(Lang Mismatch\)/i });
      expect(insertBtn).toBeDisabled();
    });

    it('supports manual fallback by allowing user to paste code and generate diff', async () => {
      render(
        <EditorTab
          activeRun={mockRun}
          selectedLanguage="python"
          detectedProblem={mockProblem}
        />
      );

      // Toggle Manual Fallback
      const manualBtn = screen.getByRole('button', { name: /Manual Fallback/i });
      fireEvent.click(manualBtn);

      // Verify textarea appears and accept input
      const textarea = screen.getByPlaceholderText(/Paste your current LeetCode editor code here/i);
      fireEvent.change(textarea, { target: { value: 'def twoSum(): return [0, 1]' } });

      // Refresh diff
      const refreshBtn = screen.getByRole('button', { name: /Refresh/i });
      fireEvent.click(refreshBtn);

      expect(screen.getByText('MANUAL INPUT')).toBeInTheDocument();
      expect(screen.getByText('Side-by-Side Comparison')).toBeInTheDocument();
    });

    it('adapts when SPA navigation changes problem slug', () => {
      document.body.innerHTML = `
        <div data-cy="question-title">Add Two Numbers</div>
        <div class="text-olive">Medium</div>
      `;
      const detected = detectProblemFromDom(document, 'https://leetcode.com/problems/add-two-numbers/');
      expect(detected).not.toBeNull();
      expect(detected!.slug).toBe('add-two-numbers');
      expect(detected!.title).toBe('Add Two Numbers');
      expect(detected!.difficulty).toBe('Medium');
    });
  });
});
