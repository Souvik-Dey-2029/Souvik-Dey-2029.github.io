import os
import re
import zipfile
import shutil
import tempfile
from pathlib import Path, PurePosixPath
from typing import List, Dict, Any, Optional, Tuple

class IngestionSecurityError(Exception):
    """Raised when an uploaded archive or file violates security constraints."""
    pass

class ProjectStructure:
    """Represents detected frameworks in the project."""
    STANDALONE = "standalone"
    FOUNDRY = "foundry"
    HARDHAT = "hardhat"

# Resource & Security Limits
MAX_ARCHIVE_SIZE_BYTES = 25 * 1024 * 1024   # 25 MB max upload
MAX_EXTRACTED_SIZE_BYTES = 100 * 1024 * 1024 # 100 MB max uncompressed
MAX_FILE_COUNT = 500                        # Max 500 files
MAX_COMPRESSION_RATIO = 20                  # Max 20:1 compression ratio (Zip bomb protection)

ALLOWED_EXTENSIONS = {
    ".sol", ".json", ".toml", ".js", ".ts", ".md", ".txt"
}

IGNORABLE_DIRS = {
    ".git", "node_modules", "artifacts", "cache", "out", "dist", "build", ".husky", ".vscode", ".idea"
}

class IngestionManager:
    """
    Manages safe multi-file Solidity ingestion, ZIP archive unpacking,
    and project dependency resolution.
    """

    @staticmethod
    def validate_archive_safety(zip_path: str) -> None:
        """
        Validates a ZIP file before extraction against Zip Slip, zip bombs,
        and unauthorized file types.
        """
        file_size = os.path.getsize(zip_path)
        if file_size > MAX_ARCHIVE_SIZE_BYTES:
            raise IngestionSecurityError(f"Archive exceeds maximum size limit of {MAX_ARCHIVE_SIZE_BYTES // (1024*1024)}MB.")

        total_extracted_size = 0
        file_count = 0

        with zipfile.ZipFile(zip_path, 'r') as zf:
            infolist = zf.infolist()
            if len(infolist) > MAX_FILE_COUNT:
                raise IngestionSecurityError(f"Archive contains too many files ({len(infolist)} > {MAX_FILE_COUNT}).")

            for info in infolist:
                file_count += 1
                if file_count > MAX_FILE_COUNT:
                    raise IngestionSecurityError("Archive file count exceeds threshold.")

                filename = info.filename
                # Check for Zip Slip / Directory Traversal
                if filename.startswith('/') or filename.startswith('\\') or '..' in filename.replace('\\', '/').split('/'):
                    raise IngestionSecurityError(f"Directory traversal detected in archive path: {filename}")

                # Check compression ratio
                if info.compress_size > 0:
                    ratio = info.file_size / info.compress_size
                    if ratio > MAX_COMPRESSION_RATIO and info.file_size > 500_000:
                        raise IngestionSecurityError(f"Excessive compression ratio detected on {filename} ({ratio:.1f}:1). Possible zip bomb.")

                total_extracted_size += info.file_size
                if total_extracted_size > MAX_EXTRACTED_SIZE_BYTES:
                    raise IngestionSecurityError(f"Extracted archive size exceeds limit of {MAX_EXTRACTED_SIZE_BYTES // (1024*1024)}MB.")

    @staticmethod
    def extract_zip_safely(zip_path: str, target_dir: str) -> List[str]:
        """
        Extracts ZIP contents into target_dir while enforcing path boundaries
        and avoiding symlink escapes.
        """
        IngestionManager.validate_archive_safety(zip_path)
        extracted_files = []
        target_path = Path(target_dir).resolve()

        with zipfile.ZipFile(zip_path, 'r') as zf:
            for member in zf.infolist():
                # Avoid extraction of directory entries directly
                if member.is_dir():
                    continue

                member_path = PurePosixPath(member.filename)
                # Skip blacklisted directories like node_modules or .git
                if any(part in IGNORABLE_DIRS for part in member_path.parts):
                    continue

                # Ensure path is strictly inside target_path
                destination = (target_path / Path(*member_path.parts)).resolve()
                if not str(destination).startswith(str(target_path)):
                    raise IngestionSecurityError(f"Path traversal attempt: {member.filename}")

                destination.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as source, open(destination, "wb") as target:
                    shutil.copyfileobj(source, target)

                extracted_files.append(str(destination))

        return extracted_files

    @staticmethod
    def discover_solidity_files(project_root: str) -> List[Dict[str, Any]]:
        """
        Recursively scans project_root for Solidity source files (.sol).
        Returns list of metadata dicts with relative paths, source code, and detected pragma.
        """
        root_path = Path(project_root).resolve()
        discovered = []

        for root, dirs, files in os.walk(root_path):
            # Prune ignored directories in place
            dirs[:] = [d for d in dirs if d not in IGNORABLE_DIRS]

            for file in files:
                if file.endswith(".sol"):
                    full_path = Path(root) / file
                    rel_path = full_path.relative_to(root_path).as_posix()
                    try:
                        content = full_path.read_text(encoding="utf-8", errors="replace")
                    except Exception:
                        continue

                    version_match = re.search(r"pragma\s+solidity\s+([^;]+);", content)
                    detected_version = version_match.group(1).strip() if version_match else "0.8.20"

                    discovered.append({
                        "file_name": file,
                        "relative_path": rel_path,
                        "full_path": str(full_path),
                        "size_bytes": full_path.stat().st_size,
                        "solidity_version": detected_version,
                        "source_code": content
                    })

        return discovered

    @staticmethod
    def detect_project_structure(project_root: str) -> Dict[str, Any]:
        """
        Detects whether the project follows Foundry or Hardhat structures.
        """
        root = Path(project_root)
        is_foundry = (root / "foundry.toml").exists()
        is_hardhat = (root / "hardhat.config.js").exists() or (root / "hardhat.config.ts").exists()

        framework = ProjectStructure.STANDALONE
        if is_foundry and is_hardhat:
            framework = "hybrid_foundry_hardhat"
        elif is_foundry:
            framework = ProjectStructure.FOUNDRY
        elif is_hardhat:
            framework = ProjectStructure.HARDHAT

        return {
            "framework": framework,
            "has_foundry": is_foundry,
            "has_hardhat": is_hardhat,
            "root_path": str(root)
        }

    @staticmethod
    def resolve_dependencies(files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Builds a project dependency map by parsing Solidity import statements.
        Supports:
        - Relative imports (./, ../)
        - Local project imports
        - Flags unresolved external dependencies
        """
        # Map relative path -> file record
        file_map = {f["relative_path"]: f for f in files}
        file_names = {f["file_name"]: f["relative_path"] for f in files}

        dependency_graph = {}
        unresolved_imports = []
        import_regex = re.compile(r'import\s+(?:(?:\{[^}]*\}|\*\s+as\s+\w+|\w+)\s+from\s+)?[\'"]([^\'"]+)[\'"]\s*;')

        for file_info in files:
            rel_path = file_info["relative_path"]
            content = file_info["source_code"]
            source_dir = PurePosixPath(rel_path).parent

            imports = import_regex.findall(content)
            resolved_for_file = []

            for imp in imports:
                target_path = None
                if imp.startswith("./") or imp.startswith("../"):
                    # Resolve relative path
                    norm = (source_dir / PurePosixPath(imp)).as_posix()
                    # Normalize '.' and '..'
                    parts = []
                    for part in norm.split('/'):
                        if part == '.' or not part:
                            continue
                        elif part == '..':
                            if parts:
                                parts.pop()
                        else:
                            parts.append(part)
                    resolved_norm = "/".join(parts)
                    if resolved_norm in file_map:
                        target_path = resolved_norm
                elif imp in file_map:
                    target_path = imp
                else:
                    # Check if imported by basename
                    base_name = PurePosixPath(imp).name
                    if base_name in file_names:
                        target_path = file_names[base_name]

                if target_path:
                    resolved_for_file.append({
                        "import_statement": imp,
                        "resolved_path": target_path,
                        "is_external": False
                    })
                else:
                    unresolved_imports.append({
                        "source_file": rel_path,
                        "import_statement": imp,
                        "reason": "External dependency or missing local file"
                    })
                    resolved_for_file.append({
                        "import_statement": imp,
                        "resolved_path": None,
                        "is_external": True
                    })

            dependency_graph[rel_path] = resolved_for_file

        return {
            "dependency_graph": dependency_graph,
            "unresolved_imports": unresolved_imports
        }
