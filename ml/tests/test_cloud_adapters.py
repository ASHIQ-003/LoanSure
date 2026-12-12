"""Unit tests for Cloud SQL PostgresStore interface parity, GCS/local EvidenceStorage, and JSON logging."""

from pathlib import Path
from unittest.mock import MagicMock

from ml.src.api.db.postgres_store import PostgresStore
from ml.src.api.db.sqlite_store import SQLiteStore
from ml.src.api.services.storage_service import EvidenceStorage


def test_postgres_store_matches_sqlite_store_interface():
    sqlite_methods = {
        m for m in dir(SQLiteStore) if not m.startswith("_") and callable(getattr(SQLiteStore, m))
    }
    pg_methods = {
        m for m in dir(PostgresStore) if not m.startswith("_") and callable(getattr(PostgresStore, m))
    }
    assert sqlite_methods.issubset(pg_methods)


def test_evidence_storage_local_fallback_and_mock_gcs(tmp_path: Path):
    src = tmp_path / "sample.txt"
    src.write_bytes(b"hello-loantrack")

    # Local fallback
    local_st = EvidenceStorage(local_uploads_dir=str(tmp_path / "uploads"), gcs_bucket="")
    saved = local_st.save_file(str(src), "DOC-1_sample.txt", "text/plain")
    assert Path(saved).exists()
    assert local_st.read_file_bytes(saved) == b"hello-loantrack"

    # Mocked GCS
    gcs_st = EvidenceStorage(local_uploads_dir=str(tmp_path / "uploads"), gcs_bucket="demo-bucket")
    mock_blob = MagicMock()
    mock_blob.exists.return_value = True
    mock_blob.download_as_bytes.return_value = b"hello-gcs"
    mock_bucket = MagicMock()
    mock_bucket.blob.return_value = mock_blob
    mock_client = MagicMock()
    mock_client.bucket.return_value = mock_bucket
    gcs_st._gcs_client = mock_client

    uri = gcs_st.save_file(str(src), "DOC-2_sample.txt", "text/plain")
    assert uri == "gs://demo-bucket/uploads/DOC-2_sample.txt"
    assert gcs_st.read_file_bytes(uri) == b"hello-gcs"
