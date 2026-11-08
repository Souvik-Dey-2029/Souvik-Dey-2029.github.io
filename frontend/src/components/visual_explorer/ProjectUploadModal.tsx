'use client';

import React, { useState } from 'react';
import { UploadCloud, FileCode, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { createVisualProject, uploadProjectZip, submitSourceFiles, triggerVisualAnalysis } from '@/lib/visualAnalysisApi';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onProjectAnalyzed: (projectId: string) => void;
}

export default function ProjectUploadModal({ isOpen, onClose, onProjectAnalyzed }: UploadModalProps) {
  const [tab, setTab] = useState<'zip' | 'paste'>('zip');
  const [projectName, setProjectName] = useState('DeFi Protocol');
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [pastedFiles, setPastedFiles] = useState<{ name: string; code: string }[]>([
    {
      name: 'Vault.sol',
      code: `// SPDX-License-Identifier: MIT\npragma solidity ^0.8.20;\n\ncontract Vault {\n    mapping(address => uint256) public balances;\n\n    function withdraw() external {\n        uint256 amount = balances[msg.sender];\n        require(amount > 0, "Zero balance");\n        (bool success, ) = msg.sender.call{value: amount}("");\n        require(success, "Transfer failed");\n        balances[msg.sender] = 0;\n    }\n}`,
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleStartAnalysis = async () => {
    setError(null);
    setLoading(true);
    try {
      // 1. Create project
      const project = await createVisualProject(projectName || 'ExploitReplay Project');

      // 2. Upload sources
      if (tab === 'zip') {
        if (!zipFile) {
          setError('Please select a .zip archive to upload.');
          setLoading(false);
          return;
        }
        await uploadProjectZip(project.id, zipFile);
      } else {
        await submitSourceFiles(
          project.id,
          pastedFiles.map((f) => ({
            file_name: f.name,
            relative_path: f.name,
            source_code: f.code,
          }))
        );
      }

      // 3. Trigger Analysis
      await triggerVisualAnalysis(project.id);
      onProjectAnalyzed(project.id);
      onClose();
    } catch (err: any) {
      setError(err.message || 'Analysis initiation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-2xl bg-[#FAF8F1] border-2 border-[#22251F] rounded-xl shadow-2xl overflow-hidden flex flex-col">
        {/* Modal Header */}
        <div className="p-4 bg-[#F3F0E7] border-b border-[#22251F] flex items-center justify-between">
          <div>
            <h3 className="font-mono text-sm font-bold text-[#171A17] uppercase">Visual Security Explorer — Project Ingestion</h3>
            <p className="text-xs font-mono text-[#62665E]">Upload a multi-file Solidity repository or paste contracts</p>
          </div>
          <button onClick={onClose} className="p-1 rounded hover:bg-[#E9E6DC] text-[#171A17] cursor-pointer">
            ✕
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-4">
          <div>
            <label className="block text-xs font-mono font-bold uppercase text-[#171A17] mb-1">Project Name</label>
            <input
              type="text"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              className="w-full px-3 py-2 bg-[#FAF8F1] border border-[#22251F] rounded text-xs font-mono focus:ring-1 focus:ring-[#B7F34A] focus:outline-none"
            />
          </div>

          {/* Tab selection */}
          <div className="flex border-b border-[#22251F]">
            <button
              onClick={() => setTab('zip')}
              className={`px-4 py-2 text-xs font-mono font-bold uppercase border-b-2 cursor-pointer ${
                tab === 'zip' ? 'border-[#171A17] text-[#171A17] bg-[#E9E6DC]' : 'border-transparent text-[#62665E]'
              }`}
            >
              Upload ZIP Archive
            </button>
            <button
              onClick={() => setTab('paste')}
              className={`px-4 py-2 text-xs font-mono font-bold uppercase border-b-2 cursor-pointer ${
                tab === 'paste' ? 'border-[#171A17] text-[#171A17] bg-[#E9E6DC]' : 'border-transparent text-[#62665E]'
              }`}
            >
              Paste Solidity Files
            </button>
          </div>

          {tab === 'zip' ? (
            <div className="border-2 border-dashed border-[#22251F] p-8 rounded-lg text-center bg-[#F3F0E7]/50">
              <UploadCloud className="w-10 h-10 text-[#62665E] mx-auto mb-2" />
              <p className="text-xs font-mono text-[#171A17] font-bold mb-1">
                Drag and drop your project ZIP or click to browse
              </p>
              <p className="text-[11px] font-mono text-[#62665E] mb-3">
                Supports Foundry, Hardhat, or standalone multi-file contracts (Max 25MB)
              </p>
              <input
                type="file"
                accept=".zip"
                onChange={(e) => setZipFile(e.target.files?.[0] || null)}
                className="text-xs font-mono file:mr-2 file:py-1 file:px-3 file:rounded file:border-0 file:text-xs file:font-mono file:bg-[#171A17] file:text-white cursor-pointer"
              />
              {zipFile && (
                <div className="mt-3 text-xs font-mono font-bold text-[#2E7D32]">
                  Selected: {zipFile.name} ({(zipFile.size / 1024).toFixed(1)} KB)
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold uppercase text-[#62665E]">Pasted Source Contracts</span>
                <button
                  onClick={() =>
                    setPastedFiles([
                      ...pastedFiles,
                      { name: `Contract${pastedFiles.length + 1}.sol`, code: 'pragma solidity ^0.8.20;\ncontract NewContract {}' },
                    ])
                  }
                  className="text-xs font-mono font-bold text-[#171A17] hover:underline cursor-pointer"
                >
                  + Add Another File
                </button>
              </div>
              {pastedFiles.map((file, idx) => (
                <div key={idx} className="border border-[#22251F] rounded p-3 bg-[#FAF8F1]">
                  <input
                    type="text"
                    value={file.name}
                    onChange={(e) => {
                      const updated = [...pastedFiles];
                      updated[idx].name = e.target.value;
                      setPastedFiles(updated);
                    }}
                    className="w-full mb-2 font-mono text-xs font-bold px-2 py-1 bg-[#F3F0E7] border border-[#22251F] rounded"
                  />
                  <textarea
                    rows={5}
                    value={file.code}
                    onChange={(e) => {
                      const updated = [...pastedFiles];
                      updated[idx].code = e.target.value;
                      setPastedFiles(updated);
                    }}
                    className="w-full font-mono text-[11px] p-2 bg-[#171A17] text-[#FAF8F1] rounded border border-[#22251F]"
                  />
                </div>
              ))}
            </div>
          )}

          {error && (
            <div className="p-3 bg-[#E5483F]/10 border border-[#E5483F] rounded text-xs font-mono text-[#E5483F] flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-4 bg-[#F3F0E7] border-t border-[#22251F] flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            disabled={loading}
            className="px-4 py-2 border border-[#22251F] text-xs font-mono rounded hover:bg-[#E9E6DC] text-[#171A17] cursor-pointer"
          >
            Cancel
          </button>
          <button
            onClick={handleStartAnalysis}
            disabled={loading}
            className="px-5 py-2 bg-[#B7F34A] text-[#171A17] font-mono text-xs font-bold rounded border border-[#22251F] hover:bg-[#a5e03b] flex items-center gap-2 cursor-pointer"
          >
            {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            {loading ? 'Analyzing Project...' : 'Analyze & Render Security Graph'}
          </button>
        </div>
      </div>
    </div>
  );
}
