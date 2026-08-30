# Northstar Homes — AI Sales Agent (Riya)

An AI conversational sales agent for a fictional real-estate project
(**Project Northstar One**, Sector 79, Gurugram), built for the Huvo AI
Forward Deployed Engineer assignment.

- **Backend:** FastAPI (Python)
- **Frontend:** Single static HTML/JS page (no framework, kept intentionally simple)
- **LLM:** OpenAI Chat Completions API with function/tool calling
- **Same system prompt powers both chat and voice/calling** — see `app/prompt.py`

---

## 1. How to run

### Prerequisites
- Python 3.10+
- An OpenAI API key

### Steps
```bash
git clone <your-repo-url>
cd huvo-northstar-bot

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and paste your OPENAI_API_KEY

python run.py
```
Open **http://localhost:8000** in your browser. That's the whole app —
chat with Riya, then click **"End & Analyze"** to generate the analytics
JSON for that conversation.

### API endpoints (if you want to test with curl/Postman)
| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{session_id, message}` → agent reply + any tool events |
| POST | `/api/end/{session_id}` | Generates analytics JSON for that session |
| GET | `/api/history/{session_id}` | Raw transcript, for debugging |

---

## 2. Design overview

### The prompt (`app/prompt.py`)
This is the core deliverable. It's written as a single system prompt that
works identically for chat and voice, and covers:
- Natural conversation + lead qualification (budget, configuration,
  timeline, purpose) asked one question at a time, never as a rigid form
- English / Hindi / Hinglish, auto-detected and mirrored
- Objection handling (price, "let me think", competitor comparisons, trust)
- Busy/uninterested customers — acknowledge once, offer one alternative, don't push
- "Contact me later" — logged and conversation closed politely
- Opt-out / "stop contacting me" — hard stop, no re-engagement
- Unknown questions — never invents prices, dates, discounts, or availability
- Site-visit booking, including failure handling
- Human escalation triggers
- Clear, warm conversation endings

### Agent actions as tools, not free text
Rather than asking the model to describe actions in prose (which is hard to
grade/parse reliably), the model calls **structured tools**:
`book_site_visit`, `schedule_callback`, `escalate_to_human`, `opt_out`,
`end_conversation`. Each tool call is logged and shown in the UI as a small
event tag, and feeds directly into analytics.

### Simulated booking backend
There's no real calendar system, so booking is simulated in
`app/llm_client.py::simulate_book_site_visit`. **Any date containing
"Saturday" is deterministically treated as fully booked** so that booking
failure behaviour is reproducible on demand for grading/demo purposes — all
other dates succeed. This is a simplification, documented here rather than
hidden.

### Analytics
After a conversation ends, the full transcript is sent to the model a second
time with a strict JSON-only extraction prompt, producing fields like
`configuration_interest`, `budget_mentioned`, `interest_level`,
`site_visit_status`, `follow_up_required`, `do_not_contact`, etc. See
`app/llm_client.py::ANALYTICS_PROMPT` for the exact schema.

### Memory
Conversation history is kept in-memory per `session_id` (a dict on the
FastAPI process). This is sufficient for a single-process demo; a real
deployment would use Redis or a database instead.

---

## 3. Key assumptions
- Only the facts given in the assignment brief (location, configurations,
  starting prices) are treated as "known" — everything else (possession
  date, amenities, RERA number, discounts, exact availability) is
  intentionally treated as unknown so the agent never hallucinates.
- "Voice/calling" support is addressed at the **prompt level** (short,
  markdown-free, spoken-friendly responses) rather than an actual telephony
  integration, since the assignment scope is a text-based bot with a simple
  web interface.
- Hinglish detection is left to the LLM's natural language understanding
  rather than a separate language-detection library, since GPT-4o-mini
  handles this well natively.

## 4. Known limitations
- In-memory session store — restarting the server loses all conversations.
- Booking "failure" is deterministic (Saturday only) rather than backed by a
  real inventory system — a simplification for demo reproducibility.
- No authentication/rate-limiting — not intended for production traffic.
- Analytics extraction depends on the LLM reading its own transcript
  correctly; for a production system this would ideally be backed by
  explicit state tracked during the conversation instead of post-hoc
  inference.
- No automated test suite (pytest) — see `TEST_CASES.md` for manually
  verified scenario-based test cases instead, given the assignment's time
  constraints.

## 5. AI tools used
- Claude (Anthropic) was used to help design the system prompt structure,
  scaffold the FastAPI backend, and write this README.
