"""
Solidity Compiler & Pragma Resolution Service
Inspects pragma statements in Solidity source code, resolves compatible solc versions,
and manages compiler installation and execution paths via solcx.
"""

import os
import re
import shutil
import logging
from typing import Optional, Tuple, List

logger = logging.getLogger("exploitreplay.compiler")

DEFAULT_SOLC_VERSION = "0.8.20"
SUPPORTED_SOLC_VERSIONS = [
    "0.8.28", "0.8.27", "0.8.26", "0.8.25", "0.8.24",
    "0.8.23", "0.8.22", "0.8.21", "0.8.20", "0.8.19",
    "0.8.18", "0.8.17", "0.8.16", "0.8.15", "0.8.14",
    "0.8.13", "0.8.12", "0.8.11", "0.8.10", "0.8.9",
    "0.8.8", "0.8.7", "0.8.6", "0.8.5", "0.8.4",
    "0.8.3", "0.8.2", "0.8.1", "0.8.0",
    "0.7.6", "0.7.5", "0.7.0",
    "0.6.12", "0.6.6", "0.6.0",
    "0.5.17", "0.5.0"
]

class SolidityCompilerService:
    """
    Manages Solidity compiler version detection, installation, and path resolution.
    Never alters user source code.
    """

    @staticmethod
    def extract_pragma(source_code: str) -> Optional[str]:
        """
        Extracts pragma solidity version declaration string from source code.
        Example: 'pragma solidity ^0.8.20;' -> '^0.8.20'
        """
        if not source_code:
            return None
        
        # Match pragma solidity version expression (ignoring comments)
        match = re.search(r'^\s*pragma\s+solidity\s+([^;]+);', source_code, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def resolve_version_from_pragma(pragma_str: Optional[str]) -> str:
        """
        Resolves a concrete, installable solc version string satisfying the pragma.
        """
        if not pragma_str:
            return DEFAULT_SOLC_VERSION

        clean = pragma_str.replace(" ", "").replace("v", "")

        # Exact match check
        exact_match = re.search(r'(0\.[45678]\.[0-9]+)', clean)
        if not exact_match:
            return DEFAULT_SOLC_VERSION

        target_base = exact_match.group(1)

        # Handle caret: ^0.8.19 -> 0.8.20 (or exact target_base if supported)
        if "^" in clean:
            # If specified e.g. ^0.8.20, check if target_base is supported
            if target_base in SUPPORTED_SOLC_VERSIONS:
                return target_base
            return DEFAULT_SOLC_VERSION

        # Handle >= or <= range
        if ">=" in clean:
            return target_base

        if target_base in SUPPORTED_SOLC_VERSIONS:
            return target_base

        return DEFAULT_SOLC_VERSION

    def ensure_compiler(self, required_version: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Ensures the requested solc binary is installed and executable.
        Returns: (success, executable_path_or_dir, error_message)
        """
        clean_version = required_version.replace("v", "").strip()

        # 1. Check venv .solc-select artifacts
        current_dir = os.path.dirname(os.path.abspath(__file__))
        backend_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
        venv_solc_dir = os.path.join(backend_dir, "venv", ".solc-select", "artifacts", f"solc-{clean_version}")
        if os.path.exists(venv_solc_dir):
            candidate = os.path.join(venv_solc_dir, f"solc-{clean_version}")
            if os.path.exists(candidate):
                return True, candidate, None
            candidate_exe = candidate + ".exe"
            if os.path.exists(candidate_exe):
                return True, candidate_exe, None

        # 2. Check solcx installed versions for exact match
        try:
            import solcx
            solcx_installed = [str(v) for v in solcx.get_installed_solc_versions()]
            if clean_version in solcx_installed:
                solc_exe = str(solcx.install.get_executable(clean_version))
                if os.path.exists(solc_exe):
                    return True, solc_exe, None
        except Exception:
            pass

        # 3. Check venv Scripts solc.exe if it matches required version
        venv_solc = os.path.join(backend_dir, "venv", "Scripts", "solc.exe")
        if os.path.exists(venv_solc):
            try:
                import subprocess
                res = subprocess.run([venv_solc, "--version"], capture_output=True, text=True, timeout=5)
                if clean_version in res.stdout:
                    return True, venv_solc, None
            except Exception:
                pass

        # 3. Check if system solc matches the version
        system_solc = shutil.which("solc")
        if system_solc:
            try:
                import subprocess
                res = subprocess.run([system_solc, "--version"], capture_output=True, text=True, timeout=5)
                if clean_version in res.stdout:
                    return True, system_solc, None
            except Exception:
                pass

        # 4. Check solcx
        try:
            import solcx
            solcx_installed = [str(v) for v in solcx.get_installed_solc_versions()]
            
            if clean_version not in solcx_installed:
                logger.info(f"Downloading and installing solc version {clean_version}...")
                solcx.install_solc(clean_version)

            solc_exe = str(solcx.install.get_executable(clean_version))
            if os.path.exists(solc_exe):
                return True, solc_exe, None
        except Exception as e:
            logger.warning(f"solcx resolution note for {clean_version}: {str(e)}")

        if system_solc:
            return True, system_solc, None

        return False, None, f"Compiler resolution failed: solc {clean_version} is not installed."

solidity_compiler = SolidityCompilerService()
compiler_service = solidity_compiler
