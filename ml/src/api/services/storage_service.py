"""Evidence file storage adapter supporting local disk (default) and Google Cloud Storage."""

import os
import shutil
from pathlib import Path
from typing import Optional


class EvidenceStorage:
    def __init__(self, local_uploads_dir: str = "ml/data/uploads", gcs_bucket: Optional[str] = None):
        self.local_uploads_dir = Path(local_uploads_dir)
        self.gcs_bucket = (gcs_bucket or os.environ.get("LOANTRACK_GCS_BUCKET", "")).strip() or None
        self._gcs_client = None

    def _get_bucket(self):
        if self._gcs_client is None:
            from google.cloud import storage

            self._gcs_client = storage.Client()
        return self._gcs_client.bucket(self.gcs_bucket)

    def save_file(self, src_path: str, object_name: str, content_type: str = "application/octet-stream") -> str:
        safe_name = Path(object_name).name
        if self.gcs_bucket:
            blob = self._get_bucket().blob(f"uploads/{safe_name}")
            blob.upload_from_filename(src_path, content_type=content_type)
            return f"gs://{self.gcs_bucket}/uploads/{safe_name}"

        self.local_uploads_dir.mkdir(parents=True, exist_ok=True)
        dest = self.local_uploads_dir / safe_name
        shutil.copy2(src_path, dest)
        return str(dest)

    def read_file_bytes(self, stored_path: str) -> Optional[bytes]:
        if not stored_path:
            return None
        if stored_path.startswith("gs://"):
            without_scheme = stored_path[len("gs://") :]
            bucket_name, _, blob_path = without_scheme.partition("/")
            if not bucket_name or not blob_path:
                return None
            if self._gcs_client is None:
                from google.cloud import storage

                self._gcs_client = storage.Client()
            blob = self._gcs_client.bucket(bucket_name).blob(blob_path)
            if not blob.exists():
                return None
            return blob.download_as_bytes()

        p = Path(stored_path)
        if not p.exists():
            return None
        return p.read_bytes()
