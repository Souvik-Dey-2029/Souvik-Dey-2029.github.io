"""
Data-Flow & Taint Propagation Analysis Engine
Tracks untrusted user-controlled inputs across assignments, local variables,
and verifies if tainted values reach sensitive operations (sinks).
"""

import re
from typing import List, Dict, Any, Set, Optional
from dataclasses import dataclass, field

@dataclass
class TaintSource:
    name: str
    kind: str  # 'CALLER' (msg.sender), 'ETHER' (msg.value), 'ORIGIN' (tx.origin), 'PARAMETER', 'CALLDATA'
    line_number: int

@dataclass
class TaintSink:
    name: str
    kind: str  # 'TRANSFER', 'DELEGATECALL', 'LOW_LEVEL_CALL', 'SELFDESTRUCT', 'PRIVILEGED_WRITE'
    statement: str
    line_number: int
    tainted_variables: List[str] = field(default_factory=list)

@dataclass
class TaintFlow:
    source: TaintSource
    sink: TaintSink
    propagation_path: List[str]
    description: str

class DataFlowTaintEngine:
    """
    Performs intra-procedural data-flow tracking and taint propagation.
    Identifies if unconstrained user inputs influence sensitive execution sinks.
    """

    @classmethod
    def analyze_function_taint(
        cls,
        func_name: str,
        parameters: List[str],
        body_source: str,
        base_line: int,
        state_variables: Set[str]
    ) -> List[TaintFlow]:
        flows: List[TaintFlow] = []
        if not body_source.strip():
            return flows

        # 1. Identify initial tainted symbols
        tainted_vars: Set[str] = set(parameters)
        source_map: Dict[str, TaintSource] = {}

        for p in parameters:
            source_map[p] = TaintSource(name=p, kind="PARAMETER", line_number=base_line)

        # 2. Track propagation through lines
        lines = body_source.splitlines()
        for idx, line in enumerate(lines):
            line_no = base_line + idx
            clean = line.strip()

            # Direct tainted sources introduced
            if "msg.sender" in clean:
                tainted_vars.add("msg.sender")
                source_map["msg.sender"] = TaintSource(name="msg.sender", kind="CALLER", line_number=line_no)
            if "msg.value" in clean:
                tainted_vars.add("msg.value")
                source_map["msg.value"] = TaintSource(name="msg.value", kind="ETHER", line_number=line_no)
            if "tx.origin" in clean:
                tainted_vars.add("tx.origin")
                source_map["tx.origin"] = TaintSource(name="tx.origin", kind="ORIGIN", line_number=line_no)

            # Assignment propagation: var = expr
            assign_match = re.search(r'([A-Za-z0-9_]+)\s*=\s*([^;]+);', clean)
            if assign_match:
                lhs = assign_match.group(1).strip()
                rhs = assign_match.group(2).strip()
                # If any tainted variable is in RHS, LHS becomes tainted
                for t in list(tainted_vars):
                    if re.search(r'\b' + re.escape(t) + r'\b', rhs):
                        tainted_vars.add(lhs)
                        if t in source_map and lhs not in source_map:
                            source_map[lhs] = source_map[t]

            # 3. Check Sensitive Sinks
            # Sink A: Delegatecall
            if ".delegatecall" in clean:
                matching_taint = [t for t in tainted_vars if re.search(r'\b' + re.escape(t) + r'\b', clean)]
                if matching_taint:
                    sink = TaintSink(
                        name="delegatecall",
                        kind="DELEGATECALL",
                        statement=clean,
                        line_number=line_no,
                        tainted_variables=matching_taint
                    )
                    src = source_map.get(matching_taint[0], TaintSource(name=matching_taint[0], kind="INPUT", line_number=line_no))
                    flows.append(TaintFlow(
                        source=src,
                        sink=sink,
                        propagation_path=matching_taint,
                        description=f"User-controlled value(s) {matching_taint} flow into delegatecall target or payload on line {line_no}"
                    ))

            # Sink B: Selfdestruct
            if "selfdestruct" in clean or "suicide" in clean:
                matching_taint = [t for t in tainted_vars if re.search(r'\b' + re.escape(t) + r'\b', clean)]
                sink = TaintSink(
                    name="selfdestruct",
                    kind="SELFDESTRUCT",
                    statement=clean,
                    line_number=line_no,
                    tainted_variables=matching_taint
                )
                src = source_map.get(matching_taint[0], TaintSource(name="caller", kind="UNRESTRICTED", line_number=line_no)) if matching_taint else TaintSource(name="unrestricted", kind="CONTROL", line_number=line_no)
                flows.append(TaintFlow(
                    source=src,
                    sink=sink,
                    propagation_path=matching_taint,
                    description=f"Critical selfdestruct opcode reached on line {line_no}"
                ))

            # Sink C: Arbitrary low-level call target
            if re.search(r'([A-Za-z0-9_]+)\.call\s*\{', clean):
                target = re.search(r'([A-Za-z0-9_]+)\.call', clean).group(1)
                if target in tainted_vars and target not in {"address(this)"}:
                    sink = TaintSink(
                        name="arbitrary_call",
                        kind="LOW_LEVEL_CALL",
                        statement=clean,
                        line_number=line_no,
                        tainted_variables=[target]
                    )
                    src = source_map.get(target, TaintSource(name=target, kind="PARAMETER", line_number=line_no))
                    flows.append(TaintFlow(
                        source=src,
                        sink=sink,
                        propagation_path=[target],
                        description=f"Untrusted target address '{target}' directly invoked via low-level call on line {line_no}"
                    ))

        return flows
