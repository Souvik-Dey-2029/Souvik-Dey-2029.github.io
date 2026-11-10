"""
Local EVM Contract Compilation & Deployment Service
Compiles Solidity contracts with Forge / solc, deploys to isolated Anvil nodes,
and captures deployment transaction hashes, addresses, and gas usage.
"""

import os
import json
import logging
import tempfile
import subprocess
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from web3 import Web3
from app.services.foundry_runner import foundry_runner

logger = logging.getLogger("exploitreplay.deployment")


@dataclass
class DeploymentResult:
    success: bool
    contract_name: str
    contract_address: Optional[str] = None
    transaction_hash: Optional[str] = None
    gas_used: Optional[int] = None
    block_number: Optional[int] = None
    abi: Optional[List[Dict[str, Any]]] = None
    bytecode: Optional[str] = None
    error: Optional[str] = None


class ContractDeploymentService:
    """
    Handles compilation and local EVM deployment to ephemeral Anvil instances.
    """

    def __init__(self):
        self.runner = foundry_runner

    def compile_contract(
        self,
        source_code: str,
        contract_name: Optional[str] = None,
        compiler_version: str = "0.8.20",
    ) -> Dict[str, Any]:
        """
        Compiles Solidity source using Forge and extracts ABI & Bytecode.
        Returns dict with keys: 'abi', 'bytecode', 'contract_name' or raises RuntimeError.
        """
        if not source_code or not source_code.strip():
            raise ValueError("Empty contract source code.")

        if not self.runner.is_foundry_available():
            raise RuntimeError("Foundry (forge) is not installed or available.")

        with tempfile.TemporaryDirectory(prefix="deploy_compile_") as tmpdir:
            src_dir = os.path.join(tmpdir, "src")
            os.makedirs(src_dir, exist_ok=True)

            primary_name = contract_name or self.runner._find_primary_contract_name(
                source_code, "TargetContract"
            )

            solc_bin = self.runner._resolve_solc_bin(compiler_version)
            solc_line = f"solc = '{solc_bin.replace(os.sep, '/')}'\n" if solc_bin else ""

            foundry_toml = (
                "[profile.default]\n"
                "src = 'src'\n"
                "out = 'out'\n"
                "libs = ['lib']\n"
                "ffi = false\n"
                f"{solc_line}"
                "fs_permissions = [{ access = 'read', path = './' }]\n"
            )
            with open(os.path.join(tmpdir, "foundry.toml"), "w", encoding="utf-8") as f:
                f.write(foundry_toml)

            file_path = os.path.join(src_dir, f"{primary_name}.sol")
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(source_code)

            env = os.environ.copy()
            if solc_bin:
                env["PATH"] = os.path.dirname(solc_bin) + os.pathsep + env.get("PATH", "")

            cmd = [self.runner.forge_bin, "build", "--extra-output", "abi", "--extra-output", "evm.bytecode"]
            if solc_bin:
                cmd.extend(["--use", solc_bin.replace(os.sep, "/")])

            proc = subprocess.run(cmd, cwd=tmpdir, capture_output=True, timeout=30, env=env)
            if proc.returncode != 0:
                stderr = proc.stderr.decode("utf-8", errors="replace")
                stdout = proc.stdout.decode("utf-8", errors="replace")
                raise RuntimeError(f"Foundry compilation failed:\n{stderr or stdout}")

            # Locate artifact
            artifact_path = os.path.join(tmpdir, "out", f"{primary_name}.sol", f"{primary_name}.json")
            if not os.path.exists(artifact_path):
                # Search out directory for any matching json
                out_dir = os.path.join(tmpdir, "out")
                found = False
                for root, _, files in os.walk(out_dir):
                    for f in files:
                        if f.endswith(".json") and not f.endswith(".metadata.json"):
                            artifact_path = os.path.join(root, f)
                            primary_name = f.replace(".json", "")
                            found = True
                            break
                    if found:
                        break

            if not os.path.exists(artifact_path):
                raise RuntimeError(f"Compiled artifact not found for {primary_name}.")

            with open(artifact_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            abi = data.get("abi", [])
            bytecode_obj = data.get("bytecode", {})
            bytecode = (
                bytecode_obj.get("object", "")
                if isinstance(bytecode_obj, dict)
                else str(bytecode_obj)
            )

            if not bytecode or bytecode == "0x":
                raise RuntimeError(
                    f"Compiled bytecode is empty for contract {primary_name}. (Is it an interface or abstract contract?)"
                )

            return {
                "abi": abi,
                "bytecode": bytecode if bytecode.startswith("0x") else f"0x{bytecode}",
                "contract_name": primary_name,
            }

    async def deploy_contract(
        self,
        rpc_url: str,
        source_code: str,
        contract_name: Optional[str] = None,
        deployer_private_key: Optional[str] = None,
        constructor_args: Optional[List[Any]] = None,
        compiler_version: str = "0.8.20",
    ) -> DeploymentResult:
        """
        Compiles and deploys a contract to the designated local Anvil node.
        """
        try:
            compiled = self.compile_contract(source_code, contract_name, compiler_version)
            primary_name = compiled["contract_name"]
            abi = compiled["abi"]
            bytecode = compiled["bytecode"]

            w3 = Web3(Web3.HTTPProvider(rpc_url))
            if not w3.is_connected():
                return DeploymentResult(
                    success=False,
                    contract_name=primary_name,
                    error=f"Cannot connect to local EVM node at {rpc_url}",
                )

            # Default to Anvil Account 0
            priv_key = (
                deployer_private_key
                or "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
            )
            account = w3.eth.account.from_key(priv_key)

            contract_factory = w3.eth.contract(abi=abi, bytecode=bytecode)
            args = constructor_args or []

            tx_params = {
                "from": account.address,
                "nonce": w3.eth.get_transaction_count(account.address),
                "gas": 6_000_000,
                "gasPrice": w3.eth.gas_price,
            }

            construct_tx = contract_factory.constructor(*args).build_transaction(tx_params)
            signed_tx = w3.eth.account.sign_transaction(construct_tx, priv_key)
            tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)

            receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=15)
            if receipt.status != 1:
                return DeploymentResult(
                    success=False,
                    contract_name=primary_name,
                    transaction_hash=tx_hash.hex(),
                    error="Deployment transaction reverted on EVM.",
                )

            return DeploymentResult(
                success=True,
                contract_name=primary_name,
                contract_address=receipt.contractAddress,
                transaction_hash=tx_hash.hex(),
                gas_used=receipt.gasUsed,
                block_number=receipt.blockNumber,
                abi=abi,
                bytecode=bytecode,
            )

        except Exception as e:
            logger.error(f"Deployment error: {e}", exc_info=True)
            return DeploymentResult(
                success=False,
                contract_name=contract_name or "UnknownContract",
                error=str(e),
            )


# Global singleton instance
contract_deployment_service = ContractDeploymentService()

