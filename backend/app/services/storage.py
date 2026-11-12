import os
import logging
from pathlib import Path
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


class StoragePersistenceError(RuntimeError):
    """Raised when a production upload cannot be durably persisted."""

class StorageService:
    """
    Manages contract file persistence in Supabase Storage or local fallback directory.
    In serverless environments (like Vercel), local disk persistence is strictly avoided.
    """
    def __init__(self):
        # In serverless/Vercel, write permissions are only guaranteed in /tmp
        if os.getenv("VERCEL") or os.name != "nt":
            self.local_storage_dir = Path("/tmp/storage/contracts")
        else:
            self.local_storage_dir = Path("storage/contracts")
        try:
            self.local_storage_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

    async def save_contract_file(
        self,
        project_id: str,
        filename: str,
        content_bytes: bytes,
        user_id: Optional[str] = None
    ) -> str:
        """
        Saves contract source file and returns its storage path identifier.
        Prioritizes Supabase Storage bucket for persistence organized by user_id/project_id/filename.
        """
        user_segment = user_id or "default"
        storage_path = f"{user_segment}/{project_id}/{filename}"

        # A service-role client intentionally bypasses object RLS; authorization was
        # already enforced by the route and the key never reaches the browser.
        if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
            try:
                from supabase import create_client
                supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
                # Upload to bucket
                supabase.storage.from_(settings.STORAGE_BUCKET_CONTRACTS).upload(
                    path=storage_path,
                    file=content_bytes,
                    file_options={"content-type": "text/plain", "upsert": "true"}
                )
                return storage_path
            except Exception as exc:
                logger.exception("Supabase Storage upload failed for project %s", project_id)
                if settings.is_production and not settings.PUBLIC_DEMO_MODE:
                    raise StoragePersistenceError("Contract storage is temporarily unavailable.") from exc
        elif settings.is_production and not settings.PUBLIC_DEMO_MODE:
            logger.error("Supabase Storage is not configured for a production upload")
            raise StoragePersistenceError("Contract storage is not configured.")

        # Fallback to local storage (ephemeral in serverless)
        try:
            project_dir = self.local_storage_dir / user_segment / project_id
            project_dir.mkdir(parents=True, exist_ok=True)
            file_path = project_dir / filename
            with open(file_path, "wb") as f:
                f.write(content_bytes)
            return str(file_path)
        except Exception as exc:
            logger.exception("Local contract storage failed for project %s", project_id)
            raise StoragePersistenceError("Contract storage is unavailable.") from exc

storage_service = StorageService()
