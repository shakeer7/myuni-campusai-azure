from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core Application
    APP_NAME: str = "CampusAI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: List[str] = ["*"]

    # Cloud Provider ("azure", "local")
    CLOUD_PROVIDER: str = "azure"

    # Database Settings (Azure Database for PostgreSQL Flexible Server / SQLite)
    POSTGRES_USER: str = "campusai_admin"
    POSTGRES_PASSWORD: str = "campusai_secure_pass"
    POSTGRES_DB: str = "campusai_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_SSLMODE: str = "require"
    AZURE_POSTGRES_HOST: str = ""
    DATABASE_URL: str = "sqlite:///./campusai.db"  # Defaults to local SQLite for zero-friction local run/test

    # Authentication & JWT
    JWT_SECRET_KEY: str = "campusai_super_secret_jwt_key_minimum_32_characters_for_security_2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM Provider Configuration ("azure_openai", "ollama", "mock")
    LLM_PROVIDER: str = "azure_openai"

    # Azure Subscription & Region Context
    AZURE_SUBSCRIPTION_ID: str = ""
    AZURE_TENANT_ID: str = ""
    AZURE_RESOURCE_GROUP: str = ""
    AZURE_LOCATION: str = "centralindia"

    # Azure OpenAI Settings
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_API_VERSION: str = "2024-10-21"
    AZURE_OPENAI_CHAT_DEPLOYMENT: str = "gpt-4o"
    AZURE_OPENAI_FALLBACK_DEPLOYMENT: str = "gpt-4o-mini"
    AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = "text-embedding-3-small"
    AZURE_OPENAI_MAX_TOKENS: int = 2048
    AZURE_OPENAI_TEMPERATURE: float = 0.2
    AZURE_MOCK_FALLBACK: bool = True

    # Azure Blob Storage Document Storage
    AZURE_STORAGE_ACCOUNT_NAME: str = ""
    AZURE_STORAGE_CONNECTION_STRING: str = ""
    AZURE_STORAGE_CONTAINER_DOCUMENTS: str = "academic-documents"

    # Azure Key Vault
    AZURE_KEY_VAULT_ENABLED: bool = False
    AZURE_KEY_VAULT_URL: str = ""

    # Azure AI Translator
    AZURE_TRANSLATOR_ENABLED: bool = True
    AZURE_TRANSLATOR_KEY: str = ""
    AZURE_TRANSLATOR_ENDPOINT: str = "https://api.cognitive.microsofttranslator.com"
    AZURE_TRANSLATOR_REGION: str = "centralindia"

    # Azure AI Speech (TTS / STT)
    SPEECH_SERVICE_ENABLED: bool = True
    AZURE_SPEECH_KEY: str = ""
    AZURE_SPEECH_REGION: str = "centralindia"
    AZURE_TTS_VOICE_EN: str = "en-IN-NeerjaNeural"
    AZURE_TTS_VOICE_HI: str = "hi-IN-SwaraNeural"
    AZURE_TTS_VOICE_TE: str = "te-IN-ShrutiNeural"

    # Ollama Settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_TIMEOUT: int = 45
    OLLAMA_TEMPERATURE: float = 0.2
    OLLAMA_KEEP_ALIVE: str = "5m"

    # MCP Server
    MCP_SERVER_HOST: str = "0.0.0.0"
    MCP_SERVER_PORT: int = 8001
    MCP_API_KEY: str = "campusai_mcp_secure_token_key_2026"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)


settings = Settings()
