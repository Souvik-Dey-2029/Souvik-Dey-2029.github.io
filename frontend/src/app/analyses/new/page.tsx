"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { Upload, Terminal, ArrowRight } from "lucide-react";

export default function NewAnalysisPage() {
  const router = useRouter();
  const [contractName, setContractName] = useState("VaultRouter.sol");
  const [sourceCode, setSourceCode] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setTimeout(() => {
      setIsSubmitting(false);
      router.push("/workspace");
    }, 1200);
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6 animate-fade-in-up">
        <div className="pb-4 border-b-2 border-er-border space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-black text-er-text tracking-tight">
              Submit Contract for Analysis
            </h1>
            <span className="text-er-danger font-display font-black text-xl">///</span>
          </div>
          <p className="text-xs text-er-text-secondary font-medium">
            Upload raw Solidity source code to trigger AST parsing and historical exploit correlation.
          </p>
        </div>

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
              rows={12}
              value={sourceCode}
              onChange={(e) => setSourceCode(e.target.value)}
              placeholder="// Paste Solidity code here... (pragma solidity ^0.8.0;)"
              className="w-full p-3 border-2 border-er-border rounded-er-md bg-er-code-bg text-er-code-text text-xs font-mono focus-ring shadow-er-sm"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="neo-btn w-full bg-er-accent text-er-text font-bold text-xs py-3 flex items-center justify-center gap-2 shadow-er-md hover:bg-er-accent-dark"
          >
            <Terminal className="w-4 h-4" />
            <span>{isSubmitting ? "Running AST Engine..." : "Start Security Scan"}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>
      </div>
    </AppShell>
  );
}
