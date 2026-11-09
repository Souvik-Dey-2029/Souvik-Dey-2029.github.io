"""
Control-Flow Graph (CFG) Analysis Engine
Decomposes function bodies into basic blocks, tracks conditional branches,
execution ordering, and validates state-mutation boundaries relative to external interactions.
"""

import re
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field

@dataclass
class CFGInstruction:
    line_number: int
    statement: str
    kind: str  # 'CALL', 'STATE_WRITE', 'STATE_READ', 'BRANCH', 'RETURN', 'REVERT', 'ASSIGNMENT'
    details: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BasicBlock:
    block_id: int
    instructions: List[CFGInstruction] = field(default_factory=list)
    predecessors: List[int] = field(default_factory=list)
    successors: List[int] = field(default_factory=list)
    terminator: Optional[str] = None  # 'BRANCH', 'RETURN', 'REVERT', 'FALLTHROUGH'

@dataclass
class FunctionCFG:
    function_name: str
    contract_name: str
    blocks: Dict[int, BasicBlock] = field(default_factory=dict)
    entry_block_id: int = 0
    exit_blocks: List[int] = field(default_factory=list)
    has_external_call: bool = False
    has_state_write_after_call: bool = False
    violating_writes: List[CFGInstruction] = field(default_factory=list)

class ControlFlowGraphEngine:
    """
    Constructs and analyzes basic block CFGs from Solidity function structures.
    Identifies control-flow sequencing, CEI violations, and branch reachability.
    """

    @classmethod
    def build_cfg_for_function(
        cls,
        func_name: str,
        contract_name: str,
        body_source: str,
        base_line: int,
        state_variable_names: Set[str]
    ) -> FunctionCFG:
        cfg = FunctionCFG(function_name=func_name, contract_name=contract_name)
        if not body_source.strip():
            return cfg

        # Tokenize lines and identify instructions
        lines = body_source.splitlines()
        instructions: List[CFGInstruction] = []

        for offset, raw_line in enumerate(lines):
            line_no = base_line + offset
            clean = raw_line.strip()
            if not clean or clean.startswith("//") or clean.startswith("/*"):
                continue

            # Identify instruction kind
            if re.search(r'\.(call|transfer|send|delegatecall)\s*[\(\{]', clean):
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="CALL",
                    details={"raw": clean}
                ))
                cfg.has_external_call = True

            elif any(re.search(r'\b' + re.escape(v) + r'\s*(?:\[[^\]]*\])*\s*(?:=|\+=|-=|\*=|/=|%=)', clean) for v in state_variable_names):
                matched_vars = [v for v in state_variable_names if re.search(r'\b' + re.escape(v) + r'\b', clean)]
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="STATE_WRITE",
                    details={"variables": matched_vars, "raw": clean}
                ))

            elif re.search(r'\b(if|else if|while|for)\b', clean):
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="BRANCH",
                    details={"condition": clean}
                ))

            elif re.search(r'\brequire\s*\(|assert\s*\(|revert\s*\(', clean):
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="REVERT",
                    details={"guard": clean}
                ))

            elif re.search(r'\breturn\b', clean):
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="RETURN",
                    details={"statement": clean}
                ))

            else:
                instructions.append(CFGInstruction(
                    line_number=line_no,
                    statement=clean,
                    kind="ASSIGNMENT",
                    details={"statement": clean}
                ))

        # Partition instructions into sequential basic blocks
        current_block = BasicBlock(block_id=0)
        cfg.blocks[0] = current_block
        block_counter = 0

        for inst in instructions:
            current_block.instructions.append(inst)
            if inst.kind in {"CALL", "BRANCH", "RETURN", "REVERT"}:
                # Split basic block
                current_block.terminator = inst.kind
                block_counter += 1
                next_block = BasicBlock(block_id=block_counter, predecessors=[current_block.block_id])
                current_block.successors.append(next_block.block_id)
                cfg.blocks[block_counter] = next_block
                current_block = next_block

        # Check sequence: state writes occurring after an external call
        seen_call = False
        for inst in instructions:
            if inst.kind == "CALL":
                seen_call = True
            elif inst.kind == "STATE_WRITE" and seen_call:
                cfg.has_state_write_after_call = True
                cfg.violating_writes.append(inst)

        return cfg
