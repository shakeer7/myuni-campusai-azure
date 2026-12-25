import logging
from typing import Optional
from urllib.parse import urlparse
from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_blob_service_client():
    from azure.storage.blob import BlobServiceClient

    if settings.AZURE_STORAGE_CONNECTION_STRING:
        return BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)

    if settings.AZURE_STORAGE_ACCOUNT_NAME:
        from azure.identity import DefaultAzureCredential

        account_url = f"https://{settings.AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net"
        return BlobServiceClient(account_url=account_url, credential=DefaultAzureCredential())

    raise ValueError("Neither AZURE_STORAGE_CONNECTION_STRING nor AZURE_STORAGE_ACCOUNT_NAME is configured.")


def upload_document_to_blob(
    content: bytes,
    blob_name: str,
    content_type: str = "application/pdf",
    container_name: Optional[str] = None,
) -> Optional[str]:
    """
    Uploads academic document bytes to Azure Blob Storage.
    Returns the blob HTTPS URI on success, or None when running in mock/local mode
    or when Azure credentials are unavailable.
    """
    target_container = container_name or settings.AZURE_STORAGE_CONTAINER_DOCUMENTS
    if not target_container:
        return None

    has_azure_storage = bool(settings.AZURE_STORAGE_CONNECTION_STRING or settings.AZURE_STORAGE_ACCOUNT_NAME)
    can_call_blob = has_azure_storage and not settings.AZURE_MOCK_FALLBACK
    if not can_call_blob:
        logger.debug(f"Azure Blob upload skipped (mock/local mode). Target blob: {target_container}/{blob_name}")
        return None

    try:
        from azure.storage.blob import ContentSettings

        client = _get_blob_service_client()
        blob_client = client.get_blob_client(container=target_container, blob=blob_name)
        blob_client.upload_blob(
            content,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
        blob_uri = blob_client.url
        logger.info(f"Uploaded document to Azure Blob Storage: {blob_uri}")
        return blob_uri
    except Exception as e:
        logger.warning(f"Azure Blob upload failed for '{blob_name}': {e}. Continuing with DB-only storage.")
        return None


def download_document_from_blob(blob_uri: str) -> Optional[bytes]:
    """
    Downloads document bytes from an Azure Blob Storage HTTPS URL
    (`https://<account>.blob.core.windows.net/<container>/<blob>`).
    Returns None if storage is disabled or download fails.
    """
    if not blob_uri or not blob_uri.startswith("https://"):
        return None

    try:
        parsed = urlparse(blob_uri)
        path_parts = parsed.path.lstrip("/").split("/", 1)
        if len(path_parts) != 2:
            return None
        container_name, blob_name = path_parts
        client = _get_blob_service_client()
        blob_client = client.get_blob_client(container=container_name, blob=blob_name)
        return blob_client.download_blob().readall()
    except Exception as e:
        logger.warning(f"Azure Blob download failed for '{blob_uri}': {e}")
        return None
