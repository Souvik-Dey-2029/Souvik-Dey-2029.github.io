"""
Solidity Code Intelligence & AST Analysis Service
Performs lexical parsing, AST extraction, function/modifier mapping,
external call identification, state-variable interaction analysis, and
Checks-Effects-Interactions (CEI) violation detection.
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

@dataclass
class StateVariable:
    name: str
    var_type: str
    visibility: str
    is_constant: bool = False
    is_immutable: bool = False
    line_number: int = 0

@dataclass
class ExternalCall:
    call_type: str  # 'low_level_call', 'delegatecall', 'staticcall', 'transfer', 'send'
    target: str
    value_expr: Optional[str] = None
    line_number: int = 0
    raw_statement: str = ""

@dataclass
class FunctionNode:
    name: str
    visibility: str
    state_mutability: str  # 'pure', 'view', 'nonpayable', 'payable'
    modifiers: List[str] = field(default_factory=list)
    parameters: List[str] = field(default_factory=list)
    start_line: int = 0
    end_line: int = 0
    external_calls: List[ExternalCall] = field(default_factory=list)
    state_writes: List[str] = field(default_factory=list)
    has_reentrancy_guard: bool = False
    has_owner_guard: bool = False
    cei_violation: bool = False
    raw_body: str = ""

@dataclass
class ContractStructure:
    name: str
    contract_type: str  # 'contract', 'interface', 'library'
    inherits: List[str] = field(default_factory=list)
    state_variables: List[StateVariable] = field(default_factory=list)
    functions: List[FunctionNode] = field(default_factory=list)
    modifiers: List[str] = field(default_factory=list)
    start_line: int = 0
    end_line: int = 0

class SolidityCodeIntelligence:
    """
    Robust Solidity code intelligence analyzer.
    Extracts structural components, call graphs, state mutations,
    and identifies structural anti-patterns.
    """

    def parse(self, source_code: str) -> List[ContractStructure]:
        if not source_code:
            return []

        lines = source_code.splitlines()
        contracts: List[ContractStructure] = []
        
        # Regex to locate contract / interface / library definition
        contract_regex = re.compile(
            r'^\s*(abstract\s+)?(contract|interface|library)\s+([A-Za-z0-9_]+)(\s+is\s+([^{]+))?\s*\{',
            re.MULTILINE
        )

        for match in contract_regex.finditer(source_code):
            c_type = match.group(2)
            c_name = match.group(3)
            raw_inherits = match.group(5)
            inherits = [i.strip() for i in raw_inherits.split(",")] if raw_inherits else []

            # Find matching closing brace for contract scope
            open_pos = match.end() - 1
            close_pos = self._find_closing_brace(source_code, open_pos)
            if close_pos == -1:
                close_pos = len(source_code)

            c_body = source_code[open_pos:close_pos]
            start_line = source_code[:open_pos].count("\n") + 1
            end_line = source_code[:close_pos].count("\n") + 1

            contract_obj = ContractStructure(
                name=c_name,
                contract_type=c_type,
                inherits=inherits,
                start_line=start_line,
                end_line=end_line
            )

            # Extract state variables
            contract_obj.state_variables = self._extract_state_variables(c_body, start_line)

            # Extract modifiers
            contract_obj.modifiers = self._extract_modifiers(c_body)

            # Extract functions & evaluate CEI
            contract_obj.functions = self._extract_functions(c_body, start_line)

            contracts.append(contract_obj)

        return contracts

    def _find_closing_brace(self, text: str, open_pos: int) -> int:
        depth = 0
        in_string = False
        in_comment_single = False
        in_comment_multi = False
        escape = False

        for i in range(open_pos, len(text)):
            c = text[i]

            if in_comment_single:
                if c == '\n':
                    in_comment_single = False
                continue

            if in_comment_multi:
                if c == '*' and i + 1 < len(text) and text[i+1] == '/':
                    in_comment_multi = False
                continue

            if in_string:
                if escape:
                    escape = False
                elif c == '\\':
                    escape = True
                elif c in ('"', "'"):
                    in_string = False
                continue

            if c == '/' and i + 1 < len(text):
                if text[i+1] == '/':
                    in_comment_single = True
                    continue
                elif text[i+1] == '*':
                    in_comment_multi = True
                    continue

            if c in ('"', "'"):
                in_string = True
                continue

            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return i + 1

        return -1

    def _extract_state_variables(self, body: str, contract_start_line: int) -> List[StateVariable]:
        variables: List[StateVariable] = []
        var_regex = re.compile(
            r'^\s*(mapping\s*\([^;]+\)|[A-Za-z0-9_\[\]]+)\s+(public|private|internal)?\s*(constant|immutable)?\s*([A-Za-z0-9_]+)\s*(=[^;]+)?;',
            re.MULTILINE
        )
        for m in var_regex.finditer(body):
            v_type = m.group(1).strip()
            # Ignore function declarations
            if v_type.startswith("function") or v_type.startswith("event") or v_type.startswith("modifier"):
                continue
            visibility = m.group(2) or "internal"
            modifier_kw = m.group(3) or ""
            name = m.group(4)
            line_no = contract_start_line + body[:m.start()].count("\n")
            variables.append(StateVariable(
                name=name,
                var_type=v_type,
                visibility=visibility,
                is_constant="constant" in modifier_kw,
                is_immutable="immutable" in modifier_kw,
                line_number=line_no
            ))
        return variables

    def _extract_modifiers(self, body: str) -> List[str]:
        mod_regex = re.compile(r'^\s*modifier\s+([A-Za-z0-9_]+)', re.MULTILINE)
        return [m.group(1) for m in mod_regex.finditer(body)]

    def _extract_functions(self, body: str, contract_start_line: int) -> List[FunctionNode]:
        functions: List[FunctionNode] = []
        fn_header_regex = re.compile(
            r'(function|receive|fallback)\s*([A-Za-z0-9_]*)\s*\(([^)]*)\)\s*([^{;]*)(\{)?',
            re.MULTILINE
        )

        for m in fn_header_regex.finditer(body):
            fn_kind = m.group(1)
            fn_name = m.group(2) or (f"__{fn_kind}__")
            params = [p.strip() for p in m.group(3).split(",") if p.strip()]
            attributes_str = m.group(4)
            has_body = m.group(5) == "{"

            # Extract visibility
            vis_match = re.search(r'\b(public|external|internal|private)\b', attributes_str)
            visibility = vis_match.group(1) if vis_match else "public"

            # Extract mutability
            mut_match = re.search(r'\b(pure|view|payable)\b', attributes_str)
            mutability = mut_match.group(1) if mut_match else "nonpayable"

            # Extract modifier names
            tokens = attributes_str.split()
            known_kws = {'public', 'external', 'internal', 'private', 'pure', 'view', 'payable', 'virtual', 'override', 'returns'}
            custom_mods = []
            for t in tokens:
                clean_t = re.sub(r'\(.*?\)', '', t).strip()
                if clean_t and clean_t not in known_kws and not clean_t.startswith('('):
                    custom_mods.append(clean_t)

            fn_start_line = contract_start_line + body[:m.start()].count("\n")
            fn_end_line = fn_start_line

            raw_fn_body = ""
            if has_body:
                open_brace = m.end() - 1
                close_brace = self._find_closing_brace(body, open_brace)
                if close_brace != -1:
                    raw_fn_body = body[open_brace:close_brace]
                    fn_end_line = contract_start_line + body[:close_brace].count("\n")
                else:
                    raw_fn_body = body[open_brace:]

            fn_node = FunctionNode(
                name=fn_name,
                visibility=visibility,
                state_mutability=mutability,
                modifiers=custom_mods,
                parameters=params,
                start_line=fn_start_line,
                end_line=fn_end_line,
                has_reentrancy_guard=any("nonreentrant" in mod.lower() or "guard" in mod.lower() for mod in custom_mods),
                has_owner_guard=any("onlyowner" in mod.lower() or "auth" in mod.lower() for mod in custom_mods),
                raw_body=raw_fn_body
            )

            # Analyze internal body operations
            if raw_fn_body:
                self._analyze_function_body(fn_node, fn_start_line)

            functions.append(fn_node)

        return functions

    def _analyze_function_body(self, fn: FunctionNode, fn_start_line: int) -> None:
        lines = fn.raw_body.splitlines()
        first_call_line: Optional[int] = None
        state_write_lines: List[int] = []

        for idx, line in enumerate(lines):
            abs_line = fn_start_line + idx
            clean_line = line.strip()

            # Ignore pure comment lines
            if clean_line.startswith("//") or clean_line.startswith("*") or clean_line.startswith("/*"):
                continue

            # 1. External Call Detection
            if ".call{" in clean_line or ".call.value(" in clean_line:
                fn.external_calls.append(ExternalCall(
                    call_type="low_level_call",
                    target="recipient",
                    line_number=abs_line,
                    raw_statement=clean_line
                ))
                if first_call_line is None:
                    first_call_line = abs_line
            elif ".delegatecall(" in clean_line:
                fn.external_calls.append(ExternalCall(
                    call_type="delegatecall",
                    target="target",
                    line_number=abs_line,
                    raw_statement=clean_line
                ))
                if first_call_line is None:
                    first_call_line = abs_line
            elif ".staticcall(" in clean_line:
                fn.external_calls.append(ExternalCall(
                    call_type="staticcall",
                    target="target",
                    line_number=abs_line,
                    raw_statement=clean_line
                ))

            # 2. State Mutation Detection
            # Look for storage write patterns: identifier[expr] -=/+=/=/delete or identifier = expr
            if re.search(r'([A-Za-z0-9_]+(\[[^\]]+\])*)\s*(\+\=|\-\=|\=|\*\/)\s*[^=]', clean_line):
                # Ensure it is not a local variable definition (uint256 x = ..., bool sent = ...)
                if not re.match(r'^(uint|int|bool|address|bytes|string|mapping|struct)\b', clean_line) and not "bool " in clean_line:
                    fn.state_writes.append(clean_line)
                    state_write_lines.append(abs_line)

        # 3. Checks-Effects-Interactions (CEI) Evaluation
        # If an external call exists and any state write occurs on or AFTER the call line
        if first_call_line is not None and state_write_lines:
            has_subsequent_write = any(w_line > first_call_line for w_line in state_write_lines)
            if has_subsequent_write and not fn.has_reentrancy_guard:
                fn.cei_violation = True

solidity_intelligence = SolidityCodeIntelligence()

