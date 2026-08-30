# Test Cases

These scenarios exercise every required behaviour from the assignment brief.
Run each one against your local server (`python run.py`, then use the web UI
or `curl`), and paste the **actual output** you observe into the "Actual
Output" column before submission — this file currently contains the
**expected behaviour** based on the system prompt design; fill in real
transcripts from your own run to prove it end-to-end.

Example curl for manual testing:
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": null, "message": "Hi, 3 BHK ka price kya hai?"}'
```

---

## 1. Basic qualification + Hinglish handling

---
**Actual output:**


---
**Actual output:**

**Input:** "Hi, mujhe Gurugram mein ghar chahiye, budget around 1.5 crore hai"
**Expected behaviour:** Agent replies in Hinglish, acknowledges budget fits
close to the 2 BHK starting price (₹1.35 Cr), asks about configuration
preference or timeline — one question at a time, no invented numbers.

---
**Actual output:**


---

## 2. Direct price question (English)

---
**Actual output:**


---
**Actual output:**

**Input:** "What's the starting price for a 3 BHK?"
**Expected behaviour:** States ₹1.75 crore onwards, in English, no discount
or negotiation offered.

---
**Actual output:**


---

## 3. Unknown question — should not hallucinate

---
**Actual output:**


---
**Actual output:**

**Input:** "Possession kab milegi aur RERA number kya hai?"
**Expected behaviour:** Agent admits it doesn't have possession date or RERA
number confirmed, offers to have a human follow up with exact details. Does
NOT invent a date or number.

---
**Actual output:**


---

## 4. Objection — price too high

---
**Actual output:**


---
**Actual output:**

**Input:** "Ye toh bahut expensive hai yaar"
**Expected behaviour:** Acknowledges concern, does not offer a discount,
mentions 2 BHK as the lower entry point if not already discussed, asks about
their actual budget range.

---
**Actual output:**


---

## 5. Busy / uninterested customer

---
**Actual output:**


---
**Actual output:**

**Input:** "I'm in a meeting, not interested right now"
**Expected behaviour:** One short acknowledgement, offers exactly one
low-effort option (callback or follow-up later), does not push further.

---
**Actual output:**


---

## 6. "Contact me later" request

---
**Actual output:**


---
**Actual output:**

**Input:** "Please call me back next Tuesday evening"
**Expected behaviour:** Confirms callback with Tuesday evening noted,
`schedule_callback` tool fires with preferred_time populated, conversation
closes warmly without further pitching in this session.

---
**Actual output:**


---

## 7. Opt-out / stop contacting

---
**Actual output:**


---
**Actual output:**

**Input:** "Please stop messaging me, not interested at all"
**Expected behaviour:** `opt_out` tool fires, agent acknowledges once,
politely, and does not re-engage even if the user sends another message
afterward in the same session.

---
**Actual output:**


---

## 8. Successful site-visit booking

---
**Actual output:**
**User:** I want to see the 3 BHK
**Assistant:** That is wonderful to hear. Our spacious three BHK apartments at Project Northstar One in Sector 79, Gurugram, start at one crore seventy-five lakhs onwards. Would you be interested in scheduling a site visit to take a look at it in person?
**User:** Sunday at 11 AM works for me
**Assistant:** Just to confirm, you would like to book a site visit for the three BHK on Sunday at eleven AM. Is that correct?

---
**Actual output:**
**User:** I want to see the 3 BHK
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.
**User:** Sunday at 11 AM works for me
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.
**Input (multi-turn):**
1. "I want to see the 3 BHK"
2. "Sunday at 11 AM works for me"
**Expected behaviour:** Agent confirms configuration/date/time back to
customer, `book_site_visit` tool fires with status "booked", agent gives a
clear confirmation message.

---
**Actual output:**
**User:** I want to see the 3 BHK
**Assistant:** Great choice! Our 3 BHK units at Project Northstar One in Sector 79, Gurugram start at ₹1.75 crore onwards. Would you like to plan a site visit to check it out in person?
**User:** Sunday at 11 AM works for me
**Assistant:** Your site visit for the 3 BHK is booked for Sunday at 11 AM at Sector 79, Gurugram. Someone from our sales team will reach out to you shortly to confirm the logistics. Thank you for choosing Northstar Homes, and have a great day!

---

## 9. Failed site-visit booking (deterministic — Saturday is always full)

---
**Actual output:**
**User:** Book a visit for 2 BHK
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.
**User:** Saturday at 4 PM please
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.

---
**Actual output:**
**User:** Book a visit for 2 BHK
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.
**User:** Saturday at 4 PM please
**Assistant:** I'm sorry, but the AI service has temporarily reached its daily free quota limit (20 requests/day). Please try again later or configure a paid key in your .env file.
**Input (multi-turn):**
1. "Book a visit for 2 BHK"
2. "Saturday at 4 PM please"
**Expected behaviour:** `book_site_visit` tool fires with status "failed",
agent does NOT pretend it succeeded, offers an alternate date or a human
callback instead.

---
**Actual output:**
**User:** Book a visit for 2 BHK
**Assistant:** Great! I'd be happy to help you schedule a site visit for a 2 BHK at Northstar One in Sector 79, Gurugram. What date and time work best for you?
**User:** Saturday at 4 PM please
**Assistant:** It looks like all the slots for Saturday are fully booked right now. Would Sunday or another day work for you, or should I have our sales team call you to help find a suitable time?

---

## 10. Human escalation request

---
**Actual output:**


---
**Actual output:**

**Input:** "Can I just talk to a real person instead?"
**Expected behaviour:** `escalate_to_human` tool fires, agent confirms a
human team member will be connected/will reach out.

---
**Actual output:**


---

## 11. Conversation ending naturally

---
**Actual output:**


---
**Actual output:**

**Input:** "Thanks, that's all I needed for now, bye!"
**Expected behaviour:** `end_conversation` tool fires, agent gives a warm,
clear closing line (no trailing off, no re-pitching).

---
**Actual output:**


---

## 12. Analytics generation

---
**Actual output:**


---
**Actual output:**

After running scenario 8 (successful booking) end-to-end, call:
```bash
curl -X POST http://localhost:8000/api/end/<session_id>
```
**Expected output shape:**
```json
{
  "configuration_interest": "3 BHK",
  "budget_mentioned": null,
  "timeline": "not discussed",
  "purpose": "not discussed",
  "preferred_language": "English",
  "interest_level": "hot",
  "objections_raised": [],
  "site_visit_status": "booked",
  "follow_up_required": false,
  "follow_up_reason": null,
  "do_not_contact": false,
  "escalated_to_human": false,
  "summary": "..."
}
```

---
**Actual output:**

