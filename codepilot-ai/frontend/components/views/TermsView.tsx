'use client';

import React from 'react';
import Link from 'next/link';
import { BookOpen, ShieldCheck, ArrowLeft, CheckCircle2, AlertTriangle } from 'lucide-react';

export const TermsView: React.FC = () => {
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
        <div className="flex items-center gap-2 text-black">
          <BookOpen size={24} />
          <span className="text-xs font-mono uppercase font-bold tracking-wider text-[#6E6866]">
            Legal Agreements & Open-Source Terms
          </span>
        </div>
        <h1 className="text-3xl md:text-4xl font-serif font-bold text-black tracking-tight">
          Terms of Service
        </h1>
        <p className="text-xs text-[#6E6866] font-mono">
          Last Updated: November 2026 • CodePilot AI Universal Algorithmic Practice Runtime
        </p>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-2">
          <span className="font-bold text-xs font-mono uppercase text-black">
            Open-Source Licensing
          </span>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            CodePilot AI is distributed under the MIT Open Source License. You are free to inspect, modify, fork, and self-host the software according to the terms of the license.
          </p>
        </div>

        <div className="p-4 bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg shadow-sm flex flex-col gap-2">
          <span className="font-bold text-xs font-mono uppercase text-[#A6342E]">
            Platform Compliance & Responsibility
          </span>
          <p className="text-xs text-[#6E6866] leading-relaxed">
            Users must comply with the Terms of Service of third-party platforms (including LeetCode and GitHub). CodePilot AI enforces an explicit confirmation gate on submissions.
          </p>
        </div>
      </div>

      {/* Detailed Legal Sections */}
      <div className="flex flex-col gap-6 text-xs text-[#2C2C2C] leading-relaxed">
        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            1. Acceptance of Terms
          </h2>
          <p>
            By downloading, installing, running, or accessing CodePilot AI (including the web dashboard, FastAPI backend, and browser extension), you agree to be bound by these Terms of Service. If you do not agree with any provision, discontinue use and uninstall the software.
          </p>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            2. Local Execution and System Requirements
          </h2>
          <p>
            CodePilot AI is local-first software. You acknowledge that:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>You are responsible for provisioning the hardware and software prerequisites, including Docker Desktop and Ollama.</li>
            <li>Local code execution inside Docker containers consumes host CPU and memory resources. You are responsible for ensuring sufficient available system capacity.</li>
            <li>CodePilot AI is designed to run non-destructively; however, all automated executions and scheduled runs are executed at your own discretion.</li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            3. Third-Party Platform Policies and Acceptable Use
          </h2>
          <p>
            CodePilot AI provides developer tools for educational and personal skill development. When using integrations:
          </p>
          <ul className="list-disc pl-5 space-y-1 text-[#6E6866]">
            <li>
              <strong className="text-black">LeetCode Policy Compliance:</strong> You agree not to use CodePilot AI to cheat in live competitions, graded assessments, or hiring evaluations. Automatic LeetCode submissions are intentionally disabled by default. You assume full responsibility for any submissions transmitted using your session credentials.
            </li>
            <li>
              <strong className="text-black">GitHub Usage:</strong> Repository synchronization uses standard Git commits. You are responsible for maintaining your repository permissions, branch protection rules, and access control.
            </li>
            <li>
              <strong className="text-black">No Abuse:</strong> You agree not to abuse third-party APIs, execute denial-of-service attacks, or bypass security access restrictions.
            </li>
          </ul>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            4. Disclaimer of Warranty
          </h2>
          <div className="p-3 bg-[#F2EBEA] border border-[#D5CECC] rounded font-mono text-[11px] text-[#2C2C2C]">
            THE SOFTWARE IS PROVIDED &quot;AS IS&quot;, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES, OR OTHER LIABILITY ARISING FROM THE USE OF THE SOFTWARE.
          </div>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            5. Limitation of Liability
          </h2>
          <p>
            To the maximum extent permitted by applicable law, neither the developers, contributors, nor maintainers of CodePilot AI shall be liable for any indirect, incidental, special, consequential, or punitive damages, including loss of data, loss of account standing, hardware damage, or interruption of business arising out of the use or inability to use this software.
          </p>
        </section>

        <section className="flex flex-col gap-2">
          <h2 className="text-base font-serif font-bold text-black m-0">
            6. Changes and Termination
          </h2>
          <p>
            We reserve the right to modify these Terms at any time by updating this document in the public repository. Your continued use of CodePilot AI following any changes constitutes acceptance of the modified Terms.
          </p>
        </section>
      </div>
    </div>
  );
};
