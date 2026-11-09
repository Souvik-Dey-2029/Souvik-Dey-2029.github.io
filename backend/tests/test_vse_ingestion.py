import pytest
import os
import zipfile
import tempfile
from pathlib import Path
from app.services.ingestion_manager import IngestionManager, IngestionSecurityError

def test_extract_zip_safely_valid():
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "test_project.zip")
        extract_to = os.path.join(tmpdir, "extracted")
        os.makedirs(extract_to, exist_ok=True)

        # Create valid zip
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr("contracts/Vault.sol", "pragma solidity ^0.8.20; contract Vault {}")
            zf.writestr("contracts/interfaces/IVault.sol", "pragma solidity ^0.8.20; interface IVault {}")
            zf.writestr("foundry.toml", "[profile.default]")

        extracted = IngestionManager.extract_zip_safely(zip_path, extract_to)
        assert len(extracted) == 3

        discovered = IngestionManager.discover_solidity_files(extract_to)
        assert len(discovered) == 2
        file_names = [d["file_name"] for d in discovered]
        assert "Vault.sol" in file_names
        assert "IVault.sol" in file_names

        framework = IngestionManager.detect_project_structure(extract_to)
        assert framework["has_foundry"] is True
        assert framework["framework"] == "foundry"

def test_extract_zip_path_traversal_zip_slip():
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "evil.zip")
        extract_to = os.path.join(tmpdir, "extracted")
        os.makedirs(extract_to, exist_ok=True)

        with zipfile.ZipFile(zip_path, "w") as zf:
            # Dangerous Zip Slip payload
            zf.writestr("../../../evil.sol", "contract Evil {}")

        with pytest.raises(IngestionSecurityError) as exc_info:
            IngestionManager.extract_zip_safely(zip_path, extract_to)
        assert "Directory traversal" in str(exc_info.value)

def test_dependency_resolution_relative_and_missing():
    files = [
        {
            "file_name": "Vault.sol",
            "relative_path": "contracts/Vault.sol",
            "source_code": 'pragma solidity ^0.8.20;\nimport "./interfaces/IVault.sol";\nimport "@openzeppelin/token/ERC20.sol";\ncontract Vault {}'
        },
        {
            "file_name": "IVault.sol",
            "relative_path": "contracts/interfaces/IVault.sol",
            "source_code": 'pragma solidity ^0.8.20;\ninterface IVault {}'
        }
    ]

    res = IngestionManager.resolve_dependencies(files)
    dep_graph = res["dependency_graph"]
    unresolved = res["unresolved_imports"]

    assert "contracts/Vault.sol" in dep_graph
    resolved_vault = dep_graph["contracts/Vault.sol"]
    assert len(resolved_vault) == 2

    # Check relative import was resolved
    rel_imp = next(i for i in resolved_vault if "./interfaces/IVault.sol" in i["import_statement"])
    assert rel_imp["resolved_path"] == "contracts/interfaces/IVault.sol"
    assert rel_imp["is_external"] is False

    # Check external openzeppelin import was flagged as unresolved/external
    ext_imp = next(i for i in resolved_vault if "@openzeppelin" in i["import_statement"])
    assert ext_imp["is_external"] is True

    assert len(unresolved) == 1
    assert unresolved[0]["source_file"] == "contracts/Vault.sol"
