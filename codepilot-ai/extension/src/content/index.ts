/**
 * Stage 13A: CodePilot AI Extension - LeetCode Content Script
 * Observes LeetCode DOM, handles SPA navigation, broadcasts detected problem state,
 * and renders an unobtrusive minimal launcher pill.
 */
import {
  detectProblemFromDom,
  extractSlugFromUrl,
  readMonacoEditorContent,
  safeInsertCodeToEditor,
} from './detector';
import { hashContent } from '../utils/diff';
import { LeetCodeDetectedProblem, ReadEditorContentResponse, EditorState, InsertCodeResponse } from '../api/types';

let currentDetected: LeetCodeDetectedProblem | null = null;
let lastKnownUrl = window.location.href;

function notifyBackground(problem: LeetCodeDetectedProblem | null): void {
  if (typeof chrome === 'undefined' || !chrome.runtime?.sendMessage) return;

  chrome.runtime.sendMessage(
    {
      type: 'LEETCODE_PROBLEM_DETECTED',
      payload: problem,
    },
    () => {
      // Ignore background listener errors if worker is waking up
      if (chrome.runtime.lastError) {
        // no-op
      }
    }
  );
}

function checkAndSyncProblem(): void {
  const currentUrl = window.location.href;
  const slug = extractSlugFromUrl(currentUrl);

  if (!slug) {
    if (currentDetected !== null) {
      currentDetected = null;
      notifyBackground(null);
      removeFloatingPill();
    }
    return;
  }

  const detected = detectProblemFromDom(document, currentUrl);
  if (detected) {
    const slugChanged = !currentDetected || currentDetected.slug !== detected.slug;
    const langChanged = Boolean(detected.language && detected.language !== currentDetected?.language);
    const titleChanged = Boolean(detected.title && detected.title !== currentDetected?.title);

    if (slugChanged || langChanged || titleChanged || (!currentDetected?.detectedReliably && detected.detectedReliably)) {
      currentDetected = detected;
      notifyBackground(detected);
      injectFloatingPill(detected);
    }
  }
}

// -------------------------------------------------------------
// SPA Navigation & Language Observers
// -------------------------------------------------------------

function setupSpaNavigationListeners(): void {
  // 1. Monkey-patch pushState & replaceState for SPA route changes
  const originalPushState = history.pushState;
  history.pushState = function (...args) {
    originalPushState.apply(this, args);
    handleUrlChange();
  };

  const originalReplaceState = history.replaceState;
  history.replaceState = function (...args) {
    originalReplaceState.apply(this, args);
    handleUrlChange();
  };

  // 2. Popstate listener (back/forward navigation)
  window.addEventListener('popstate', handleUrlChange);

  // 3. Storage listener (detects when LeetCode saves global_lang in localStorage)
  window.addEventListener('storage', (e) => {
    if (e.key === 'global_lang' || e.key === 'dynamic_layout_lang' || e.key === 'editor_language') {
      checkAndSyncProblem();
    }
  });

  // 4. Click listener on buttons/listboxes (detects editor language selection in dropdown)
  document.addEventListener('click', (e) => {
    const target = e.target as HTMLElement | null;
    if (target && target.closest('button, [role="option"], [role="listbox"], div[class*="editor"]')) {
      setTimeout(checkAndSyncProblem, 350);
    }
  }, true);

  // 5. Title mutation observer (LeetCode SPA updates title after route transitions)
  const titleEl = document.querySelector('title');
  if (titleEl) {
    const observer = new MutationObserver(() => {
      handleUrlChange();
    });
    observer.observe(titleEl, { childList: true, subtree: true, characterData: true });
  }

  // 6. Periodic heartbeat: fast polling for initial 5 seconds, then relaxed 3-second sync
  let checks = 0;
  const pollInterval = setInterval(() => {
    checks++;
    checkAndSyncProblem();
    if (checks >= 6) {
      clearInterval(pollInterval);
      // Continuous relaxed monitor for in-page editor language switches
      setInterval(checkAndSyncProblem, 3000);
    }
  }, 1000);
}

function handleUrlChange(): void {
  if (window.location.href !== lastKnownUrl) {
    lastKnownUrl = window.location.href;
    setTimeout(checkAndSyncProblem, 300);
  }
}

// -------------------------------------------------------------
// Unobtrusive Minimalist Floating Pill
// -------------------------------------------------------------

const PILL_ID = 'codepilot-ai-floating-pill';

function injectFloatingPill(problem: LeetCodeDetectedProblem): void {
  let existing = document.getElementById(PILL_ID);
  if (existing) {
    existing.setAttribute('data-slug', problem.slug);
    return;
  }

  const pill = document.createElement('div');
  pill.id = PILL_ID;
  pill.setAttribute('data-slug', problem.slug);

  // Warm minimalist styling strictly adhering to #F1E9E7 and black primary
  Object.assign(pill.style, {
    position: 'fixed',
    bottom: '24px',
    right: '24px',
    zIndex: '999999',
    backgroundColor: '#000000',
    color: '#FFFFFF',
    padding: '8px 14px',
    borderRadius: '8px',
    fontSize: '13px',
    fontWeight: '500',
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    border: '1px solid #C1BBB9',
    transition: 'transform 0.15s ease, background-color 0.15s ease',
    userSelect: 'none',
  });

  pill.innerHTML = `
    <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background-color:#2E6B47;"></span>
    <span>CodePilot AI</span>
  `;

  pill.onmouseenter = () => {
    pill.style.transform = 'translateY(-2px)';
    pill.style.backgroundColor = '#222222';
  };
  pill.onmouseleave = () => {
    pill.style.transform = 'translateY(0)';
    pill.style.backgroundColor = '#000000';
  };

  pill.onclick = () => {
    if (typeof chrome !== 'undefined' && chrome.runtime?.sendMessage) {
      chrome.runtime.sendMessage({ type: 'OPEN_SIDE_PANEL' });
    }
  };

  document.body.appendChild(pill);
}

function removeFloatingPill(): void {
  const existing = document.getElementById(PILL_ID);
  if (existing) {
    existing.remove();
  }
}

// -------------------------------------------------------------
// Message Listener
// -------------------------------------------------------------

if (typeof chrome !== 'undefined' && chrome.runtime?.onMessage) {
  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type === 'REQUEST_ACTIVE_PROBLEM') {
      sendResponse({ problem: currentDetected });
      return true;
    }

    if (message?.type === 'GET_EDITOR_STATE') {
      const editor = readMonacoEditorContent(document);
      const hash = hashContent(editor.content);
      const state: EditorState = {
        available: editor.detectionMode !== 'manual' || editor.content.length > 0,
        language: editor.detectedLanguage,
        problemSlug: currentDetected?.slug,
        editorId: editor.editorId,
        isCleanEmpty: editor.isEmpty,
        contentHash: hash,
        lineCount: editor.lineCount,
        detectionMode: editor.detectionMode,
        lastUpdated: new Date().toISOString(),
      };
      sendResponse({ success: true, state });
      return true;
    }

    if (message?.type === 'READ_EDITOR_CONTENT') {
      // User-authorized read request
      const editor = readMonacoEditorContent(document);
      const hash = hashContent(editor.content);
      const response: ReadEditorContentResponse = {
        success: true,
        content: editor.content,
        contentHash: hash,
        language: editor.detectedLanguage,
        problemSlug: currentDetected?.slug,
        editorId: editor.editorId,
        isEmpty: editor.isEmpty,
        lineCount: editor.lineCount,
      };
      sendResponse(response);
      return true;
    }

    if (message?.type === 'INSERT_CODE_TO_EDITOR') {
      const payload = message.payload;
      // Pre-flight check and insertion
      const res: InsertCodeResponse = safeInsertCodeToEditor(payload, document, window.location.href);
      sendResponse(res);
      return true;
    }

    return false;
  });
}

// Initialize on script injection
setupSpaNavigationListeners();
checkAndSyncProblem();
