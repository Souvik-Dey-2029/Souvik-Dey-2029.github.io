"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api";
import { Upload, Terminal, ArrowRight, AlertCircle, Loader2 } from "lucide-react";
import { AnalysisLoadingOverlay } from "@/components/ui/AnalysisLoadingOverlay";

export default function NewAnalysisPage() {
  const router = useRouter();
  const [contractName, setContractName] = useState("VaultRouter.sol");
  const [sourceCode, setSourceCode] = useState(`// SPDX-License-Identifier: MIT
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
}
`);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionStage, setSubmissionStage] = useState("Initializing ExploitReplay...");
  const [submissionProgress, setSubmissionProgress] = useState(15);
  const [submissionStartedAt, setSubmissionStartedAt] = useState<number | undefined>(undefined);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourceCode.trim()) {
      setErrorMessage("Please provide Solidity source code to analyze.");
      return;
    }

    setIsSubmitting(true);
    setSubmissionStartedAt(Date.now());
    setSubmissionStage("Connecting to target & preparing project...");
    setSubmissionProgress(20);
    setErrorMessage(null);

    try {
      // 1. Get or create audit project
      const projects = await api.getProjects();
      let project = projects && projects.length > 0 ? projects[0] : null;

      if (!project) {
        project = await api.createProject("Smart Contract Security Audit", "Automated Slither & AST Audit Workspace");
      }

      // 2. Upload contract
      setSubmissionStage("Uploading contract source & extracting AST...");
      setSubmissionProgress(50);
      const fileBlob = new Blob([sourceCode], { type: "text/plain" });
      const file = new File([fileBlob], contractName.endsWith(".sol") ? contractName : `${contractName}.sol`);
      const contract = await api.uploadContract(project.id, file);

      // 3. Initiate analysis
      setSubmissionStage("Queuing Slither analysis & security inspection...");
      setSubmissionProgress(85);
      const analysis = await api.createAnalysis(project.id, contract.id, "quick");

      // 4. Navigate to workspace with active analysis context
      setSubmissionProgress(100);
      setSubmissionStage("Redirecting to active workspace...");
      router.push(`/workspace?analysisId=${analysis.id}&contractId=${contract.id}`);
    } catch (err: unknown) {
      const e = err as Error;
      setErrorMessage(e.message || "Failed to trigger analysis. Please check source code and try again.");
      setIsSubmitting(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6 animate-fade-in-up">
        <div className="pb-4 border-b-2 border-er-border space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-black text-er-text tracking-tight">
              Submit Contract for Analysis
            </h1>
            <span className="text-er-danger font-display font-black text-xl">{'///'}</span>
          </div>
          <p className="text-xs text-er-text-secondary font-medium">
            Upload raw Solidity source code to trigger compiler-aware Slither static analysis and historical exploit correlation.
          </p>
        </div>

        {errorMessage && (
          <div className="p-3.5 bg-er-danger/10 border-2 border-er-danger rounded-er-md flex items-start gap-2.5 text-xs text-er-danger font-mono">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <span className="font-bold">Analysis Request Failed</span>
              <p className="text-[11px] text-er-danger/90">{errorMessage}</p>
            </div>
          </div>
        )}

        {isSubmitting && (
          <AnalysisLoadingOverlay
            stage={submissionStage}
            progress={submissionProgress}
            status="running"
            startedAt={submissionStartedAt}
          />
        )}

        <form onSubmit={handleSubmit} className="neo-card p-6 space-y-5">
          <div className="space-y-1">
            <label className="text-xs font-mono font-bold uppercase text-er-text">
              Contract Name
            </label>
            <input
              type="text"
              value={contractName}
              onChange={(e) => setContractName(e.target.value)}
              className="w-full px-3 py-2 border-2 border-er-border rounded-er-md bg-er-surface text-xs font-mono focus-ring shadow-er-sm"
              required
            />
          </div>

          <div className="space-y-1">
            <label className="text-xs font-mono font-bold uppercase text-er-text">
              Solidity Source Code
            </label>
            <textarea
              rows={14}
              value={sourceCode}
              onChange={(e) => setSourceCode(e.target.value)}
              placeholder="// Paste Solidity code here... (pragma solidity ^0.8.20;)"
              className="w-full p-3 border-2 border-er-border rounded-er-md bg-er-code-bg text-er-code-text text-xs font-mono focus-ring shadow-er-sm"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="neo-btn w-full bg-er-accent text-er-text font-bold text-xs py-3 flex items-center justify-center gap-2 shadow-er-md hover:bg-er-accent-dark disabled:opacity-50"
          >
            <Terminal className="w-4 h-4" />
            <span>{isSubmitting ? "Running Slither Static Analyzer..." : "Start Security Scan"}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>
      </div>
    </AppShell>
  );
}
