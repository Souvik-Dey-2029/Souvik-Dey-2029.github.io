import os
from pathlib import Path
from typing import Optional
from app.core.config import settings

class StorageService:
    """
    Manages contract file persistence in Supabase Storage or local fallback directory.
    """
    def __init__(self):
        self.local_storage_dir = Path("storage/contracts")
        self.local_storage_dir.mkdir(parents=True, exist_ok=True)

    async def save_contract_file(
        self,
        project_id: str,
        filename: str,
        content_bytes: bytes
    ) -> str:
        """
        Saves contract source file and returns its storage path identifier.
        """
        # If Supabase credentials are configured, we can upload to Supabase Private Bucket
        if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
            try:
                from supabase import create_client
                supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
                storage_path = f"projects/{project_id}/{filename}"
                # Upload to private bucket
                supabase.storage.from_(settings.STORAGE_BUCKET_CONTRACTS).upload(
                    path=storage_path,
                    file=content_bytes,
                    file_options={"content-type": "text/plain", "upsert": "true"}
                )
                return storage_path
            except Exception as e:
                # Fall back to local storage if cloud storage fails
                pass

        # Local storage fallback
        project_dir = self.local_storage_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        file_path = project_dir / filename
        with open(file_path, "wb") as f:
            f.write(content_bytes)

        return str(file_path.relative_to(Path(".")))

storage_service = StorageService()

