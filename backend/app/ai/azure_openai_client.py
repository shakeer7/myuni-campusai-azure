import json
import logging
import time
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.user import User
from app.tools.registry import ACADEMIC_TOOL_SPECS, execute_tool
from app.ai.multilingual import detect_language, build_multilingual_system_prompt

logger = logging.getLogger(__name__)


def _is_reasoning_model(deployment_name: str) -> bool:
    name = (deployment_name or "").lower()
    return name.startswith(("o1", "o3", "o4")) or "-o1" in name or "-o3" in name or "-o4" in name


def get_azure_openai_client():
    """
    Initializes the OpenAI SDK AzureOpenAI client using either an API key
    or Microsoft Entra ID / Managed Identity via DefaultAzureCredential.
    """
    from openai import AzureOpenAI

    if not settings.AZURE_OPENAI_ENDPOINT:
        raise ValueError("AZURE_OPENAI_ENDPOINT is not configured.")

    if settings.AZURE_OPENAI_API_KEY:
        return AzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )

    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(),
        "https://cognitiveservices.azure.com/.default",
    )
    return AzureOpenAI(
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        azure_ad_token_provider=token_provider,
        api_version=settings.AZURE_OPENAI_API_VERSION,
    )


def get_openai_tool_definitions() -> List[Dict[str, Any]]:
    """Converts internal ACADEMIC_TOOL_SPECS into OpenAI/Azure OpenAI tool schemas."""
    tools: List[Dict[str, Any]] = []
    for spec in ACADEMIC_TOOL_SPECS:
        tool_spec = spec["toolSpec"]
        tools.append({
            "type": "function",
            "function": {
                "name": tool_spec["name"],
                "description": tool_spec["description"],
                "parameters": tool_spec["inputSchema"]["json"],
            },
        })
    return tools


def _format_tool_outputs_fallback(tools_executed: List[Dict[str, Any]], citations: List[Dict[str, Any]]) -> str:
    """Formats executed tool results cleanly if final LLM synthesis hits rate limits."""
    parts: List[str] = []
    for t in tools_executed:
        name = t.get("tool_name")
        out = t.get("tool_output")
        if name == "search_academic_documents" and isinstance(out, dict):
            results = out.get("results", [])
            if results:
                parts.append(
                    "Here are the relevant details from official MyUni documents:\n"
                    + "\n".join(f"> {r.get('content', '')}" for r in results)
                )
        elif isinstance(out, dict) and out.get("message"):
            parts.append(str(out["message"]))
        elif out is not None:
            parts.append(f"**{name}**:\n```json\n{json.dumps(out, indent=2, default=str)}\n```")
    return "\n\n".join(parts) if parts else "Your request was processed, please check the tool outputs below."


def _chat_with_deployment_fallback(client, candidate_deployments: List[str], messages, tools):
    """Calls Azure OpenAI chat completions across candidate deployments on transient 429/503/404 errors."""
    last_err: Optional[Exception] = None
    for idx, deployment in enumerate(candidate_deployments):
        try:
            kwargs: Dict[str, Any] = {
                "model": deployment,
                "messages": messages,
                "tools": tools,
                "tool_choice": "auto",
            }
            if _is_reasoning_model(deployment):
                kwargs["max_completion_tokens"] = settings.AZURE_OPENAI_MAX_TOKENS
            else:
                kwargs["temperature"] = settings.AZURE_OPENAI_TEMPERATURE
                kwargs["max_tokens"] = settings.AZURE_OPENAI_MAX_TOKENS

            resp = client.chat.completions.create(**kwargs)
            return resp, deployment
        except Exception as e:
            last_err = e
            err_str = str(e)
            is_retryable = any(
                code in err_str
                for code in ("429", "RateLimit", "503", "ServiceUnavailable", "404", "DeploymentNotFound")
            )
            if is_retryable and idx < len(candidate_deployments) - 1:
                logger.warning(
                    f"Azure OpenAI deployment '{deployment}' failed ({err_str[:120]}). "
                    "Failing over to fallback deployment."
                )
                continue
            raise
    if last_err:
        raise last_err
    raise RuntimeError("No candidate Azure OpenAI deployments configured.")


def run_azure_openai_orchestration(
    user_message: str,
    conversation_history: List[Dict[str, str]],
    current_user: User,
    db: Session,
    preferred_language: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Azure OpenAI Orchestrator:
    1. Detects input language (English, Telugu, Tenglish, Hindi, or Hinglish)
    2. Builds rich role-specific system instruction and tool definitions
    3. Calls Azure OpenAI Chat Completions with automatic deployment failover (429/503/404)
       and supports both standard chat models (gpt-4o, gpt-4o-mini) and reasoning models (o4-mini)
    4. Executes up to 5 rounds of requested academic tools securely with RBAC & audit logging
    5. Falls back gracefully to deterministic local academic engine when offline/mocked
    """
    detected_code, confidence, _ = detect_language(user_message)
    active_lang = preferred_language if preferred_language else detected_code

    system_prompt = build_multilingual_system_prompt(
        language_code=active_lang,
        user_role=current_user.role.value,
        user_name=current_user.full_name,
    )

    tools_executed: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []

    has_azure_auth = bool(settings.AZURE_OPENAI_ENDPOINT)
    use_live_azure = has_azure_auth and not settings.AZURE_MOCK_FALLBACK

    candidate_deployments = list(
        dict.fromkeys(
            d for d in [settings.AZURE_OPENAI_CHAT_DEPLOYMENT, settings.AZURE_OPENAI_FALLBACK_DEPLOYMENT] if d
        )
    )

    if use_live_azure:
        active_deployment = settings.AZURE_OPENAI_CHAT_DEPLOYMENT
        try:
            client = get_azure_openai_client()
            tools = get_openai_tool_definitions()

            messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
            for m in conversation_history[-12:]:
                role = "user" if m.get("role") == "user" else "assistant"
                messages.append({"role": role, "content": m.get("content", "")})
            messages.append({"role": "user", "content": user_message})

            response, active_deployment = _chat_with_deployment_fallback(
                client, candidate_deployments, messages, tools
            )
            assistant_msg = response.choices[0].message

            max_tool_rounds = 5
            round_idx = 0
            while getattr(assistant_msg, "tool_calls", None) and round_idx < max_tool_rounds:
                round_idx += 1
                messages.append({
                    "role": "assistant",
                    "content": assistant_msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments or "{}",
                            },
                        }
                        for tc in assistant_msg.tool_calls
                    ],
                })

                for tc in assistant_msg.tool_calls:
                    tool_name = tc.function.name
                    raw_args = tc.function.arguments or "{}"
                    try:
                        tool_input = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    except Exception:
                        tool_input = {}

                    t0 = time.time()
                    tool_res = execute_tool(tool_name, tool_input, current_user, db)
                    elapsed_ms = round((time.time() - t0) * 1000, 2)

                    tools_executed.append({
                        "tool_name": tool_name,
                        "tool_input": tool_input,
                        "tool_output": tool_res,
                        "status": "success" if "error" not in tool_res else "failed",
                        "execution_time_ms": elapsed_ms,
                    })

                    if tool_name == "search_academic_documents" and isinstance(tool_res, dict):
                        for item in tool_res.get("results", []):
                            citations.append({
                                "document_title": item.get("document_title", "Academic Document"),
                                "page_number": item.get("page_number", 1),
                                "snippet": (item.get("content", "")[:140] + "...") if item.get("content") else "",
                                "similarity_score": item.get("score"),
                            })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(tool_res, default=str),
                    })

                try:
                    response, active_deployment = _chat_with_deployment_fallback(
                        client, candidate_deployments, messages, tools
                    )
                    assistant_msg = response.choices[0].message
                except Exception as synth_err:
                    logger.warning(
                        f"Final Azure OpenAI synthesis failed after tool execution: {synth_err}. "
                        "Returning formatted tool output."
                    )
                    return {
                        "message": _format_tool_outputs_fallback(tools_executed, citations),
                        "detected_language": active_lang,
                        "language_confidence": confidence,
                        "tools_executed": tools_executed,
                        "citations": citations,
                        "llm_provider": "azure_openai-tool-fallback",
                        "model": active_deployment,
                    }

            final_text = assistant_msg.content or ""
            if not final_text and tools_executed:
                final_text = _format_tool_outputs_fallback(tools_executed, citations)
            return {
                "message": final_text,
                "detected_language": active_lang,
                "language_confidence": confidence,
                "tools_executed": tools_executed,
                "citations": citations,
                "llm_provider": "azure_openai",
                "model": active_deployment,
            }

        except Exception as e:
            logger.warning(f"Azure OpenAI call failed: {e}. Falling back to local academic engine.")

    from app.ai.orchestrator import _generate_local_academic_response

    fallback_res = _generate_local_academic_response(user_message, active_lang, current_user, db)
    fallback_res["llm_provider"] = "azure_openai-fallback"
    fallback_res["model"] = settings.AZURE_OPENAI_CHAT_DEPLOYMENT
    return fallback_res
