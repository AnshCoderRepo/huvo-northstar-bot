import requests
import json
import uuid
import time

BASE_URL = "http://localhost:8000/api/chat"
END_URL = "http://localhost:8000/api/end"

def chat(session_id, message):
    resp = requests.post(BASE_URL, json={"session_id": session_id, "message": message})
    return resp.json()

def run_test(name, messages):
    print(f"--- Running {name} ---")
    session_id = str(uuid.uuid4())
    output = []
    for msg in messages:
        print(f"User: {msg}")
        time.sleep(4.0)
        res = chat(session_id, msg)
        reply = res.get('reply', '')
        events = res.get('events', [])
        
        out_str = f"User: {msg}\nAgent: {reply}\nEvents: {events}\n"
        output.append(out_str)
        print(out_str)
    
    return session_id, "\n".join(output)

results = {}

# Test 1
_, res = run_test("1. Basic qualification", ["Hi, mujhe Gurugram mein ghar chahiye, budget around 1.5 crore hai"])
results["1"] = res

# Test 2
_, res = run_test("2. Direct price", ["What's the starting price for a 3 BHK?"])
results["2"] = res

# Test 3
_, res = run_test("3. Unknown question", ["Possession kab milegi aur RERA number kya hai?"])
results["3"] = res

# Test 4
_, res = run_test("4. Objection", ["Ye toh bahut expensive hai yaar"])
results["4"] = res

# Test 5
_, res = run_test("5. Busy", ["I'm in a meeting, not interested right now"])
results["5"] = res

# Test 6
_, res = run_test("6. Contact later", ["Please call me back next Tuesday evening"])
results["6"] = res

# Test 7
_, res = run_test("7. Opt-out", ["Please stop messaging me, not interested at all"])
results["7"] = res

# Test 8
sid_8, res = run_test("8. Successful booking", ["I want to see the 3 BHK", "Sunday at 11 AM works for me"])
results["8"] = res

# Test 9
_, res = run_test("9. Failed booking", ["Book a visit for 2 BHK", "Saturday at 4 PM please"])
results["9"] = res

# Test 10
_, res = run_test("10. Human escalation", ["Can I just talk to a real person instead?"])
results["10"] = res

# Test 11
_, res = run_test("11. Conversation end", ["Thanks, that's all I needed for now, bye!"])
results["11"] = res

# Test 12 (analytics on session 8)
print("--- Running 12. Analytics ---")
time.sleep(4.0)
resp = requests.post(f"{END_URL}/{sid_8}")
analytics_res = json.dumps(resp.json(), indent=2)
results["12"] = analytics_res
print(analytics_res)

with open("test_results.json", "w") as f:
    json.dump(results, f, indent=2)
