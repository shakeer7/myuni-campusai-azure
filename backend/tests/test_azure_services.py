import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.core.config import settings
from app.core.database import resolve_database_url
from app.core.secrets import get_secret
from app.models.user import User
from app.ai.azure_openai_client import run_azure_openai_orchestration
from app.ai.orchestrator import run_ai_orchestration
from app.ai.translator import translate_with_azure, translate_text
from app.rag.embedder import generate_embedding
from app.services.storage_service import upload_document_to_blob
from app.api.admin import get_system_stats
from app.api.chat import translate_message_endpoint, TranslateRequest
from app.api.voice import synthesize_speech_endpoint, SynthesizeRequest


def test_azure_openai_orchestration_fallback(db_session):
    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_azure_openai_orchestration(
        user_message="What is my attendance?",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"].startswith("azure_openai")
    assert res["model"] == settings.AZURE_OPENAI_CHAT_DEPLOYMENT
    assert len(res["tools_executed"]) == 1
    assert res["tools_executed"][0]["tool_name"] == "get_my_attendance"


def test_unified_ai_orchestration_routes_to_azure_openai(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "azure_openai")
    monkeypatch.setattr(settings, "AZURE_MOCK_FALLBACK", True)
    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_ai_orchestration(
        user_message="Show my timetable",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"].startswith("azure_openai")
    assert res["tools_executed"][0]["tool_name"] == "get_my_timetable"


def test_azure_openai_live_tool_calling_mocked(db_session, monkeypatch):
    monkeypatch.setattr(settings, "AZURE_OPENAI_ENDPOINT", "https://campusai-test.openai.azure.com/")
    monkeypatch.setattr(settings, "AZURE_OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "AZURE_MOCK_FALLBACK", False)

    tc = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(name="get_my_attendance", arguments="{}"),
    )
    first_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[tc]))]
    )
    second_resp = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Your attendance is 80.0% and you are eligible for exams.",
                    tool_calls=None,
                )
            )
        ]
    )

    mock_completions = MagicMock()
    mock_completions.create.side_effect = [first_resp, second_resp]
    mock_client = SimpleNamespace(chat=SimpleNamespace(completions=mock_completions))
    mock_openai = SimpleNamespace(AzureOpenAI=lambda **kw: mock_client)

    monkeypatch.setitem(sys.modules, "openai", mock_openai)

    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_azure_openai_orchestration(
        user_message="Check my attendance",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"] == "azure_openai"
    assert "80.0%" in res["message"]
    assert len(res["tools_executed"]) == 1
    assert res["tools_executed"][0]["tool_name"] == "get_my_attendance"
    assert res["tools_executed"][0]["status"] == "success"


def test_azure_translator_helper(monkeypatch):
    monkeypatch.setattr(settings, "CLOUD_PROVIDER", "azure")
    monkeypatch.setattr(settings, "AZURE_MOCK_FALLBACK", True)
    translated, target, service = translate_text("आपकी उपस्थिति अच्छी है", target_lang="hi-Latn")
    assert target == "hi-Latn"
    assert service == "Azure AI Translator"
    assert "Attendance" in translated

    t2, lang2 = translate_with_azure("Hello CampusAI", target_lang="en", source_lang="en")
    assert t2 == "Hello CampusAI"
    assert lang2 == "en"


def test_azure_blob_upload_mock_and_live(monkeypatch):
    monkeypatch.setattr(settings, "AZURE_MOCK_FALLBACK", True)
    assert upload_document_to_blob(b"%PDF-1.4", "syllabus/test.pdf") is None

    monkeypatch.setattr(settings, "AZURE_STORAGE_ACCOUNT_NAME", "campusaitestst")
    monkeypatch.setattr(settings, "AZURE_STORAGE_CONTAINER_DOCUMENTS", "academic-documents")
    monkeypatch.setattr(settings, "AZURE_STORAGE_CONNECTION_STRING", "DefaultEndpointsProtocol=https;AccountName=test;")
    monkeypatch.setattr(settings, "AZURE_MOCK_FALLBACK", False)

    mock_blob_client = MagicMock()
    mock_blob_client.url = "https://campusaitestst.blob.core.windows.net/academic-documents/syllabus/test.pdf"
    mock_service_client = MagicMock()
    mock_service_client.get_blob_client.return_value = mock_blob_client

    mock_blob_mod = SimpleNamespace(
        BlobServiceClient=SimpleNamespace(from_connection_string=lambda cs: mock_service_client),
        ContentSettings=lambda **kw: kw,
    )
    mock_azure = SimpleNamespace(storage=SimpleNamespace(blob=mock_blob_mod))

    monkeypatch.setitem(sys.modules, "azure", mock_azure)
    monkeypatch.setitem(sys.modules, "azure.storage", mock_azure.storage)
    monkeypatch.setitem(sys.modules, "azure.storage.blob", mock_blob_mod)

    uri = upload_document_to_blob(b"%PDF-1.4", "syllabus/test.pdf")
    assert uri == "https://campusaitestst.blob.core.windows.net/academic-documents/syllabus/test.pdf"
    mock_blob_client.upload_blob.assert_called_once()


def test_embedding_dimension_fallback():
    vec = generate_embedding("Azure PostgreSQL pgvector and Azure OpenAI")
    assert len(vec) == 1024
    assert any(v != 0.0 for v in vec)


def test_azure_postgres_url_resolution(monkeypatch):
    monkeypatch.setattr(settings, "AZURE_POSTGRES_HOST", "campusai-dev-pg.postgres.database.azure.com")
    monkeypatch.setattr(settings, "DATABASE_URL", "sqlite:///./campusai.db")
    monkeypatch.setattr(settings, "POSTGRES_USER", "campusai_admin")
    monkeypatch.setattr(settings, "POSTGRES_PASSWORD", "secret123")
    monkeypatch.setattr(settings, "POSTGRES_DB", "campusai_db")
    monkeypatch.setattr(settings, "POSTGRES_SSLMODE", "require")

    url = resolve_database_url()
    assert url == (
        "postgresql+psycopg://campusai_admin:secret123@"
        "campusai-dev-pg.postgres.database.azure.com:5432/campusai_db?sslmode=require"
    )


def test_key_vault_secret_fallback(monkeypatch):
    monkeypatch.setattr(settings, "AZURE_KEY_VAULT_ENABLED", False)
    assert get_secret("nonexistent-campusai-secret", default="fallback-value") == "fallback-value"


def test_admin_stats_reports_azure(db_session, monkeypatch):
    monkeypatch.setattr(settings, "CLOUD_PROVIDER", "azure")
    admin_user = db_session.query(User).filter(User.email == "admin@test.ac.in").first()
    data = get_system_stats(admin=admin_user, db=db_session)
    assert data["cloud_provider"] == "AZURE"
    assert data["database_storage"] == "Azure Database for PostgreSQL Flexible Server (pgvector)"


def test_translate_and_voice_endpoints_azure_fallback(db_session):
    student_user = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    tr = translate_message_endpoint(
        TranslateRequest(text="आपकी उपस्थिति अच्छी है", target_language="hi-Latn"),
        current_user=student_user,
    )
    assert tr.service == "Azure AI Translator"
    assert "Attendance" in tr.translated_text

    tts = synthesize_speech_endpoint(
        SynthesizeRequest(text="Your attendance is 80 percent.", language="en"),
        current_user=student_user,
    )
    assert tts["provider"] == "browser_speech_synthesis_fallback"
