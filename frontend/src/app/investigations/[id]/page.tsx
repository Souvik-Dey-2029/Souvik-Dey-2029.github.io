"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import {
  ShieldAlert,
  Play,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  History,
  Terminal,
  FileCode2,
  ExternalLink,
} from "lucide-react";

export default function InvestigationDetailPage() {
  const [activeTab, setActiveTab] = useState<"replay" | "patch" | "ast">("replay");
  const [isRunning, setIsRunning] = useState(false);
  const [replaySuccess, setReplaySuccess] = useState(false);

  const triggerReplay = () => {
    setIsRunning(true);
    setTimeout(() => {
      setIsRunning(false);
      setReplaySuccess(true);
    }, 1500);
  };

  return (
    <AppShell>
      <div className="space-y-6 animate-fade-in-up">
        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b-2 border-er-border">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono font-bold text-er-text-secondary">
                EXP-2016-001-THEDAO
              </span>
              <Badge variant="high">Reentrancy</Badge>
            </div>
            <h1 className="font-display text-2xl sm:text-3xl font-black text-er-text tracking-tight">
              The DAO Reentrancy Hack Investigation
            </h1>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={triggerReplay}
              disabled={isRunning}
              className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-2 shadow-er-sm"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{isRunning ? "Running Foundry..." : "Execute Replay"}</span>
            </button>
          </div>
        </div>

        {/* Tab Selection */}
        <div className="flex items-center gap-2 border-b-2 border-er-border pb-2">
          <button
            onClick={() => setActiveTab("replay")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "replay"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Controlled Replay
          </button>
          <button
            onClick={() => setActiveTab("patch")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "patch"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            Patch Verification
          </button>
          <button
            onClick={() => setActiveTab("ast")}
            className={`px-3 py-1.5 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
              activeTab === "ast"
                ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
            }`}
          >
            AST & Call Graph
          </button>
        </div>

        {/* Content Box */}
        {activeTab === "replay" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 neo-card p-6 space-y-4">
              <h2 className="font-display font-bold text-base text-er-text">
                Foundry Attack Simulation
              </h2>
              <p className="text-xs text-er-text-secondary leading-relaxed font-medium">
                Executes the exact attack contract against the local isolated EVM instance using Forge.
              </p>

              <div className="border-2 border-er-border rounded-er-md p-4 bg-er-code-bg font-mono text-xs text-er-code-text space-y-2">
                <div className="text-er-accent-dark font-bold">$ forge test --match-contract TheDAOHackTest -vvvv</div>
                <div className="text-er-text-secondary">[⠒] Compiling 2 files with 0.8.20...</div>
                {replaySuccess ? (
                  <>
                    <div className="text-er-danger font-bold">[FAIL. Reason: ReentrancyStealSuccessful]</div>
                    <div className="text-er-text-secondary">  ├─ [12400] DAO::splitDAO(1, 0xAttacker)</div>
                    <div className="text-er-accent">  │   ├─ [0] 0xAttacker::fallback() [reentered]</div>
                    <div className="text-er-danger font-bold">Suite result: FAILED. 1 passed; 1 failed; 0 skipped.</div>
                  </>
                ) : (
                  <div className="text-er-text-secondary">Ready to execute harness. Click Execute Replay above.</div>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 neo-card p-6 space-y-4">
              <h2 className="font-display font-bold text-base text-er-text">
                Attack Preconditions
              </h2>
              <ul className="text-xs space-y-2 font-mono">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-er-accent-dark" />
                  <span>State balance update occurs after transfer</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-er-accent-dark" />
                  <span>External call carries sufficient gas stipend</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-er-accent-dark" />
                  <span>No reentrancy guard implemented</span>
                </li>
              </ul>
            </div>
          </div>
        )}

        {activeTab === "patch" && (
          <div className="neo-card p-6 space-y-4">
            <h2 className="font-display font-bold text-base text-er-text">
              Recommended Mitigation & Verification
            </h2>
            <p className="text-xs text-er-text-secondary font-medium">
              Checks-Effects-Interactions (CEI) Pattern or OpenZeppelin ReentrancyGuard.
            </p>
            <div className="p-4 bg-er-surface-alt border-2 border-er-border rounded-er-md font-mono text-xs space-y-1">
              <p className="text-er-text-secondary">// 1. Update internal balance FIRST</p>
              <p className="text-er-accent-dark font-bold">balances[msg.sender] -= amount;</p>
              <p className="text-er-text-secondary">// 2. Execute external call SECOND</p>
              <p>(bool success, ) = msg.sender.call&#123;value: amount&#125;("");</p>
            </div>
          </div>
        )}

        {activeTab === "ast" && (
          <div className="neo-card p-6 space-y-4">
            <h2 className="font-display font-bold text-base text-er-text">
              Solidity AST Node Analysis
            </h2>
            <div className="p-4 bg-er-code-bg text-er-code-text font-mono text-xs rounded-er-md border-2 border-er-border">
              FunctionDefinition: "splitDAO" -&gt; ExpressionStatement -&gt; MemberAccess: "call"
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
