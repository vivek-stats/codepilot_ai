/**
 * Stage 13A: CodePilot AI Extension - Background Service Worker
 * Coordinates cross-context communication, side panel opening,
 * notifications, and backend status tracking.
 * 
 * NOTE: The authoritative daily 09:00 Asia/Kolkata practice schedule
 * runs in the Python FastAPI backend. The service worker coordinates
 * client notifications and UI state.
 */
import { apiClient } from '../api/client';
import { saveCurrentProblem, saveLastRunId } from '../api/storage';
import { LeetCodeDetectedProblem } from '../api/types';

// Configure Side Panel behavior on extension install or update
chrome.runtime.onInstalled.addListener(() => {
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: false }).catch(() => {
      // Ignore if not supported in older browser build
    });
  }
});

// -------------------------------------------------------------
// Message Dispatcher
// -------------------------------------------------------------

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || typeof message !== 'object') {
    sendResponse({ error: 'Invalid message payload' });
    return false;
  }

  switch (message.type) {
    case 'LEETCODE_PROBLEM_DETECTED': {
      const problem = message.payload as LeetCodeDetectedProblem | null;
      saveCurrentProblem(problem).then(() => {
        sendResponse({ success: true, saved: Boolean(problem) });
      });
      return true; // Keep message channel open for async response
    }

    case 'OPEN_SIDE_PANEL': {
      if (chrome.sidePanel && chrome.sidePanel.open) {
        const tabId = sender.tab?.id;
        const windowId = sender.tab?.windowId;

        if (tabId) {
          chrome.sidePanel.open({ tabId }).then(() => {
            sendResponse({ success: true });
          }).catch((err) => {
            // Fallback to windowId if tabId rejected
            if (windowId) {
              chrome.sidePanel.open({ windowId }).then(() => {
                sendResponse({ success: true });
              }).catch((e) => sendResponse({ error: e.message }));
            } else {
              sendResponse({ error: err.message });
            }
          });
        } else {
          sendResponse({ error: 'No active tab to open side panel for' });
        }
      } else {
        sendResponse({ error: 'SidePanel API not supported in this browser version' });
      }
      return true;
    }

    case 'CHECK_BACKEND_HEALTH': {
      apiClient.getHealth()
        .then((health) => sendResponse({ success: true, health }))
        .catch((err) => sendResponse({ success: false, error: err.message }));
      return true;
    }

    case 'TRIGGER_RUN': {
      const { problemId, language, autoApprove } = message.payload || {};
      apiClient.triggerRun({ problemId, language, autoApprove })
        .then((run) => {
          saveLastRunId(run.id);
          if (run.validation_status === 'passed') {
            showNotification(
              'Solution Validated',
              `Docker tests passed for ${run.problem?.title || 'problem'} [${run.target_language}]. Awaiting your review.`
            );
          } else {
            showNotification(
              'Run Completed',
              `Validation status: ${run.validation_status} for ${run.problem?.title || 'problem'}.`
            );
          }
          sendResponse({ success: true, run });
        })
        .catch((err) => sendResponse({ success: false, error: err.message }));
      return true;
    }

    case 'SHOW_NOTIFICATION': {
      const { title, message: body } = message.payload || {};
      showNotification(title || 'CodePilot AI', body || '');
      sendResponse({ success: true });
      return false;
    }

    default:
      return false;
  }
});

// -------------------------------------------------------------
// System Notifications Helper
// -------------------------------------------------------------

function showNotification(title: string, message: string): void {
  if (typeof chrome === 'undefined' || !chrome.notifications) return;

  chrome.notifications.create({
    type: 'basic',
    iconUrl: 'icons/icon48.png',
    title,
    message,
    priority: 1,
  });
}
