import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { ReviewTab } from '../sidepanel/tabs/ReviewTab';
import { GenerateTab } from '../sidepanel/tabs/GenerateTab';
import { Run } from '../api/types';

describe('Stage 13A Live Integration & Failure Handling', () => {
  const mockFailedRun: Run = {
    id: 'two-sum-20261112T165439Z',
    trigger: 'manual',
    problem: {
      id: 'two-sum',
      title: 'Two Sum',
      difficulty: 'Easy',
      topics: ['Array', 'Hash Table'],
    },
    target_language: 'python',
    status: 'approved',
    validation_status: 'passed',
    review_status: 'approved',
    github_status: 'failed',
    github_result: {
      status: 'failed',
      repository: 'owner/repo',
      branch: 'main',
      reason: 'GitHub authentication failed: OAuth token is expired or revoked. Reconnect your GitHub account.',
      files: [
        {
          path: 'solutions/two-sum/python/solution.py',
          status: 'failed',
          detail: 'GitHub authentication failed: OAuth token is expired or revoked. Reconnect your GitHub account.',
        },
      ],
    },
    submission_status: 'failed',
    submission_error: 'LeetCode submission endpoint returned HTTP 499.',
    created_at: '2026-11-12T16:54:39Z',
    solutions: {
      python: {
        code: 'class Solution: def twoSum(self, nums, target): return [0, 1]',
        approach: 'Hash map lookup',
        time_complexity: 'O(n)',
        space_complexity: 'O(n)',
      },
      java: {
        code: 'class Solution { public int[] twoSum(int[] nums, int target) { return new int[]{0, 1}; } }',
        approach: 'Java HashMap',
        time_complexity: 'O(n)',
        space_complexity: 'O(n)',
      },
    },
  };

  describe('ReviewTab Status Accuracy', () => {
    it('displays the exact GitHub export failure reason and retry button', () => {
      const onRetrySync = vi.fn().mockResolvedValue(undefined);
      render(
        <ReviewTab
          activeRun={mockFailedRun}
          onApprove={vi.fn()}
          onReject={vi.fn()}
          onRetrySubmit={vi.fn()}
          onRetrySync={onRetrySync}
          loading={false}
        />
      );

      // Verify GitHub export failed badge is shown
      expect(screen.getByText('GitHub Export')).toBeDefined();
      expect(screen.getByText('FAILED')).toBeDefined();

      // Verify the exact failure reason is displayed
      expect(screen.getByText(/OAuth token is expired or revoked/i)).toBeDefined();

      // Verify retry button works
      const retryButtons = screen.getAllByText('Retry');
      expect(retryButtons.length).toBeGreaterThan(0);
      fireEvent.click(retryButtons[0]);
      expect(onRetrySync).toHaveBeenCalledTimes(1);
    });

    it('distinguishes submission delivery failure from platform evaluation', () => {
      render(
        <ReviewTab
          activeRun={mockFailedRun}
          onApprove={vi.fn()}
          onReject={vi.fn()}
          onRetrySubmit={vi.fn()}
          onRetrySync={vi.fn()}
          loading={false}
        />
      );

      // Verify label is LeetCode Submission Delivery rather than a false platform verdict
      expect(screen.getByText('LeetCode Submission Delivery')).toBeDefined();
      expect(screen.getByText('DELIVERY FAILED')).toBeDefined();

      // Verify exact HTTP 499 error detail is shown
      expect(screen.getByText(/LeetCode submission endpoint returned HTTP 499/i)).toBeDefined();

      // Verify explanation that Docker PASS was not evaluated by LeetCode
      expect(screen.getByText(/Docker PASS was not submitted to LeetCode/i)).toBeDefined();
    });

    it('does not confuse approved review status with successful external submission', () => {
      render(
        <ReviewTab
          activeRun={mockFailedRun}
          onApprove={vi.fn()}
          onReject={vi.fn()}
          onRetrySubmit={vi.fn()}
          onRetrySync={vi.fn()}
          loading={false}
        />
      );

      // Review status card clearly states APPROVED
      expect(screen.getByText('APPROVED')).toBeDefined();

      // Helper notice clarifies that local approval is independent from external exports
      expect(
        screen.getByText(/Solution approved locally. Outbound integration statuses/i)
      ).toBeDefined();
    });
  });

  describe('GenerateTab Language Mismatch Detection', () => {
    it('renders a prominent warning when LeetCode editor language differs from selected language', () => {
      const onSelectLanguage = vi.fn();
      render(
        <GenerateTab
          activeRun={mockFailedRun}
          selectedLanguage="python"
          detectedLanguage="java"
          onSelectLanguage={onSelectLanguage}
          onTriggerGenerate={vi.fn()}
          loading={false}
        />
      );

      // Warning banner must be visible
      expect(screen.getByText(/Language Mismatch Detected/i)).toBeDefined();
      expect(screen.getByText(/LeetCode editor displays/i)).toBeDefined();

      // Switch to Java button is available
      const switchBtn = screen.getByRole('button', { name: /Switch to JAVA/i });
      expect(switchBtn).toBeDefined();
      fireEvent.click(switchBtn);
      expect(onSelectLanguage).toHaveBeenCalledWith('java');
    });

    it('does not display language mismatch warning when languages match', () => {
      render(
        <GenerateTab
          activeRun={mockFailedRun}
          selectedLanguage="java"
          detectedLanguage="java"
          onSelectLanguage={vi.fn()}
          onTriggerGenerate={vi.fn()}
          loading={false}
        />
      );

      expect(screen.queryByText(/Language Mismatch Detected/i)).toBeNull();
      expect(screen.getByText(/Matches Editor/i)).toBeDefined();
    });
  });
});
