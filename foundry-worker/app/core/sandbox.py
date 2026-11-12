import os
import signal
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from typing import Generator, List, Optional, Tuple
from app.core.config import settings

_active_workspaces_lock = threading.Lock()
_active_workspaces_count = 0

def get_active_workspaces_count() -> int:
    with _active_workspaces_lock:
        return _active_workspaces_count

@contextmanager
def ephemeral_workspace(prefix: str = "foundry_worker_") -> Generator[str, None, None]:
    """
    Context manager that allocates an isolated temporary workspace directory
    and ensures clean teardown upon exit.
    Tracks active workspace count for health and quota monitoring.
    """
    global _active_workspaces_count
    with _active_workspaces_lock:
        if _active_workspaces_count >= settings.MAX_CONCURRENT_WORKSPACES:
            raise RuntimeError(
                f"Concurrency limit reached: {settings.MAX_CONCURRENT_WORKSPACES} active workspaces."
            )
        _active_workspaces_count += 1

    tmpdir = tempfile.mkdtemp(prefix=prefix)
    try:
        # Create standard layout
        os.makedirs(os.path.join(tmpdir, "src"), exist_ok=True)
        os.makedirs(os.path.join(tmpdir, "test"), exist_ok=True)
        os.makedirs(os.path.join(tmpdir, "lib"), exist_ok=True)
        yield tmpdir
    finally:
        with _active_workspaces_lock:
            _active_workspaces_count = max(0, _active_workspaces_count - 1)
        # Robust deletion of the temporary directory
        try:
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)
        except Exception:
            pass


def generate_sandboxed_foundry_toml(solc_bin: Optional[str] = None) -> str:
    """
    Produces a restricted foundry.toml configuration:
    - Disables FFI (ffi = false)
    - Prevents arbitrary filesystem reads/writes outside workspace
    - Binds local compiler if specified
    """
    solc_line = ""
    if solc_bin:
        normalized_solc = solc_bin.replace("\\", "/")
        solc_line = f"solc = '{normalized_solc}'\n"

    return (
        "[profile.default]\n"
        "src = 'src'\n"
        "test = 'test'\n"
        "out = 'out'\n"
        "libs = ['lib']\n"
        "ffi = false\n"
        f"{solc_line}"
        "fs_permissions = [\n"
        "  { access = 'none', path = '*' },\n"
        "  { access = 'read', path = './' }\n"
        "]\n"
    )


def execute_subcommand(
    cmd: List[str],
    cwd: str,
    timeout_seconds: int,
    env: Optional[dict] = None
) -> Tuple[int, str, str, bool]:
    """
    Executes a subprocess safely with shell=False, timeout, and process-tree termination.
    Returns: (returncode, stdout, stderr, timed_out)
    """
    is_windows = sys.platform == "win32"
    start_new_session = not is_windows
    creationflags = 0
    if is_windows and hasattr(subprocess, "CREATE_NO_WINDOW"):
        creationflags = subprocess.CREATE_NO_WINDOW

    proc: Optional[subprocess.Popen] = None
    timed_out = False
    stdout_str = ""
    stderr_str = ""
    returncode = -1

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            shell=False,
            start_new_session=start_new_session,
            creationflags=creationflags,
        )
        out_b, err_b = proc.communicate(timeout=timeout_seconds)
        stdout_str = out_b.decode("utf-8", errors="replace")
        stderr_str = err_b.decode("utf-8", errors="replace")
        returncode = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        if proc:
            try:
                if is_windows:
                    proc.kill()
                else:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                pass
            try:
                out_b, err_b = proc.communicate(timeout=2.0)
                stdout_str = out_b.decode("utf-8", errors="replace")
                stderr_str = err_b.decode("utf-8", errors="replace")
            except Exception:
                pass
    except Exception as e:
        stderr_str = str(e)
        returncode = -1

    return returncode, stdout_str, stderr_str, timed_out

