# ExploitReplay — Core Security & Replay Engine

The core engine is the intelligence layer of ExploitReplay. It executes deterministic static code analysis, historical exploit intelligence retrieval, AI-assisted scenario modeling, and Foundry-based EVM exploit reproduction.

---

## 1. Engine Topology & Module Breakdown

```mermaid
flowchart TD
    ContractCode["Solidity Source Code"]
    
    subgraph ASTModule["solidity_ast.py: Static AST Engine"]
        Tokenizer["Regex / AST Lexer"]
        NodeVisitor["Syntax Tree Traversal"]
        TaintAnalyzer["Checks-Effects-Interactions (CEI) Tracker"]
        VulnDetector["Vulnerability Matcher (Reentrancy, Auth, Flash Loan, Oracle)"]
    end

    subgraph RetrievalModule["retrieval_engine.py: Exploit Intelligence"]
        Corpus[("historical_exploits.json\n(Curated incidents: DAO, Euler, Nomad...)")]
        BM25["BM25 Lexical Scorer"]
        VectorMatch["Opcode / Pattern Vector Similarity"]
        Ranker["Ranker & Confidence Evaluator"]
    end

    subgraph FoundryModule["foundry_runner.py: Replay Engine"]
        HarnessBuilder["Foundry Test Harness Generator"]
        ExecutionRouter{"Execution Mode Dispatcher"}
        LocalForge["Local Forge CLI (forge test -vvvv)"]
        RemoteRunner["External Foundry Runner API"]
        StructuralSim["Deterministic Structural Evaluator"]
    end

    subgraph AIModule["ai_investigation.py: AI Investigation"]
        ScenarioSynth["Exploit Precondition & Scenario Synthesis"]
        PatchSynth["Unified Diff Patch Generator"]
    end

    ContractCode --> Tokenizer
    Tokenizer --> NodeVisitor
    NodeVisitor --> TaintAnalyzer
    TaintAnalyzer --> VulnDetector
    
    VulnDetector --> BM25
    Corpus --> BM25
    BM25 --> VectorMatch
    VectorMatch --> Ranker

    VulnDetector --> HarnessBuilder
    HarnessBuilder --> ExecutionRouter
    ExecutionRouter -->|CLI Detected| LocalForge
    ExecutionRouter -->|Runner URL Set| RemoteRunner
    ExecutionRouter -->|Fallback| StructuralSim

    VulnDetector --> ScenarioSynth
    ScenarioSynth --> PatchSynth
```

---

## 2. Static AST & Pattern Analysis (`solidity_ast.py`)

The AST engine analyses Solidity contract semantics to identify anti-patterns without requiring an active blockchain RPC connection.

### 2.1 Checks-Effects-Interactions (CEI) Taint Tracking
Reentrancy occurs when an external interaction (`.call{value: ...}("")`, `.transfer()`, `.send()`) takes place *before* internal state variables are updated.
- The engine identifies all function definitions and registers their statement sequence.
- When an external call node is detected, subsequent state modifications (assignments, unary decrement/increments, array pushes) flag a `CRITICAL` reentrancy violation.
- Functions decorated with common guard patterns (e.g., `nonReentrant`) suppress false positives.

### 2.2 Access Control & Privilege Flaws
- Identifies critical state-mutating functions (such as `setOwner`, `withdraw`, `pause`, `upgradeTo`) lacking `onlyOwner`, `require(msg.sender == ...)`, or role-based modifiers.
- Flags `tx.origin` authentication checks as vulnerable to phishing (SWC-115).

### 2.3 Oracle & Flash Loan Sensitivity
- Identifies spot price dependencies directly derived from AMM reserves (e.g., Uniswap v2 `getReserves()` without TWAP or Chainlink price feeds).
- Warns of single-block arbitrage and manipulation windows.

---

## 3. Exploit Intelligence & Retrieval Engine (`retrieval_engine.py`)

Security audits are enriched by matching new contracts against a curated database of real-world Web3 incidents (`backend/data/historical_exploits.json`).

### 3.1 Scoring Algorithm
Retrieval uses a hybrid BM25 and structural pattern similarity formulation:

$$\text{Score}(Q, D) = \alpha \cdot \text{BM25}(Q_{tokens}, D_{tokens}) + \beta \cdot \text{Cosine}(\vec{V}_{vuln}, \vec{V}_{incident})$$

Where:
- $Q$ is the analyzed contract's identified vulnerability markers and function signatures.
- $D$ is a historical incident document in the corpus (containing root-cause summaries, affected protocols, loss amounts, and exploit vectors).
- $\alpha = 0.6$ (lexical/symbolic weight), $\beta = 0.4$ (structural pattern weight).

### 3.2 Corpus Schema
Each incident record contains:
- `id`: Unique identifier (e.g., `the-dao-2016`, `euler-finance-2023`).
- `name`: Human-readable protocol name.
- `category`: SWC/CWE categorization.
- `amount_stolen_usd`: Total value exploited.
- `attack_vector`: Technical breakdown of the exploit mechanism.
- `poc_template`: Minimal reproducible Foundry test template.

---

## 4. Foundry Replay & EVM Execution (`foundry_runner.py`)

Exploit reproduction verifies whether a detected pattern is exploitable under live or simulated EVM conditions.

### 4.1 Execution Dispatch Pipeline
When `/api/v1/replays/run/{analysis_id}` is invoked:

1. **Local Foundry CLI Execution**:
   - Checks if `forge` exists in system `PATH`.
   - Generates an isolated temporary Foundry project directory containing:
     - Target contract code.
     - Attacker contract harness.
     - `test/Exploit.t.sol` test file configured with target RPC fork block.
   - Executes: `forge test -vvvv --json`.
   - Parses stdout for gas consumption, state diffs, and execution traces.

2. **External Remote Execution Service**:
   - If `FOUNDRY_EXECUTION_SERVICE_URL` is set, serializes the harness and proxies the job to a containerized Foundry execution worker.
   - Ideal for serverless deployments (e.g., Vercel) where local compilation tools cannot be bundled.

3. **Deterministic Structural Simulation (Fallback)**:
   - If neither local `forge` nor a remote worker is available, the runner evaluates the AST call graph and state transition dependencies.
   - If the exploit sequence satisfies invariant violations (e.g., balance drain via reentrancy loop), it returns `REPRODUCED` with clear diagnostic notes indicating structural simulation.

---

## 5. AI Investigation & Automated Patching (`ai_investigation.py`)

The AI module uses Google Gemini (via `GEMINI_API_KEY`) or fallback LLM providers to synthesize natural-language attack narratives and code fixes:

1. **Precondition Derivation**: Translates low-level AST violations into practical attacker requirements (e.g., "Must possess flash loan liquidity of $\ge$ 1,000 ETH").
2. **Unified Diff Generation**: Produces copy-pasteable Git diffs correcting state mutations to adhere to CEI or introducing OpenZeppelin reentrancy guards.

