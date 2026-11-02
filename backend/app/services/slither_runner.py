"""
Slither Static Analysis Integration Service
Runs Slither against Solidity source contracts, validates compiler versions,
extracts structured AST findings, source line ranges, and identifies
reentrancy-related findings (reentrancy-eth, reentrancy-no-eth, reentrancy-unlimited-gas).
"""

import os
import shutil
import tempfile
import json
import re
import subprocess
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from app.core.config import settings

@dataclass
class SlitherFinding:
    check: str
    impact: str
    confidence: str
    description: str
    title: str
    file_path: str
    line_number: Optional[int] = None
    line_numbers: List[int] = field(default_factory=list)
    source_mapping: Dict[str, Any] = field(default_factory=dict)
    is_reentrancy: bool = False

@dataclass
class SlitherRunResult:
    status: str  # 'SUCCESS', 'NO_FINDINGS', 'COMPILATION_ERROR', 'TOOL_UNAVAILABLE'
    findings: List[SlitherFinding] = field(default_factory=list)
    raw_output: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    compiler_used: Optional[str] = None
    is_genuine_slither: bool = True

class SlitherIntegrationService:
    """
    Executes Slither analyzer in isolated temporary directories against target Solidity contracts.
    Never fabricates findings; preserves exact compiler diagnostic messages on failure.
    """

    REENTRANCY_DETECTORS = {
        "reentrancy-eth",
        "reentrancy-no-eth",
        "reentrancy-unlimited-gas",
        "reentrancy-benign",
        "reentrancy-events"
    }

    def __init__(self):
        self.slither_bin = shutil.which("slither")
        # Check in active python virtualenv if not on system PATH
        if not self.slither_bin:
            venv_slither = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "venv", "Scripts", "slither.exe"))
            if os.path.exists(venv_slither):
                self.slither_bin = venv_slither

    def is_slither_available(self) -> bool:
        return self.slither_bin is not None and os.path.exists(self.slither_bin)

    def resolve_solc_path(self, compiler_version: str = "0.8.20") -> Optional[str]:
        """
        Locates or installs the requested solc binary using solcx.
        """
        try:
            import solcx
            clean_ver = compiler_version.replace("v", "").strip()
            installed = [str(v) for v in solcx.get_installed_solc_versions()]
            if clean_ver not in installed:
                solcx.install_solc(clean_ver)
            solc_exe = str(solcx.install.get_executable(clean_ver))
            return os.path.dirname(solc_exe)
        except Exception:
            return None

    def analyze_source(
        self,
        source_code: str,
        filename: str = "TargetContract.sol",
        compiler_version: str = "0.8.20",
        timeout_seconds: int = 40
    ) -> SlitherRunResult:
        """
        Compiles and executes Slither against the provided Solidity source.
        """
        if not self.is_slither_available():
            return SlitherRunResult(
                status="TOOL_UNAVAILABLE",
                error_message="Slither analyzer binary is not installed in the environment."
            )

        solc_dir = self.resolve_solc_path(compiler_version)

        with tempfile.TemporaryDirectory(prefix="slither_scan_") as tmpdir:
            file_path = os.path.join(tmpdir, filename)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(source_code)

            env = os.environ.copy()
            if solc_dir:
                env["PATH"] = solc_dir + os.pathsep + env.get("PATH", "")

            cmd = [
                self.slither_bin,
                file_path,
                "--json",
                "-"
            ]

            try:
                proc = subprocess.run(
                    cmd,
                    cwd=tmpdir,
                    capture_output=True,
                    timeout=timeout_seconds,
                    env=env
                )

                stdout_text = proc.stdout.decode("utf-8", errors="replace")
                stderr_text = proc.stderr.decode("utf-8", errors="replace")

                # Slither writes JSON to stdout
                json_data = None
                try:
                    json_data = json.loads(stdout_text)
                except Exception:
                    # Look for embedded JSON object in stdout
                    match = re.search(r"\{.*\}", stdout_text, re.DOTALL)
                    if match:
                        try:
                            json_data = json.loads(match.group(0))
                        except Exception:
                            pass

                if not json_data:
                    return SlitherRunResult(
                        status="COMPILATION_ERROR",
                        error_message=f"Slither execution failed or could not parse JSON output. Stderr: {stderr_text[:500]}",
                        compiler_used=compiler_version
                    )

                findings: List[SlitherFinding] = []
                detectors = json_data.get("results", {}).get("detectors", [])

                for det in detectors:
                    check_name = det.get("check", "unknown")
                    impact = det.get("impact", "Informational")
                    confidence = det.get("confidence", "Medium")
                    description = det.get("description", "")
                    is_reentrancy = check_name.lower() in self.REENTRANCY_DETECTORS

                    # Extract line numbers from elements
                    line_numbers = []
                    for el in det.get("elements", []):
                        lines = el.get("source_mapping", {}).get("lines", [])
                        if lines:
                            line_numbers.extend(lines)

                    primary_line = line_numbers[0] if line_numbers else None

                    # Craft informative title
                    title = f"Slither [{check_name}]: {impact} Severity"
                    if is_reentrancy:
                        title = f"Slither Detection: Reentrancy ({check_name})"

                    findings.append(
                        SlitherFinding(
                            check=check_name,
                            impact=impact,
                            confidence=confidence,
                            description=description.strip(),
                            title=title,
                            file_path=filename,
                            line_number=primary_line,
                            line_numbers=sorted(list(set(line_numbers))),
                            is_reentrancy=is_reentrancy
                        )
                    )

                return SlitherRunResult(
                    status="SUCCESS" if findings else "NO_FINDINGS",
                    findings=findings,
                    raw_output=json_data,
                    compiler_used=compiler_version
                )

            except subprocess.TimeoutExpired:
                return SlitherRunResult(
                    status="COMPILATION_ERROR",
                    error_message=f"Slither analysis timed out after {timeout_seconds} seconds."
                )
            except Exception as e:
                return SlitherRunResult(
                    status="COMPILATION_ERROR",
                    error_message=f"Slither encountered unexpected error: {str(e)}"
                )

slither_service = SlitherIntegrationService()

