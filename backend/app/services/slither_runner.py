"""
Slither Static Analysis Integration Service
Executes Slither against Solidity source contracts in an isolated temporary workspace,
resolves and manages compiler versions via solcx, captures structured JSON output,
and normalizes genuine security findings.
"""

import os
import sys
import shutil
import tempfile
import json
import logging
import subprocess
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from app.core.config import settings
from app.services.solidity_compiler import solidity_compiler
from app.services.slither_normalizer import slither_normalizer, NormalizedFinding

logger = logging.getLogger("exploitreplay.slither")

@dataclass
class SlitherRunResult:
    status: str  # 'SUCCESS', 'NO_FINDINGS', 'COMPILATION_ERROR', 'TOOL_UNAVAILABLE', 'TIMEOUT'
    findings: List[NormalizedFinding] = field(default_factory=list)
    raw_output: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    compiler_used: Optional[str] = None
    is_genuine_slither: bool = True

class SlitherIntegrationService:
    """
    Executes Slither analyzer in isolated temporary directories against target Solidity contracts.
    Never fabricates findings; preserves exact compiler diagnostic messages on failure.
    """

    def __init__(self):
        self._find_slither_binary()

    def _find_slither_binary(self) -> Optional[str]:
        # 1. System PATH
        slither_path = shutil.which("slither")
        if slither_path and os.path.exists(slither_path):
            self.slither_bin = slither_path
            return self.slither_bin

        # 2. Virtual environment Scripts/slither.exe relative to this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        backend_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
        candidate_paths = [
            os.path.join(backend_dir, "venv", "Scripts", "slither.exe"),
            os.path.join(backend_dir, "venv", "bin", "slither"),
            os.path.join(sys.prefix, "Scripts", "slither.exe"),
            os.path.join(sys.prefix, "bin", "slither"),
        ]

        for p in candidate_paths:
            if os.path.exists(p):
                self.slither_bin = p
                return self.slither_bin

        self.slither_bin = None
        return None

    def is_slither_available(self) -> bool:
        if not self.slither_bin or not os.path.exists(self.slither_bin):
            self._find_slither_binary()
        return self.slither_bin is not None and os.path.exists(self.slither_bin)

    def analyze_source(
        self,
        source_code: str,
        filename: str = "Contract.sol",
        compiler_version: Optional[str] = None,
        timeout_seconds: int = 45,
        target_dir: Optional[str] = None
    ) -> SlitherRunResult:
        """
        Compiles and executes Slither against the provided Solidity source code.
        """
        if not source_code or not source_code.strip():
            return SlitherRunResult(
                status="COMPILATION_ERROR",
                error_message="Uploaded source code is empty.",
                is_genuine_slither=False
            )

        # Detect pragma if version not explicitly provided
        pragma = solidity_compiler.extract_pragma(source_code)
        resolved_version = compiler_version or solidity_compiler.resolve_version_from_pragma(pragma)

        # Ensure compiler is available
        solc_ok, solc_path, solc_err = solidity_compiler.ensure_compiler(resolved_version)
        if not solc_ok:
            logger.warning(f"Solc compiler resolution warning: {solc_err}")

        # Check Slither availability
        if not self.is_slither_available():
            # Try python -m slither as fallback invocation
            try:
                res = subprocess.run([sys.executable, "-m", "slither", "--version"], capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    self.slither_bin = f"{sys.executable} -m slither"
            except Exception:
                pass

        if not self.is_slither_available():
            return SlitherRunResult(
                status="TOOL_UNAVAILABLE",
                error_message=(
                    f"Slither analyzer binary is not installed or accessible in the environment. "
                    f"(Resolved solc: {resolved_version})"
                ),
                compiler_used=resolved_version,
                is_genuine_slither=False
            )

        # Execute analysis in isolated or specified workspace
        use_custom_dir = target_dir and os.path.exists(target_dir)
        workspace = target_dir if use_custom_dir else tempfile.mkdtemp(prefix="slither_scan_")

        try:
            file_path = os.path.join(workspace, filename)
            json_output_path = os.path.join(workspace, "slither_output.json")

            if not os.path.exists(file_path):
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(source_code)

            # Build command line
            if isinstance(self.slither_bin, str) and " -m slither" in self.slither_bin:
                cmd = [sys.executable, "-m", "slither", file_path, "--json", json_output_path]
            else:
                cmd = [self.slither_bin, file_path, "--json", json_output_path]

            if solc_path:
                cmd.extend(["--solc", solc_path])

            cmd.extend(["--exclude", "solc-version,naming-convention,pragma"])

            env = os.environ.copy()
            current_dir = os.path.dirname(os.path.abspath(__file__))
            backend_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
            venv_dir = os.path.join(backend_dir, "venv")
            scripts_dir = os.path.join(venv_dir, "Scripts")
            if os.path.exists(venv_dir):
                env["VIRTUAL_ENV"] = venv_dir
                env["PATH"] = scripts_dir + os.pathsep + env.get("PATH", "")
            if solc_path:
                solc_dir = os.path.dirname(solc_path)
                env["PATH"] = solc_dir + os.pathsep + env.get("PATH", "")

            try:
                proc = subprocess.run(
                    cmd,
                    cwd=workspace,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    env=env
                )

                stdout_text = proc.stdout or ""
                stderr_text = proc.stderr or ""

                json_data = None
                # Read structured JSON file if created
                if os.path.exists(json_output_path):
                    try:
                        with open(json_output_path, "r", encoding="utf-8") as jf:
                            json_data = json.load(jf)
                    except Exception as je:
                        logger.warning(f"Error reading slither_output.json: {je}")

                # If JSON file missing, attempt to extract JSON from stdout
                if not json_data and stdout_text:
                    try:
                        import re
                        match = re.search(r"\{.*\}", stdout_text, re.DOTALL)
                        if match:
                            json_data = json.loads(match.group(0))
                    except Exception:
                        pass

                # If no JSON output was obtained, analyze failure
                if not json_data:
                    err_msg = stderr_text.strip() or stdout_text.strip() or "Unknown compilation or execution failure."
                    return SlitherRunResult(
                        status="COMPILATION_ERROR",
                        error_message=f"Slither execution failed or contract did not compile. Details: {err_msg[:600]}",
                        compiler_used=resolved_version,
                        is_genuine_slither=True
                    )

                # Normalize Slither findings using the normalizer service
                normalized_findings = slither_normalizer.normalize_json(json_data, default_file_path=filename)

                return SlitherRunResult(
                    status="SUCCESS" if normalized_findings else "NO_FINDINGS",
                    findings=normalized_findings,
                    raw_output=json_data,
                    compiler_used=resolved_version,
                    is_genuine_slither=True
                )

            except subprocess.TimeoutExpired:
                return SlitherRunResult(
                    status="TIMEOUT",
                    error_message=f"Slither analysis timed out after {timeout_seconds} seconds.",
                    compiler_used=resolved_version,
                    is_genuine_slither=True
                )
            except Exception as e:
                return SlitherRunResult(
                    status="COMPILATION_ERROR",
                    error_message=f"Unexpected error executing Slither: {str(e)}",
                    compiler_used=resolved_version,
                    is_genuine_slither=True
                )
        finally:
            if not use_custom_dir and os.path.exists(workspace):
                shutil.rmtree(workspace, ignore_errors=True)

slither_service = SlitherIntegrationService()
