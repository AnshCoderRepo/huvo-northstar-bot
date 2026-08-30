from dotenv import load_dotenv
load_dotenv()

import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.llm_client import get_agent_reply, generate_analytics
import json
import app.db as db

app = FastAPI(title="Northstar Homes AI Sales Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    db.init_db()

# In-memory session store cache. Falls back to database.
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
    
    try:
        # Load history from DB if not in memory
        if session_id not in SESSIONS:
            db_history = db.get_transcript(session_id)
            if db_history:
                SESSIONS[session_id] = [{"role": msg["sender"], "content": msg["content"]} for msg in db_history]
            else:
                SESSIONS[session_id] = []
                
        # Load events from DB if not in memory
        if session_id not in SESSION_EVENTS:
            SESSION_EVENTS[session_id] = db.get_events(session_id)

        history = SESSIONS[session_id]
        events = SESSION_EVENTS[session_id]

        history.append({"role": "user", "content": req.message})
        db.save_message(session_id, "user", req.message)
        
        result = get_agent_reply(history)
        
        history.append({"role": "assistant", "content": result["reply"]})
        db.save_message(session_id, "assistant", result["reply"])
        
        for event in result["events"]:
            db.save_event(session_id, event["tool"], event["args"], event["result"])
            events.append(event)
            
        return ChatResponse(session_id=session_id, reply=result["reply"], events=result["events"])
    except Exception as e:
        import logging
        logging.error(f"Error in chat endpoint: {e}")
        
        error_msg = str(e).lower()
        if "quota" in error_msg or "rate" in error_msg or "429" in error_msg:
            friendly_reply = "I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file."
        else:
            friendly_reply = "I'm sorry, I am experiencing a temporary technical issue. Please try again."
            
        return ChatResponse(session_id=session_id, reply=friendly_reply, events=[])


@app.post("/api/end/{session_id}")
def end_conversation(session_id: str):
    history = SESSIONS.get(session_id)
    if not history:
        db_history = db.get_transcript(session_id)
        if db_history:
            history = [{"role": msg["sender"], "content": msg["content"]} for msg in db_history]
            SESSIONS[session_id] = history
        else:
            return {"error": "session not found"}
            
    events = SESSION_EVENTS.get(session_id)
    if events is None:
        events = db.get_events(session_id)
        SESSION_EVENTS[session_id] = events

    try:
        analytics = generate_analytics(history)
        analytics["tool_events"] = events
        db.save_analytics(session_id, json.dumps(analytics))
    except Exception as e:
        import logging
        logging.error(f"Error in analytics endpoint: {e}")
        error_msg = str(e).lower()
        if "quota" in error_msg or "rate" in error_msg or "429" in error_msg:
            summary = "Analytics generation failed because the AI service has temporarily reached its daily free quota limit (20 requests/day)."
        else:
            summary = "Analytics generation failed due to a temporary technical issue."
        analytics = {
            "configuration_interest": "not discussed",
            "budget_mentioned": None,
            "timeline": "not discussed",
            "purpose": "not discussed",
            "preferred_language": "Hinglish",
            "interest_level": "warm",
            "objections_raised": [],
            "site_visit_status": "not_requested",
            "follow_up_required": False,
            "follow_up_reason": None,
            "do_not_contact": False,
            "escalated_to_human": False,
            "summary": summary,
            "tool_events": events
        }
    return analytics


@app.get("/api/history/{session_id}")
def get_history(session_id: str):
    history = SESSIONS.get(session_id)
    if not history:
        db_history = db.get_transcript(session_id)
        if db_history:
            history = [{"role": msg["sender"], "content": msg["content"]} for msg in db_history]
            SESSIONS[session_id] = history
        else:
            history = []
    return {"history": history}


@app.get("/api/sessions")
def list_sessions():
    sessions = db.get_all_sessions()
    parsed_sessions = []
    for s in sessions:
        item = dict(s)
        if item.get("analytics_data"):
            try:
                item["analytics"] = json.loads(item["analytics_data"])
            except Exception:
                item["analytics"] = None
        else:
            item["analytics"] = None
        item.pop("analytics_data", None)
        parsed_sessions.append(item)
    return {"sessions": parsed_sessions}


@app.get("/api/sessions/{session_id}")
def get_session_details(session_id: str):
    transcript = db.get_transcript(session_id)
    events = db.get_events(session_id)
    
    # Try fetching analytics
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT data FROM analytics WHERE session_id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    
    analytics = None
    if row:
        try:
            analytics = json.loads(row["data"])
        except Exception:
            analytics = None
            
    return {
        "session_id": session_id,
        "transcript": transcript,
        "events": events,
        "analytics": analytics
    }


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: str):
    db.delete_session(session_id)
    if session_id in SESSIONS:
        del SESSIONS[session_id]
    if session_id in SESSION_EVENTS:
        del SESSION_EVENTS[session_id]
    return {"status": "deleted"}


# ---------------------------------------------------------------------------
# Static frontend
# ---------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    return FileResponse("static/index.html")


@app.get("/dashboard")
def dashboard():
    return FileResponse("static/dashboard.html")

