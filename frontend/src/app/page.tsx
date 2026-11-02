import React from "react";
import Link from "next/link";
import {
  ShieldAlert,
  Terminal,
  CheckCircle2,
  Database,
  ArrowRight,
  History,
  Layers,
  Bug,
  Cpu,
  ExternalLink,
} from "lucide-react";
import SecurityDataField from "@/components/background/SecurityDataField";
import CustomCursor from "@/components/background/CustomCursor";
import { AnimatedText } from "@/components/motion/AnimatedText";
import { HeroTerminal3D } from "@/components/motion/HeroTerminal3D";
import { MagneticButton } from "@/components/motion/MagneticButton";
import { RevealOnScroll } from "@/components/motion/RevealOnScroll";
import { SecurityGeometry } from "@/components/motion/SecurityGeometry";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-er-bg text-er-text flex flex-col selection:bg-er-accent selection:text-er-text relative overflow-x-hidden">
      {/* 1. Security Intelligence Data Field & Custom Magnetic Cursor */}
      <SecurityDataField />
      <CustomCursor />
      <SecurityGeometry />

      {/* 2. Top Navigation Bar */}
      <header className="border-b-2 border-er-border bg-er-surface/90 backdrop-blur-md sticky top-0 z-40 px-6 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm group-hover:rotate-6 transition-transform">
              <ShieldAlert className="w-4 h-4 stroke-[2.5]" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-display font-bold text-lg text-er-text tracking-tight">
                ExploitReplay
              </span>
              <span className="text-[10px] font-mono font-bold uppercase bg-er-surface-alt border border-er-border text-er-text px-1.5 py-0.2 rounded-er-sm">
                Beta
              </span>
            </div>
          </Link>
        </div>

        {/* Center links */}
        <nav className="hidden md:flex items-center gap-6 text-xs text-er-text-secondary font-semibold">
          <a href="#features" className="hover:text-er-text transition-colors">
            Features
          </a>
          <a href="#how-it-works" className="hover:text-er-text transition-colors">
            How It Works
          </a>
          <Link href="/knowledge-base" className="hover:text-er-text transition-colors">
            Exploit Corpus
          </Link>
          <Link href="/workspace" className="hover:text-er-text transition-colors">
            Workspace
          </Link>
        </nav>

        {/* Right Actions */}
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-xs font-semibold text-er-text-secondary hover:text-er-text px-3 py-1.5 transition-colors"
          >
            Sign In
          </Link>
          <MagneticButton>
            <Link
              href="/analyses/new"
              className="neo-btn bg-er-accent text-er-text text-xs font-bold px-3.5 py-2 group shadow-er-sm hover:shadow-er-md"
            >
              <Terminal className="w-3.5 h-3.5 group-hover:rotate-12 transition-transform" />
              <span>Start Investigating</span>
            </Link>
          </MagneticButton>
        </div>
      </header>

      {/* 3. Hero Section: Editorial Neo-Brutalism with 3D Layered Security Terminal */}
      <section className="relative px-6 py-16 md:py-24 max-w-7xl mx-auto w-full z-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* Left Column: Headline, Copy & CTAs */}
          <div className="lg:col-span-6 space-y-6 text-left">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-er-sm border-2 border-er-border bg-er-surface text-er-text text-xs font-mono font-bold shadow-er-sm">
              <span className="text-er-accent-dark font-extrabold">//</span>
              <span>SMART CONTRACT SECURITY PLATFORM</span>
            </div>

            <div className="space-y-2">
              <AnimatedText
                text="INVESTIGATE SMART CONTRACTS."
                className="font-display text-4xl sm:text-6xl font-black tracking-tight text-er-text leading-[1.05]"
              />
              <AnimatedText
                text="LEARN FROM REAL EXPLOITS."
                delay={0.3}
                highlightWord="REAL"
                className="font-display text-4xl sm:text-6xl font-black tracking-tight leading-[1.05]"
              />
            </div>

            <p className="text-sm sm:text-base text-er-text-secondary leading-relaxed max-w-xl font-medium">
              Static analysis, historical exploit intelligence, and controlled replay — unified in one deterministic verification workspace for Solidity developers.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <MagneticButton>
                <Link
                  href="/analyses/new"
                  className="neo-btn bg-er-accent text-er-text font-bold text-sm px-6 py-3.5 shadow-er-md hover:bg-er-accent-dark flex items-center gap-2 group"
                >
                  <span>Start Investigating</span>
                  <ArrowRight className="w-4 h-4 stroke-[2.5] group-hover:translate-x-1 transition-transform" />
                </Link>
              </MagneticButton>
              <MagneticButton>
                <Link
                  href="/dashboard"
                  className="neo-btn bg-er-surface text-er-text font-bold text-sm px-6 py-3.5 border-2 border-er-border shadow-er-md hover:bg-er-surface-alt"
                >
                  Explore Demo
                </Link>
              </MagneticButton>
            </div>

            {/* Staggered Trust Indicators */}
            <div className="pt-6 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono font-bold border-t-2 border-er-border/40">
              <div className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                <CheckCircle2 className="w-4 h-4 text-er-accent-dark" />
                <span>Zero Fabricated Alerts</span>
              </div>
              <div className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                <Database className="w-4 h-4 text-er-accent-dark" />
                <span>Curated Corpus</span>
              </div>
              <div className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                <Terminal className="w-4 h-4 text-er-accent-dark" />
                <span>Sandboxed Replay</span>
              </div>
              <div className="flex items-center gap-1.5 hover:text-er-accent-dark transition-colors">
                <Layers className="w-4 h-4 text-er-accent-dark" />
                <span>Patch Verification</span>
              </div>
            </div>
          </div>

          {/* Right Column: Layered 3D Security Analysis Terminal */}
          <div className="lg:col-span-6 w-full">
            <HeroTerminal3D />
          </div>
        </div>
      </section>

      {/* 4. Features Section with Scroll Reveal */}
      <section id="features" className="px-6 py-20 border-t-2 border-er-border bg-er-surface relative z-10">
        <div className="max-w-7xl mx-auto space-y-12">
          <RevealOnScroll className="text-center max-w-2xl mx-auto space-y-2">
            <h2 className="font-display text-3xl sm:text-4xl font-black text-er-text tracking-tight">
              ENGINEERED FOR CONTRACT AUDITORS
            </h2>
            <p className="text-sm text-er-text-secondary font-medium">
              A comprehensive toolkit bridging static analysis with real-world exploit benchmarks.
            </p>
          </RevealOnScroll>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <RevealOnScroll delay={0.1}>
              <div className="neo-card p-6 space-y-3 h-full">
                <div className="w-10 h-10 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm font-bold">
                  <Cpu className="w-5 h-5" />
                </div>
                <h3 className="font-display font-bold text-base text-er-text">
                  Static Analysis
                </h3>
                <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                  Deep AST extraction, control-flow graph mapping, and vulnerability pattern matching for Solidity 0.8.x contracts.
                </p>
              </div>
            </RevealOnScroll>

            <RevealOnScroll delay={0.2}>
              <div className="neo-card p-6 space-y-3 h-full">
                <div className="w-10 h-10 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm font-bold">
                  <History className="w-5 h-5" />
                </div>
                <h3 className="font-display font-bold text-base text-er-text">
                  Historical Corpus
                </h3>
                <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                  Vetted incident database spanning Cream Finance, Parity Multisig, The DAO, and Euler Finance with reproducible PoCs.
                </p>
              </div>
            </RevealOnScroll>

            <RevealOnScroll delay={0.3}>
              <div className="neo-card p-6 space-y-3 h-full">
                <div className="w-10 h-10 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm font-bold">
                  <Terminal className="w-5 h-5" />
                </div>
                <h3 className="font-display font-bold text-base text-er-text">
                  Sandboxed Replay
                </h3>
                <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                  Execute controlled test suites in isolated Foundry EVM harnesses without exposing sensitive keys or networks.
                </p>
              </div>
            </RevealOnScroll>

            <RevealOnScroll delay={0.4}>
              <div className="neo-card p-6 space-y-3 h-full">
                <div className="w-10 h-10 rounded-er-md bg-er-accent border-2 border-er-border flex items-center justify-center text-er-text shadow-er-sm font-bold">
                  <Layers className="w-5 h-5" />
                </div>
                <h3 className="font-display font-bold text-base text-er-text">
                  Patch Verification
                </h3>
                <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                  Verify suggested mitigations against historical attack vectors to ensure zero regressions before mainnet deployment.
                </p>
              </div>
            </RevealOnScroll>
          </div>
        </div>
      </section>

      {/* 5. Minimal Footer */}
      <footer className="mt-auto border-t-2 border-er-border bg-er-surface-alt py-8 px-6 text-xs text-er-text-secondary relative z-10">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 font-semibold">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-er-accent-dark stroke-[2.5]" />
            <span className="font-display font-bold text-er-text">ExploitReplay</span>
            <span>— Historical Exploit Intelligence Platform</span>
          </div>
          <div className="flex items-center gap-6">
            <Link href="/dashboard" className="hover:text-er-text transition-colors">
              Dashboard
            </Link>
            <Link href="/workspace" className="hover:text-er-text transition-colors">
              Workspace
            </Link>
            <Link href="/knowledge-base" className="hover:text-er-text transition-colors">
              Knowledge Base
            </Link>
            <a
              href="https://github.com"
              target="_blank"
              rel="noreferrer"
              className="hover:text-er-text transition-colors inline-flex items-center gap-1"
            >
              GitHub <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <p>© 2026 ExploitReplay. Built for developer security.</p>
        </div>
      </footer>
    </div>
  );
}
