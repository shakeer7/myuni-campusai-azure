import logging
import os
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


def get_secret(secret_name: str, default: Optional[str] = None) -> Optional[str]:
    """
    Retrieves a secret from Azure Key Vault when enabled and configured
    (via DefaultAzureCredential / Managed Identity / Workload Identity),
    falling back seamlessly to environment variables or the provided default.
    """
    env_val = os.getenv(secret_name.upper().replace("-", "_"))
    if env_val:
        return env_val

    if not settings.AZURE_KEY_VAULT_ENABLED or not settings.AZURE_KEY_VAULT_URL:
        return default

    try:
        from azure.identity import DefaultAzureCredential
        from azure.keyvault.secrets import SecretClient

        credential = DefaultAzureCredential()
        client = SecretClient(vault_url=settings.AZURE_KEY_VAULT_URL, credential=credential)
        # Azure Key Vault secret names use hyphens instead of underscores
        kv_name = secret_name.replace("_", "-").lower()
        secret = client.get_secret(kv_name)
        return secret.value
    except Exception as e:
        logger.warning(f"Azure Key Vault lookup failed for '{secret_name}': {e}. Using fallback.")
        return default
