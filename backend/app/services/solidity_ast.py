"""
Solidity Structural Analysis & Pattern Inspection Service
Performs lexical scanning, structural scoping, function/modifier mapping,
external call identification, state-variable interaction analysis, and
Checks-Effects-Interactions (CEI) violation detection.

NOTE: This service uses a regex- and brace-scoping-based structural analyzer,
not a full Solidity compiler AST parser.
"""

import re
from typing import List, Dict, Any, Optional, Set, Tuple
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
class StateWrite:
    variable_name: str
    line_number: int
    raw_statement: str

@dataclass
class DangerousOperation:
    op_type: str  # 'selfdestruct', 'tx_origin'
    line_number: int
    raw_statement: str
    context_notes: str = ""

@dataclass
class ModifierDefinition:
    name: str
    parameters: List[str] = field(default_factory=list)
    raw_body: str = ""
    line_number: int = 0
    has_auth_check: bool = False  # True only if implementation verifies sender or role

@dataclass
class FunctionNode:
    name: str
    visibility: str  # 'public', 'external', 'internal', 'private'
    state_mutability: str  # 'pure', 'view', 'nonpayable', 'payable'
    modifiers: List[str] = field(default_factory=list)
    parameters: List[str] = field(default_factory=list)
    start_line: int = 0
    end_line: int = 0
    external_calls: List[ExternalCall] = field(default_factory=list)
    state_writes: List[StateWrite] = field(default_factory=list)
    dangerous_ops: List[DangerousOperation] = field(default_factory=list)
    has_reentrancy_guard: bool = False
    has_owner_guard: bool = False
    access_control_uncertain: bool = False
    cei_violation: bool = False
    cei_violating_writes: List[StateWrite] = field(default_factory=list)
    raw_body: str = ""

@dataclass
class ContractStructure:
    name: str
    contract_type: str  # 'contract', 'interface', 'library'
    inherits: List[str] = field(default_factory=list)
    state_variables: List[StateVariable] = field(default_factory=list)
    functions: List[FunctionNode] = field(default_factory=list)
    modifiers: List[ModifierDefinition] = field(default_factory=list)
    start_line: int = 0
    end_line: int = 0

class SolidityCodeIntelligence:
    """
    Structural Solidity code analyzer.
    Extracts structural components, function scopes, external calls,
    state mutations, and identifies common anti-patterns using lexical
    and brace-scoped structural analysis.
    """

    def parse(self, source_code: str) -> List[ContractStructure]:
        if not source_code:
            return []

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

            # Extract full modifier definitions
            contract_obj.modifiers = self._extract_modifiers(c_body, start_line)

            contracts.append(contract_obj)

        # Build global modifier map across contracts (including inherited contracts in the source)
        global_modifiers: Dict[str, ModifierDefinition] = {}
        for c in contracts:
            for m in c.modifiers:
                global_modifiers[m.name] = m

        # Now extract functions for each contract with resolved modifier context
        for contract_obj in contracts:
            # Gather available modifiers for this contract
            contract_modifiers: Dict[str, ModifierDefinition] = dict(global_modifiers)
            open_pos_match = contract_regex.search(source_code)
            # Find body again
            for m in contract_regex.finditer(source_code):
                if m.group(3) == contract_obj.name:
                    op = m.end() - 1
                    cp = self._find_closing_brace(source_code, op)
                    if cp == -1:
                        cp = len(source_code)
                    c_body = source_code[op:cp]
                    contract_obj.functions = self._extract_functions(
                        c_body,
                        contract_obj.start_line,
                        state_vars=contract_obj.state_variables,
                        available_modifiers=contract_modifiers
                    )
                    break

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
            # Ignore function declarations, events, modifiers
            if v_type.startswith("function") or v_type.startswith("event") or v_type.startswith("modifier") or v_type.startswith("constructor"):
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

    def _extract_modifiers(self, body: str, contract_start_line: int) -> List[ModifierDefinition]:
        """
        Extracts modifier definitions, their bodies, and inspects whether their actual
        implementation enforces an authorization check (sender equality, role mapping, etc.).
        """
        modifiers: List[ModifierDefinition] = []
        mod_regex = re.compile(
            r'^\s*modifier\s+([A-Za-z0-9_]+)\s*(\([^)]*\))?\s*\{',
            re.MULTILINE
        )
        for m in mod_regex.finditer(body):
            mod_name = m.group(1)
            raw_params = m.group(2)
            params = [p.strip() for p in raw_params[1:-1].split(",") if p.strip()] if raw_params else []
            open_pos = m.end() - 1
            close_pos = self._find_closing_brace(body, open_pos)
            raw_mod_body = body[open_pos:close_pos] if close_pos != -1 else body[open_pos:]
            line_no = contract_start_line + body[:m.start()].count("\n")

            has_auth = self._check_modifier_auth_implementation(raw_mod_body)

            modifiers.append(ModifierDefinition(
                name=mod_name,
                parameters=params,
                raw_body=raw_mod_body,
                line_number=line_no,
                has_auth_check=has_auth
            ))
        return modifiers

    def _check_modifier_auth_implementation(self, mod_body: str) -> bool:
        """
        Inspects the modifier's implementation to confirm it enforces genuine access control:
        1. Authenticated sender comparison (e.g. msg.sender == owner, _msgSender() == admin)
        2. Role check (e.g. hasRole(..., msg.sender), isAuthorized(msg.sender), roles[msg.sender])
        3. Custom auth check expressions.
        Does NOT trust modifier names alone.
        """
        if not mod_body:
            return False

        lines = mod_body.splitlines()
        for line in lines:
            clean = line.strip()
            # Ignore comments
            if clean.startswith("//") or clean.startswith("/*") or clean.startswith("*"):
                continue
            code_line = clean.split("//")[0].strip()
            if not code_line:
                continue

            # Sender comparison: msg.sender / _msgSender() == ... or != ...
            if re.search(r'require\s*\(\s*(msg\.sender|_msgSender\(\))\s*==', code_line) or \
               re.search(r'require\s*\(\s*[A-Za-z0-9_.]+\s*==\s*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'if\s*\(\s*(msg\.sender|_msgSender\(\))\s*!=', code_line) or \
               re.search(r'if\s*\(\s*[A-Za-z0-9_.]+\s*!=\s*(msg\.sender|_msgSender\(\))', code_line):
                return True

            # Role/Permission check: hasRole(ROLE, msg.sender), isAuthorized(msg.sender), checkRole(...), permissions[msg.sender], _roles[...][msg.sender]
            if re.search(r'hasRole\s*\([^)]*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'isAuthorized\s*\([^)]*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'checkRole\s*\([^)]*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'_checkRole\s*\([^)]*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'\[\s*(msg\.sender|_msgSender\(\))\s*\]', code_line):
                return True

        return False

    def _extract_functions(
        self, 
        body: str, 
        contract_start_line: int, 
        state_vars: List[StateVariable],
        available_modifiers: Dict[str, ModifierDefinition]
    ) -> List[FunctionNode]:
        functions: List[FunctionNode] = []
        fn_header_regex = re.compile(
            r'(function|receive|fallback|constructor)\s*([A-Za-z0-9_]*)\s*\(([^)]*)\)\s*([^{;]*)(\{)?',
            re.MULTILINE
        )

        known_state_var_names = {v.name for v in state_vars if not v.is_constant}

        for m in fn_header_regex.finditer(body):
            fn_kind = m.group(1)
            fn_name = m.group(2) or f"__{fn_kind}__"
            params = [p.strip() for p in m.group(3).split(",") if p.strip()]
            attributes_str = m.group(4)
            has_body = m.group(5) == "{"

            # Extract visibility
            vis_match = re.search(r'\b(public|external|internal|private)\b', attributes_str)
            if vis_match:
                visibility = vis_match.group(1)
            else:
                if fn_kind in ("receive", "fallback"):
                    visibility = "external"
                else:
                    visibility = "public"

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

            # Reentrancy guard modifier detection
            has_reentrancy_guard = any(
                "nonreentrant" in mod.lower() or "guard" in mod.lower() or "lock" in mod.lower()
                for mod in custom_mods
            )

            # Access-control evaluation:
            # 1. Inspect actual modifier definitions if available
            has_owner_guard = False
            has_uncertain_modifier = False

            for mod_name in custom_mods:
                # If modifier definition is in source
                if mod_name in available_modifiers:
                    mod_def = available_modifiers[mod_name]
                    if mod_def.has_auth_check:
                        has_owner_guard = True
                    # If defined but has_auth_check is False, it's a known non-auth modifier (e.g. fake onlyOwner or nonReentrant)
                else:
                    # Modifier definition is NOT in current source (unresolved external/inherited modifier)
                    # Exclude known non-auth modifiers (e.g. nonReentrant)
                    if not ("nonreentrant" in mod_name.lower() or "guard" in mod_name.lower() or "lock" in mod_name.lower()):
                        has_uncertain_modifier = True

            fn_node = FunctionNode(
                name=fn_name,
                visibility=visibility,
                state_mutability=mutability,
                modifiers=custom_mods,
                parameters=params,
                start_line=fn_start_line,
                end_line=fn_end_line,
                has_reentrancy_guard=has_reentrancy_guard,
                has_owner_guard=has_owner_guard,
                access_control_uncertain=has_uncertain_modifier and not has_owner_guard,
                raw_body=raw_fn_body
            )

            # Analyze internal body operations within this specific function context
            # (including inline sender authorization checks)
            if raw_fn_body:
                self._analyze_function_body(fn_node, fn_start_line, known_state_var_names)

            functions.append(fn_node)

        return functions

    def _analyze_function_body(
        self, 
        fn: FunctionNode, 
        fn_start_line: int, 
        known_state_var_names: Set[str]
    ) -> None:
        lines = fn.raw_body.splitlines()

        # Check genuine inline authorization checks:
        # require(msg.sender == ...), require(_msgSender() == ...), if (msg.sender != ...) revert, hasRole(..., msg.sender)
        for line in lines:
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*") or clean.startswith("*"):
                continue
            code_line = clean.split("//")[0].strip()
            if not code_line:
                continue

            if re.search(r'require\s*\(\s*(msg\.sender|_msgSender\(\))\s*==\s*[A-Za-z0-9_.]+', code_line) or \
               re.search(r'require\s*\(\s*[A-Za-z0-9_.]+\s*==\s*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'if\s*\(\s*(msg\.sender|_msgSender\(\))\s*!=\s*[A-Za-z0-9_.]+', code_line) or \
               re.search(r'if\s*\(\s*[A-Za-z0-9_.]+\s*!=\s*(msg\.sender|_msgSender\(\))', code_line) or \
               re.search(r'hasRole\s*\([^)]*(msg\.sender|_msgSender\(\))', code_line):
                fn.has_owner_guard = True
                fn.access_control_uncertain = False  # Verified inline

        for idx, line in enumerate(lines):
            abs_line = fn_start_line + idx
            clean_line = line.strip()

            if clean_line.startswith("//") or clean_line.startswith("*") or clean_line.startswith("/*"):
                continue

            code_line = clean_line.split("//")[0].strip()
            if not code_line:
                continue

            # 1. External Call Detection
            if ".call{" in code_line or ".call.value(" in code_line:
                fn.external_calls.append(ExternalCall(
                    call_type="low_level_call",
                    target="recipient",
                    line_number=abs_line,
                    raw_statement=code_line
                ))
            elif ".delegatecall(" in code_line:
                fn.external_calls.append(ExternalCall(
                    call_type="delegatecall",
                    target="target",
                    line_number=abs_line,
                    raw_statement=code_line
                ))
            elif ".staticcall(" in code_line:
                fn.external_calls.append(ExternalCall(
                    call_type="staticcall",
                    target="target",
                    line_number=abs_line,
                    raw_statement=code_line
                ))
            elif re.search(r'\b[A-Za-z0-9_]+\.(transfer|send)\s*\(', code_line):
                fn.external_calls.append(ExternalCall(
                    call_type="transfer" if ".transfer" in code_line else "send",
                    target="recipient",
                    line_number=abs_line,
                    raw_statement=code_line
                ))

            # 2. State Mutation Detection
            is_local_decl = re.match(
                r'^(uint|int|bool|address|bytes|string|mapping|struct|\(bool|\(address|\(uint)\b', 
                code_line
            ) or bool(re.match(r'^\([A-Za-z0-9_,\s]+\)\s*=', code_line))

            if not is_local_decl:
                write_match = re.search(
                    r'(delete\s+([A-Za-z0-9_]+))|'
                    r'(([A-Za-z0-9_]+)(\[[^\]]+\])*)\s*(\+\=|\-\=|\*\=|\/\=|\=(?!=))\s*|'
                    r'(([A-Za-z0-9_]+)(\[[^\]]+\])*)(\+\+|\-\-)',
                    code_line
                )
                if write_match:
                    var_candidate = (
                        write_match.group(2) or 
                        write_match.group(4) or 
                        write_match.group(8) or 
                        ""
                    ).strip()

                    is_known_state_var = var_candidate in known_state_var_names if known_state_var_names else True
                    has_storage_indexing = bool(re.search(r'\[.+\]', code_line))

                    if is_known_state_var or has_storage_indexing:
                        if not code_line.startswith("require(") and not code_line.startswith("if (") and not code_line.startswith("if("):
                            sw = StateWrite(
                                variable_name=var_candidate or "state_var",
                                line_number=abs_line,
                                raw_statement=code_line
                            )
                            fn.state_writes.append(sw)

            # 3. Dangerous Operation Detection (contextual)
            if "selfdestruct(" in code_line or "suicide(" in code_line:
                fn.dangerous_ops.append(DangerousOperation(
                    op_type="selfdestruct",
                    line_number=abs_line,
                    raw_statement=code_line,
                    context_notes="Direct selfdestruct instruction in function body"
                ))

            if "tx.origin" in code_line:
                is_auth_check = (
                    ("==" in code_line or "!=" in code_line) and 
                    ("require(" in code_line or "if (" in code_line or "if(" in code_line or "assert(" in code_line)
                )
                fn.dangerous_ops.append(DangerousOperation(
                    op_type="tx_origin",
                    line_number=abs_line,
                    raw_statement=code_line,
                    context_notes="Used in authentication check" if is_auth_check else "Referenced in non-auth expression"
                ))

        # 4. Checks-Effects-Interactions (CEI) Evaluation
        external_call_lines = [call.line_number for call in fn.external_calls]
        if external_call_lines and fn.state_writes:
            first_call_line = min(external_call_lines)
            violating_writes = [sw for sw in fn.state_writes if sw.line_number > first_call_line]
            if violating_writes and not fn.has_reentrancy_guard:
                fn.cei_violation = True
                fn.cei_violating_writes = violating_writes

solidity_intelligence = SolidityCodeIntelligence()
