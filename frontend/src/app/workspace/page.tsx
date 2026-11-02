"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { SolidityEditor } from "@/components/ui/SolidityEditor";
import { Badge } from "@/components/ui/Badge";
import {
  Play,
  CheckCircle2,
  AlertTriangle,
  History,
  FileCode2,
  Terminal,
  Bug,
  ChevronRight,
} from "lucide-react";

const SAMPLE_VAULT_CONTRACT = `// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract VaultRouter {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");

        // Vulnerable external call before state balance reduction
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Ether transfer failed");

        balances[msg.sender] -= amount;
    }

    function emergencyWithdraw() external {
        uint256 bal = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool success, ) = msg.sender.call{value: bal}("");
        require(success, "Transfer failed");
    }
}
`;

export default function WorkspacePage() {
  const [code, setCode] = useState(SAMPLE_VAULT_CONTRACT);
  const [activeTab, setActiveTab] = useState<"code" | "flow" | "execution" | "history">("code");
  const [highlightLine, setHighlightLine] = useState<number>(14);

  return (
    <AppShell>
      <div className="space-y-4 animate-fade-in-up h-[calc(100vh-7rem)] flex flex-col">
        {/* Workspace Breadcrumb & Header Action */}
        <div className="flex items-center justify-between pb-3 border-b-2 border-er-border shrink-0">
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-er-text">
            <span className="text-er-text-secondary">Workspace</span>
            <span>&gt;</span>
            <span className="bg-er-surface-alt px-2 py-0.5 rounded-er-sm border border-er-border">
              VaultRouter.sol
            </span>
          </div>

          <button className="neo-btn bg-er-accent text-er-text font-bold text-xs px-4 py-2 flex items-center gap-1.5 shadow-er-sm">
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>Run Analysis</span>
            <span>&gt;</span>
          </button>
        </div>

        {/* 3-Column / IDE Layout Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 flex-1 min-h-0">
          {/* Main Code Editor Panel */}
          <div className="lg:col-span-8 flex flex-col h-full neo-card overflow-hidden">
            {/* Editor Top Bar */}
            <div className="bg-er-surface-alt px-4 py-2 border-b-2 border-er-border flex items-center justify-between shrink-0">
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-er-text">
                <FileCode2 className="w-4 h-4 text-er-text-secondary" />
                <span>VaultRouter.sol</span>
                <span className="w-2 h-2 rounded-full bg-er-accent-dark ml-2" />
                <span className="text-[11px] text-er-text-secondary">Solidity v0.8.20</span>
              </div>
              <span className="text-[10px] font-mono font-bold uppercase bg-er-surface border border-er-border px-2 py-0.5 rounded-er-sm">
                Read-only
              </span>
            </div>

            {/* Monaco Container */}
            <div className="flex-1 min-h-0">
              <SolidityEditor
                value={code}
                onChange={(val) => setCode(val || "")}
                highlightLine={highlightLine}
                height="100%"
              />
            </div>

            {/* Bottom IDE Navigation Tabs */}
            <div className="bg-er-surface-alt border-t-2 border-er-border px-3 py-2 flex items-center gap-2 shrink-0">
              {(["code", "flow", "execution", "history"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`px-3 py-1 rounded-er-sm text-xs font-mono font-bold uppercase border-2 transition-all ${
                    activeTab === tab
                      ? "bg-er-accent text-er-text border-er-border shadow-er-sm"
                      : "bg-er-surface text-er-text-secondary border-transparent hover:border-er-border/40"
                  }`}
                >
                  {tab === "code" && "Code"}
                  {tab === "flow" && "Analysis Flow"}
                  {tab === "execution" && "Execution"}
                  {tab === "history" && "History"}
                </button>
              ))}
            </div>
          </div>

          {/* Right Findings & Replay Panel */}
          <div className="lg:col-span-4 flex flex-col h-full neo-card p-5 space-y-4 overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b-2 border-er-border shrink-0">
              <h2 className="font-display font-bold text-base text-er-text">
                Security Findings (3)
              </h2>
            </div>

            <div className="space-y-3">
              {/* Finding 1: Reentrancy */}
              <div
                onClick={() => setHighlightLine(14)}
                className="p-3.5 rounded-er-md border-2 border-er-border bg-er-surface hover:bg-er-surface-alt cursor-pointer transition-colors space-y-2 shadow-er-sm"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-full bg-er-danger border border-er-border flex items-center justify-center text-white text-[10px] font-bold">
                      !
                    </span>
                    <span className="font-display font-bold text-xs text-er-text">
                      Reentrancy
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-er-text-secondary" />
                </div>
                <div className="flex items-center gap-2 text-[11px] font-mono">
                  <Badge variant="high">High</Badge>
                  <span className="text-er-text-secondary">Line 14</span>
                </div>
              </div>

              {/* Finding 2: Access Control */}
              <div
                onClick={() => setHighlightLine(20)}
                className="p-3.5 rounded-er-md border-2 border-er-border bg-er-surface hover:bg-er-surface-alt cursor-pointer transition-colors space-y-2 shadow-er-sm"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-full bg-er-warning border border-er-border flex items-center justify-center text-er-text text-[10px] font-bold">
                      !
                    </span>
                    <span className="font-display font-bold text-xs text-er-text">
                      Access Control
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-er-text-secondary" />
                </div>
                <div className="flex items-center gap-2 text-[11px] font-mono">
                  <Badge variant="medium">Medium</Badge>
                  <span className="text-er-text-secondary">Line 20</span>
                </div>
              </div>

              {/* Finding 3: CEI Violation */}
              <div
                onClick={() => setHighlightLine(14)}
                className="p-3.5 rounded-er-md border-2 border-er-border bg-er-surface hover:bg-er-surface-alt cursor-pointer transition-colors space-y-2 shadow-er-sm"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-5 h-5 rounded-full bg-er-warning border border-er-border flex items-center justify-center text-er-text text-[10px] font-bold">
                      !
                    </span>
                    <span className="font-display font-bold text-xs text-er-text">
                      CEI Violation
                    </span>
                  </div>
                  <ChevronRight className="w-4 h-4 text-er-text-secondary" />
                </div>
                <div className="flex items-center gap-2 text-[11px] font-mono">
                  <Badge variant="medium">Medium</Badge>
                  <span className="text-er-text-secondary">Line 14</span>
                </div>
              </div>
            </div>

            {/* Historical Corpus Match Callout */}
            <div className="mt-auto pt-4 border-t-2 border-er-border space-y-2">
              <div className="text-xs font-mono font-bold text-er-text-secondary uppercase">
                Corpus Intelligence
              </div>
              <div className="p-3 rounded-er-md bg-er-surface-alt border-2 border-er-border text-xs space-y-1">
                <div className="font-bold text-er-text flex items-center gap-1.5">
                  <History className="w-3.5 h-3.5 text-er-accent-dark" />
                  <span>The DAO (2016)</span>
                </div>
                <p className="text-[11px] text-er-text-secondary leading-relaxed">
                  Call pattern mirrors the reentrancy attack on splitDAO state updates.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
