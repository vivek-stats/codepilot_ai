'use client';

import React from 'react';

export default function Loading() {
  return (
    <div className="min-h-screen bg-[#F1E9E7] text-black flex flex-col items-center justify-center p-6">
      <div className="flex flex-col items-center gap-4 max-w-sm text-center">
        <div className="w-12 h-12 rounded-xl bg-black text-[#F1E9E7] flex items-center justify-center font-bold font-mono text-lg shadow-sm animate-pulse">
          CP
        </div>
        <div className="flex flex-col gap-1">
          <h2 className="text-sm font-semibold tracking-wide font-mono uppercase text-[#2C2C2C]">
            Initializing CodePilot AI
          </h2>
          <p className="text-xs text-[#6E6866]">
            Connecting to local runtime, sandbox, and schedule state...
          </p>
        </div>
        <div className="w-48 h-1 bg-[#C1BBB9] rounded-full overflow-hidden mt-2">
          <div className="h-full bg-black rounded-full animate-[shimmer_1.5s_infinite]" style={{ width: '60%' }} />
        </div>
      </div>
    </div>
  );
}
