# run_tests.py
"""Utility to run the test cases defined in TEST_CASES.md against the
running Northstar Homes AI Sales Agent API.

Usage:
    1. Start the server (if not already running):
            python run.py
    2. Run this script:
            python run_tests.py

The script parses TEST_CASES.md, extracts each test case's input, sends a
POST request to `/api/chat`, prints the reply and any tool events, and appends
the actual output back into the markdown file under the "Actual output" line.

For multi‑turn scenarios (e.g., booking flows) the script follows the
provided sequence of inputs.
"""

import re
import json
import sys
import time
from pathlib import Path
import requests

BASE_URL = "http://localhost:8000"
TEST_CASES_FILE = Path(__file__).with_name("TEST_CASES.md")

# Regex patterns
SECTION_RE = re.compile(r"^##\s+(\d+\.\s+.+?)$", re.MULTILINE)
INPUT_RE = re.compile(r"\*\*Input\*\*:?(?:\s*\n)?(?:\`\`\`(?:\w+)?\n)?(.+?)(?:\n\`\`\`|$)", re.DOTALL)
MULTI_TURN_RE = re.compile(r"Input \(multi-turn\):\s*(.+?)\n\*\*Expected", re.DOTALL)

def parse_test_cases(md_text: str):
    cases = []
    # Split by the header lines (## 1., ## 2., ...)
    parts = SECTION_RE.split(md_text)
    # parts[0] is text before first header, then pairs of (title, body)
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        body = parts[i+1]
        # Determine if multi‑turn (looks for a numbered list under Input)
        multi = False
        inputs = []
        m_multi = MULTI_TURN_RE.search(body)
        if m_multi:
            multi = True
            # Extract each numbered line (1. "text")
            lines = re.findall(r"\d+\.\s*\"([^\"]+)\"", m_multi.group(1))
            inputs = lines
        else:
            m_input = INPUT_RE.search(body)
            if m_input:
                raw = m_input.group(1).strip()
                raw = raw.strip('"')
                inputs = [raw]
        cases.append({"title": title, "inputs": inputs, "multi": multi, "body": body, "start_idx": md_text.find(title)})
    return cases

def send_chat(message: str, session_id: str | None = None):
    payload = {"session_id": session_id, "message": message}
    resp = requests.post(f"{BASE_URL}/api/chat", json=payload)
    resp.raise_for_status()
    return resp.json()

def run_cases():
    md = TEST_CASES_FILE.read_text(encoding="utf-8")
    cases = parse_test_cases(md)
    updated_md = md
    offset = 0
    for case in cases:
        print(f"Running {case['title']}")
        session_id = None
        replies = []
        for msg in case["inputs"]:
            time.sleep(4.0)
            result = send_chat(msg, session_id)
            session_id = result.get("session_id")
            replies.append(result.get("reply"))
        actual_text = "\n---\n**Actual output:**\n" + "\n".join([f"**User:** {u}\n**Assistant:** {r}" for u, r in zip(case["inputs"], replies)])
        placeholder = "**Actual output:** _(paste real run here)_"
        idx = updated_md.find(placeholder, case["start_idx"] + offset)
        if idx != -1:
            updated_md = updated_md[:idx] + actual_text + updated_md[idx + len(placeholder):]
            offset += len(actual_text) - len(placeholder)
        else:
            # Append after the section title if placeholder missing
            insert_pos = updated_md.find(case["title"], case["start_idx"] + offset) + len(case["title"]) + 1
            updated_md = updated_md[:insert_pos] + actual_text + "\n" + updated_md[insert_pos:]
        print("Done.")
    TEST_CASES_FILE.write_text(updated_md, encoding="utf-8")
    print("All cases executed and TEST_CASES.md updated.")

if __name__ == "__main__":
    try:
        run_cases()
    except Exception as e:
        print("Error while running tests:", e, file=sys.stderr)
        sys.exit(1)
