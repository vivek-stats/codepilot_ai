/**
 * Stage 13A: CodePilot AI Extension - LeetCode Page Detector
 * Pure functions for URL parsing, DOM detection, and language recognition.
 */
import {
  LeetCodeDetectedProblem,
  ProblemDifficulty,
  SupportedLanguage,
  InsertCodeRequest,
  InsertCodeResponse,
} from '../api/types';
import { hashContent } from '../utils/diff';

const LEETCODE_PROBLEM_REGEX = /^https?:\/\/(?:www\.)?leetcode\.(?:com|cn)\/problems\/([a-zA-Z0-9-]+)/i;

/**
 * Extracts normalized LeetCode problem slug from URL string.
 */
export function extractSlugFromUrl(url: string): string | null {
  if (!url) return null;
  const match = url.match(LEETCODE_PROBLEM_REGEX);
  if (!match || !match[1]) return null;
  return match[1].toLowerCase().trim();
}

/**
 * Converts a hyphenated slug into a clean title as fallback.
 * Example: 'two-sum' -> 'Two Sum'
 */
export function formatSlugToTitle(slug: string): string {
  if (!slug) return '';
  return slug
    .split('-')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

/**
 * Maps raw language label to CodePilot supported language.
 */
export function normalizeLeetCodeLanguage(rawLang: string): SupportedLanguage | undefined {
  const lower = (rawLang || '').toLowerCase().trim();
  if (lower.includes('python')) return 'python';
  if (lower.includes('java') && !lower.includes('script')) return 'java';
  if (lower.includes('c++') || lower.includes('cpp')) return 'cpp';
  if (lower.includes('typescript') || lower.includes('ts')) return 'typescript';
  return undefined;
}

/**
 * Detects difficulty string ("Easy", "Medium", "Hard") from text.
 */
export function parseDifficulty(rawText: string): ProblemDifficulty | undefined {
  const lower = (rawText || '').toLowerCase().trim();
  if (lower === 'easy' || lower.includes('easy')) return 'Easy';
  if (lower === 'medium' || lower.includes('medium')) return 'Medium';
  if (lower === 'hard' || lower.includes('hard')) return 'Hard';
  return undefined;
}

/**
 * Robustly detects active editor language from LeetCode DOM, Monaco editor, or localStorage.
 */
export function detectLanguageFromDom(doc: Document): SupportedLanguage | undefined {
  // 1. Check window.localStorage (most reliable on leetcode.com as LeetCode persists active language here)
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      const keys = ['global_lang', 'dynamic_layout_lang', 'editor_language', 'problem_lang'];
      for (const k of keys) {
        const val = window.localStorage.getItem(k);
        if (val) {
          const norm = normalizeLeetCodeLanguage(val);
          if (norm) return norm;
        }
      }
    }
  } catch {}

  // 2. Check Monaco editor container and data attributes
  try {
    const monacoEl = doc.querySelector('.monaco-editor') || doc.querySelector('[data-mode-id]');
    if (monacoEl) {
      const mode = monacoEl.getAttribute('data-mode-id') || monacoEl.getAttribute('data-language');
      if (mode) {
        const norm = normalizeLeetCodeLanguage(mode);
        if (norm) return norm;
      }
    }
  } catch {}

  // 3. Check language dropdown button specifically
  try {
    const candidateSelectors = [
      'button[data-cy="lang-select"]',
      'button[id*="headlessui-listbox-button"]',
      'div[class*="select-language"] button',
      'div[class*="select-language"]',
      'div[data-track-load="code_editor"] button',
      'div[class*="editor"] button',
    ];
    for (const sel of candidateSelectors) {
      const els = Array.from(doc.querySelectorAll(sel));
      for (const el of els) {
        const text = (el.textContent || '').trim();
        if (text && text.length <= 30) {
          const norm = normalizeLeetCodeLanguage(text);
          if (norm) return norm;
        }
      }
    }
  } catch {}

  // 4. Broader scan of buttons with language text
  try {
    const buttons = Array.from(doc.querySelectorAll('button')).slice(0, 60);
    for (const btn of buttons) {
      const text = (btn.textContent || '').trim();
      if (/^(python3?|java|c\+\+|cpp|typescript)$/i.test(text)) {
        const norm = normalizeLeetCodeLanguage(text);
        if (norm) return norm;
      }
    }
  } catch {}

  return undefined;
}

/**
 * Extracts visible problem metadata from LeetCode DOM without scraping private data.
 */
export function detectProblemFromDom(doc: Document, url: string): LeetCodeDetectedProblem | null {
  const slug = extractSlugFromUrl(url);
  if (!slug) return null;

  let title = '';
  let difficulty: ProblemDifficulty | undefined;
  let detectedLanguage: SupportedLanguage | undefined;
  let detectedReliably = false;

  try {
    // 1. Title detection strategy
    // Selector A: Standard problem title header
    const titleEl =
      doc.querySelector('div[data-cy="question-title"]') ||
      doc.querySelector('.text-title-large') ||
      doc.querySelector('div.flex-1 > div.text-lg') ||
      doc.querySelector('h4[data-cy="question-title"]');

    if (titleEl && titleEl.textContent) {
      // LeetCode titles often include numbering: "1. Two Sum" -> "Two Sum"
      const rawTitle = titleEl.textContent.trim();
      title = rawTitle.replace(/^\d+\.\s*/, '').trim();
      detectedReliably = true;
    }

    // Fallback: document.title usually is "Two Sum - LeetCode"
    if (!title && doc.title) {
      const match = doc.title.match(/^(.+?)\s*[-|]\s*LeetCode/i);
      if (match && match[1]) {
        title = match[1].replace(/^\d+\.\s*/, '').trim();
      }
    }

    if (!title) {
      title = formatSlugToTitle(slug);
    }

    // 2. Difficulty detection strategy
    // Selector B: LeetCode colored difficulty badges
    const difficultyEl =
      doc.querySelector('div[class*="text-difficulty-"]') ||
      doc.querySelector('div[class*="text-olive"]') ||
      doc.querySelector('div[class*="text-yellow"]') ||
      doc.querySelector('div[class*="text-pink"]') ||
      doc.querySelector('span[class*="text-difficulty"]');

    if (difficultyEl && difficultyEl.textContent) {
      difficulty = parseDifficulty(difficultyEl.textContent);
    }

    if (!difficulty) {
      // Check for elements containing explicit difficulty text
      const candidates = Array.from(doc.querySelectorAll('div, span')).slice(0, 50);
      for (const el of candidates) {
        const text = (el.textContent || '').trim();
        if (text === 'Easy' || text === 'Medium' || text === 'Hard') {
          difficulty = text as ProblemDifficulty;
          break;
        }
      }
    }

    // 3. Robust language detection
    detectedLanguage = detectLanguageFromDom(doc);
  } catch (err) {
    // Graceful fallback to slug-derived metadata
    title = formatSlugToTitle(slug);
  }

  return {
    slug,
    title: title || formatSlugToTitle(slug),
    difficulty,
    language: detectedLanguage,
    url,
    timestamp: new Date().toISOString(),
    detectedReliably,
  };
}

export interface InsertCodeResult {
  success: boolean;
  error?: 'LANGUAGE_MISMATCH' | 'NO_CODE' | 'EDITOR_NOT_FOUND' | 'SLUG_MISMATCH' | 'CONTENT_CHANGED' | 'REPLACEMENT_NOT_CONFIRMED';
  message: string;
}

/**
 * Reads the active Monaco editor content from LeetCode DOM or window.monaco.
 * Only invoked with explicit user authorization.
 */
export function readMonacoEditorContent(doc: Document): {
  content: string;
  detectedLanguage?: SupportedLanguage;
  editorId?: string;
  isEmpty: boolean;
  lineCount: number;
  detectionMode: 'monaco' | 'dom' | 'manual';
} {
  const win = doc.defaultView || (typeof window !== 'undefined' ? window : null);
  const monaco = win && (win as any).monaco;

  // 1. Try Monaco editor API if accessible in window context
  try {
    if (monaco?.editor?.getModels && typeof monaco.editor.getModels === 'function') {
      const models = monaco.editor.getModels();
      if (models.length > 0) {
        const code = models[0].getValue() || '';
        const langId = models[0].getLanguageId ? models[0].getLanguageId() : '';
        const normLang = normalizeLeetCodeLanguage(langId) || detectLanguageFromDom(doc);
        const editorId = models[0].uri ? models[0].uri.toString() : 'monaco-model-0';
        return {
          content: code,
          detectedLanguage: normLang,
          editorId,
          isEmpty: code.trim().length === 0,
          lineCount: code ? code.split(/\r?\n/).length : 0,
          detectionMode: 'monaco',
        };
      }
    }
  } catch {}

  // 2. Try DOM .view-lines .view-line representation
  try {
    const monacoEl = doc.querySelector('.monaco-editor');
    if (monacoEl) {
      const lineEls = Array.from(monacoEl.querySelectorAll('.view-lines .view-line'));
      if (lineEls.length > 0) {
        const lines = lineEls.map((el) => el.textContent || '');
        const code = lines.join('\n');
        const normLang = detectLanguageFromDom(doc);
        const editorId = monacoEl.getAttribute('data-keybinding-context') || 'monaco-dom-editor';
        return {
          content: code,
          detectedLanguage: normLang,
          editorId,
          isEmpty: code.trim().length === 0,
          lineCount: lines.length,
          detectionMode: 'dom',
        };
      }
    }
  } catch {}

  // 3. Fallback: textarea or code container
  try {
    const textarea = doc.querySelector('.monaco-editor textarea.inputarea') as HTMLTextAreaElement | null;
    if (textarea && textarea.value) {
      const code = textarea.value;
      return {
        content: code,
        detectedLanguage: detectLanguageFromDom(doc),
        editorId: 'monaco-textarea',
        isEmpty: code.trim().length === 0,
        lineCount: code.split(/\r?\n/).length,
        detectionMode: 'dom',
      };
    }
  } catch {}

  return {
    content: '',
    detectedLanguage: detectLanguageFromDom(doc),
    editorId: 'editor-unknown',
    isEmpty: true,
    lineCount: 0,
    detectionMode: 'manual',
  };
}

/**
 * Stage 13B: Intelligent Safe Code Insertion Engine.
 * Verifies active problem slug, editor language, editor content hash,
 * and requires explicit replacement confirmation for non-empty editors.
 */
export function safeInsertCodeToEditor(
  request: InsertCodeRequest,
  doc: Document,
  currentUrl?: string
): InsertCodeResponse {
  if (!request || !request.code) {
    return {
      success: false,
      error: 'NO_CODE',
      message: 'No code provided for editor insertion.',
    };
  }

  // 1. Verify active problem slug if currentUrl and expectedSlug are provided
  if (currentUrl && request.expectedSlug) {
    const currentSlug = extractSlugFromUrl(currentUrl);
    if (currentSlug && request.expectedSlug.toLowerCase() !== currentSlug.toLowerCase()) {
      return {
        success: false,
        error: 'SLUG_MISMATCH',
        message: `Safety Block: Code was generated for '${request.expectedSlug}', but active page is '${currentSlug}'. Switch to the matching problem before inserting.`,
      };
    }
  }

  // 2. Verify editor language
  const activeEditorLang = detectLanguageFromDom(doc);
  if (activeEditorLang && request.language && activeEditorLang !== request.language) {
    return {
      success: false,
      error: 'LANGUAGE_MISMATCH',
      message: `Safety Block: Cannot insert ${request.language.toUpperCase()} code into editor set to ${activeEditorLang.toUpperCase()}. Switch the editor language first.`,
    };
  }

  // 3. Read current editor content & compute current hash
  const currentEditor = readMonacoEditorContent(doc);
  const currentHash = hashContent(currentEditor.content);

  // 4. Verify editor content has not changed since comparison was generated
  if (
    !currentEditor.isEmpty &&
    request.expectedContentHash &&
    currentHash !== request.expectedContentHash
  ) {
    return {
      success: false,
      error: 'CONTENT_CHANGED',
      message: 'Editor content has changed since the comparison was generated. The comparison has been refreshed. Please review the updated diff and confirm again.',
      currentContent: currentEditor.content,
      newContentHash: currentHash,
    };
  }

  // 5. Require explicit confirmation if editor contains non-empty code
  if (!currentEditor.isEmpty && !request.allowReplace) {
    return {
      success: false,
      error: 'REPLACEMENT_NOT_CONFIRMED',
      message: `Safety Confirmation Required: The editor already contains ${currentEditor.lineCount} lines of code. Please confirm replacement before overwriting.`,
      currentContent: currentEditor.content,
      newContentHash: currentHash,
    };
  }

  // 6. Perform actual insertion into Monaco model if available
  let inserted = false;
  try {
    const win = doc.defaultView || (typeof window !== 'undefined' ? window : null);
    const monaco = win && (win as any).monaco;
    if (monaco?.editor?.getModels && typeof monaco.editor.getModels === 'function') {
      const models = monaco.editor.getModels();
      if (models.length > 0) {
        models[0].setValue(request.code);
        inserted = true;
      }
    }
  } catch {}

  const newHash = hashContent(request.code);

  return {
    success: true,
    message: inserted
      ? `Successfully inserted ${request.language.toUpperCase()} solution into Monaco editor.`
      : `Ready for pasting into ${request.language.toUpperCase()} editor.`,
    newContentHash: newHash,
  };
}

/**
 * Safely validates and inserts code into the LeetCode editor with a strict language mismatch guard.
 * Backward-compatible single-step insertion wrapper.
 */
export function validateAndInsertCode(
  payload: { code: string; language: SupportedLanguage },
  doc: Document
): InsertCodeResult {
  const currentUrl = doc.defaultView?.location?.href || '';
  const res = safeInsertCodeToEditor(
    {
      code: payload.code,
      language: payload.language,
      allowReplace: true, // single-step call explicitly permits insertion
    },
    doc,
    currentUrl
  );

  return {
    success: res.success,
    error: res.error,
    message: res.message,
  };
}

