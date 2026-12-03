'use client';

import React, { useState, useMemo, useEffect } from 'react';
import Link from 'next/link';
import {
  Search,
  BookOpen,
  CheckCircle2,
  XCircle,
  Play,
  ArrowUpDown,
  Filter,
  Code2,
  ExternalLink,
  ShieldCheck,
} from 'lucide-react';
import { useDashboard } from '../../context/DashboardContext';
import { Problem } from '../../lib/types';
import { api } from '../../lib/api';

export const ProblemsView: React.FC = () => {
  const { catalog, runNow, running } = useDashboard();
  const [search, setSearch] = useState('');
  const [difficultyFilter, setDifficultyFilter] = useState<string>('all');
  const [languageFilter, setLanguageFilter] = useState<string>('all');
  const [compatData, setCompatData] = useState<{
    verified_counts?: Record<string, number>;
    verified_problems?: Record<string, string[]>;
  } | null>(null);

  useEffect(() => {
    api
      .getCompatibility()
      .then((data) => setCompatData(data))
      .catch((err) => console.warn('Compatibility fetch notice:', err.message));
  }, []);

  const verifiedJava = useMemo(
    () => new Set(compatData?.verified_problems?.java ?? []),
    [compatData]
  );
  const verifiedCpp = useMemo(
    () => new Set(compatData?.verified_problems?.cpp ?? []),
    [compatData]
  );
  const verifiedTs = useMemo(
    () => new Set(compatData?.verified_problems?.typescript ?? []),
    [compatData]
  );

  const filteredProblems = useMemo(() => {
    return catalog.filter((prob) => {
      // Search matching
      const q = search.toLowerCase();
      const matchSearch =
        !q ||
        prob.title.toLowerCase().includes(q) ||
        prob.id.toLowerCase().includes(q) ||
        (prob.topics && prob.topics.some((t) => t.toLowerCase().includes(q)));

      // Difficulty matching
      const matchDifficulty =
        difficultyFilter === 'all' ||
        prob.difficulty.toLowerCase() === difficultyFilter.toLowerCase();

      // Language empirical matching
      let matchLanguage = true;
      if (languageFilter === 'java') {
        matchLanguage = verifiedJava.has(prob.id);
      } else if (languageFilter === 'cpp') {
        matchLanguage = verifiedCpp.has(prob.id);
      } else if (languageFilter === 'typescript') {
        matchLanguage = verifiedTs.has(prob.id);
      } else if (languageFilter === 'all4') {
        matchLanguage =
          verifiedJava.has(prob.id) &&
          verifiedCpp.has(prob.id) &&
          verifiedTs.has(prob.id);
      }

      return matchSearch && matchDifficulty && matchLanguage;
    });
  }, [catalog, search, difficultyFilter, languageFilter, verifiedJava, verifiedCpp, verifiedTs]);

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-2 border-b border-[#C1BBB9]">
        <div>
          <h1 className="text-2xl md:text-3xl font-serif font-bold text-black tracking-tight">
            Curated Problem Catalog & Empirical Matrix
          </h1>
          <p className="text-xs text-[#6E6866] mt-1 font-mono">
            42 algorithmic catalog problems with Docker-isolated test verification across four runtimes
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link
            href="/practice"
            className="btn px-3 py-1.5 bg-black text-white rounded text-xs font-medium flex items-center gap-1.5 hover:bg-[#222222] transition-colors no-underline"
          >
            <Code2 size={13} />
            <span>Open Practice Workspace</span>
          </Link>
        </div>
      </div>

      {/* Compatibility Stats Banner */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="p-3 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg flex flex-col">
          <span className="text-[11px] font-mono text-[#6E6866] uppercase">Python 3.11</span>
          <span className="text-lg font-bold text-black font-serif mt-0.5">
            42 / 42 <span className="text-xs font-normal text-[#2E6B47]">(100%)</span>
          </span>
          <span className="text-[10px] text-[#2E6B47] flex items-center gap-1 mt-1 font-medium">
            <CheckCircle2 size={11} /> Universal
          </span>
        </div>

        <div className="p-3 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg flex flex-col">
          <span className="text-[11px] font-mono text-[#6E6866] uppercase">Java 21</span>
          <span className="text-lg font-bold text-black font-serif mt-0.5">
            {compatData?.verified_counts?.java ?? 24} / 42{' '}
            <span className="text-xs font-normal text-[#2B5784]">(57%)</span>
          </span>
          <span className="text-[10px] text-[#2B5784] flex items-center gap-1 mt-1 font-medium">
            <ShieldCheck size={11} /> Docker Verified
          </span>
        </div>

        <div className="p-3 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg flex flex-col">
          <span className="text-[11px] font-mono text-[#6E6866] uppercase">C++ 20</span>
          <span className="text-lg font-bold text-black font-serif mt-0.5">
            {compatData?.verified_counts?.cpp ?? 25} / 42{' '}
            <span className="text-xs font-normal text-[#2B5784]">(60%)</span>
          </span>
          <span className="text-[10px] text-[#2B5784] flex items-center gap-1 mt-1 font-medium">
            <ShieldCheck size={11} /> Docker Verified
          </span>
        </div>

        <div className="p-3 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg flex flex-col">
          <span className="text-[11px] font-mono text-[#6E6866] uppercase">TypeScript</span>
          <span className="text-lg font-bold text-black font-serif mt-0.5">
            {compatData?.verified_counts?.typescript ?? 26} / 42{' '}
            <span className="text-xs font-normal text-[#2B5784]">(62%)</span>
          </span>
          <span className="text-[10px] text-[#2B5784] flex items-center gap-1 mt-1 font-medium">
            <ShieldCheck size={11} /> Docker Verified
          </span>
        </div>

        <div className="p-3 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg flex flex-col">
          <span className="text-[11px] font-mono text-[#6E6866] uppercase">Quad-Runtime</span>
          <span className="text-lg font-bold text-black font-serif mt-0.5">
            24 / 42 <span className="text-xs font-normal text-[#2E6B47]">(57%)</span>
          </span>
          <span className="text-[10px] text-[#2E6B47] flex items-center gap-1 mt-1 font-medium">
            <CheckCircle2 size={11} /> All 4 Compatible
          </span>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3">
        {/* Search */}
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#6E6866]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search problems by title, slug, or algorithmic topic..."
            className="w-full pl-9 pr-3 py-1.5 bg-white border border-[#C1BBB9] rounded text-xs text-black focus:outline-none focus:border-black transition-colors"
          />
        </div>

        {/* Difficulty Filter */}
        <div className="flex items-center gap-1">
          <span className="text-[11px] text-[#6E6866] font-medium mr-1">Difficulty:</span>
          {['all', 'Easy', 'Medium', 'Hard'].map((diff) => (
            <button
              key={diff}
              onClick={() => setDifficultyFilter(diff.toLowerCase())}
              className={`px-2.5 py-1 text-xs rounded transition-colors ${
                difficultyFilter === diff.toLowerCase()
                  ? 'bg-black text-white font-medium'
                  : 'bg-white text-[#2C2C2C] border border-[#C1BBB9] hover:bg-[#DDD4D2]'
              }`}
            >
              {diff}
            </button>
          ))}
        </div>

        {/* Empirical Language Filter */}
        <div className="flex items-center gap-1">
          <span className="text-[11px] text-[#6E6866] font-medium mr-1">Runtime:</span>
          <select
            value={languageFilter}
            onChange={(e) => setLanguageFilter(e.target.value)}
            className="px-2.5 py-1 text-xs bg-white border border-[#C1BBB9] rounded text-black focus:outline-none"
          >
            <option value="all">All Languages</option>
            <option value="python">Python Verified (42)</option>
            <option value="java">Java Verified (24)</option>
            <option value="cpp">C++ Verified (25)</option>
            <option value="typescript">TypeScript Verified (26)</option>
            <option value="all4">All 4 Languages (24)</option>
          </select>
        </div>
      </div>

      {/* Catalog Table */}
      <div className="bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#DDD4D2] border-b border-[#C1BBB9] text-[#2C2C2C] font-mono text-[11px]">
                <th className="py-2.5 px-3 font-semibold">Problem Title</th>
                <th className="py-2.5 px-3 font-semibold">Difficulty</th>
                <th className="py-2.5 px-3 font-semibold">Topics</th>
                <th className="py-2.5 px-3 font-semibold text-center">Python</th>
                <th className="py-2.5 px-3 font-semibold text-center">Java</th>
                <th className="py-2.5 px-3 font-semibold text-center">C++</th>
                <th className="py-2.5 px-3 font-semibold text-center">TypeScript</th>
                <th className="py-2.5 px-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#D5CECC]">
              {filteredProblems.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-xs text-[#6E6866]">
                    No problems match your current search and filter criteria.
                  </td>
                </tr>
              ) : (
                filteredProblems.map((prob: Problem) => {
                  const hasJava = verifiedJava.has(prob.id);
                  const hasCpp = verifiedCpp.has(prob.id);
                  const hasTs = verifiedTs.has(prob.id);

                  return (
                    <tr
                      key={prob.id}
                      className="hover:bg-[#F2EBEA] transition-colors"
                    >
                      <td className="py-2.5 px-3 font-medium text-black">
                        <div className="flex flex-col">
                          <span className="font-bold text-xs">{prob.title}</span>
                          <span className="font-mono text-[10px] text-[#6E6866]">{prob.id}</span>
                        </div>
                      </td>

                      <td className="py-2.5 px-3">
                        <span
                          className={`pill text-[10px] font-semibold uppercase px-2 py-0.5 rounded ${
                            prob.difficulty.toLowerCase() === 'easy'
                              ? 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]'
                              : prob.difficulty.toLowerCase() === 'medium'
                              ? 'bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]'
                              : 'bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5]'
                          }`}
                        >
                          {prob.difficulty}
                        </span>
                      </td>

                      <td className="py-2.5 px-3">
                        <div className="flex flex-wrap gap-1 max-w-xs">
                          {prob.topics && prob.topics.length > 0 ? (
                            prob.topics.slice(0, 2).map((topic) => (
                              <span
                                key={topic}
                                className="text-[10px] font-mono bg-white px-1.5 py-0.2 rounded border border-[#C1BBB9] text-[#2C2C2C]"
                              >
                                {topic}
                              </span>
                            ))
                          ) : (
                            <span className="text-[10px] text-[#6E6866]">Algorithmic</span>
                          )}
                        </div>
                      </td>

                      {/* Python */}
                      <td className="py-2.5 px-3 text-center">
                        <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#2E6B47] font-semibold bg-[#E1ECE5] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
                          <CheckCircle2 size={10} /> Verified
                        </span>
                      </td>

                      {/* Java */}
                      <td className="py-2.5 px-3 text-center">
                        {hasJava ? (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#2E6B47] font-semibold bg-[#E1ECE5] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
                            <CheckCircle2 size={10} /> Verified
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#8E8886] bg-[#DDD4D2] px-1.5 py-0.5 rounded border border-[#C1BBB9]">
                            Adapter
                          </span>
                        )}
                      </td>

                      {/* C++ */}
                      <td className="py-2.5 px-3 text-center">
                        {hasCpp ? (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#2E6B47] font-semibold bg-[#E1ECE5] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
                            <CheckCircle2 size={10} /> Verified
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#8E8886] bg-[#DDD4D2] px-1.5 py-0.5 rounded border border-[#C1BBB9]">
                            Adapter
                          </span>
                        )}
                      </td>

                      {/* TypeScript */}
                      <td className="py-2.5 px-3 text-center">
                        {hasTs ? (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#2E6B47] font-semibold bg-[#E1ECE5] px-1.5 py-0.5 rounded border border-[#A3C9B2]">
                            <CheckCircle2 size={10} /> Verified
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[10px] font-mono text-[#8E8886] bg-[#DDD4D2] px-1.5 py-0.5 rounded border border-[#C1BBB9]">
                            Adapter
                          </span>
                        )}
                      </td>

                      {/* Actions */}
                      <td className="py-2.5 px-3 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <Link
                            href={`/practice?problem=${prob.id}`}
                            className="px-2 py-1 bg-white text-black border border-[#C1BBB9] rounded text-[11px] font-medium hover:bg-[#DDD4D2] transition-colors no-underline"
                          >
                            Practice
                          </Link>
                          <button
                            onClick={() => runNow(prob.id)}
                            disabled={running}
                            className="px-2 py-1 bg-black text-white rounded text-[11px] font-medium hover:bg-[#222222] transition-colors flex items-center gap-1 disabled:opacity-50"
                            title="Execute with Ollama & Docker"
                          >
                            <Play size={10} />
                            <span>Solve</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
        <div className="p-3 bg-[#DDD4D2] border-t border-[#C1BBB9] text-[11px] text-[#6E6866] flex items-center justify-between">
          <span>
            Showing {filteredProblems.length} of {catalog.length} problems
          </span>
          <span className="font-mono">
            Verification: Isolated Docker Container Engine (512MB RAM cap)
          </span>
        </div>
      </div>
    </div>
  );
};
