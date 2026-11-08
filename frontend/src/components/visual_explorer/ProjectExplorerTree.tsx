'use client';

import React, { useState } from 'react';
import {
  Folder,
  FolderOpen,
  FileCode,
  Shield,
  Layers,
  ChevronRight,
  ChevronDown,
  AlertTriangle,
  Code,
  CheckCircle2,
} from 'lucide-react';
import { VisualProjectSummary, GraphNodeData } from '@/types/visual_explorer';

interface ProjectExplorerTreeProps {
  summary: VisualProjectSummary | null;
  selectedFilePath?: string | null;
  onSelectFile: (filePath: string) => void;
  onSelectContract?: (contractName: string) => void;
  findingCountByFile?: Record<string, number>;
}

export default function ProjectExplorerTree({
  summary,
  selectedFilePath,
  onSelectFile,
  onSelectContract,
  findingCountByFile = {},
}: ProjectExplorerTreeProps) {
  const [openFolders, setOpenFolders] = useState<Record<string, boolean>>({
    contracts: true,
    interfaces: true,
    libraries: true,
    root: true,
  });

  const toggleFolder = (folderKey: string) => {
    setOpenFolders((prev) => ({ ...prev, [folderKey]: !prev[folderKey] }));
  };

  if (!summary || !summary.files || summary.files.length === 0) {
    return (
      <div className="p-4 text-center text-xs font-mono text-er-text-secondary">
        No project files loaded.
      </div>
    );
  }

  // Categorize files safely
  const categorized = {
    contracts: summary.files.filter((f) => {
      const name = f.file_name || f.relative_path.split('/').pop() || f.relative_path;
      return !f.relative_path.toLowerCase().includes('interface') && !name.startsWith('I');
    }),
    interfaces: summary.files.filter((f) => {
      const name = f.file_name || f.relative_path.split('/').pop() || f.relative_path;
      return f.relative_path.toLowerCase().includes('interface') || name.startsWith('I');
    }),
  };

  return (
    <div className="py-2 space-y-2 text-xs font-mono">
      {/* Root/Contracts Group */}
      <div>
        <button
          onClick={() => toggleFolder('contracts')}
          className="w-full flex items-center gap-1.5 px-3 py-1 text-left font-bold text-er-text hover:bg-er-surface-alt transition-colors"
        >
          {openFolders.contracts ? (
            <ChevronDown className="w-3.5 h-3.5 text-er-text-secondary" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-er-text-secondary" />
          )}
          {openFolders.contracts ? (
            <FolderOpen className="w-4 h-4 text-er-accent-dark" />
          ) : (
            <Folder className="w-4 h-4 text-er-text-secondary" />
          )}
          <span className="uppercase text-[11px] tracking-wider">Contracts ({summary.files.length})</span>
        </button>

        {openFolders.contracts && (
          <div className="pl-6 pr-2 py-1 space-y-0.5">
            {summary.files.map((file) => {
              const displayName = file.file_name || file.relative_path.split('/').pop() || file.relative_path;
              const isSelected = selectedFilePath === file.relative_path;
              const findingCount = findingCountByFile[file.relative_path] || 0;
              const isInterface = displayName.startsWith('I') || file.relative_path.toLowerCase().includes('interface');

              return (
                <div
                  key={file.relative_path}
                  onClick={() => onSelectFile(file.relative_path)}
                  className={`flex items-center justify-between px-2 py-1.5 rounded-er-sm cursor-pointer transition-colors ${
                    isSelected
                      ? 'bg-er-accent text-er-text font-bold border border-er-border shadow-xs'
                      : 'hover:bg-er-surface text-er-text-secondary hover:text-er-text'
                  }`}
                >
                  <div className="flex items-center gap-1.5 truncate">
                    {isInterface ? (
                      <Layers className={`w-3.5 h-3.5 shrink-0 ${isSelected ? 'text-er-text' : 'text-er-text-secondary'}`} />
                    ) : (
                      <FileCode className={`w-3.5 h-3.5 shrink-0 ${isSelected ? 'text-er-text' : 'text-er-text-secondary'}`} />
                    )}
                    <span className="truncate">{displayName}</span>
                  </div>

                  {findingCount > 0 && (
                    <span
                      title={`${findingCount} findings in this file`}
                      className={`text-[10px] font-bold px-1.5 py-0.2 rounded-er-sm shrink-0 border ${
                        isSelected
                          ? 'bg-er-surface text-er-danger border-er-border'
                          : 'bg-er-danger/10 text-er-danger border-er-danger/30'
                      }`}
                    >
                      {findingCount}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

