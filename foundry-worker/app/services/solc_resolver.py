import os
import shutil
from typing import Optional
from app.core.config import settings

def resolve_solc_bin(compiler_version: str = "0.8.20") -> Optional[str]:
    """Resolves solc executable path."""
    if settings.SOLC_BIN_PATH and os.path.exists(settings.SOLC_BIN_PATH):
        return settings.SOLC_BIN_PATH

    clean_ver = compiler_version.replace("v", "").strip()

    # 1. solcx if available
    try:
        import solcx
        solc_exe = str(solcx.install.get_executable(clean_ver))
        if os.path.exists(solc_exe):
            return solc_exe
    except Exception:
        pass

    # 2. System PATH
    which_solc = shutil.which("solc")
    if which_solc:
        return which_solc

    # 3. Check ~/.solcx or standard locations
    user_solcx = os.path.expanduser(f"~/.solcx/solc-v{clean_ver}")
    if os.name == "nt":
        user_solcx += ".exe"
    if os.path.exists(user_solcx):
        return user_solcx

    return None

