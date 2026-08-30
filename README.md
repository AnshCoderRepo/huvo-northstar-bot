# Northstar Homes – AI Sales Agent (Riya)

An AI‑driven conversational sales agent for the fictional **Northstar One** real‑estate project (Sector 79, Gurugram). The bot qualifies leads, handles objections, and books site visits—all powered by a single system prompt that works for both chat and voice interactions.

---

## 📦 Tech Stack
- **Backend**: FastAPI (Python)
- **Frontend**: Minimal static HTML/JS (no framework)
- **LLM**: OpenAI Chat Completion API (function/tool calling)
- **Prompt**: `app/prompt.py` – the core system prompt

---

## 🚀 Quick Start (Recruiter Friendly)
### Prerequisites
- **Python 3.10+** (we recommend using the bundled `pythoncore‑3.14‑64` on Windows)
- **OpenAI API key** – sign up at https://platform.openai.com and generate a key.

### Setup Steps
```bash
# 1. Clone the repo (you've already done this)
git clone https://github.com/AnshCoderRepo/huvo-northstar-bot.git
cd huvo-northstar-bot

# 2. Create a virtual environment (highly recommended)
python -m venv venv
# Windows activation
venv\Scripts\activate
# macOS / Linux activation
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and paste your OpenAI key:
# OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxx

# 5. Run the application
python run.py
```
Open **http://localhost:8000** in a browser. You’ll see a simple chat UI where you can talk to *Riya*.

---

## 📡 API Endpoints (for testing with curl / Postman)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/chat` | Send `{ "session_id": null, "message": "Hi" }` → agent reply |
| `POST` | `/api/end/{session_id}` | End a conversation and receive analytics JSON |
| `GET` | `/api/history/{session_id}` | Raw transcript for debugging |

---

## 🧪 Running the Provided Test Cases
```bash
python run_tests.py
```
The script walks through the test scenarios in `TEST_CASES.md` and prints a pass/fail summary.

---

## 🛠️ Project Structure
```
├─ app/                # FastAPI app and business logic
│   ├─ __init__.py
│   ├─ main.py         # FastAPI entry point
│   ├─ llm_client.py   # LLM wrapper, tool definitions, analytics
│   └─ prompt.py       # System prompt used by the model
├─ static/             # Front‑end HTML/JS (single page)
├─ requirements.txt    # Python dependencies (includes openai)
├─ .env.example        # Template for environment variables
├─ TEST_CASES.md       # Manual test scenarios
└─ run.py              # Convenience script to launch the server
```

---

## 📖 How It Works
1. **Prompt design** – `app/prompt.py` contains a giant system prompt that:
   - Handles English, Hindi, and Hinglish automatically.
   - Qualifies the lead (budget, configuration, timeline) one question at a time.
   - Uses structured **tools** (`book_site_visit`, `schedule_callback`, …) instead of free‑text actions, making downstream analytics reliable.
2. **Site‑visit booking** – simulated in code; any date containing the word *Saturday* is deliberately marked as fully booked to showcase failure handling.
3. **Analytics** – after a session ends, the transcript is re‑sent to the model with a JSON‑only extraction prompt (`ANALYTICS_PROMPT`). The resulting JSON is returned by `/api/end/`.

---

## ⚠️ Known Limitations
- In‑memory session store – restarting the server clears all conversations.
- No real calendar integration – booking is deterministic for demo purposes.
- No authentication or rate‑limiting – this is a proof‑of‑concept, not production‑ready.
- No automated test suite (pytest) – tests are manual, described in `TEST_CASES.md`.

---

## 🙋‍♀️ Want to Contribute?
Feel free to open issues or PRs. The repo is deliberately lightweight to focus on prompt engineering and tool‑calling mechanics.

---

## 🎉 Enjoy!
Drop a message to the bot, explore the conversation flow, and see the analytics JSON at the end of each session.
