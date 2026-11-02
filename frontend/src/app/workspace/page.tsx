"use client";

import React, { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import {
  FileCode2,
  FolderGit2,
  AlertTriangle,
  ChevronRight,
  ShieldAlert,
  ExternalLink,
  Code2,
  Terminal,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { SolidityEditor } from "@/components/ui/SolidityEditor";
import { SeverityBadge } from "@/components/ui/Badge";
import { api } from "@/lib/api";
import type { Project, Contract, Finding } from "@/types";

const FALLBACK_SAMPLE_CODE = `// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title EtherVault (Sample Vulnerable Contract)
 * @notice Demonstrates classical state modification after low-level external call.
 */
contract EtherVault {
    mapping(address => uint256) public balances;

    event Deposit(address indexed user, uint256 amount);
    event Withdrawal(address indexed user, uint256 amount);

    function deposit() external payable {
        require(msg.value > 0, "Zero deposit");
        balances[msg.sender] += msg.value;
        emit Deposit(msg.sender, msg.value);
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");

        // VULNERABILITY (Line 23): External interaction occurs BEFORE balance is deducted
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Ether transfer failed");

        // State update happens too late!
        balances[msg.sender] -= amount;
        emit Withdrawal(msg.sender, amount);
    }
}
`;

function WorkspaceContent() {
  const searchParams = useSearchParams();
  const initialProjectId = searchParams.get("projectId") || "";

  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>(initialProjectId);
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [selectedContract, setSelectedContract] = useState<Contract | null>(null);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [highlightLine, setHighlightLine] = useState<number | null>(23);
  const [code, setCode] = useState<string>(FALLBACK_SAMPLE_CODE);

  // 1. Fetch Projects
  useEffect(() => {
    api.getProjects()
      .then((data) => {
        setProjects(data);
        if (data.length > 0 && !selectedProjectId) {
          setSelectedProjectId(data[0].id);
        }
      })
      .catch(() => {});
  }, [selectedProjectId]);

  // 2. Fetch Contracts when project changes
  useEffect(() => {
    if (!selectedProjectId) return;
    api.getProjectContracts(selectedProjectId)
      .then((data) => {
        setContracts(data);
        if (data.length > 0) {
          setSelectedContract(data[0]);
          setCode(data[0].source_code || FALLBACK_SAMPLE_CODE);
        } else {
          setSelectedContract(null);
          setCode(FALLBACK_SAMPLE_CODE);
        }
      })
      .catch(() => {});

    // Fetch findings for this project
    api.getFindings({ projectId: selectedProjectId })
      .then((data) => setFindings(data))
      .catch(() => {});
  }, [selectedProjectId]);

  const handleSelectContract = (c: Contract) => {
    setSelectedContract(c);
    setCode(c.source_code || "// Empty contract source");
    setHighlightLine(null);
  };

  const handleSelectFinding = (f: Finding) => {
    if (f.line_number) {
      setHighlightLine(f.line_number);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />

        {/* 3-Pane Workspace */}
        <div className="flex-1 flex flex-col lg:flex-row h-[calc(100vh-3.5rem)] overflow-hidden">
          {/* Left Pane: Project & File Explorer */}
          <div className="w-full lg:w-64 border-r border-[#232836] bg-[#0E1118] flex flex-col shrink-0">
            <div className="p-3 border-b border-[#232836]">
              <label className="block text-[11px] font-mono uppercase text-[#929BAA] mb-1">
                Project Scope
              </label>
              <select
                value={selectedProjectId}
                onChange={(e) => setSelectedProjectId(e.target.value)}
                className="w-full bg-[#171B24] border border-[#232836] rounded px-2.5 py-1.5 text-xs text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
              >
                {projects.length === 0 ? (
                  <option value="">(No projects created)</option>
                ) : (
                  projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))
                )}
              </select>
            </div>

            <div className="flex-1 overflow-y-auto p-2">
              <p className="text-[10px] font-mono uppercase text-[#929BAA] px-2 py-1 tracking-wider">
                Contracts ({contracts.length})
              </p>

              {contracts.length === 0 ? (
                <div className="p-3 text-[11px] text-[#929BAA]">
                  <p>No contracts uploaded.</p>
                  <span className="inline-block mt-1 text-[10px] font-mono text-indigo-400 bg-indigo-950/30 px-1.5 py-0.5 rounded border border-indigo-800/40">
                    Viewing Example Sandbox
                  </span>
                </div>
              ) : (
                <div className="space-y-0.5 mt-1">
                  {contracts.map((c) => (
                    <button
                      key={c.id}
                      onClick={() => handleSelectContract(c)}
                      className={`w-full flex items-center gap-2 px-2.5 py-1.5 rounded text-xs text-left transition-colors ${
                        selectedContract?.id === c.id
                          ? "bg-[#171B24] text-[#F4F6FA] border border-[#232836]"
                          : "text-[#929BAA] hover:bg-[#11141B] hover:text-[#F4F6FA]"
                      }`}
                    >
                      <FileCode2 className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                      <span className="truncate">{c.name}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Center Pane: Monaco Editor */}
          <div className="flex-1 flex flex-col min-w-0 bg-[#0B0D12]">
            {/* Editor tab bar */}
            <div className="h-10 border-b border-[#232836] bg-[#0E1118] px-4 flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <FileCode2 className="w-4 h-4 text-indigo-400" />
                <span className="font-mono text-[#F4F6FA]">
                  {selectedContract ? selectedContract.name : "EtherVault.sol (Example)"}
                </span>
                {!selectedContract && (
                  <span className="text-[10px] font-mono uppercase bg-amber-950/40 border border-amber-800/50 text-amber-400 px-1.5 py-0.2 rounded">
                    Demo Code
                  </span>
                )}
              </div>
              <span className="font-mono text-[11px] text-[#929BAA]">
                Solidity v{selectedContract?.compiler_version || "0.8.20"} (Read-Only)
              </span>
            </div>

            {/* Editor View */}
            <div className="flex-1 p-2 overflow-hidden">
              <SolidityEditor
                code={code}
                highlightLine={highlightLine}
                readOnly={true}
              />
            </div>
          </div>

          {/* Right Pane: Analysis & Findings Navigation */}
          <div className="w-full lg:w-80 border-l border-[#232836] bg-[#0E1118] flex flex-col shrink-0 overflow-y-auto p-4">
            <div className="pb-3 border-b border-[#232836]">
              <h2 className="text-xs font-semibold text-[#F4F6FA] uppercase font-mono tracking-wider">
                Security Findings ({findings.length})
              </h2>
              <p className="text-[11px] text-[#929BAA] mt-0.5">
                Click any finding to navigate directly to its source line.
              </p>
            </div>

            {findings.length === 0 ? (
              <div className="py-8 text-center text-xs text-[#929BAA]">
                <ShieldAlert className="w-8 h-8 text-[#929BAA] mx-auto mb-2 opacity-40" />
                <p>No findings recorded for this project.</p>
                <p className="text-[11px] mt-1 text-slate-500">
                  Run a security analysis to inspect control flows.
                </p>
              </div>
            ) : (
              <div className="space-y-3 mt-3">
                {findings.map((f) => (
                  <div
                    key={f.id}
                    onClick={() => handleSelectFinding(f)}
                    className="p-3 rounded-md bg-[#11141B] border border-[#232836] hover:border-indigo-500/50 cursor-pointer transition-colors"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <SeverityBadge severity={f.severity} />
                      {f.line_number && (
                        <span className="text-[10px] font-mono text-[#929BAA] bg-[#171B24] px-1.5 py-0.5 rounded border border-[#232836]">
                          Line {f.line_number}
                        </span>
                      )}
                    </div>
                    <h3 className="text-xs font-semibold text-[#F4F6FA] line-clamp-1">
                      {f.title}
                    </h3>
                    <p className="text-[11px] text-[#929BAA] mt-1 line-clamp-2">
                      {f.description}
                    </p>
                    <div className="mt-2 pt-2 border-t border-[#232836]/60 flex items-center justify-between text-[10px]">
                      <span className="text-slate-400 capitalize">{f.vulnerability_type}</span>
                      <a
                        href={`/investigations/${f.id}`}
                        className="text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
                      >
                        Investigate <ExternalLink className="w-2.5 h-2.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex items-center justify-center text-xs font-mono">
          Loading workspace...
        </div>
      }
    >
      <WorkspaceContent />
    </Suspense>
  );
}
