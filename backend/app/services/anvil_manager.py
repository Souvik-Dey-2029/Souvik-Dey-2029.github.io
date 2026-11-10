"""
Isolated Local EVM (Anvil) Process Lifecycle Manager
Manages ephemeral, local-only Anvil node instances with automated port allocation,
health monitoring, RPC polling, and graceful process teardown.
Strictly local: never connects to external or live networks.
"""

import os
import sys
import shutil
import socket
import logging
import asyncio
import subprocess
import time
from typing import Dict, List, Optional
import httpx

logger = logging.getLogger("exploitreplay.anvil")

# Standard Anvil default dev accounts and keys (deterministic)
ANVIL_DEFAULT_ACCOUNTS = [
    "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266",
    "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
    "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
    "0x90F79bf6EB2c4f870365E785982E1f101E93b906",
    "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65",
]

ANVIL_DEFAULT_PRIVATE_KEYS = [
    "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",
    "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d",
    "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a",
    "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6",
    "0x47e179ec342056716e97d8ed41fc9b9b5a528e45e05ae563ac71545e79529e37",
]


class AnvilInstance:
    """Represents an active, ephemeral Anvil EVM node."""

    def __init__(
        self,
        port: int,
        rpc_url: str,
        process: subprocess.Popen,
        accounts: List[str],
        private_keys: List[str],
    ):
        self.port = port
        self.rpc_url = rpc_url
        self.process = process
        self.accounts = accounts
        self.private_keys = private_keys
        self.started_at = time.time()
        self._stopped = False

    async def is_healthy(self) -> bool:
        """Query eth_blockNumber to verify RPC node responsiveness."""
        if self._stopped or self.process.poll() is not None:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.post(
                    self.rpc_url,
                    json={"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1},
                )
                if res.status_code == 200:
                    data = res.json()
                    return "result" in data
        except Exception:
            pass
        return False

    def stop(self) -> None:
        """Terminate the Anvil process and release resources."""
        if self._stopped:
            return
        self._stopped = True
        try:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=3.0)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2.0)
        except Exception as e:
            logger.warning(f"Error stopping Anvil process on port {self.port}: {e}")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.stop()


class AnvilManager:
    """
    Orchestrates the lifecycle of isolated Anvil EVM processes.
    Guarantees no orphaned background processes remain on teardown.
    """

    def __init__(self):
        self.anvil_bin = self._resolve_anvil_bin()
        self._active_instances: Dict[int, AnvilInstance] = {}

    def _resolve_anvil_bin(self) -> Optional[str]:
        # 1. System PATH
        which_anvil = shutil.which("anvil")
        if which_anvil:
            return which_anvil
        # 2. Local workspace bin
        current_dir = os.path.dirname(os.path.abspath(__file__))
        backend_dir = os.path.abspath(os.path.join(current_dir, "..", ".."))
        local_anvil = os.path.join(backend_dir, "bin", "anvil.exe" if os.name == "nt" else "anvil")
        if os.path.exists(local_anvil):
            return local_anvil
        # 3. Standard ~/.foundry/bin
        user_foundry = os.path.expanduser("~/.foundry/bin/anvil.exe" if os.name == "nt" else "~/.foundry/bin/anvil")
        if os.path.exists(user_foundry):
            return user_foundry
        return None

    def is_anvil_available(self) -> bool:
        self.anvil_bin = self._resolve_anvil_bin()
        return self.anvil_bin is not None and os.path.exists(self.anvil_bin)

    @staticmethod
    def find_available_port() -> int:
        """Finds a free ephemeral TCP port on localhost."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            return s.getsockname()[1]

    async def launch_instance(
        self,
        port: Optional[int] = None,
        startup_timeout: float = 8.0,
    ) -> AnvilInstance:
        """
        Launches an isolated local Anvil node and awaits RPC readiness.
        """
        if not self.is_anvil_available():
            raise RuntimeError(
                "Anvil executable not found. Install Foundry or place anvil.exe in backend/bin."
            )

        allocated_port = port or self.find_available_port()
        rpc_url = f"http://127.0.0.1:{allocated_port}"

        cmd = [
            self.anvil_bin,
            "--port", str(allocated_port),
            "--host", "127.0.0.1",
            "--silent",
            "--gas-limit", "30000000",
            "--chain-id", "31337",
        ]

        # Windows-specific process creation flags to allow clean shutdown
        creationflags = 0
        if sys.platform == "win32":
            creationflags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=creationflags,
        )

        instance = AnvilInstance(
            port=allocated_port,
            rpc_url=rpc_url,
            process=process,
            accounts=list(ANVIL_DEFAULT_ACCOUNTS),
            private_keys=list(ANVIL_DEFAULT_PRIVATE_KEYS),
        )

        # Wait for RPC to respond
        start_time = time.time()
        ready = False
        while time.time() - start_time < startup_timeout:
            if process.poll() is not None:
                stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
                raise RuntimeError(f"Anvil process exited unexpectedly (code {process.returncode}): {stderr}")
            if await instance.is_healthy():
                ready = True
                break
            await asyncio.sleep(0.15)

        if not ready:
            instance.stop()
            raise TimeoutError(f"Anvil node failed to start within {startup_timeout}s on {rpc_url}")

        self._active_instances[allocated_port] = instance
        logger.info(f"Anvil EVM node started on {rpc_url} (PID {process.pid})")
        return instance

    def stop_instance(self, instance: AnvilInstance) -> None:
        """Stops and unregisters an Anvil instance."""
        if instance.port in self._active_instances:
            del self._active_instances[instance.port]
        instance.stop()

    def cleanup_all(self) -> None:
        """Ensures all active Anvil processes are killed."""
        for port, inst in list(self._active_instances.items()):
            inst.stop()
        self._active_instances.clear()


# Global singleton instance
anvil_manager = AnvilManager()
