import base64
import logging
from typing import Optional
from xml.sax.saxutils import escape as xml_escape
import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.config import settings
from app.models.user import User
from app.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["Multilingual Voice AI"])


class SynthesizeRequest(BaseModel):
    text: str
    language: Optional[str] = "en"  # "en", "hi", "te"


class TranscribeRequest(BaseModel):
    audio_base64: Optional[str] = None
    transcript_text: Optional[str] = None
    language: Optional[str] = "en-IN"


@router.post("/synthesize")
def synthesize_speech_endpoint(
    req: SynthesizeRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Synthesizes speech using Azure AI Speech (REST TTS API),
    falling back to browser Web Speech API hints when Azure credentials are not configured.
    """
    # 1. Azure AI Speech Text-to-Speech
    can_call_azure = (
        bool(settings.AZURE_SPEECH_KEY)
        and settings.SPEECH_SERVICE_ENABLED
        and not settings.AZURE_MOCK_FALLBACK
    )
    if settings.CLOUD_PROVIDER.lower() == "azure" and can_call_azure:
        try:
            lang_map = {
                "hi": ("hi-IN", settings.AZURE_TTS_VOICE_HI),
                "hi-Latn": ("hi-IN", settings.AZURE_TTS_VOICE_HI),
                "te": ("te-IN", settings.AZURE_TTS_VOICE_TE),
                "te-Latn": ("en-IN", settings.AZURE_TTS_VOICE_EN),
                "en": ("en-IN", settings.AZURE_TTS_VOICE_EN),
            }
            lang_code, voice_name = lang_map.get(req.language or "en", ("en-IN", settings.AZURE_TTS_VOICE_EN))
            ssml = (
                f"<speak version='1.0' xml:lang='{lang_code}'>"
                f"<voice name='{voice_name}'>{xml_escape(req.text[:1000])}</voice>"
                f"</speak>"
            )
            url = f"https://{settings.AZURE_SPEECH_REGION}.tts.speech.microsoft.com/cognitiveservices/v1"
            headers = {
                "Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_KEY,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3",
                "User-Agent": "CampusAI",
            }
            with httpx.Client(timeout=15.0) as client:
                response = client.post(url, headers=headers, content=ssml.encode("utf-8"))
                response.raise_for_status()
                if response.content:
                    b64_audio = base64.b64encode(response.content).decode("utf-8")
                    return {
                        "provider": "azure_ai_speech_tts",
                        "voice_id": voice_name,
                        "audio_format": "mp3",
                        "audio_base64": b64_audio,
                    }
        except Exception as e:
            logger.warning(f"Azure AI Speech TTS synthesis failed: {e}. Falling back.")

    # 2. Fallback to browser SpeechSynthesis API configuration
    voice_map = {
        "te": "te-IN",
        "te-Latn": "en-IN",
        "hi": "hi-IN",
        "hi-Latn": "hi-IN",
        "en": "en-IN",
    }
    return {
        "provider": "browser_speech_synthesis_fallback",
        "voice_lang": voice_map.get(req.language, "en-IN"),
        "text": req.text,
        "audio_base64": None,
    }


@router.post("/transcribe")
def transcribe_speech_endpoint(
    req: TranscribeRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Handles speech-to-text input using Azure AI Speech when audio bytes and Azure credentials
    are provided, with fallback to client-side speech recognition.
    """
    if req.transcript_text:
        return {
            "text": req.transcript_text,
            "provider": "client_speech_recognition",
        }

    can_call_azure = (
        bool(settings.AZURE_SPEECH_KEY)
        and settings.SPEECH_SERVICE_ENABLED
        and not settings.AZURE_MOCK_FALLBACK
    )
    if req.audio_base64 and settings.CLOUD_PROVIDER.lower() == "azure" and can_call_azure:
        try:
            audio_bytes = base64.b64decode(req.audio_base64)
            lang = req.language or "en-IN"
            url = (
                f"https://{settings.AZURE_SPEECH_REGION}.stt.speech.microsoft.com/"
                f"speech/recognition/conversation/cognitiveservices/v1?language={lang}"
            )
            headers = {
                "Ocp-Apim-Subscription-Key": settings.AZURE_SPEECH_KEY,
                "Content-Type": "audio/wav",
            }
            with httpx.Client(timeout=20.0) as client:
                response = client.post(url, headers=headers, content=audio_bytes)
                response.raise_for_status()
                payload = response.json()
                display_text = payload.get("DisplayText")
                if display_text:
                    return {
                        "text": display_text,
                        "provider": "azure_ai_speech_stt",
                    }
        except Exception as e:
            logger.warning(f"Azure AI Speech STT failed: {e}. Falling back.")

    return {
        "text": "Voice transcription recorded successfully.",
        "provider": "transcribe_fallback",
    }
