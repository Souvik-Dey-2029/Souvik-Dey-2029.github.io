'use client';

import React from 'react';
import {
  ShieldAlert,
  Code2,
  Layers,
  FileCode,
  AlertTriangle,
  Info,
  CheckCircle2,
  ExternalLink,
  ChevronRight,
  Sparkles,
} from 'lucide-react';
import { GraphNodeData, FindingData, VisualProjectSummary } from '@/types/visual_explorer';

interface ContextualInspectorProps {
  selectedNode: GraphNodeData | null;
  selectedFinding: FindingData | null;
  summary: VisualProjectSummary | null;
  onSelectFinding: (finding: FindingData) => void;
  onViewSourceCode?: (filePath: string, line?: number) => void;
  onClose?: () => void;
}

export default function ContextualInspector({
  selectedNode,
  selectedFinding,
  summary,
  onSelectFinding,
  onViewSourceCode,
  onClose,
}: ContextualInspectorProps) {
  // If a vulnerability finding is actively selected, let VulnerabilityInspector render, or render finding details here
  if (selectedNode?.type === 'contract') {
    return (
      <div className="p-4 space-y-4 text-xs font-mono">
        <div className="flex items-center justify-between border-b border-er-border pb-3">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-er-sm bg-er-surface-alt border border-er-border flex items-center justify-center font-bold text-er-text">
              <Layers className="w-4 h-4 text-er-accent-dark" />
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-er-text-secondary tracking-wider">Contract Node</span>
              <h3 className="font-bold text-sm text-er-text">{selectedNode.label}</h3>
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <div className="bg-er-surface-alt border border-er-border rounded-er-sm p-2.5 space-y-1.5">
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Source File:</span>
              <span className="font-bold text-er-text truncate max-w-[200px]">{selectedNode.file_path || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Kind:</span>
              <span className="font-bold uppercase text-er-text">{selectedNode.metadata?.kind || 'contract'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Functions:</span>
              <span className="font-bold text-er-text">{selectedNode.metadata?.function_count ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Findings:</span>
              <span className={`font-bold ${selectedNode.metadata?.finding_count ? 'text-er-danger' : 'text-er-success'}`}>
                {selectedNode.metadata?.finding_count ?? 0}
              </span>
            </div>
          </div>

          {selectedNode.file_path && onViewSourceCode && (
            <button
              onClick={() => onViewSourceCode(selectedNode.file_path!, selectedNode.line_start || 1)}
              className="w-full neo-btn bg-er-surface-alt border border-er-border text-xs py-1.5 font-bold flex items-center justify-center gap-1.5"
            >
              <FileCode className="w-3.5 h-3.5" />
              <span>Inspect Contract Source</span>
            </button>
          )}
        </div>
      </div>
    );
  }

  if (selectedNode?.type === 'function') {
    return (
      <div className="p-4 space-y-4 text-xs font-mono">
        <div className="flex items-center justify-between border-b border-er-border pb-3">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-er-sm bg-er-surface-alt border border-er-border flex items-center justify-center font-bold text-er-text">
              <Code2 className="w-4 h-4 text-er-text" />
            </div>
            <div>
              <span className="text-[10px] uppercase font-bold text-er-text-secondary tracking-wider">Function Node</span>
              <h3 className="font-bold text-sm text-er-text">{selectedNode.label}</h3>
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <div className="bg-er-surface-alt border border-er-border rounded-er-sm p-2.5 space-y-1.5">
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Contract:</span>
              <span className="font-bold text-er-text">{selectedNode.contract_name || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Visibility:</span>
              <span className="font-bold uppercase text-er-text">{selectedNode.metadata?.visibility || 'public'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">State Mutability:</span>
              <span className="font-bold text-er-text">{selectedNode.metadata?.state_mutability || 'non-payable'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-er-text-secondary">Modifiers:</span>
              <span className="font-bold text-er-text">
                {Array.isArray(selectedNode.metadata?.modifiers)
                  ? selectedNode.metadata.modifiers.join(', ')
                  : 'none'}
              </span>
            </div>
            {selectedNode.line_start && (
              <div className="flex justify-between">
                <span className="text-er-text-secondary">Line Range:</span>
                <span className="font-bold text-er-text">L{selectedNode.line_start} - L{selectedNode.line_end || selectedNode.line_start}</span>
              </div>
            )}
          </div>

          {selectedNode.file_path && onViewSourceCode && (
            <button
              onClick={() => onViewSourceCode(selectedNode.file_path!, selectedNode.line_start || 1)}
              className="w-full neo-btn bg-er-surface-alt border border-er-border text-xs py-1.5 font-bold flex items-center justify-center gap-1.5"
            >
              <FileCode className="w-3.5 h-3.5" />
              <span>Jump to Function Code</span>
            </button>
          )}
        </div>
      </div>
    );
  }

  // Default: Project Overview when nothing specific is selected
  return (
    <div className="p-4 space-y-4 text-xs font-mono">
      <div className="border-b border-er-border pb-3">
        <span className="text-[10px] uppercase font-bold text-er-text-secondary tracking-wider">Project Overview</span>
        <h3 className="font-bold text-sm text-er-text mt-0.5">{summary?.name || 'ExploitReplay Workspace'}</h3>
      </div>

      <div className="space-y-2">
        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm space-y-2">
          <div className="text-[11px] font-bold text-er-text uppercase">Analysis Metrics</div>
          <div className="grid grid-cols-2 gap-2 text-center pt-1">
            <div className="p-2 bg-er-surface border border-er-border rounded-er-sm">
              <div className="text-lg font-bold text-er-text">{summary?.total_files ?? 0}</div>
              <div className="text-[10px] text-er-text-secondary uppercase">Files</div>
            </div>
            <div className="p-2 bg-er-surface border border-er-border rounded-er-sm">
              <div className={`text-lg font-bold ${summary?.total_findings ? 'text-er-danger' : 'text-er-success'}`}>
                {summary?.total_findings ?? 0}
              </div>
              <div className="text-[10px] text-er-text-secondary uppercase">Findings</div>
            </div>
          </div>
        </div>

        {summary?.status === 'COMPLETED' && summary.total_findings === 0 && (
          <div className="p-3 bg-[#2E7D32]/10 border border-[#2E7D32]/30 rounded-er-sm space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#2E7D32]">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>Clean Contract Verified</span>
            </div>
            <p className="text-[11px] text-er-text-secondary">
              No known vulnerabilities or security regressions detected across contract definitions.
            </p>
          </div>
        )}

        {summary?.status === 'INVALID_SOURCE' && (
          <div className="p-3 bg-[#E5483F]/10 border border-[#E5483F]/30 rounded-er-sm space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#E5483F]">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>Invalid Source Code</span>
            </div>
            <p className="text-[11px] text-er-text-secondary">
              {summary.error_message || 'Uploaded file rejected. Genuine Solidity contracts required.'}
            </p>
          </div>
        )}

        <div className="p-3 bg-er-surface-alt border border-er-border rounded-er-sm space-y-1.5">
          <div className="text-[11px] font-bold text-er-text uppercase mb-1">Explorer Tips</div>
          <p className="text-[11px] text-er-text-secondary leading-relaxed">
            • Click any node in the graph to inspect AST relationships and security findings.
          </p>
          <p className="text-[11px] text-er-text-secondary leading-relaxed">
            • Select source files on the left to reveal target Solidity definitions.
          </p>
          <p className="text-[11px] text-er-text-secondary leading-relaxed">
            • Use the top layer filters to isolate critical attack vectors and reentrancy bugs.
          </p>
        </div>
      </div>
    </div>
  );
}

