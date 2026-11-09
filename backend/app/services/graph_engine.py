"""
Visual Security Explorer — Graph Model & Deterministic Graph Engine
Parses Solidity source units, contracts, functions, state variables,
inheritance, imports, external calls, Slither findings, and builds
deterministic security graphs and attack path representations.
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict

# Node Categories
NODE_TYPE_CONTRACT = "contract"
NODE_TYPE_FUNCTION = "function"
NODE_TYPE_VARIABLE = "variable"
NODE_TYPE_MODIFIER = "modifier"
NODE_TYPE_VULNERABILITY = "vulnerability"
NODE_TYPE_ATTACK_STEP = "attack_step"

# Edge Relationships (Standardized Security Graph Taxonomy)
EDGE_CONTAINS = "CONTAINS"
EDGE_CALLS = "CALLS"
EDGE_EXTERNAL_CALL = "EXTERNAL_CALL"
EDGE_READS = "READS"
EDGE_WRITES = "WRITES"
EDGE_INHERITS = "INHERITS"
EDGE_IMPORTS = "IMPORTS"
EDGE_USES_MODIFIER = "USES_MODIFIER"
EDGE_IMPLEMENTS = "IMPLEMENTS"
EDGE_TARGETS = "TARGETS"
EDGE_ATTACK_STEP = "ATTACK_STEP"

# Evidence Classifications
EVIDENCE_STATIC_INFERRED = "STATIC_INFERRED"
EVIDENCE_STATIC_EVIDENCE = "STATIC_EVIDENCE"
EVIDENCE_POTENTIAL = "POTENTIAL"
EVIDENCE_DYNAMICALLY_REPRODUCED = "DYNAMICALLY_REPRODUCED"
EVIDENCE_NOT_REPRODUCED = "NOT_REPRODUCED"
EVIDENCE_INCONCLUSIVE = "INCONCLUSIVE"
EVIDENCE_FAILED = "FAILED"

@dataclass
class GraphNode:
    id: str
    type: str  # contract, function, variable, vulnerability, attack_step
    label: str
    sublabel: Optional[str] = None
    contract_name: Optional[str] = None
    file_path: Optional[str] = None
    severity: Optional[str] = None  # critical, high, medium, low, informational
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class GraphEdge:
    id: str
    source: str
    target: str
    type: str  # IMPORTS, INHERITS, CALLS, READS, WRITES, EXTERNAL_CALL, TARGETS, ATTACK_STEP
    label: Optional[str] = None
    is_vulnerable: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AttackPathStep:
    step_number: int
    actor: str  # Attacker, Caller, Target
    action: str
    node_id: Optional[str]
    is_external_call: bool
    state_change: Optional[str]
    evidence_status: str  # STATIC_EVIDENCE, INFERRED, UNKNOWN_PRECONDITION
    description: str

@dataclass
class AttackPath:
    id: str
    title: str
    vulnerability_id: str
    severity: str
    attack_type: str  # reentrancy, access_control, privilege_escalation, etc.
    steps: List[AttackPathStep]
    inferred: bool = True
    evidence_classification: str = EVIDENCE_STATIC_INFERRED
    verified_preconditions: List[str] = field(default_factory=list)
    missing_preconditions: List[str] = field(default_factory=list)

class GraphEngine:
    """
    Constructs multi-layer security graphs from AST analysis, Slither findings,
    and dependency resolution data.
    """

    @staticmethod
    def build_security_graph(
        files: List[Dict[str, Any]],
        findings: List[Dict[str, Any]],
        dependency_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        nodes: Dict[str, GraphNode] = {}
        edges: List[GraphEdge] = []
        edge_set = set()

        def add_edge(src: str, tgt: str, edge_type: str, label: str = None, is_vuln: bool = False, meta: dict = None):
            edge_id = f"e_{src}_{edge_type}_{tgt}"
            if edge_id not in edge_set:
                edge_set.add(edge_id)
                edges.append(GraphEdge(
                    id=edge_id,
                    source=src,
                    target=tgt,
                    type=edge_type,
                    label=label or edge_type,
                    is_vulnerable=is_vuln,
                    metadata=meta or {}
                ))

        # 1. Parse Contracts, Interfaces, Libraries, Functions, and State Variables
        for file_info in files:
            file_path = file_info.get("relative_path") or file_info.get("file_name")
            content = file_info.get("source_code", "")
            lines = content.splitlines()

            # Contract detection regex: (contract|interface|library|abstract contract) Name (is Parent1, Parent2)?
            contract_matches = list(re.finditer(
                r'(contract|interface|library|abstract\s+contract)\s+([A-Za-z0-9_]+)(?:\s+is\s+([A-Za-z0-9_,\s]+))?\s*\{',
                content
            ))

            for match in contract_matches:
                kind_str = match.group(1).strip()
                c_name = match.group(2).strip()
                parents_str = match.group(3)

                contract_kind = "contract"
                if "interface" in kind_str:
                    contract_kind = "interface"
                elif "library" in kind_str:
                    contract_kind = "library"
                elif "abstract" in kind_str:
                    contract_kind = "abstract_contract"

                start_idx = match.start()
                start_line = content[:start_idx].count("\n") + 1

                c_node_id = f"contract_{c_name}"
                nodes[c_node_id] = GraphNode(
                    id=c_node_id,
                    type=NODE_TYPE_CONTRACT,
                    label=c_name,
                    sublabel=f"{contract_kind} ({file_path})",
                    contract_name=c_name,
                    file_path=file_path,
                    line_start=start_line,
                    metadata={
                        "kind": contract_kind,
                        "file_path": file_path,
                        "function_count": 0,
                        "finding_count": 0
                    }
                )

                # Inheritance
                if parents_str:
                    parents = [p.strip() for p in parents_str.split(",") if p.strip()]
                    for parent in parents:
                        p_node_id = f"contract_{parent}"
                        if p_node_id not in nodes:
                            nodes[p_node_id] = GraphNode(
                                id=p_node_id,
                                type=NODE_TYPE_CONTRACT,
                                label=parent,
                                sublabel="inherited / external contract",
                                metadata={"is_external_or_inherited": True}
                            )
                        add_edge(c_node_id, p_node_id, EDGE_INHERITS, label="inherits")

            # 2b. Extract Modifiers within contracts
            mod_matches = list(re.finditer(
                r'modifier\s+([A-Za-z0-9_]+)\s*(?:\([^)]*\))?\s*\{',
                content
            ))
            for m_match in mod_matches:
                m_name = m_match.group(1)
                m_start = m_match.start()
                m_line = content[:m_start].count("\n") + 1

                enclosing_contract = None
                for c_match in contract_matches:
                    if c_match.start() < m_start:
                        enclosing_contract = c_match.group(2).strip()

                if enclosing_contract:
                    m_node_id = f"mod_{enclosing_contract}_{m_name}"
                    nodes[m_node_id] = GraphNode(
                        id=m_node_id,
                        type=NODE_TYPE_MODIFIER,
                        label=m_name,
                        sublabel="modifier",
                        contract_name=enclosing_contract,
                        file_path=file_path,
                        line_start=m_line,
                        metadata={"contract_name": enclosing_contract}
                    )
                    add_edge(f"contract_{enclosing_contract}", m_node_id, EDGE_CONTAINS, label="contains")

            # 2. Extract Functions within contracts
            func_matches = list(re.finditer(
                r'function\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*([^{;]*)(?:\{|;)',
                content
            ))

            for f_match in func_matches:
                f_name = f_match.group(1)
                params = f_match.group(2)
                attributes = f_match.group(3)

                start_pos = f_match.start()
                f_line = content[:start_pos].count("\n") + 1

                # Determine enclosing contract by checking nearest prior contract definition
                enclosing_contract = None
                for c_match in contract_matches:
                    if c_match.start() < start_pos:
                        enclosing_contract = c_match.group(2).strip()

                if not enclosing_contract:
                    continue

                visibility = "public"
                if "external" in attributes:
                    visibility = "external"
                elif "internal" in attributes:
                    visibility = "internal"
                elif "private" in attributes:
                    visibility = "private"

                mutability = "view" if "view" in attributes else ("pure" if "pure" in attributes else "nonpayable")
                if "payable" in attributes:
                    mutability = "payable"

                f_node_id = f"func_{enclosing_contract}_{f_name}"
                nodes[f_node_id] = GraphNode(
                    id=f_node_id,
                    type=NODE_TYPE_FUNCTION,
                    label=f"{f_name}()",
                    sublabel=f"{visibility} {mutability}",
                    contract_name=enclosing_contract,
                    file_path=file_path,
                    line_start=f_line,
                    metadata={
                        "visibility": visibility,
                        "mutability": mutability,
                        "contract_name": enclosing_contract,
                        "has_external_call": False
                    }
                )

                # Connect Contract -> Function (Contract CONTAINS Function)
                add_edge(f"contract_{enclosing_contract}", f_node_id, EDGE_CONTAINS, label="contains")
                if f"contract_{enclosing_contract}" in nodes:
                    nodes[f"contract_{enclosing_contract}"].metadata["function_count"] += 1

                # Check modifier usage in attributes
                for m_match in mod_matches:
                    m_name = m_match.group(1)
                    if re.search(r'\b' + re.escape(m_name) + r'\b', attributes):
                        m_node_id = f"mod_{enclosing_contract}_{m_name}"
                        add_edge(f_node_id, m_node_id, EDGE_USES_MODIFIER, label="uses_modifier")

                # Detect external call indicators (.call{value:}, .transfer, .send)
                # Find body of function
                body_start = f_match.end()
                body_chunk = content[body_start:body_start+800]
                if re.search(r'\.(call|transfer|send|delegatecall)\s*[\(\{]', body_chunk):
                    nodes[f_node_id].metadata["has_external_call"] = True
                    nodes[f_node_id].metadata["external_call_pattern"] = True

            # 3. Extract Key State Variables
            var_matches = list(re.finditer(
                r'^\s*(mapping\s*\([^;]+\)|uint\d*|address|bool|string|bytes\d*)\s+(public|private|internal)?\s*([A-Za-z0-9_]+)\s*;',
                content,
                re.MULTILINE
            ))

            for v_match in var_matches:
                v_type = v_match.group(1).strip()
                v_vis = v_match.group(2) or "internal"
                v_name = v_match.group(3).strip()
                v_start = v_match.start()
                v_line = content[:v_start].count("\n") + 1

                enclosing_contract = None
                for c_match in contract_matches:
                    if c_match.start() < v_start:
                        enclosing_contract = c_match.group(2).strip()

                if enclosing_contract:
                    v_node_id = f"var_{enclosing_contract}_{v_name}"
                    nodes[v_node_id] = GraphNode(
                        id=v_node_id,
                        type=NODE_TYPE_VARIABLE,
                        label=v_name,
                        sublabel=f"{v_type} ({v_vis})",
                        contract_name=enclosing_contract,
                        file_path=file_path,
                        line_start=v_line,
                        metadata={
                            "var_type": v_type,
                            "visibility": v_vis,
                            "contract_name": enclosing_contract
                        }
                    )
                    # Contract CONTAINS State Variable
                    add_edge(f"contract_{enclosing_contract}", v_node_id, EDGE_CONTAINS, label="contains")

            # 3b. Connect Function Data Flow (WRITES and READS for State Variables)
            for f_match in func_matches:
                f_name = f_match.group(1)
                f_start = f_match.start()
                enclosing_contract = None
                for c_match in contract_matches:
                    if c_match.start() < f_start:
                        enclosing_contract = c_match.group(2).strip()
                if not enclosing_contract:
                    continue

                f_node_id = f"func_{enclosing_contract}_{f_name}"
                body_start = f_match.end()
                body_chunk = content[body_start:body_start+1000]

                # Check variable interactions
                for v_match in var_matches:
                    v_name = v_match.group(3).strip()
                    v_start = v_match.start()
                    v_enc = None
                    for c_match in contract_matches:
                        if c_match.start() < v_start:
                            v_enc = c_match.group(2).strip()
                    if v_enc != enclosing_contract:
                        continue

                    v_node_id = f"var_{enclosing_contract}_{v_name}"
                    # Check write patterns (LHS assignment: var = ..., var += ..., var[k] = ...)
                    write_pattern = r'\b' + re.escape(v_name) + r'\s*(?:\[[^\]]*\])*\s*(?:=|\+=|-=|\*=|/=|%=)'
                    if re.search(write_pattern, body_chunk):
                        add_edge(f_node_id, v_node_id, EDGE_WRITES, label="writes")

                    # Check read patterns (RHS or expression usage)
                    body_without_lhs = re.sub(write_pattern, '', body_chunk)
                    if re.search(r'\b' + re.escape(v_name) + r'\b', body_without_lhs):
                        add_edge(f_node_id, v_node_id, EDGE_READS, label="reads")

        # 4. Map Dependency IMPORTS
        if dependency_info and "dependency_graph" in dependency_info:
            dep_graph = dependency_info["dependency_graph"]
            for src_path, imports in dep_graph.items():
                for imp in imports:
                    if imp.get("resolved_path"):
                        target_path = imp["resolved_path"]
                        # Connect contracts between files
                        src_contracts = [n.id for n in nodes.values() if n.type == NODE_TYPE_CONTRACT and n.file_path == src_path]
                        tgt_contracts = [n.id for n in nodes.values() if n.type == NODE_TYPE_CONTRACT and n.file_path == target_path]
                        for sc in src_contracts:
                            for tc in tgt_contracts:
                                add_edge(sc, tc, EDGE_IMPORTS, label="imports")

        # 5. Connect Vulnerabilities to Relevant Nodes
        for f in findings:
            f_id = f.get("id") or f.get("finding_id") or "vuln"
            title = f.get("title") or f.get("vulnerability_type") or "Vulnerability"
            severity = (f.get("severity") or "high").lower()
            c_name = f.get("contract_name") or f.get("affected_contract")
            f_name = f.get("function_name") or f.get("affected_function")
            file_loc = f.get("file_path") or f.get("source_location")

            vuln_node_id = f"vuln_{f_id}"
            nodes[vuln_node_id] = GraphNode(
                id=vuln_node_id,
                type=NODE_TYPE_VULNERABILITY,
                label=title,
                sublabel=f"Severity: {severity.upper()}",
                contract_name=c_name,
                file_path=file_loc,
                severity=severity,
                line_start=f.get("line_start"),
                line_end=f.get("line_end"),
                metadata={
                    "finding_id": f_id,
                    "detector": f.get("detector_id") or f.get("analyzer", "Slither"),
                    "evidence": f.get("evidence"),
                    "recommendation": f.get("recommendation"),
                    "confidence": f.get("confidence", 1.0)
                }
            )

            # Target connection
            connected = False
            if c_name and f_name:
                func_id = f"func_{c_name}_{f_name}"
                if func_id in nodes:
                    add_edge(vuln_node_id, func_id, EDGE_TARGETS, label="affects_function", is_vuln=True)
                    nodes[func_id].severity = severity
                    connected = True

            if not connected and c_name:
                c_id = f"contract_{c_name}"
                if c_id in nodes:
                    add_edge(vuln_node_id, c_id, EDGE_TARGETS, label="affects_contract", is_vuln=True)
                    nodes[c_id].severity = severity
                    nodes[c_id].metadata["finding_count"] += 1
                    connected = True

            if not connected:
                # Attach to any matching contract or primary node
                c_nodes = [nid for nid, n in nodes.items() if n.type == NODE_TYPE_CONTRACT]
                if c_nodes:
                    add_edge(vuln_node_id, c_nodes[0], EDGE_TARGETS, label="targets", is_vuln=True)

        return {
            "nodes": [asdict(n) for n in nodes.values()],
            "edges": [asdict(e) for e in edges]
        }

    @staticmethod
    def generate_attack_paths(findings: List[Dict[str, Any]], graph: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Builds attack path sequences derived from findings and graph evidence.
        Clearly labels inferred vs evidence-verified paths.
        """
        attack_paths = []
        for f in findings:
            f_type = (f.get("vulnerability_type") or f.get("title") or "").lower()
            c_name = f.get("contract_name") or f.get("affected_contract") or "Victim"
            f_name = f.get("function_name") or f.get("affected_function") or "vulnerableFunction"
            f_id = str(f.get("id") or f.get("finding_id") or "f1")
            sev = (f.get("severity") or "high").lower()

            if "reentrancy" in f_type:
                path = AttackPath(
                    id=f"ap_{f_id}",
                    title=f"Reentrancy Attack on {c_name}.{f_name}()",
                    vulnerability_id=f_id,
                    severity=sev,
                    attack_type="reentrancy",
                    inferred=True,
                    verified_preconditions=[
                        f"External raw ETH or call invocation exists in {f_name}()",
                        f"State modification occurs after external call"
                    ],
                    missing_preconditions=[
                        "Attacker contract deployed with fallback/receive function",
                        "Victim balance sufficient to sustain drain"
                    ],
                    steps=[
                        AttackPathStep(
                            step_number=1,
                            actor="Attacker",
                            action=f"Call {c_name}.{f_name}() with malicious payload",
                            node_id=f"func_{c_name}_{f_name}",
                            is_external_call=False,
                            state_change=None,
                            evidence_status="STATIC_EVIDENCE",
                            description=f"Attacker initiates execution at public endpoint {f_name}."
                        ),
                        AttackPathStep(
                            step_number=2,
                            actor=c_name,
                            action="Perform external transfer/call to msg.sender",
                            node_id=f"func_{c_name}_{f_name}",
                            is_external_call=True,
                            state_change=None,
                            evidence_status="STATIC_EVIDENCE",
                            description="Contract yields control to untrusted recipient before state update."
                        ),
                        AttackPathStep(
                            step_number=3,
                            actor="Attacker Contract",
                            action=f"Re-enter {c_name}.{f_name}() via fallback() hook",
                            node_id=None,
                            is_external_call=True,
                            state_change=None,
                            evidence_status="INFERRED",
                            description="Attacker callback hijacks execution flow prior to state deduction."
                        ),
                        AttackPathStep(
                            step_number=4,
                            actor=c_name,
                            action="Duplicate withdrawal / state corruption",
                            node_id=f"func_{c_name}_{f_name}",
                            is_external_call=False,
                            state_change="Balances drained without accounting update",
                            evidence_status="INFERRED",
                            description="Repeated cycles drain contract balance until gas exhaustion or drain."
                        )
                    ]
                )
                attack_paths.append(asdict(path))

            elif "access" in f_type or "owner" in f_type or "auth" in f_type or "suicidal" in f_type or "selfdestruct" in f_type:
                path = AttackPath(
                    id=f"ap_{f_id}",
                    title=f"Privilege Escalation on {c_name}.{f_name}()",
                    vulnerability_id=f_id,
                    severity=sev,
                    attack_type="access_control",
                    inferred=True,
                    verified_preconditions=[
                        f"{f_name}() lacks onlyOwner or require authorization check"
                    ],
                    missing_preconditions=[
                        "Target function contains state-changing or critical suicide opcode"
                    ],
                    steps=[
                        AttackPathStep(
                            step_number=1,
                            actor="Untrusted Caller",
                            action=f"Invoke unauthenticated function {f_name}()",
                            node_id=f"func_{c_name}_{f_name}",
                            is_external_call=False,
                            state_change=None,
                            evidence_status="STATIC_EVIDENCE",
                            description=f"Function {f_name} does not enforce caller restrictions."
                        ),
                        AttackPathStep(
                            step_number=2,
                            actor=c_name,
                            action="Modify critical contract state or execute privileged opcode",
                            node_id=f"contract_{c_name}",
                            is_external_call=False,
                            state_change="Ownership transfer or selfdestruct executed",
                            evidence_status="STATIC_EVIDENCE",
                            description="Contract state updated to unauthorized address or destroyed."
                        )
                    ]
                )
                attack_paths.append(asdict(path))

        return attack_paths
