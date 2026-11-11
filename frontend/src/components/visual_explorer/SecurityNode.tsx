'use client';

import React from 'react';
import { Handle, Position } from '@xyflow/react';
import { Shield, Box, Code, AlertTriangle, Cpu } from 'lucide-react';
import { GraphNodeData } from '@/types/visual_explorer';

export default function SecurityNode({ data }: { data: GraphNodeData & { isSelected?: boolean } }) {
  const isSelected = data.isSelected;

  let borderColor = 'border-[#22251F]';
  let badgeBg = 'bg-[#E9E6DC] text-[#171A17]';
  let Icon = Box;

  if (data.type === 'contract') {
    Icon = Box;
    borderColor = 'border-[#171A17]';
  } else if (data.type === 'modifier') {
    Icon = Shield;
    borderColor = 'border-purple-600';
    badgeBg = 'bg-purple-100 text-purple-900';
  } else if (data.type === 'function') {
    Icon = Code;
    borderColor = 'border-[#62665E]';
  } else if (data.type === 'variable') {
    Icon = Cpu;
    borderColor = 'border-blue-400';
  } else if (data.type === 'vulnerability') {
    Icon = AlertTriangle;
    if (data.severity === 'critical') {
      borderColor = 'border-[#E5483F] shadow-[0_0_12px_rgba(229,72,63,0.3)]';
      badgeBg = 'bg-[#E5483F] text-white';
    } else if (data.severity === 'high') {
      borderColor = 'border-[#F08A35] shadow-[0_0_10px_rgba(240,138,53,0.3)]';
      badgeBg = 'bg-[#F08A35] text-white';
    } else {
      borderColor = 'border-[#E7B93F]';
      badgeBg = 'bg-[#E7B93F] text-black';
    }
  }

  return (
    <div
      className={`px-3.5 py-2.5 rounded-lg bg-[#FAF8F1] border-2 ${borderColor} ${
        isSelected ? 'ring-2 ring-[#B7F34A] ring-offset-2' : ''
      } transition-all duration-200 min-w-[190px] shadow-sm select-none cursor-pointer`}
    >
      <Handle type="target" position={Position.Top} className="!bg-[#171A17] !w-2 !h-2" />
      <div className="flex items-center gap-2 mb-1">
        <Icon className="w-4 h-4 shrink-0 text-[#171A17]" />
        <span className="font-mono text-xs font-bold text-[#171A17] truncate">{data.label}</span>
      </div>
      {data.sublabel && (
        <div className="text-[10px] font-mono text-[#62665E] truncate mb-1">
          {data.sublabel}
        </div>
      )}
      {data.severity && (
        <span className={`inline-block px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider ${badgeBg}`}>
          {data.severity}
        </span>
      )}
      <Handle type="source" position={Position.Bottom} className="!bg-[#171A17] !w-2 !h-2" />
    </div>
  );
}
