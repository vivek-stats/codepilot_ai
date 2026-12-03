'use client';

import React, { useEffect } from 'react';
import Link from 'next/link';
import { AlertOctagon, RotateCw, Home } from 'lucide-react';

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log sanitized error internally
    console.error('CodePilot AI Application Error:', error.message);
  }, [error]);

  return (
    <div className="min-h-screen bg-[#F1E9E7] text-black flex flex-col items-center justify-center p-6">
      <div className="max-w-md w-full bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg p-6 shadow-sm flex flex-col gap-4 text-center">
        <div className="w-12 h-12 rounded-full bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5] flex items-center justify-center mx-auto">
          <AlertOctagon size={24} />
        </div>

        <div className="flex flex-col gap-1.5">
          <h1 className="text-xl font-serif font-bold text-black">
            Something unexpected occurred
          </h1>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            The application encountered a transient interface state. Your local execution records,
            Ollama runtime, and Docker environment remain intact.
          </p>
        </div>

        {error.message && (
          <div className="p-3 bg-[#F2EBEA] border border-[#D5CECC] rounded text-[11px] font-mono text-[#2C2C2C] text-left break-words overflow-x-auto">
            {error.message}
          </div>
        )}

        <div className="flex items-center justify-center gap-3 mt-2">
          <button
            onClick={() => reset()}
            className="btn px-4 py-2 bg-black text-white rounded text-xs font-medium flex items-center gap-2 hover:bg-[#222222] transition-colors"
          >
            <RotateCw size={13} />
            <span>Try Again</span>
          </button>
          <Link
            href="/dashboard"
            className="btn px-4 py-2 bg-[#DDD4D2] text-black border border-[#C1BBB9] rounded text-xs font-medium flex items-center gap-2 hover:bg-[#C1BBB9] transition-colors no-underline"
          >
            <Home size={13} />
            <span>Return to Dashboard</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
