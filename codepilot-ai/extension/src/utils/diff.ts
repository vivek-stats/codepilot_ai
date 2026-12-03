/**
 * Stage 13B: Intelligent Code Comparison - Line Diff Algorithm
 * High-performance, zero-dependency Myers / LCS line difference engine
 * computing added, removed, modified, and unchanged lines with line numbers.
 */

export type DiffChangeType = 'unchanged' | 'added' | 'removed' | 'modified';

export interface DiffLine {
  type: DiffChangeType;
  oldLineNumber?: number;
  newLineNumber?: number;
  oldContent?: string;
  newContent?: string;
  content: string;
}

export interface DiffSummary {
  addedCount: number;
  removedCount: number;
  modifiedCount: number;
  unchangedCount: number;
  totalLines: number;
  hasDifferences: boolean;
  lines: DiffLine[];
}

/**
 * Computes deterministic line difference between two code strings.
 */
export function computeLineDiff(oldText: string, newText: string): DiffSummary {
  const oldLines = oldText ? oldText.split(/\r?\n/) : [];
  const newLines = newText ? newText.split(/\r?\n/) : [];

  // Special fast path: both empty
  if (oldLines.length === 0 && newLines.length === 0) {
    return {
      addedCount: 0,
      removedCount: 0,
      modifiedCount: 0,
      unchangedCount: 0,
      totalLines: 0,
      hasDifferences: false,
      lines: [],
    };
  }

  // Special fast path: old is empty (all added)
  if (oldLines.length === 0 || (oldLines.length === 1 && oldLines[0] === '')) {
    const lines: DiffLine[] = newLines.map((line, idx) => ({
      type: 'added',
      newLineNumber: idx + 1,
      newContent: line,
      content: line,
    }));
    return {
      addedCount: lines.length,
      removedCount: 0,
      modifiedCount: 0,
      unchangedCount: 0,
      totalLines: lines.length,
      hasDifferences: lines.length > 0,
      lines,
    };
  }

  // Special fast path: new is empty (all removed)
  if (newLines.length === 0 || (newLines.length === 1 && newLines[0] === '')) {
    const lines: DiffLine[] = oldLines.map((line, idx) => ({
      type: 'removed',
      oldLineNumber: idx + 1,
      oldContent: line,
      content: line,
    }));
    return {
      addedCount: 0,
      removedCount: lines.length,
      modifiedCount: 0,
      unchangedCount: 0,
      totalLines: lines.length,
      hasDifferences: lines.length > 0,
      lines,
    };
  }

  // LCS Dynamic Programming table
  const n = oldLines.length;
  const m = newLines.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));

  for (let i = 0; i < n; i++) {
    for (let j = 0; j < m; j++) {
      if (oldLines[i] === newLines[j]) {
        dp[i + 1][j + 1] = dp[i][j] + 1;
      } else {
        dp[i + 1][j + 1] = Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
  }

  // Backtrack to find aligned operations
  type RawOp = { type: 'equal' | 'delete' | 'insert'; oldIdx?: number; newIdx?: number };
  const rawOps: RawOp[] = [];
  let i = n;
  let j = m;

  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && oldLines[i - 1] === newLines[j - 1]) {
      rawOps.push({ type: 'equal', oldIdx: i - 1, newIdx: j - 1 });
      i--;
      j--;
    } else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
      rawOps.push({ type: 'insert', newIdx: j - 1 });
      j--;
    } else if (i > 0 && (j === 0 || dp[i][j - 1] < dp[i - 1][j])) {
      rawOps.push({ type: 'delete', oldIdx: i - 1 });
      i--;
    }
  }

  rawOps.reverse();

  // Combine consecutive delete + insert operations into 'modified'
  const diffLines: DiffLine[] = [];
  let addedCount = 0;
  let removedCount = 0;
  let modifiedCount = 0;
  let unchangedCount = 0;

  let opIdx = 0;
  while (opIdx < rawOps.length) {
    const op = rawOps[opIdx];

    if (op.type === 'equal') {
      const oldNum = op.oldIdx! + 1;
      const newNum = op.newIdx! + 1;
      const content = oldLines[op.oldIdx!];
      diffLines.push({
        type: 'unchanged',
        oldLineNumber: oldNum,
        newLineNumber: newNum,
        oldContent: content,
        newContent: content,
        content,
      });
      unchangedCount++;
      opIdx++;
    } else if (op.type === 'delete') {
      // Check if immediately followed by insert
      const nextOp = rawOps[opIdx + 1];
      if (nextOp && nextOp.type === 'insert') {
        const oldNum = op.oldIdx! + 1;
        const newNum = nextOp.newIdx! + 1;
        const oldContent = oldLines[op.oldIdx!];
        const newContent = newLines[nextOp.newIdx!];

        diffLines.push({
          type: 'modified',
          oldLineNumber: oldNum,
          newLineNumber: newNum,
          oldContent,
          newContent,
          content: newContent,
        });
        modifiedCount++;
        opIdx += 2;
      } else {
        const oldNum = op.oldIdx! + 1;
        const content = oldLines[op.oldIdx!];
        diffLines.push({
          type: 'removed',
          oldLineNumber: oldNum,
          oldContent: content,
          content,
        });
        removedCount++;
        opIdx++;
      }
    } else if (op.type === 'insert') {
      const newNum = op.newIdx! + 1;
      const content = newLines[op.newIdx!];
      diffLines.push({
        type: 'added',
        newLineNumber: newNum,
        newContent: content,
        content,
      });
      addedCount++;
      opIdx++;
    }
  }

  const hasDifferences = addedCount > 0 || removedCount > 0 || modifiedCount > 0;

  return {
    addedCount,
    removedCount,
    modifiedCount,
    unchangedCount,
    totalLines: diffLines.length,
    hasDifferences,
    lines: diffLines,
  };
}

/**
 * Produces a simple fast 32-bit hash of text content for change detection.
 */
export function hashContent(content: string): string {
  let hash = 0x811c9dc5;
  for (let i = 0; i < content.length; i++) {
    hash ^= content.charCodeAt(i);
    hash += (hash << 1) + (hash << 4) + (hash << 7) + (hash << 8) + (hash << 24);
  }
  return (hash >>> 0).toString(16);
}
