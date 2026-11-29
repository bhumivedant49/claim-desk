"""
Agentic AI review loop for ClaimDesk.

Supports:
  1. Google Gemini (via google-genai SDK)
  2. OpenRouter (via OpenAI-compatible API, e.g. for free models like google/gemma-4-26b-a4b-it:free)

Flow:
  1. Permission check (done by router before calling run_review).
  2. For non-SUBMITTED claims: return an OUTCOME_SUMMARY without calling the LLM.
  3. For SUBMITTED claims: run tool-calling loop capped at 6 iterations.
  4. Parse and validate the final JSON answer against AIReviewResult.
  5. Persist the review in ai_reviews and return it.

Error handling:
  - LLM 429 → 503 LLM_RATE_LIMITED
  - Any other LLM/timeout error → 503 LLM_UNAVAILABLE
  - Loop cap exceeded → 503 LLM_UNAVAILABLE
  - Invalid final JSON after retry → 503 LLM_UNAVAILABLE
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.policy import get_policy_text
from app.ai.prompts import get_system_prompt
from app.ai.tools import tool_get_claim, tool_get_claim_history, tool_get_policy
from app.config import settings
from app.errors import AppException
from app.models import AIReview, Claim, User
from app.schemas import AIReviewResult

logger = logging.getLogger("claimdesk.ai")

MAX_ITERATIONS = 6


# ---------------------------------------------------------------------------
# Google Gemini client + tool declarations
# ---------------------------------------------------------------------------

def _get_gemini_client():
    """Create and return a Gemini client. Raises 503 if no API key."""
    if not settings.GEMINI_API_KEY:
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="GEMINI_API_KEY is not configured. AI review is unavailable.",
        )
    from google import genai
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _make_tool_declarations():
    """Return Gemini FunctionDeclaration objects for all three AI tools."""
    from google.genai import types

    get_claim_decl = types.FunctionDeclaration(
        name="get_claim",
        description="Fetch full details of a single expense claim by its numeric id. Always call this first.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "claim_id": types.Schema(type="INTEGER", description="Numeric id of the claim to retrieve"),
            },
            required=["claim_id"],
        ),
    )

    get_policy_decl = types.FunctionDeclaration(
        name="get_policy",
        description="Return the full company reimbursement policy text (P1-P5). Takes no arguments.",
        parameters=types.Schema(
            type="OBJECT",
            properties={},
        ),
    )

    get_claim_history_decl = types.FunctionDeclaration(
        name="get_claim_history",
        description=(
            "Return all expense claims submitted by a given employee. "
            "Use to check the P1 daily meals cap and P5 duplicate detection."
        ),
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "employee_id": types.Schema(type="INTEGER", description="Numeric user id of the employee"),
            },
            required=["employee_id"],
        ),
    )

    return types.Tool(function_declarations=[get_claim_decl, get_policy_decl, get_claim_history_decl])


# ---------------------------------------------------------------------------
# OpenRouter / OpenAI tool declarations
# ---------------------------------------------------------------------------

def _make_openai_tool_declarations() -> List[Dict[str, Any]]:
    """Return OpenAI-compatible tool specifications for OpenRouter models."""
    return [
        {
            "type": "function",
            "function": {
                "name": "get_claim",
                "description": "Fetch full details of a single expense claim by its numeric id. Always call this first.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "claim_id": {"type": "integer", "description": "Numeric id of the claim to retrieve"}
                    },
                    "required": ["claim_id"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_policy",
                "description": "Return the full company reimbursement policy text (P1-P5). Takes no arguments.",
                "parameters": {"type": "object", "properties": {}}
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_claim_history",
                "description": "Return all expense claims submitted by a given employee. Use to check the P1 daily meals cap and P5 duplicate detection.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "employee_id": {"type": "integer", "description": "Numeric user id of the employee"}
                    },
                    "required": ["employee_id"]
                }
            }
        }
    ]


def _get_openrouter_client(api_key: str):
    """Return an OpenAI client pointing to OpenRouter."""
    try:
        from openai import OpenAI
        return OpenAI(
            api_key=api_key,
            base_url=settings.OPENROUTER_BASE_URL,
            default_headers={
                "HTTP-Referer": "https://claimdesk.test",
                "X-Title": "ClaimDesk",
            }
        )
    except ImportError:
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="openai package is required for OpenRouter integration.",
        )


# ---------------------------------------------------------------------------
# Tool dispatcher — enforces RBAC using the calling user's context
# ---------------------------------------------------------------------------

def _dispatch_tool(
    name: str,
    args: Dict[str, Any],
    current_user: User,
    db: Session,
) -> Dict[str, Any]:
    """Execute a tool by name and return its result dict."""
    if name == "get_claim":
        return tool_get_claim(claim_id=int(args["claim_id"]), current_user=current_user, db=db)
    if name == "get_policy":
        return tool_get_policy()
    if name == "get_claim_history":
        return tool_get_claim_history(employee_id=int(args["employee_id"]), current_user=current_user, db=db)
    return {"error": "UNKNOWN_TOOL", "tool": name}


# ---------------------------------------------------------------------------
# Non-SUBMITTED short-circuit: return OUTCOME_SUMMARY without calling the LLM
# ---------------------------------------------------------------------------

def _build_outcome_summary(claim: Claim) -> Dict[str, Any]:
    """Build a review result dict for a claim that is no longer SUBMITTED."""
    if claim.status == "APPROVED":
        decided_at = claim.decided_at.isoformat() if claim.decided_at else "unknown date"
        decided_by = claim.decided_by.name if claim.decided_by else "unknown approver"
        summary = f"Claim {claim.display_ref} was approved by {decided_by} on {decided_at}."
    elif claim.status == "REJECTED":
        decided_at = claim.decided_at.isoformat() if claim.decided_at else "unknown date"
        decided_by = claim.decided_by.name if claim.decided_by else "unknown reviewer"
        reason = claim.rejection_reason or "no reason recorded"
        summary = (
            f"Claim {claim.display_ref} was rejected by {decided_by} on {decided_at}. "
            f"Reason: {reason}"
        )
    elif claim.status == "PAID":
        paid_at = claim.paid_at.isoformat() if claim.paid_at else "unknown date"
        paid_by = claim.paid_by.name if claim.paid_by else "unknown payee"
        summary = f"Claim {claim.display_ref} was approved and paid by {paid_by} on {paid_at}."
    else:
        summary = f"Claim {claim.display_ref} has status {claim.status}."

    return {
        "review_type": "OUTCOME_SUMMARY",
        "recommendation": None,
        "violations": [],
        "summary": summary,
        "security_flags": [],
        "tool_calls": [],
        "model": "n/a (outcome summary)",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def _parse_review_result(raw: str) -> Optional[Dict[str, Any]]:
    """Parse and validate the LLM's final JSON output."""
    try:
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        data = json.loads(text)
        if "review_type" not in data or "summary" not in data:
            return None
        return data
    except (json.JSONDecodeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# OpenRouter Loop (OpenAI-compatible)
# ---------------------------------------------------------------------------

def _run_review_openrouter(
    claim: Claim,
    current_user: User,
    db: Session,
    api_key: str,
    model_name: str,
) -> AIReview:
    """Run the agentic review loop using OpenRouter."""
    client = _get_openrouter_client(api_key)
    system_prompt = get_system_prompt()
    openai_tools = _make_openai_tool_declarations()

    initial_user_message = (
        f"Please review expense claim with id={claim.id} ({claim.display_ref}) "
        f"according to company policy. Call the required tools (get_claim, get_policy, get_claim_history) "
        f"to gather all necessary information before returning your final JSON recommendation."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": initial_user_message},
    ]

    tool_calls_log: List[Dict[str, Any]] = []
    step = 0
    final_text: Optional[str] = None
    use_native_tools = True

    try:
        for iteration in range(MAX_ITERATIONS):
            step += 1

            kwargs: Dict[str, Any] = {
                "model": model_name,
                "messages": messages,
                "temperature": 0.0,
            }
            if use_native_tools:
                kwargs["tools"] = openai_tools
                kwargs["tool_choice"] = "auto"

            try:
                completion = client.chat.completions.create(**kwargs)
            except Exception as e:
                err_msg = str(e)
                # If provider does not support native tools parameter, fall back to prompt execution
                if use_native_tools and ("tool" in err_msg.lower() or "support" in err_msg.lower()):
                    logger.warning("Model %s does not support native tools. Falling back to prompt-guided tools.", model_name)
                    use_native_tools = False
                    messages.append({
                        "role": "user",
                        "content": (
                            "Please execute tools by responding with JSON in the form: "
                            "{\"tool\": \"get_claim\", \"args\": {\"claim_id\": " + str(claim.id) + "}} "
                            "Once all data is gathered, output the final review JSON."
                        )
                    })
                    continue
                raise

            choice = completion.choices[0]
            msg = choice.message

            # 1. Native tool calling
            if msg.tool_calls:
                # Add assistant message with tool calls
                messages.append(msg)

                for tc in msg.tool_calls:
                    fn_name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except Exception:
                        args = {}

                    result = _dispatch_tool(fn_name, args, current_user, db)
                    ok = "error" not in result

                    tool_calls_log.append({
                        "step": step,
                        "tool": fn_name,
                        "args": args,
                        "ok": ok,
                        "result": result,
                    })

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": fn_name,
                        "content": json.dumps(result),
                    })
                continue

            # 2. Text response: check if it's asking for a tool via prompt or returning final JSON
            content = msg.content or ""
            parsed = _parse_review_result(content)
            if parsed and parsed.get("review_type") in ["POLICY_REVIEW", "OUTCOME_SUMMARY"]:
                final_text = content
                break

            # Check if text contains tool request like {"tool": "...", "args": ...}
            try:
                possible_tool = json.loads(content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
                if isinstance(possible_tool, dict) and "tool" in possible_tool:
                    fn_name = possible_tool["tool"]
                    args = possible_tool.get("args", {})
                    result = _dispatch_tool(fn_name, args, current_user, db)
                    ok = "error" not in result

                    tool_calls_log.append({
                        "step": step,
                        "tool": fn_name,
                        "args": args,
                        "ok": ok,
                        "result": result,
                    })
                    messages.append({"role": "assistant", "content": content})
                    messages.append({"role": "user", "content": f"Tool '{fn_name}' result: {json.dumps(result)}\nNow proceed or output final JSON."})
                    continue
            except Exception:
                pass

            # If plain text that isn't final review, remind model to output final JSON
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": "Please output the final review JSON matching the required schema."})

        else:
            raise AppException(
                status_code=503,
                code="LLM_UNAVAILABLE",
                message=f"AI review loop exceeded maximum of {MAX_ITERATIONS} iterations.",
            )

    except AppException:
        raise
    except Exception as exc:
        err_str = str(exc)
        logger.error("OpenRouter error during review: %s", err_str, exc_info=True)
        if "429" in err_str or "rate limit" in err_str.lower():
            raise AppException(
                status_code=503,
                code="LLM_RATE_LIMITED",
                message="OpenRouter rate limit reached. Please try again shortly.",
            )
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message=f"AI review failed: {err_str}",
        )

    result_data = _parse_review_result(final_text) if final_text else None
    if result_data is None:
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="AI review did not return a valid structured response.",
        )

    result_data["tool_calls"] = tool_calls_log
    result_data["model"] = model_name
    result_data["created_at"] = datetime.now(timezone.utc).isoformat()
    result_data.setdefault("review_type", "POLICY_REVIEW")
    result_data.setdefault("violations", [])
    result_data.setdefault("security_flags", [])

    ai_review = AIReview(
        claim_id=claim.id,
        requested_by_id=current_user.id,
        result_json=result_data,
    )
    db.add(ai_review)
    db.commit()
    db.refresh(ai_review)
    return ai_review


# ---------------------------------------------------------------------------
# Google Gemini Loop (Original)
# ---------------------------------------------------------------------------

def _run_review_gemini(
    claim: Claim,
    current_user: User,
    db: Session,
) -> AIReview:
    """Run the Gemini function-calling loop."""
    try:
        client = _get_gemini_client()
    except AppException:
        raise

    from google.genai import types

    tool_declarations = _make_tool_declarations()
    system_prompt = get_system_prompt()

    initial_user_message = (
        f"Please review expense claim with id={claim.id} ({claim.display_ref}) "
        f"according to company policy. Call the required tools to gather all necessary information "
        f"before returning your final JSON recommendation."
    )

    messages: List[types.Content] = [
        types.Content(role="user", parts=[types.Part(text=initial_user_message)])
    ]

    tool_calls_log: List[Dict[str, Any]] = []
    step = 0
    final_text: Optional[str] = None
    model_name = settings.GEMINI_MODEL

    try:
        for iteration in range(MAX_ITERATIONS):
            step += 1

            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=[tool_declarations],
                tool_config=types.ToolConfig(
                    function_calling_config=types.FunctionCallingConfig(mode="AUTO")
                ),
                temperature=0.0,
            )

            response = client.models.generate_content(
                model=model_name,
                contents=messages,
                config=config,
            )

            if not response.candidates:
                raise AppException(
                    status_code=503,
                    code="LLM_UNAVAILABLE",
                    message="Gemini returned an empty response.",
                )

            candidate = response.candidates[0]
            response_content = candidate.content

            fn_calls = [
                part.function_call
                for part in response_content.parts
                if part.function_call is not None
            ]

            text_parts = [part.text for part in response_content.parts if part.text]
            if text_parts and not fn_calls:
                final_text = "\n".join(text_parts)
                break

            if not fn_calls:
                break

            messages.append(response_content)

            tool_response_parts: List[types.Part] = []
            for fn_call in fn_calls:
                args = dict(fn_call.args) if fn_call.args else {}
                result = _dispatch_tool(fn_call.name, args, current_user, db)
                ok = "error" not in result

                tool_calls_log.append({
                    "step": step,
                    "tool": fn_call.name,
                    "args": args,
                    "ok": ok,
                    "result": result,
                })

                tool_response_parts.append(
                    types.Part.from_function_response(name=fn_call.name, response=result)
                )

            messages.append(
                types.Content(role="user", parts=tool_response_parts)
            )

        else:
            raise AppException(
                status_code=503,
                code="LLM_UNAVAILABLE",
                message=f"AI review loop exceeded the maximum of {MAX_ITERATIONS} iterations without a final answer.",
            )

    except AppException:
        raise
    except Exception as exc:
        err_str = str(exc)
        logger.error("Gemini API error during review: %s", err_str, exc_info=True)
        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str.upper():
            raise AppException(
                status_code=503,
                code="LLM_RATE_LIMITED",
                message="Gemini API rate limit reached. Please try again shortly.",
            )
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message=f"AI review failed: {err_str}",
        )

    result_data = None
    if final_text:
        result_data = _parse_review_result(final_text)

    if result_data is None:
        try:
            messages.append(
                types.Content(
                    role="user",
                    parts=[types.Part(text=(
                        "Your previous response was not valid JSON. "
                        "Return ONLY a valid JSON object matching the required schema — "
                        "no markdown, no prose."
                    ))],
                )
            )
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=[tool_declarations],
                temperature=0.0,
            )
            retry_response = client.models.generate_content(
                model=model_name,
                contents=messages,
                config=config,
            )
            retry_texts = [
                part.text
                for part in retry_response.candidates[0].content.parts
                if part.text
            ]
            if retry_texts:
                result_data = _parse_review_result("\n".join(retry_texts))
        except Exception:
            pass

    if result_data is None:
        raise AppException(
            status_code=503,
            code="LLM_UNAVAILABLE",
            message="AI review did not return a valid structured response after retry.",
        )

    result_data["tool_calls"] = tool_calls_log
    result_data["model"] = model_name
    result_data["created_at"] = datetime.now(timezone.utc).isoformat()
    result_data.setdefault("review_type", "POLICY_REVIEW")
    result_data.setdefault("violations", [])
    result_data.setdefault("security_flags", [])

    ai_review = AIReview(
        claim_id=claim.id,
        requested_by_id=current_user.id,
        result_json=result_data,
    )
    db.add(ai_review)
    db.commit()
    db.refresh(ai_review)
    return ai_review


# ---------------------------------------------------------------------------
# Main Router
# ---------------------------------------------------------------------------

def run_review(
    claim: Claim,
    current_user: User,
    db: Session,
) -> AIReview:
    """Run AI review for a claim using configured provider (OpenRouter or Gemini)."""
    # Short-circuit for non-SUBMITTED claims
    if claim.status != "SUBMITTED":
        result_data = _build_outcome_summary(claim)
        ai_review = AIReview(
            claim_id=claim.id,
            requested_by_id=current_user.id,
            result_json=result_data,
        )
        db.add(ai_review)
        db.commit()
        db.refresh(ai_review)
        return ai_review

    # Check for OpenRouter configuration
    if settings.OPENROUTER_API_KEY:
        return _run_review_openrouter(
            claim=claim,
            current_user=current_user,
            db=db,
            api_key=settings.OPENROUTER_API_KEY,
            model_name=settings.OPENROUTER_MODEL,
        )

    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.startswith("sk-or-"):
        model = settings.OPENROUTER_MODEL if "/" in settings.GEMINI_MODEL or settings.GEMINI_MODEL == "gemini-2.5-flash" else settings.GEMINI_MODEL
        return _run_review_openrouter(
            claim=claim,
            current_user=current_user,
            db=db,
            api_key=settings.GEMINI_API_KEY,
            model_name=model,
        )

    if "/" in settings.GEMINI_MODEL and (settings.GEMINI_API_KEY or settings.OPENROUTER_API_KEY):
        api_key = settings.OPENROUTER_API_KEY or settings.GEMINI_API_KEY
        return _run_review_openrouter(
            claim=claim,
            current_user=current_user,
            db=db,
            api_key=api_key,
            model_name=settings.GEMINI_MODEL,
        )

    # Default: Google Gemini SDK
    return _run_review_gemini(claim=claim, current_user=current_user, db=db)
