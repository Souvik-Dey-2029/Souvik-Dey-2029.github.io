'use client';

import React from 'react';
import { FileCode, ArrowLeft, X } from 'lucide-react';

interface SourceCodeViewerProps {
  filePath: string;
  sourceCode: string;
  highlightLine?: number;
  onClose: () => void;
}

export default function SourceCodeViewer({
  filePath,
  sourceCode,
  highlightLine,
  onClose,
}: SourceCodeViewerProps) {
  const lines = sourceCode.split('\n');

  return (
    <div className="flex flex-col h-full bg-[#171A17] text-[#FAF8F1] font-mono text-xs select-text">
      {/* Viewer Header */}
      <div className="h-10 px-4 bg-[#22251F] border-b border-[#353933] flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2">
          <FileCode className="w-4 h-4 text-[#B7F34A]" />
          <span className="font-bold text-xs truncate max-w-sm">{filePath}</span>
        </div>
        <button
          onClick={onClose}
          className="flex items-center gap-1 px-2 py-0.5 rounded bg-[#171A17] hover:bg-[#353933] text-[11px] text-[#FAF8F1] border border-[#454A42] cursor-pointer"
        >
          <ArrowLeft className="w-3 h-3" />
          <span>Return to Graph</span>
        </button>
      </div>

      {/* Code Listing with Line Numbers */}
      <div className="flex-1 overflow-auto p-4 font-mono leading-relaxed">
        <table className="w-full border-collapse">
          <tbody>
            {lines.map((line, idx) => {
              const lineNum = idx + 1;
              const isHighlighted = highlightLine === lineNum;

              return (
                <tr
                  key={lineNum}
                  className={isHighlighted ? 'bg-[#E5483F]/25 border-l-2 border-[#E5483F]' : 'hover:bg-[#22251F]/60'}
                >
                  <td className="w-12 pr-4 text-right select-none text-[#62665E] font-mono text-[11px]">
                    {lineNum}
                  </td>
                  <td className={`pl-2 font-mono whitespace-pre ${isHighlighted ? 'text-white font-bold' : 'text-[#FAF8F1]'}`}>
                    {line}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

