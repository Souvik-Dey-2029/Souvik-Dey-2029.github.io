"use client";

import React, { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import {
  UploadCloud,
  FileCode2,
  CheckCircle2,
  AlertCircle,
  Terminal,
  Loader2,
  Cpu,
  Layers,
  ArrowRight,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import type { Project, Analysis } from "@/types";

const COMPILER_VERSIONS = [
  "0.8.26",
  "0.8.24",
  "0.8.20",
  "0.8.19",
  "0.8.17",
  "0.8.0",
  "0.7.6",
  "0.6.12",
  "0.5.16",
  "0.4.26",
];

const SAMPLE_CONTRACTS = [
  {
    name: "EtherVault.sol (Reentrancy Example)",
    content: `// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract EtherVault {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        // Critical Flaw: External call before state mutation
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");

        balances[msg.sender] -= amount;
    }
}`,
  },
  {
    name: "WalletManager.sol (Selfdestruct Flaw)",
    content: `// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract WalletManager {
    address public owner;

    constructor() {
        owner = msg.sender;
    }

    // Flaw: Arbitrary unauthenticated selfdestruct
    function destroyWallet(address payable recipient) external {
        selfdestruct(recipient);
    }
}`,
  },
];

export default function NewAnalysisPage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [newProjectName, setNewProjectName] = useState("");
  const [compilerVersion, setCompilerVersion] = useState("0.8.20");
  const [analysisType, setAnalysisType] = useState("quick");

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileContent, setFileContent] = useState<string>("");

  const [isUploading, setIsUploading] = useState(false);
  const [uploadStage, setUploadStage] = useState<string>("");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getProjects()
      .then((data) => {
        setProjects(data);
        if (data.length > 0) {
          setSelectedProjectId(data[0].id);
        }
      })
      .catch(() => {});
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.endsWith(".sol")) {
        setError("Only Solidity (.sol) files are accepted.");
        return;
      }
      setSelectedFile(file);
      setError(null);

      const reader = new FileReader();
      reader.onload = (event) => {
        setFileContent(event.target?.result as string);
      };
      reader.readAsText(file);
    }
  };

  const loadSampleContract = (sample: { name: string; content: string }) => {
    const blob = new Blob([sample.content], { type: "text/plain" });
    const file = new File([blob], sample.name.split(" ")[0], { type: "text/plain" });
    setSelectedFile(file);
    setFileContent(sample.content);
    setError(null);
  };

  const handleRunAnalysis = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select or drop a Solidity contract file.");
      return;
    }

    setIsUploading(true);
    setError(null);
    setProgress(15);
    setUploadStage("Preparing project workspace...");

    try {
      let targetProjectId = selectedProjectId;

      // Create a default project if none exists
      if (!targetProjectId) {
        setUploadStage("Creating project repository...");
        const proj = await api.createProject(
          newProjectName || "ExploitReplay Smart Contract Workspace",
          "Generated for automated contract analysis"
        );
        targetProjectId = proj.id;
        setSelectedProjectId(proj.id);
      }

      setProgress(40);
      setUploadStage("Uploading Solidity source to private storage...");

      const uploadedContract = await api.uploadContract(
        targetProjectId,
        selectedFile,
        compilerVersion
      );

      setProgress(70);
      setUploadStage("Spawning security analysis engine pipeline...");

      const analysis = await api.createAnalysis(
        targetProjectId,
        uploadedContract.id,
        analysisType
      );

      setProgress(90);
      setUploadStage("Executing static AST inspection & exploit matching...");

      // Poll status briefly
      let attempts = 0;
      const interval = setInterval(async () => {
        attempts++;
        try {
          const status = await api.getAnalysisStatus(analysis.id);
          if (status.status === "completed" || attempts > 5) {
            clearInterval(interval);
            setProgress(100);
            setUploadStage("Analysis finished! Redirecting to report...");
            setTimeout(() => {
              router.push(`/reports/${analysis.id}`);
            }, 800);
          }
        } catch {
          // Keep polling
        }
      }, 1000);
    } catch (err: any) {
      setError(err.message || "Failed to execute analysis");
      setIsUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-4xl overflow-y-auto">
          {/* Header */}
          <div className="pb-6 border-b border-[#232836]">
            <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
              New Security Analysis
            </h1>
            <p className="text-xs text-[#929BAA] mt-1">
              Upload Solidity smart contracts to trigger static analysis, AST control-flow mapping, and historical exploit matching.
            </p>
          </div>

          {error && (
            <div className="my-5 p-3 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {isUploading ? (
            <div className="my-12 p-8 rounded-lg bg-[#11141B] border border-[#232836] text-center max-w-lg mx-auto">
              <Loader2 className="w-10 h-10 text-indigo-400 animate-spin mx-auto mb-4" />
              <h3 className="text-base font-semibold text-[#F4F6FA]">{uploadStage}</h3>
              <p className="text-xs text-[#929BAA] mt-1">
                Analyzing AST control flow, checking exploit corpus, and verifying execution paths.
              </p>

              {/* Progress Bar */}
              <div className="w-full bg-[#171B24] rounded-full h-2 my-6 overflow-hidden border border-[#232836]">
                <div
                  className="bg-indigo-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <span className="text-xs font-mono text-indigo-400">{progress}%</span>
            </div>
          ) : (
            <form onSubmit={handleRunAnalysis} className="space-y-6 mt-6">
              {/* Project & Compiler Version Selection */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-[#11141B] border border-[#232836] rounded-lg p-4">
                  <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                    Target Project
                  </label>
                  {projects.length > 0 ? (
                    <select
                      value={selectedProjectId}
                      onChange={(e) => setSelectedProjectId(e.target.value)}
                      className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
                    >
                      {projects.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="text"
                      value={newProjectName}
                      onChange={(e) => setNewProjectName(e.target.value)}
                      placeholder="e.g. DeFi Lending Protocol"
                      className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
                    />
                  )}
                  <p className="text-[11px] text-[#929BAA] mt-1">
                    Projects keep your uploaded contracts and audit history isolated.
                  </p>
                </div>

                <div className="bg-[#11141B] border border-[#232836] rounded-lg p-4">
                  <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                    Solidity Compiler Version
                  </label>
                  <select
                    value={compilerVersion}
                    onChange={(e) => setCompilerVersion(e.target.value)}
                    className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm font-mono text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
                  >
                    {COMPILER_VERSIONS.map((v) => (
                      <option key={v} value={v}>
                        v{v}
                      </option>
                    ))}
                  </select>
                  <p className="text-[11px] text-[#929BAA] mt-1">
                    Used for AST parsing, semantics, and opcode compatibility.
                  </p>
                </div>
              </div>

              {/* Analysis Type */}
              <div className="bg-[#11141B] border border-[#232836] rounded-lg p-4">
                <label className="block text-xs font-medium text-[#929BAA] mb-2">
                  Analysis Pipeline
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div
                    onClick={() => setAnalysisType("quick")}
                    className={`p-3 rounded-md border cursor-pointer transition-colors ${
                      analysisType === "quick"
                        ? "bg-[#171B24] border-indigo-500 text-[#F4F6FA]"
                        : "bg-[#0E1118] border-[#232836] text-[#929BAA] hover:border-[#2F374A]"
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Cpu className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-semibold">Quick Static Pass</span>
                    </div>
                    <p className="text-[11px]">
                      AST linting, taint propagation, and known pattern matching.
                    </p>
                  </div>

                  <div
                    onClick={() => setAnalysisType("deep")}
                    className={`p-3 rounded-md border cursor-pointer transition-colors ${
                      analysisType === "deep"
                        ? "bg-[#171B24] border-indigo-500 text-[#F4F6FA]"
                        : "bg-[#0E1118] border-[#232836] text-[#929BAA] hover:border-[#2F374A]"
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Layers className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-semibold">Deep Control-Flow</span>
                    </div>
                    <p className="text-[11px]">
                      Cross-function inter-procedural analysis & state invariants.
                    </p>
                  </div>

                  <div
                    onClick={() => setAnalysisType("historical_exploit_replay")}
                    className={`p-3 rounded-md border cursor-pointer transition-colors ${
                      analysisType === "historical_exploit_replay"
                        ? "bg-[#171B24] border-indigo-500 text-[#F4F6FA]"
                        : "bg-[#0E1118] border-[#232836] text-[#929BAA] hover:border-[#2F374A]"
                    }`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <Terminal className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-semibold">Exploit Replay</span>
                    </div>
                    <p className="text-[11px]">
                      Corpus matching against real historical incident harnesses.
                    </p>
                  </div>
                </div>
              </div>

              {/* File Upload Area */}
              <div className="bg-[#11141B] border border-[#232836] rounded-lg p-5">
                <label className="block text-xs font-medium text-[#929BAA] mb-2">
                  Contract File (.sol)
                </label>

                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".sol"
                  onChange={handleFileChange}
                  className="hidden"
                />

                <div
                  onClick={() => fileInputRef.current?.click()}
                  className="border-2 border-dashed border-[#232836] hover:border-indigo-500/60 rounded-lg p-8 text-center cursor-pointer transition-colors bg-[#0E1118]"
                >
                  <UploadCloud className="w-10 h-10 text-indigo-400 mx-auto mb-2 opacity-80" />
                  <p className="text-xs font-semibold text-[#F4F6FA]">
                    {selectedFile ? selectedFile.name : "Click to select or drop a Solidity file"}
                  </p>
                  <p className="text-[11px] text-[#929BAA] mt-1">
                    Accepts single .sol source files up to 5MB. Code is stored privately and never exposed publicly.
                  </p>
                </div>

                {/* Sample contracts quick selector */}
                <div className="mt-4 pt-3 border-t border-[#232836] flex flex-wrap items-center gap-2">
                  <span className="text-[11px] text-[#929BAA]">Or load a vetted test sample:</span>
                  {SAMPLE_CONTRACTS.map((sample) => (
                    <button
                      key={sample.name}
                      type="button"
                      onClick={() => loadSampleContract(sample)}
                      className="text-[11px] font-mono bg-[#171B24] hover:bg-[#1E232F] text-indigo-300 border border-[#232836] px-2.5 py-1 rounded transition-colors"
                    >
                      {sample.name}
                    </button>
                  ))}
                </div>
              </div>

              {/* Source Preview if selected */}
              {fileContent && (
                <div className="bg-[#11141B] border border-[#232836] rounded-lg p-4">
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-[#232836]">
                    <span className="text-xs font-mono text-[#929BAA]">
                      Preview: {selectedFile?.name}
                    </span>
                    <span className="text-[11px] text-[#929BAA]">
                      {fileContent.split("\n").length} lines
                    </span>
                  </div>
                  <pre className="text-xs font-mono bg-[#0E1118] p-3 rounded border border-[#232836] text-[#929BAA] overflow-x-auto max-h-48">
                    {fileContent}
                  </pre>
                </div>
              )}

              <div className="flex justify-end pt-2">
                <Button
                  type="submit"
                  size="lg"
                  className="text-xs px-6"
                >
                  Launch Security Analysis <ArrowRight className="w-4 h-4 ml-1.5" />
                </Button>
              </div>
            </form>
          )}
        </main>
      </div>
    </div>
  );
}

