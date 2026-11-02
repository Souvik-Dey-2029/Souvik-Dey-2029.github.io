import React from "react";
import Link from "next/link";
import {
  ShieldAlert,
  Terminal,
  History,
  FileCode2,
  Cpu,
  ArrowRight,
  CheckCircle2,
  Database,
  Layers,
  Bug,
  AlertTriangle,
  Play,
  Search,
  ExternalLink,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col selection:bg-indigo-600 selection:text-white">
      {/* 1. Top Navigation Bar */}
      <header className="border-b border-[#232836] bg-[#0B0D12]/95 backdrop-blur-md sticky top-0 z-50 px-6 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-white shadow-md shadow-indigo-900/40">
              <ShieldAlert className="w-4 h-4" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-semibold text-base text-[#F4F6FA] tracking-tight group-hover:text-indigo-400 transition-colors">
                ExploitReplay
              </span>
              <span className="text-[10px] font-mono uppercase bg-[#171B24] border border-[#232836] text-[#929BAA] px-1.5 py-0.5 rounded">
                Beta
              </span>
            </div>
          </Link>
        </div>

        {/* Center links */}
        <nav className="hidden md:flex items-center gap-6 text-xs text-[#929BAA] font-medium">
          <a href="#features" className="hover:text-[#F4F6FA] transition-colors">
            Features
          </a>
          <a href="#how-it-works" className="hover:text-[#F4F6FA] transition-colors">
            How It Works
          </a>
          <Link href="/knowledge-base" className="hover:text-[#F4F6FA] transition-colors">
            Exploit Corpus
          </Link>
          <Link href="/workspace" className="hover:text-[#F4F6FA] transition-colors">
            Contract Workspace
          </Link>
        </nav>

        {/* Right Actions */}
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-xs text-[#929BAA] hover:text-[#F4F6FA] px-3 py-1.5 rounded transition-colors"
          >
            Sign In
          </Link>
          <Link
            href="/analyses/new"
            className="text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-2 rounded-md transition-all shadow-sm shadow-indigo-600/30 flex items-center gap-1.5"
          >
            <Terminal className="w-3.5 h-3.5" />
            Start Investigating
          </Link>
        </div>
      </header>

      {/* 2. Hero Section: 2-Column Professional Developer Tool Layout */}
      <section className="relative px-6 py-16 md:py-24 max-w-7xl mx-auto w-full">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* Left Column: Copy & Actions */}
          <div className="lg:col-span-6 space-y-6 text-left">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-indigo-500/30 bg-indigo-950/30 text-indigo-400 text-xs font-mono">
              <span className="w-2 h-2 rounded-full bg-indigo-400 animate-pulse" />
              Smart Contract Security Platform
            </div>

            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-[#F4F6FA] leading-[1.15]">
              Investigate Smart Contracts.{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-indigo-300 to-violet-400">
                Learn From Real Exploits.
              </span>
            </h1>

            <p className="text-sm sm:text-base text-[#929BAA] leading-relaxed max-w-xl">
              ExploitReplay combines static security analysis, historical exploit intelligence, and controlled testing to help developers investigate vulnerabilities with evidence.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                href="/analyses/new"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs sm:text-sm transition-all shadow-lg shadow-indigo-600/25"
              >
                Start Investigating
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-[#171B24] hover:bg-[#1E232F] text-[#F4F6FA] border border-[#232836] font-medium text-xs sm:text-sm transition-colors"
              >
                Explore Demo
              </Link>
            </div>

            <div className="pt-4 flex items-center gap-6 text-xs text-[#929BAA] font-mono border-t border-[#232836]/60">
              <div className="flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Zero Fabricated Alerts</span>
              </div>
              <div className="flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Curated Incident Corpus</span>
              </div>
              <div className="flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Sandboxed Replay</span>
              </div>
            </div>
          </div>

          {/* Right Column: High-Fidelity Security Analysis Terminal Preview */}
          <div className="lg:col-span-6 w-full">
            <div className="border border-[#232836] rounded-xl bg-[#11141B] shadow-2xl overflow-hidden">
              {/* Terminal Window Title Bar */}
              <div className="bg-[#171B24] border-b border-[#232836] px-4 py-3 flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <div className="flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded-full bg-red-500/80 inline-block" />
                    <span className="w-3 h-3 rounded-full bg-amber-500/80 inline-block" />
                    <span className="w-3 h-3 rounded-full bg-emerald-500/80 inline-block" />
                  </div>
                  <span className="ml-2 font-mono text-[#F4F6FA] font-medium text-[11px]">
                    VaultRouter.sol — Security Engine
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-mono uppercase bg-indigo-950/60 text-indigo-400 border border-indigo-800/50 px-2 py-0.5 rounded">
                    ANALYSIS: COMPLETED
                  </span>
                </div>
              </div>

              {/* Terminal Body */}
              <div className="p-4 sm:p-5 font-mono text-xs space-y-3.5 bg-[#0E1118]">
                {/* Command executed */}
                <div className="text-slate-400 text-[11px] pb-2 border-b border-[#232836]/60">
                  <span className="text-indigo-400 font-bold">$</span> exploitreplay scan --contract VaultRouter.sol --compiler 0.8.20
                </div>

                {/* Progress Pipeline */}
                <div className="space-y-1 text-[11px]">
                  <div className="flex items-center justify-between text-[#929BAA]">
                    <span>[1/4] AST & Control Flow Graph Generation</span>
                    <span className="text-emerald-400">100%</span>
                  </div>
                  <div className="flex items-center justify-between text-[#929BAA]">
                    <span>[2/4] Cross-Contract Taint Propagation</span>
                    <span className="text-emerald-400">100%</span>
                  </div>
                  <div className="flex items-center justify-between text-[#929BAA]">
                    <span>[3/4] Historical Incident Corpus Matching</span>
                    <span className="text-emerald-400">100%</span>
                  </div>
                </div>

                {/* Vulnerability Finding Card Inside Terminal */}
                <div className="p-3.5 rounded-lg bg-[#171B24] border border-amber-800/40 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] uppercase font-mono font-bold bg-amber-950/80 text-amber-400 border border-amber-800/60 px-2 py-0.5 rounded">
                      High Risk: Reentrancy (CEI Pattern)
                    </span>
                    <span className="text-[10px] text-slate-400">Line 24</span>
                  </div>

                  {/* Code snippet with highlight */}
                  <div className="p-2.5 rounded bg-[#0B0D12] border border-[#232836] text-[11px] text-slate-300">
                    <p className="text-slate-500">22  require(balances[msg.sender] &gt;= amount);</p>
                    <p className="text-red-400 font-semibold bg-red-950/30 px-1 py-0.5 rounded">
                      23  (bool sent, ) = msg.sender.call&#123;value: amount&#125;("");
                    </p>
                    <p className="text-amber-400">24  balances[msg.sender] -= amount; // State update after call</p>
                  </div>

                  {/* Corpus match reference */}
                  <div className="flex items-center justify-between text-[11px] pt-1 text-slate-400 border-t border-[#232836]/60">
                    <span className="flex items-center gap-1.5 text-indigo-300">
                      <History className="w-3.5 h-3.5 text-indigo-400" />
                      Corpus Match: The DAO Hack (2016)
                    </span>
                    <span className="text-emerald-400 font-mono">Similarity: 92%</span>
                  </div>
                </div>

                {/* Status bar */}
                <div className="pt-1 flex items-center justify-between text-[10px] text-[#929BAA]">
                  <span>Foundry Replay Harness: READY</span>
                  <Link
                    href="/findings"
                    className="text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1 font-medium"
                  >
                    Open Investigation &rarr;
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Features Section */}
      <section id="features" className="px-6 py-20 border-t border-[#232836] bg-[#11141B]/30">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#F4F6FA] tracking-tight">
              Engineered for smart contract security researchers
            </h2>
            <p className="mt-2.5 text-xs sm:text-sm text-[#929BAA]">
              Moving beyond noisy static alerts to grounded, evidence-based vulnerability verification.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
            {/* Feature 1 */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] hover:border-indigo-500/40 transition-colors flex flex-col justify-between">
              <div>
                <div className="w-9 h-9 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <Cpu className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-[#F4F6FA] mb-1.5">
                  Static Security Analysis
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  AST linting, control-flow mapping, and taint propagation targeting reentrancy, unchecked low-level calls, and dangerous opcode executions.
                </p>
              </div>
            </div>

            {/* Feature 2 */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] hover:border-indigo-500/40 transition-colors flex flex-col justify-between">
              <div>
                <div className="w-9 h-9 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <History className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-[#F4F6FA] mb-1.5">
                  Historical Exploit Intelligence
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Correlates code signatures with vetted historical incidents (The DAO, Lendf.Me, Parity), providing real-world context and proven preconditions.
                </p>
              </div>
            </div>

            {/* Feature 3 */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] hover:border-indigo-500/40 transition-colors flex flex-col justify-between">
              <div>
                <div className="w-9 h-9 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <Bug className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-[#F4F6FA] mb-1.5">
                  Evidence-Based Investigation
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Dedicated investigation workspaces displaying affected code windows, attack preconditions, similarity scores, and verification status toggles.
                </p>
              </div>
            </div>

            {/* Feature 4 */}
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] hover:border-indigo-500/40 transition-colors flex flex-col justify-between">
              <div>
                <div className="w-9 h-9 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <Terminal className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-semibold text-[#F4F6FA] mb-1.5">
                  Controlled Security Testing
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Foundry/Anvil compatible test harness structures designed for isolated local replay without exposing code or keys to live networks.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. How It Works Section: Structured Responsive Horizontal Workflow */}
      <section id="how-it-works" className="px-6 py-20 border-t border-[#232836]">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-xl mx-auto mb-14">
            <h2 className="text-2xl font-bold text-[#F4F6FA] tracking-tight">
              Investigation Workflow
            </h2>
            <p className="mt-2 text-xs sm:text-sm text-[#929BAA]">
              From raw Solidity source to actionable, verified security intelligence.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] relative">
              <span className="font-mono text-xs text-indigo-400 font-bold bg-indigo-950/40 px-2 py-0.5 rounded border border-indigo-800/40">
                01
              </span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-3 mb-1">
                Upload Contract
              </h4>
              <p className="text-xs text-[#929BAA] leading-relaxed">
                Securely upload Solidity contracts into private isolated project workspaces with compiler version targets.
              </p>
            </div>

            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] relative">
              <span className="font-mono text-xs text-indigo-400 font-bold bg-indigo-950/40 px-2 py-0.5 rounded border border-indigo-800/40">
                02
              </span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-3 mb-1">
                Investigate Findings
              </h4>
              <p className="text-xs text-[#929BAA] leading-relaxed">
                Review discovered vulnerabilities in the interactive Monaco editor with precise line highlights and severity tiers.
              </p>
            </div>

            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] relative">
              <span className="font-mono text-xs text-indigo-400 font-bold bg-indigo-950/40 px-2 py-0.5 rounded border border-indigo-800/40">
                03
              </span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-3 mb-1">
                Retrieve Historical Evidence
              </h4>
              <p className="text-xs text-[#929BAA] leading-relaxed">
                Correlate identified flaws against vetted real-world Web3 exploit writeups and known attack preconditions.
              </p>
            </div>

            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836] relative">
              <span className="font-mono text-xs text-indigo-400 font-bold bg-indigo-950/40 px-2 py-0.5 rounded border border-indigo-800/40">
                04
              </span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-3 mb-1">
                Verify With Testing
              </h4>
              <p className="text-xs text-[#929BAA] leading-relaxed">
                Validate vulnerabilities with reproducible local Foundry harnesses and generate comprehensive audit reports.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Minimal Footer */}
      <footer className="mt-auto border-t border-[#232836] bg-[#0B0D12] py-8 px-6 text-xs text-[#929BAA]">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="w-4 h-4 text-indigo-500" />
            <span className="font-semibold text-[#F4F6FA]">ExploitReplay</span>
            <span>— Smart Contract Security Platform</span>
          </div>
          <div className="flex items-center gap-6 text-[#929BAA]">
            <Link href="/dashboard" className="hover:text-[#F4F6FA] transition-colors">
              Dashboard
            </Link>
            <Link href="/workspace" className="hover:text-[#F4F6FA] transition-colors">
              Workspace
            </Link>
            <Link href="/knowledge-base" className="hover:text-[#F4F6FA] transition-colors">
              Knowledge Base
            </Link>
            <a
              href="https://github.com"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#F4F6FA] transition-colors inline-flex items-center gap-1"
            >
              GitHub <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <p>© 2026 ExploitReplay. Designed for technical security research.</p>
        </div>
      </footer>
    </div>
  );
}
