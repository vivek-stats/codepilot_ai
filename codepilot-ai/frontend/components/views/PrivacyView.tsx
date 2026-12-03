'use client';

import React from 'react';
import Link from 'next/link';
import { ShieldCheck, Lock, HardDrive, Cpu, Terminal, ArrowLeft } from 'lucide-react';

export const PrivacyView: React.FC = () => {
  return (
    <div className="flex flex-col gap-8 max-w-4xl mx-auto py-4">
      {/* Back button */}
      <div>
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-1.5 text-xs text-[#6E6866] hover:text-black font-medium no-underline transition-colors"
        >
          <ArrowLeft size={13} />
          <span>Back to Dashboard</span>
        </Link>
      </div>

      {/* Header */}
      <div className="flex flex-col gap-2 pb-4 border-b border-[#C1BBB9]">
        <div className="flex items-center gap-2 text-[#2E6B47]">
          <ShieldCheck size={24} />
          <span className="text-xs font-mono uppercase font-bold tracking-wider">
            Privacy Policy & Data Security
          </span>
        </div>
        <h1 className="text-3xl md:text-4xl font-serif font-bold text-black tracking-tight">
          Privacy Policy
        </h1>
        <p className="text-xs text-[#6E6866] font-mono">
          Last Updated: November 2026 • CodePilot AI Universal Practice Platform
        </p>
      </div>

      {/* Core Privacy Guarantees */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-2">
          <div className="flex items-center gap-2 text-black">
            <Cpu size={16} />
            <span className="font-bold text-xs uppercase font-mono">100% Local Inference</span>
          </div>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            All algorithmic synthesis is performed on your host machine by local Ollama instances (<code className="font-mono text-black">qwen2.5-coder:3b</code>). No code or prompts are sent to external cloud LLM providers.
          </p>
        </div>

        <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-2">
          <div className="flex items-center gap-2 text-black">
            <Lock size={16} />
            <span className="font-bold text-xs uppercase font-mono">Local Credential Vault</span>
          </div>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            GitHub Personal Access Tokens and LeetCode session cookies reside exclusively in your local configuration database on disk. We operate zero cloud telemetry or centralized storage servers.
          </p>
        </div>

        <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-2">
          <div className="flex items-center gap-2 text-black">
            <HardDrive size={16} />
            <span className="font-bold text-xs uppercase font-mono">Zero Telemetry</span>
          </div>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            CodePilot AI includes zero analytics trackers, advertising cookies, behavioral beacons, or third-party tracking scripts. The software operates entirely within your private environment.
          </p>
        </div>
      </div>

      {/* Detailed Legal and Technical Sections */}
      <div className="flex flex-col gap-6 text-xs text-[#2C2C2C] leading-relaxed">
        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            1. Information Collection and Local Processing
          </h2>
          <p>
            CodePilot AI is designed with an uncompromising local-first architecture. When you install and run CodePilot AI:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>
              <strong className="text-black">Algorithmic Prompts and Code:</strong> Problem descriptions, system prompts, synthesized solutions, and Docker execution traces are generated and processed strictly on <code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">localhost:11434</code> (Ollama) and inside ephemeral Docker containers.
            </li>
            <li>
              <strong className="text-black">Account Credentials:</strong> If you connect GitHub or LeetCode, credentials are stored in your local SQLite database file at <code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">codepilot-ai/data/codepilot.db</code>. They are never uploaded to any remote CodePilot server.
            </li>
            <li>
              <strong className="text-black">Browser Extension Storage:</strong> The Chrome Manifest V3 browser extension communicates solely with your local backend on <code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">http://localhost:8000</code> and direct user-initiated calls to LeetCode. Extension storage (<code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">chrome.storage.local</code>) stores only interface preferences and temporary run caches.
            </li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            2. Docker Container Sandbox Security
          </h2>
          <p>
            All generated code executions occur inside hardened, ephemeral Docker sandbox containers. To safeguard your system:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>All outbound network access is explicitly disabled (<code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">network_mode: none</code>).</li>
            <li>Memory is strictly capped at 512MB per execution.</li>
            <li>Wall-clock execution time is bounded by a rigid 15-second timeout.</li>
            <li>Root file system permissions are restricted, and containers are destroyed immediately upon test completion.</li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            3. Third-Party Platform Interactions
          </h2>
          <p>
            CodePilot AI connects to third-party services only upon your explicit direction:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>
              <strong className="text-black">GitHub:</strong> When repository synchronization is triggered, CodePilot connects directly to the official GitHub API (<code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">api.github.com</code>) using your provided PAT to commit files to your repository.
            </li>
            <li>
              <strong className="text-black">LeetCode:</strong> When you verify your session or confirm a submission, CodePilot connects directly to LeetCode endpoints (<code className="bg-[#EAE2E0] px-1 py-0.5 rounded text-black font-mono">leetcode.com/graphql</code>). Automated submissions are permanently disabled by default to comply with platform standards.
            </li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            4. Data Retention, Export, and Erasure
          </h2>
          <p>
            Because all application state resides locally on your personal storage device:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>You can inspect, export, or back up your execution history at any time through the Execution History audit interface.</li>
            <li>You can instantly purge all execution records and stored tokens by deleting the local SQLite database file or using the Disconnect buttons in the Integrations view.</li>
            <li>Uninstalling the extension or stopping the local Docker daemon completely halts all background processing.</li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            5. Contact and Open-Source Transparency
          </h2>
          <p>
            CodePilot AI is an open-source software project. All source code, Dockerfiles, test suites, and extension manifests are publicly auditable on GitHub. For security questions or vulnerabilities, please file an issue in our open-source repository.
          </p>
        </section>
      </div>
    </div>
  );
};
