import { describe, it, expect } from 'vitest';
import {
  extractSlugFromUrl,
  formatSlugToTitle,
  normalizeLeetCodeLanguage,
  parseDifficulty,
  detectProblemFromDom,
  validateAndInsertCode,
} from '../content/detector';

describe('LeetCode Content Detector', () => {
  describe('extractSlugFromUrl', () => {
    it('extracts slug from standard LeetCode problem URL', () => {
      expect(extractSlugFromUrl('https://leetcode.com/problems/two-sum/')).toBe('two-sum');
      expect(extractSlugFromUrl('https://leetcode.com/problems/trapping-rain-water/description/')).toBe(
        'trapping-rain-water'
      );
      expect(extractSlugFromUrl('https://leetcode.cn/problems/coin-change/solutions/')).toBe('coin-change');
    });

    it('returns null for non-problem URLs', () => {
      expect(extractSlugFromUrl('https://leetcode.com/explore/')).toBeNull();
      expect(extractSlugFromUrl('https://leetcode.com/discuss/')).toBeNull();
      expect(extractSlugFromUrl('https://github.com/vivek-stats')).toBeNull();
      expect(extractSlugFromUrl('')).toBeNull();
    });
  });

  describe('formatSlugToTitle', () => {
    it('formats hyphenated slugs to title case', () => {
      expect(formatSlugToTitle('two-sum')).toBe('Two Sum');
      expect(formatSlugToTitle('coin-change')).toBe('Coin Change');
      expect(formatSlugToTitle('binary-tree-inorder-traversal')).toBe('Binary Tree Inorder Traversal');
    });

    it('handles empty input gracefully', () => {
      expect(formatSlugToTitle('')).toBe('');
    });
  });

  describe('normalizeLeetCodeLanguage', () => {
    it('correctly maps LeetCode editor languages', () => {
      expect(normalizeLeetCodeLanguage('Python3')).toBe('python');
      expect(normalizeLeetCodeLanguage('Python 3')).toBe('python');
      expect(normalizeLeetCodeLanguage('Java')).toBe('java');
      expect(normalizeLeetCodeLanguage('C++')).toBe('cpp');
      expect(normalizeLeetCodeLanguage('TypeScript')).toBe('typescript');
    });

    it('does not confuse JavaScript with Java', () => {
      expect(normalizeLeetCodeLanguage('JavaScript')).toBeUndefined();
    });

    it('returns undefined for unsupported languages', () => {
      expect(normalizeLeetCodeLanguage('Ruby')).toBeUndefined();
      expect(normalizeLeetCodeLanguage('Rust')).toBeUndefined();
      expect(normalizeLeetCodeLanguage('Go')).toBeUndefined();
    });
  });

  describe('parseDifficulty', () => {
    it('parses valid difficulty strings case-insensitively', () => {
      expect(parseDifficulty('Easy')).toBe('Easy');
      expect(parseDifficulty('medium')).toBe('Medium');
      expect(parseDifficulty('HARD')).toBe('Hard');
      expect(parseDifficulty('Difficulty: Medium')).toBe('Medium');
    });

    it('returns undefined for invalid strings', () => {
      expect(parseDifficulty('Impossible')).toBeUndefined();
      expect(parseDifficulty('')).toBeUndefined();
    });
  });

  describe('detectProblemFromDom', () => {
    it('extracts metadata from populated DOM structure', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const container = doc.createElement('div');
      container.innerHTML = `
        <div data-cy="question-title">1. Two Sum</div>
        <div class="text-difficulty-easy">Easy</div>
        <button id="headlessui-listbox-button-1">Python3</button>
      `;
      doc.body.appendChild(container);

      const result = detectProblemFromDom(doc, 'https://leetcode.com/problems/two-sum/');
      expect(result).not.toBeNull();
      expect(result?.slug).toBe('two-sum');
      expect(result?.title).toBe('Two Sum');
      expect(result?.difficulty).toBe('Easy');
      expect(result?.language).toBe('python');
      expect(result?.detectedReliably).toBe(true);
    });

    it('falls back gracefully to document title or slug if DOM elements are missing', () => {
      const doc = document.implementation.createHTMLDocument('Coin Change - LeetCode');
      const result = detectProblemFromDom(doc, 'https://leetcode.com/problems/coin-change/');
      expect(result).not.toBeNull();
      expect(result?.slug).toBe('coin-change');
      expect(result?.title).toBe('Coin Change');
      expect(result?.detectedReliably).toBe(false);
    });

    it('detects Java from Monaco editor data-mode-id attribute', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const editor = doc.createElement('div');
      editor.className = 'monaco-editor';
      editor.setAttribute('data-mode-id', 'java');
      doc.body.appendChild(editor);

      const result = detectProblemFromDom(doc, 'https://leetcode.com/problems/two-sum/');
      expect(result?.language).toBe('java');
    });

    it('detects language from editor toolbar button with Java text', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const toolbar = doc.createElement('div');
      toolbar.className = 'editor-toolbar';
      toolbar.innerHTML = `
        <button data-cy="lang-select">Java</button>
      `;
      doc.body.appendChild(toolbar);

      const result = detectProblemFromDom(doc, 'https://leetcode.com/problems/two-sum/');
      expect(result?.language).toBe('java');
    });

    it('detects language from localStorage global_lang key', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      window.localStorage.setItem('global_lang', 'typescript');

      const result = detectProblemFromDom(doc, 'https://leetcode.com/problems/two-sum/');
      expect(result?.language).toBe('typescript');

      window.localStorage.removeItem('global_lang');
    });

    it('returns null for non-problem URL', () => {
      const doc = document.implementation.createHTMLDocument('Home - LeetCode');
      const result = detectProblemFromDom(doc, 'https://leetcode.com/explore/');
      expect(result).toBeNull();
    });
  });

  describe('validateAndInsertCode Strict Language Guard', () => {
    it('blocks insertion when editor language is Java and code language is Python', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const monaco = doc.createElement('div');
      monaco.className = 'monaco-editor';
      monaco.setAttribute('data-mode-id', 'java');
      doc.body.appendChild(monaco);

      const result = validateAndInsertCode(
        { code: 'def twoSum(nums, target): return []', language: 'python' },
        doc
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('LANGUAGE_MISMATCH');
      expect(result.message).toContain('Safety Block: Cannot insert PYTHON code into editor set to JAVA');
    });

    it('blocks insertion when editor language is Python and code language is Java', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      window.localStorage.setItem('global_lang', 'python3');

      const result = validateAndInsertCode(
        { code: 'class Solution { public int[] twoSum() {} }', language: 'java' },
        doc
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('LANGUAGE_MISMATCH');
      expect(result.message).toContain('Safety Block: Cannot insert JAVA code into editor set to PYTHON');

      window.localStorage.removeItem('global_lang');
    });

    it('allows insertion when editor and code languages match exactly', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const monaco = doc.createElement('div');
      monaco.className = 'monaco-editor';
      monaco.setAttribute('data-mode-id', 'java');
      doc.body.appendChild(monaco);

      const result = validateAndInsertCode(
        { code: 'class Solution { public int[] twoSum() {} }', language: 'java' },
        doc
      );

      expect(result.success).toBe(true);
      expect(result.message).toContain('JAVA');
    });

    it('rejects insertion when code is empty', () => {
      const doc = document.implementation.createHTMLDocument('1. Two Sum - LeetCode');
      const result = validateAndInsertCode(
        { code: '', language: 'python' },
        doc
      );

      expect(result.success).toBe(false);
      expect(result.error).toBe('NO_CODE');
    });
  });
});
