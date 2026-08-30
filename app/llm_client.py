"""
Wrapper around the OpenAI Chat Completions API with function/tool calling.
Tools let the model take structured actions (book a visit, escalate, opt-out,
schedule a callback, end the conversation) instead of just free-texting them,
which makes agent behaviour auditable and analytics extraction reliable.
"""
import os
import json
import random
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

from app.prompt import SYSTEM_PROMPT

def get_client_and_model():
    load_dotenv(override=True)
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL") or None
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=api_key, base_url=base_url)
    return client, model

# ---------------------------------------------------------------------------
# Simulated booking backend
# ---------------------------------------------------------------------------
# To make "booking failure" behaviour reproducible for grading/demo purposes,
# any requested slot that falls on a Saturday is deterministically "fully
# booked". Everything else succeeds. This is intentionally simple and is
# documented in the README as a known simplification.
FULLY_BOOKED_DAYS = {"saturday"}


def simulate_book_site_visit(date: str, time_slot: str, configuration: str) -> dict:
    day = (date or "").strip().lower()
    if any(d in day for d in FULLY_BOOKED_DAYS):
        return {
            "status": "failed",
            "reason": f"No slots available on {date}. All slots are fully booked that day.",
        }
    return {
        "status": "booked",
        "confirmation_id": f"NS-{random.randint(10000, 99999)}",
        "date": date,
        "time_slot": time_slot,
        "configuration": configuration,
    }


# ---------------------------------------------------------------------------
# Tool schema exposed to the model
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "book_site_visit",
            "description": (
                "Attempt to book a site visit for the customer once they have "
                "agreed on a configuration, date, and time."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Requested date or day, as given by the customer"},
                    "time_slot": {"type": "string", "description": "Requested time, as given by the customer"},
                    "configuration": {"type": "string", "description": "2 BHK or 3 BHK"},
                },
                "required": ["date", "time_slot", "configuration"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "schedule_callback",
            "description": "Log a request to contact the customer later instead of continuing now.",
            "parameters": {
                "type": "object",
                "properties": {
                    "preferred_time": {"type": "string", "description": "When the customer wants to be contacted, if given"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Flag this conversation for hand-off to a human Northstar Homes sales executive.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Why escalation is needed"},
                },
                "required": ["reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "opt_out",
            "description": "Mark the customer as do-not-contact because they asked to stop being contacted.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "end_conversation",
            "description": "Call this once the conversation has reached a natural, polite close.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def run_tool(name: str, args: dict) -> dict:
    if name == "book_site_visit":
        return simulate_book_site_visit(
            args.get("date", ""), args.get("time_slot", ""), args.get("configuration", "")
        )
    if name == "schedule_callback":
        return {"status": "callback_scheduled", "preferred_time": args.get("preferred_time", "unspecified")}
    if name == "escalate_to_human":
        return {"status": "escalated", "reason": args.get("reason", "")}
    if name == "opt_out":
        return {"status": "opted_out"}
    if name == "end_conversation":
        return {"status": "conversation_ended"}
    return {"status": "unknown_tool"}


def get_agent_reply(history: list[dict]) -> dict:
    """
    history: list of {"role": "user"/"assistant", "content": str}
    Returns: {"reply": str, "events": [ {tool, args, result}, ... ]}
    """
    client, model = get_client_and_model()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    events = []
    for _ in range(4):  # allow a couple of tool round-trips
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            temperature=0.4,
        )
        msg = resp.choices[0].message

        if msg.tool_calls:
            messages.append(
                {"role": "assistant", "content": msg.content or "", "tool_calls": msg.tool_calls}
            )
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments or "{}")
                result = run_tool(tc.function.name, args)
                events.append({"tool": tc.function.name, "args": args, "result": result})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    }
                )
            continue  # let the model produce a final natural-language reply

        return {"reply": msg.content or "", "events": events}

    return {"reply": "Sorry, let me get a human colleague to help you with this.", "events": events}


ANALYTICS_PROMPT = """
You will be given a full transcript of a conversation between an AI sales
agent (Riya) and a customer regarding Project Northstar One. Extract analytics
as STRICT JSON only, no markdown, no commentary, matching exactly this shape:

{
  "configuration_interest": "2 BHK" | "3 BHK" | "undecided" | "not discussed",
  "budget_mentioned": "<string or null>",
  "timeline": "immediate" | "3-6 months" | "just exploring" | "not discussed",
  "purpose": "self-use" | "investment" | "not discussed",
  "preferred_language": "English" | "Hindi" | "Hinglish",
  "interest_level": "hot" | "warm" | "cold",
  "objections_raised": ["<string>", ...],
  "site_visit_status": "booked" | "failed" | "not_requested" | "declined",
  "follow_up_required": true | false,
  "follow_up_reason": "<string or null>",
  "do_not_contact": true | false,
  "escalated_to_human": true | false,
  "summary": "<one or two sentence summary>"
}

Only use information present in the transcript. If something wasn't discussed,
use the "not discussed" / null / false values as appropriate. Output JSON only.
"""


def generate_analytics(history: list[dict]) -> dict:
    client, model = get_client_and_model()
    transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history if m.get("content"))
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": ANALYTICS_PROMPT},
            {"role": "user", "content": transcript},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(resp.choices[0].message.content)
    except Exception:
        return {"error": "could not parse analytics", "raw": resp.choices[0].message.content}
