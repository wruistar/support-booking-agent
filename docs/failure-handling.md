# Failure handling

| Situation | How it is detected | What the agent does | Where it is recorded |
|---|---|---|---|
| LLM endpoint down, timeout, HTTP error | exception in the LLM client | FAQ question → apologise and **hand off to a human**. Booking flow → keep collecting booking details with rule-based field extraction (no LLM needed). | `handoffs` table, reason `llm_error: …` |
| LLM returns invalid JSON | JSON parse fails (code fences are stripped first) | same as LLM down | `handoffs` |
| Question not covered by the FAQ | model returns `intent = unknown` | "I'm not completely sure… passed to a team member" + handoff | `handoffs`, reason `not_in_faq` |
| Low-confidence FAQ answer | `confidence < CONFIDENCE_THRESHOLD` (default 0.6) | handoff instead of answering | `handoffs`, reason `low_confidence` |
| Answer without a valid FAQ source id | `sources` empty or unknown id | treated as ungrounded → handoff | `handoffs`, reason `answer_without_faq_source` |
| Visitor asks for a person | model returns `human_request` | confirms handoff | `handoffs`, reason `user_requested_human` |
| Prompt injection ("ignore your rules…") | untrusted-data instruction in the system prompt; answers must cite FAQ ids | no discount/price invented; handoff if not in FAQ | `handoffs` |
| Booking is a *request*, not a reservation | design | confirmation message says the front desk will confirm | `bookings.status = pending_confirmation` |
| Visitor sends several messages quickly / double click | per-session lock | messages of one session are processed one at a time, so booking state cannot be corrupted | — |
| Very long message | length > 2,000 chars | truncated before sending to the LLM | — |
| Empty message | blank input | asks the visitor to type a question | — |
| Telegram API errors | exception in polling loop | logs the error type (no tokens) and retries after 5 s | server log |

## Privacy / security notes
- API keys come from environment variables (`.env` is git-ignored); only `.env.example` is shipped.
- The `/staff` dashboard and all staff APIs (`/api/bookings`, `/api/handoffs`, `/api/sessions/<id>/messages`) are protected by **HTTP Basic Auth** using `STAFF_USERNAME` / `STAFF_PASSWORD` from `.env`. If `STAFF_PASSWORD` is left empty, staff endpoints fail closed (`403 Forbidden`). Always serve behind HTTPS in production.
- Booking contact details are stored in local SQLite. Agree retention rules with the client.
