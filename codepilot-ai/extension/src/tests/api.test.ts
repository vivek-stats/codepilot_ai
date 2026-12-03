import { describe, it, expect, vi, beforeEach } from 'vitest';
import { CodePilotClient } from '../api/client';
import { mockStorage } from './setup';

describe('CodePilotClient API Client', () => {
  let client: CodePilotClient;

  beforeEach(() => {
    vi.restoreAllMocks();
    mockStorage._reset();
    client = new CodePilotClient({ baseUrl: 'http://localhost:8000', apiKey: 'test-api-key' });
  });

  it('injects base URL and X-Agent-Key header into outgoing requests', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ status: 'ok', version: '1.0.0' }),
    });
    globalThis.fetch = fetchMock;

    const res = await client.getHealth();
    expect(res).toEqual({ status: 'ok', version: '1.0.0' });
    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/health', expect.objectContaining({
      headers: expect.objectContaining({
        'X-Agent-Key': 'test-api-key',
        'Content-Type': 'application/json',
      }),
    }));
  });

  it('checkHealth returns true on success and false on failure', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ status: 'healthy' }),
    });

    const isHealthy = await client.checkHealth();
    expect(isHealthy).toBe(true);

    globalThis.fetch = vi.fn().mockRejectedValue(new Error('Connection refused'));
    const isUnhealthy = await client.checkHealth();
    expect(isUnhealthy).toBe(false);
  });

  it('throws ApiError with status and message when server returns non-ok response', async () => {
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      json: () => Promise.resolve({ detail: 'Problem not found in catalog' }),
    });

    await expect(client.getRun('nonexistent-run')).rejects.toThrow('API Error 404: Problem not found in catalog');
  });

  it('triggers run with correct payload', async () => {
    const mockRun = { id: 'run-123', problem_id: 'two-sum', status: 'completed' };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve(mockRun),
    });
    globalThis.fetch = fetchMock;

    const result = await client.triggerRun({ problemId: 'two-sum', language: 'python' });
    expect(result).toEqual(mockRun);
    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/run', expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ problem_id: 'two-sum', language: 'python', auto_approve: false }),
    }));
  });

  it('approves run with submission and sync parameters', async () => {
    const mockRun = { id: 'run-123', review_status: 'approved' };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ status: 'approved', run_id: 'run-123', run: mockRun }),
    });
    globalThis.fetch = fetchMock;

    const result = await client.approveRun('run-123', { submit: true, sync: false });
    expect(result).toEqual(mockRun);
    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/runs/run-123/approve', expect.objectContaining({
      method: 'POST',
      body: JSON.stringify({ submit: true, sync: false, force: false }),
    }));
  });

  it('rejects run with reason', async () => {
    const mockRun = { id: 'run-123', review_status: 'rejected' };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ status: 'rejected', run_id: 'run-123' }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockRun),
      });
    globalThis.fetch = fetchMock;

    const result = await client.rejectRun('run-123', 'Inaccurate time complexity');
    expect(result).toEqual(mockRun);
  });
});
