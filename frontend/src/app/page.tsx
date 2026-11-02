import React from "react";
import Link from "next/link";
import {
  ShieldAlert,
  Terminal,
  History,
  FileCode2,
  Cpu,
  ArrowRight,
  CheckCircle,
  Database,
  Layers,
  Bug,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col selection:bg-indigo-600 selection:text-white">
      {/* Top Bar */}
      <header className="border-b border-[#232836] bg-[#0B0D12]/90 backdrop-blur-md sticky top-0 z-50 px-6 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center text-white shadow-md shadow-indigo-900/40">
            <ShieldAlert className="w-4 h-4" />
          </div>
          <span className="font-semibold text-base text-[#F4F6FA] tracking-tight">
            ExploitReplay
          </span>
          <span className="text-[10px] font-mono uppercase bg-[#171B24] border border-[#232836] text-[#929BAA] px-1.5 py-0.5 rounded">
            Security Intelligence
          </span>
        </div>
        <div className="flex items-center gap-4">
          <Link
            href="/login"
            className="text-xs text-[#929BAA] hover:text-[#F4F6FA] transition-colors"
          >
            Sign In
          </Link>
          <Link
            href="/dashboard"
            className="text-xs font-medium bg-[#171B24] hover:bg-[#1E232F] text-[#F4F6FA] border border-[#232836] px-3.5 py-1.5 rounded-md transition-colors"
          >
            Open Dashboard
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative px-6 py-24 md:py-32 flex flex-col items-center text-center max-w-4xl mx-auto">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-indigo-500/30 bg-indigo-950/20 text-indigo-400 text-xs font-mono mb-6">
          <Terminal className="w-3.5 h-3.5" />
          Smart Contract Security Platform
        </div>
        <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold tracking-tight text-[#F4F6FA] leading-tight">
          Investigate Solidity contracts with{" "}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-indigo-300 to-purple-400">
            historical exploit intelligence
          </span>
        </h1>
        <p className="mt-6 text-base sm:text-lg text-[#929BAA] max-w-2xl leading-relaxed">
          ExploitReplay pairs deep static analysis with a curated corpus of historical Web3 exploits, controlled execution testing, and evidence-based remediation.
        </p>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/analyses/new"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm transition-all shadow-lg shadow-indigo-600/20"
          >
            Start Investigating
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-md bg-[#171B24] hover:bg-[#1E232F] text-[#F4F6FA] border border-[#232836] font-medium text-sm transition-colors"
          >
            Explore Demo Workspace
          </Link>
        </div>

        {/* Visual Terminal preview */}
        <div className="mt-14 w-full border border-[#232836] rounded-lg bg-[#11141B] p-4 text-left font-mono text-xs shadow-2xl overflow-hidden">
          <div className="flex items-center justify-between pb-3 border-b border-[#232836] text-[#929BAA]">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-red-500/80 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500/80 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/80 inline-block" />
              <span className="ml-2 text-[#929BAA]">analysis-pipeline: Vault.sol</span>
            </div>
            <span className="text-[11px] text-emerald-400">STATUS: MATCH_IDENTIFIED</span>
          </div>
          <div className="pt-3 space-y-1.5 text-[#929BAA]">
            <p className="text-slate-400">
              <span className="text-indigo-400">$</span> exploitreplay scan --contract EtherVault.sol --compiler 0.8.20
            </p>
            <p className="text-slate-500">[1/4] Parsing AST and verifying inheritance graph...</p>
            <p className="text-slate-500">[2/4] Executing static taint analysis across low-level external calls...</p>
            <p className="text-amber-400">
              [!] Finding identified at line 15: External .call&#123;value: amount&#125; precedes balances[msg.sender] -= amount
            </p>
            <p className="text-indigo-300">
              [3/4] Correlating against Historical Exploit Corpus... Match found: The DAO Hack (2016) [Similarity: 92%]
            </p>
            <p className="text-emerald-400">
              [4/4] Report compiled: 1 High Risk, 0 Critical, 0 False Positives confirmed.
            </p>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="px-6 py-20 border-t border-[#232836] bg-[#11141B]/40">
        <div className="max-w-6xl mx-auto">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <h2 className="text-2xl sm:text-3xl font-bold text-[#F4F6FA] tracking-tight">
              Engineered for smart contract security researchers
            </h2>
            <p className="mt-3 text-sm text-[#929BAA]">
              Moving beyond noisy static alerts to grounded, evidence-based vulnerability verification.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-6 rounded-lg bg-[#11141B] border border-[#232836] flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <Cpu className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-[#F4F6FA] mb-2">
                  Static Security Analysis
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Automated detection of reentrancy patterns, unhandled external calls, unchecked transfers, and dangerous authorization practices.
                </p>
              </div>
            </div>

            <div className="p-6 rounded-lg bg-[#11141B] border border-[#232836] flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <History className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-[#F4F6FA] mb-2">
                  Historical Exploit Intelligence
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Correlates code signatures with vetted historical Web3 security incidents, giving developers real-world context and proven preconditions.
                </p>
              </div>
            </div>

            <div className="p-6 rounded-lg bg-[#11141B] border border-[#232836] flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-md bg-[#171B24] border border-[#232836] flex items-center justify-center text-indigo-400 mb-4">
                  <Terminal className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-[#F4F6FA] mb-2">
                  Controlled Testing & Proofs
                </h3>
                <p className="text-xs text-[#929BAA] leading-relaxed">
                  Foundry-compatible test harness design to verify vulnerabilities in isolated local sandboxes without live chain exposure.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="px-6 py-20 border-t border-[#232836]">
        <div className="max-w-5xl mx-auto">
          <div className="text-center max-w-xl mx-auto mb-14">
            <h2 className="text-2xl font-bold text-[#F4F6FA] tracking-tight">
              Investigation Workflow
            </h2>
            <p className="mt-2 text-xs text-[#929BAA]">
              From raw Solidity source to actionable, verified security intelligence.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <span className="font-mono text-xs text-indigo-400 font-semibold">01</span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-2 mb-1">Upload Contract</h4>
              <p className="text-xs text-[#929BAA]">Secure private storage in dedicated project repositories.</p>
            </div>
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <span className="font-mono text-xs text-indigo-400 font-semibold">02</span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-2 mb-1">Static Analysis</h4>
              <p className="text-xs text-[#929BAA]">Control flow and AST inspection targeting common smart contract weaknesses.</p>
            </div>
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <span className="font-mono text-xs text-indigo-400 font-semibold">03</span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-2 mb-1">Corpus Matching</h4>
              <p className="text-xs text-[#929BAA]">Cross-matching with curated historical exploits and attack vectors.</p>
            </div>
            <div className="p-5 rounded-lg bg-[#11141B] border border-[#232836]">
              <span className="font-mono text-xs text-indigo-400 font-semibold">04</span>
              <h4 className="text-sm font-semibold text-[#F4F6FA] mt-2 mb-1">Verified Report</h4>
              <p className="text-xs text-[#929BAA]">Comprehensive remediation plan with exact code diffs and exploit harnesses.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto border-t border-[#232836] bg-[#0B0D12] py-8 px-6 text-center text-xs text-[#929BAA]">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-indigo-500" />
            <span className="font-semibold text-[#F4F6FA]">ExploitReplay</span>
            <span>— Smart Contract Security Platform</span>
          </div>
          <p>© 2026 ExploitReplay. Designed for technical security research.</p>
        </div>
      </footer>
    </div>
  );
}
