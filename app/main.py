from dotenv import load_dotenv
load_dotenv()

import uuid
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.llm_client import get_agent_reply, generate_analytics

app = FastAPI(title="Northstar Homes AI Sales Agent")

# In-memory session store. Simple by design — fine for this assignment's
# scope (single-process demo). Would move to Redis/DB for production.
SESSIONS: dict[str, list[dict]] = {}
SESSION_EVENTS: dict[str, list[dict]] = {}


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    events: list[dict]


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    history = SESSIONS.setdefault(session_id, [])
    events = SESSION_EVENTS.setdefault(session_id, [])

    history.append({"role": "user", "content": req.message})
    result = get_agent_reply(history)
    history.append({"role": "assistant", "content": result["reply"]})
    events.extend(result["events"])

    return ChatResponse(session_id=session_id, reply=result["reply"], events=result["events"])


@app.post("/api/end/{session_id}")
def end_conversation(session_id: str):
    history = SESSIONS.get(session_id, [])
    if not history:
        return {"error": "session not found"}
    analytics = generate_analytics(history)
    analytics["tool_events"] = SESSION_EVENTS.get(session_id, [])
    return analytics


@app.get("/api/history/{session_id}")
def get_history(session_id: str):
    return {"history": SESSIONS.get(session_id, [])}


# ---------------------------------------------------------------------------
# Static frontend
# ---------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse("static/index.html")
