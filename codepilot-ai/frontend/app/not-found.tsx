import Link from 'next/link';
import { ArrowLeft, Home, BookOpen, History, ShieldAlert } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="min-h-screen bg-[#F1E9E7] text-black flex items-center justify-center p-6 font-sans">
      <div className="w-full max-w-lg bg-[#EAE2E0] border border-[#C1BBB9] rounded-xl p-8 shadow-sm flex flex-col gap-6 text-center">
        <div className="w-14 h-14 bg-black text-[#F1E9E7] rounded-xl flex items-center justify-center mx-auto shadow-sm">
          <ShieldAlert size={28} className="text-[#A6342E]" />
        </div>

        <div className="flex flex-col gap-2">
          <span className="font-mono text-xs uppercase tracking-widest text-[#6E6866] font-semibold">
            HTTP 404
          </span>
          <h1 className="font-serif text-3xl font-bold tracking-tight text-black m-0">
            Page Not Found
          </h1>
          <p className="text-sm text-[#2C2C2C] max-w-md mx-auto leading-relaxed mt-1">
            The algorithmic workspace, practice route, or run audit record you requested does not exist or has been relocated.
          </p>
        </div>

        <div className="pt-4 border-t border-[#C1BBB9] flex flex-col sm:flex-row gap-3 justify-center">
          <Link
            href="/dashboard"
            className="btn btn-primary px-4 py-2.5 bg-black text-white rounded-md text-xs font-semibold flex items-center justify-center gap-2 hover:bg-[#222222] transition-colors no-underline"
          >
            <Home size={14} />
            <span>Return to Dashboard</span>
          </Link>
          <Link
            href="/problems"
            className="btn btn-secondary px-4 py-2.5 bg-[#F2EBEA] border border-[#C1BBB9] text-black rounded-md text-xs font-semibold flex items-center justify-center gap-2 hover:bg-[#DDD4D2] transition-colors no-underline"
          >
            <BookOpen size={14} />
            <span>Browse Problem Catalog</span>
          </Link>
        </div>

        <div className="text-[11px] text-[#6E6866] flex items-center justify-center gap-1.5">
          <ArrowLeft size={12} />
          <span>Or navigate using the sidebar workspace controls</span>
        </div>
      </div>
    </div>
  );
}
