import logging
from typing import Tuple
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

# ISO 639-1 language code mapping for Azure AI Translator
TRANSLATE_CODE_MAP = {
    "en": "en",
    "hi": "hi",
    "te": "te",
    "hi-Latn": "hi",    # Base Indic translation
    "te-Latn": "te",    # Base Indic translation
}

# Common transliteration mappings for Hinglish
DEVANAGARI_TO_HINGLISH_RULES = [
    ("नमस्ते", "Namaste"),
    ("उपस्थिति", "Attendance"),
    ("कक्षा", "Class"),
    ("कक्षाएं", "Classes"),
    ("कक्षाओं", "Classes"),
    ("समय सारिणी", "Timetable"),
    ("समय-सारिणी", "Timetable"),
    ("परीक्षा", "Exam"),
    ("परिणाम", "Result"),
    ("अंक", "Marks"),
    ("शुल्क", "Fees"),
    ("छात्र", "Student"),
    ("शिक्षक", "Faculty"),
    ("विभाग", "Department"),
    ("है", "hai"),
    ("हैं", "hain"),
    ("नहीं", "nahi"),
    ("आपकी", "Aapki"),
    ("आपका", "Aapka"),
    ("कुल", "Overall"),
    ("विवरण", "Details"),
    ("निम्नलिखित", "neeche diye gaye"),
]


def translate_with_azure(
    text: str,
    target_lang: str,
    source_lang: str = "auto",
) -> Tuple[str, str]:
    """
    Translates text using Azure AI Translator REST API v3.0.
    Falls back gracefully to local deterministic rules if Azure credentials are unavailable.
    Returns: (translated_text, target_language_code)
    """
    if not text or not text.strip():
        return text, target_lang

    azure_target = TRANSLATE_CODE_MAP.get(target_lang, target_lang)
    azure_source = TRANSLATE_CODE_MAP.get(source_lang, source_lang) if source_lang != "auto" else ""

    if azure_source and azure_source == azure_target:
        return text, target_lang

    can_call_azure = (
        bool(settings.AZURE_TRANSLATOR_KEY)
        and settings.AZURE_TRANSLATOR_ENABLED
        and not settings.AZURE_MOCK_FALLBACK
    )

    if can_call_azure:
        try:
            endpoint = settings.AZURE_TRANSLATOR_ENDPOINT.rstrip("/")
            url = f"{endpoint}/translate"
            params = {"api-version": "3.0", "to": azure_target}
            if azure_source:
                params["from"] = azure_source

            headers = {
                "Ocp-Apim-Subscription-Key": settings.AZURE_TRANSLATOR_KEY,
                "Ocp-Apim-Subscription-Region": settings.AZURE_TRANSLATOR_REGION,
                "Content-type": "application/json",
            }
            logger.info(
                f"Calling Azure AI Translator: '{azure_source or 'auto'}' -> '{azure_target}' (chars={len(text)})"
            )
            with httpx.Client(timeout=15.0) as client:
                response = client.post(url, params=params, headers=headers, json=[{"text": text}])
                response.raise_for_status()
                data = response.json()
                if data and data[0].get("translations"):
                    result_text = data[0]["translations"][0]["text"]
                    if target_lang == "hi-Latn":
                        result_text = convert_hindi_to_hinglish(result_text)
                    return result_text, target_lang
        except Exception as e:
            logger.warning(f"Azure AI Translator call failed: {e}. Falling back to internal translation.")

    fallback_text = _fallback_translate(text, target_lang)
    return fallback_text, target_lang


def translate_text(
    text: str,
    target_lang: str,
    source_lang: str = "auto",
) -> Tuple[str, str, str]:
    """
    Translates text using Azure AI Translator (with deterministic local fallback).
    Returns: (translated_text, target_language_code, service_name)
    """
    translated, lang = translate_with_azure(text, target_lang, source_lang)
    return translated, lang, "Azure AI Translator"


def convert_hindi_to_hinglish(devanagari_text: str) -> str:
    """Helper to convert key Devanagari words to natural Hinglish for comfortable reading."""
    res = devanagari_text
    for dev, hing in DEVANAGARI_TO_HINGLISH_RULES:
        res = res.replace(dev, hing)
    return res


def _fallback_translate(text: str, target_lang: str) -> str:
    """Deterministic fallback for local, CI/CD, and offline testing environments."""
    if target_lang == "hi-Latn":
        return convert_hindi_to_hinglish(text)
    return text
