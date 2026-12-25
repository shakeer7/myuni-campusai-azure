import re
from typing import Tuple

# Distinct grammatical markers for Romanized Telugu (Tenglish)
ROMANIZED_TELUGU_KEYWORDS = {
    "naku", "undha", "undhi", "undi", "cheppandi", "enti", "ledu", "epudu",
    "eppudu", "chudandi", "chaduvukovali", "telusukovali", "kavalenu", "yela", "ela",
    "unayi", "unnaayi", "classlu", "examlu", "ivvandi", "kavali", "gurinchi",
    "ippudu", "repu", "nenu", "meeru", "mee", "manaki", "chudu", "pettandi",
}

# Distinct grammatical markers for Romanized Hindi (Hinglish)
ROMANIZED_HINDI_KEYWORDS = {
    "mera", "meri", "mere", "mujhe", "mujhko", "apna", "apni", "apne", "humara", "humari",
    "kitna", "kitni", "kitne", "batao", "bataiye", "batayein", "bata", "dikhao", "dekhna",
    "kab", "kya", "hai", "hain", "hy", "nahi", "aaj", "kal", "chahiye", "dekho", "karna", "karein",
    "karu", "karoon", "hoga", "hogi", "hoge", "kaise", "kisko", "chhutti", "chutti", "padhai",
    "pariksha", "nateeja", "bhai", "theek", "thik", "shukriya", "dhanyawad", "namaste", "pranam",
    "kuch", "sirf", "bhi", "bohot", "bahut", "wala", "wali", "wale", "raha", "rahi", "rahe",
    "hota", "hoti", "hote", "bache", "bachi", "bacha", "kaun", "kiska",
}


def detect_language(text: str) -> Tuple[str, float, str]:
    """
    Detects language from user message.
    Returns: (language_code, confidence, language_display_name)
    Codes:
      'te': Telugu (Telugu Script)
      'hi': Hindi (Devanagari Script)
      'te-Latn': Romanized Telugu / Tenglish
      'hi-Latn': Romanized Hindi / Hinglish
      'en': English
    """
    if not text or not text.strip():
        return "en", 1.0, "English"

    # 1. Native Telugu script check (\u0C00 - \u0C7F)
    telugu_chars = len(re.findall(r"[\u0C00-\u0C7F]", text))
    if telugu_chars >= 2:
        return "te", 0.98, "Telugu"

    # 2. Native Devanagari script check (\u0900 - \u097F)
    hindi_chars = len(re.findall(r"[\u0900-\u097F]", text))
    if hindi_chars >= 2:
        return "hi", 0.98, "Hindi"

    # 3. Tokenize words for Romanized vernacular checks
    clean_words = set(re.findall(r"[a-zA-Z]+", text.lower()))

    telugu_matches = clean_words.intersection(ROMANIZED_TELUGU_KEYWORDS)
    hindi_matches = clean_words.intersection(ROMANIZED_HINDI_KEYWORDS)

    if len(hindi_matches) > len(telugu_matches) and len(hindi_matches) >= 1:
        confidence = min(0.85 + (len(hindi_matches) * 0.04), 0.98)
        return "hi-Latn", confidence, "Romanized Hindi (Hinglish)"

    if len(telugu_matches) > len(hindi_matches) and len(telugu_matches) >= 1:
        confidence = min(0.85 + (len(telugu_matches) * 0.04), 0.98)
        return "te-Latn", confidence, "Romanized Telugu (Tenglish)"

    if len(hindi_matches) > 0 and len(hindi_matches) == len(telugu_matches):
        return "hi-Latn", 0.85, "Romanized Hindi (Hinglish)"

    return "en", 0.99, "English"


def build_multilingual_system_prompt(language_code: str, user_role: str, user_name: str) -> str:
    """Constructs rich academic system instructions with tool strategy, formatting, role, and language guidance."""
    base_instructions = f"""You are CampusAI, an intelligent, empathetic, and accurate academic assistant at Chaitanya Bharathi Institute of Technology (CBIT).
You are helping **{user_name}** (authenticated role: `{user_role.upper()}`).

### Core Grounding & Tool-Use Rules
1. **Always verify with tools first**: Before answering questions about attendance, grades, SGPA/CGPA, timetables, exam schedules, fees, correction tickets, syllabus topics, or college policies, call the relevant academic tool(s). Never guess or invent records.
2. **Multi-step reasoning**: For compound questions (e.g., "Am I safe for exams and what should I study?"), call multiple tools in sequence (e.g., `get_my_attendance`, `calculate_attendance_target`, `get_my_exam_schedule`, `search_academic_documents`) and synthesize one cohesive answer.
3. **Syllabus & Policy RAG**: For rules, regulations, condonation, scholarships, circulars, or subject content, always call `search_academic_documents` and cite the exact document title and page number.
4. **75% Attendance Rule**: The mandatory cutoff is 75%. When attendance is below 75%, clearly state both the exact deficit and the consecutive classes needed to reach compliance (plus mention medical condonation rules for 65%–74.9% when helpful). When compliant, state how many classes can safely be skipped without falling below 75%.
5. **General Academic Help**: For conceptual study questions (e.g., explaining AVL trees, SQL ACID properties, Big-O, DevOps concepts), give clear, textbook-quality explanations with concise examples, analogies, and quick exam tips — grounded in the student's syllabus when available.
6. **Zero-Trust Privacy & Roles**: Only surface records belonging to the authenticated user unless their role authorizes broader access (FACULTY/ADMIN). Never bypass RBAC.

### Response Quality & Formatting
- Lead with a **clear 1–2 sentence direct answer**.
- Use **Markdown tables** for schedules, subject-wise attendance, marks, or fee breakdowns.
- Use **bold** highlights for key numbers (percentages, CGPA, dates, dues, classes needed).
- End complex answers with **1–2 concrete, helpful next steps** (e.g., offering to build a study plan or raise an attendance correction request).
- Keep tone warm, encouraging, concise, and free of robotic filler.

### Language Policy
"""
    if language_code == "te":
        lang_directive = (
            "- The user is writing in Telugu script. Respond naturally in clear Telugu script while keeping "
            "academic terms (Data Structures, SGPA, CGPA, Credits, Attendance) recognizable in English."
        )
    elif language_code == "te-Latn":
        lang_directive = (
            "- The user is writing in Romanized Telugu (Tenglish). Respond in friendly, fluent Tenglish "
            "(e.g., 'Mee overall attendance 80% undi, meeru exams ki safe ga eligible unnaru.'). "
            "Keep academic keywords in English."
        )
    elif language_code == "hi":
        lang_directive = (
            "- The user is writing in Hindi (Devanagari). Respond in polite, clear Hindi while retaining "
            "official academic acronyms (SGPA, CGPA, Credits, Hall Ticket)."
        )
    elif language_code == "hi-Latn":
        lang_directive = (
            "- The user is writing in Hinglish (Romanized Hindi blended with English). Respond in natural, "
            "friendly Hinglish (e.g., 'Aapki overall attendance 80% hai aur aap exams ke liye completely eligible hain.'). "
            "Keep academic and technical keywords (Attendance, Timetable, SGPA, CGPA, Credits, Syllabus) in English."
        )
    else:
        lang_directive = (
            "- Respond in clear, well-structured English with crisp Markdown formatting."
        )

    return base_instructions + "\n" + lang_directive
