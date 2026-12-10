# Support & Booking Agent (Web Chat + Telegram + Staff Ops)

**A 24/7 AI receptionist for clinics and local service businesses that answers strictly from your verified FAQ, guides appointment requests step-by-step, and escalates uncertain questions to human staff—with zero external Python dependencies.**

https://github.com/user-attachments/assets/00d0736d-e22c-48e1-86be-7e26b2ed1057

![Architecture](docs/architecture.png)

| Capability | Implementation |
|---|---|
| **Channels** | Embeddable **Web Chat Widget** (`GET /`) + optional **Telegram Bot** (background long polling) |
| **Operations UI** | Password-protected **Staff Operations Dashboard** (`GET /staff`, HTTP Basic Auth via `STAFF_PASSWORD`) with Confirm/Cancel booking, Resolve handoff & full Conversation Transcripts |
| **Stack** | **Python 3.10+ standard library only** (`http.server`, `sqlite3`, `urllib`, `threading`) — zero `pip install` |
| **LLM Support** | Any OpenAI-compatible `/chat/completions` API, plus a built-in deterministic offline mock for instant demos |
| **Demo Scenario** | Fictional dental clinic (*Bright Smile Dental Clinic*, 11 structured FAQ sections in `data/faq.md`) |

---

## Why Small Businesses Need Guardrailed Support Agents

Generic chatbots hurt small businesses by inventing discounts, hallucinating insurance coverage, or dropping leads mid-conversation. This agent is engineered around **three strict reliability rules**:

1. **Mandatory FAQ Source Grounding**: Every FAQ answer must cite a valid section ID from `data/faq.md` **and** exceed the confidence threshold (`0.60`). If the model hallucinates an answer without a verified source ID, the router intercepts it and triggers a human handoff automatically.
2. **Structured 4-Step Booking Intake**: Collects *Full Name → Phone/Email → Service → Preferred Time*, handles mid-booking side questions gracefully, allows visitors to type `cancel` anytime, and stores requests as `pending_confirmation` so front-desk staff stay in control.
3. **Resilient Failure Handling**: If the upstream LLM goes down mid-booking, rule-based field extraction keeps collecting the appointment cleanly instead of dropping the visitor; FAQ questions degrade safely to a human handoff ticket. (Full matrix in [`docs/failure-handling.md`](docs/failure-handling.md).)

---

## Quick Start (Zero Dependencies, Runs in 10 Seconds)

```bash
cp .env.example .env          # set STAFF_PASSWORD=<your-strong-password> to enable /staff
python3 app/server.py --seed-demo

# Open in browser:
#   http://127.0.0.1:8080/       Clinic portal + Web Chat + Guardrail Inspector (public)
#   http://127.0.0.1:8080/staff  Staff Operations Dashboard (requires STAFF_USERNAME / STAFF_PASSWORD)
```

> **Security default (fail-closed)**: All staff routes (`/staff`, `/api/bookings*`, `/api/handoffs*`, `/api/sessions/<id>/messages`) require HTTP Basic Auth configured via `STAFF_USERNAME` and `STAFF_PASSWORD` in `.env`. If `STAFF_PASSWORD` is left empty, those endpoints return `403 Forbidden`. Always serve behind HTTPS in production.

### Connect a Real OpenAI-Compatible LLM

Edit `.env`:

```ini
LLM_MODE=openai
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=your-key-here
```

### Enable Telegram (Optional)

1. Create a bot with `@BotFather` and paste the token into `.env` as `TELEGRAM_BOT_TOKEN=...`.
2. Restart `python3 app/server.py`. The Telegram poller runs automatically in a background thread and shares the exact same `SupportBookingAgent.handle()` state machine and SQLite database as the web widget.

---

## Product Tour & Screenshots

### 1. Live Web Chat + Real-Time Guardrail Inspector
Visitors get instant FAQ answers with clickable source badges and smooth booking intake, while the left-hand **Live Agent Guardrail Inspector** exposes real-time intent routing, confidence score, and verified FAQ citations.

![Web Chat Booking Flow](screenshots/webchat-2-booking.png)

### 2. Staff Operations Dashboard & Conversation Transcripts
Front-desk staff monitor live KPIs, confirm or cancel appointment requests with one click, resolve human handoff tickets, and open the full conversation transcript drawer for context.

![Staff Operations Dashboard](screenshots/staff-dashboard.png)

- **Demo Walkthrough Video (1080p, offline mock mode)**: [`media/demo-support-booking.mp4`](media/demo-support-booking.mp4)
- **FAQ Grounding View**: [`screenshots/webchat-1-faq.png`](screenshots/webchat-1-faq.png)
- **Out-of-Scope Handoff View**: [`screenshots/webchat-3-handoff.png`](screenshots/webchat-3-handoff.png)
- **Staff Transcript Drawer**: [`screenshots/staff-transcript-drawer.png`](screenshots/staff-transcript-drawer.png)

---

## HTTP API Reference

| Endpoint | Purpose |
|---|---|
| `POST /api/chat` | Send `{"session_id": "web-123", "message": "What are your opening hours?"}` → returns reply, intent, confidence, cited `sources`, `booking_id`, and `handoff` flag |
| `GET /api/bookings` / `POST /api/bookings/<id>/status` | *(Basic Auth)* List booking requests or update status (`confirmed`, `cancelled`) |
| `GET /api/handoffs` / `POST /api/handoffs/<id>/status` | *(Basic Auth)* List escalations or mark `resolved` |
| `GET /api/sessions/<id>/messages` | *(Basic Auth)* Retrieve complete message history with guardrail metadata |
| `GET /healthz` | Service health check (LLM engine + loaded FAQ section count) |

---

## Automated Verification (14/14 Passing)

```bash
python3 tests/test_agent.py
```

Covers: verified FAQ citation, end-to-end booking + staff confirmation, mid-booking cancellation, out-of-scope escalation, prompt-injection refusal, explicit human request, LLM outage fallback, mid-booking LLM outage continuity, invalid FAQ source rejection, low-confidence handoff, empty input handling, multi-threaded per-session concurrency locks, and staff Basic Auth (fail-closed + credential validation).

> **Verification scope**: Web chat, SQLite storage, guardrail logic, and Staff Ops APIs are fully covered by automated tests and verified against both real OpenAI-compatible LLMs and offline mock mode. The Telegram adapter reuses the identical `SupportBookingAgent.handle()` engine and is bound to the client's bot token during deployment.

## Customizing & Production Hardening Options

- **Cloud Deployment Ready**: Includes a zero-dependency [`Dockerfile`](Dockerfile) and [`render.yaml`](render.yaml) blueprint (`STAFF_PASSWORD` auto-generated via `generateValue: true` so `/staff` is never exposed unauthenticated) for hosting on **Render, Railway, or Fly.io** behind HTTPS and embedding the public chat widget via `<iframe>` on WordPress, Shopify, or Webflow.
- **Swap Business Knowledge**: Replace `data/faq.md` (`## ` sections), `BUSINESS_NAME`, and `BUSINESS_PHONE` in `.env`.
- **Scale Beyond Small FAQs**: For knowledge bases exceeding ~30 sections, add embedding-based vector retrieval (SQLite-vec / pgvector).
- **Calendar & TLS**: Connect confirmed bookings directly to **Google Calendar / Calendly / Cal.com**, and always serve `/staff` behind **HTTPS** (e.g. Caddy, Nginx, or Render TLS) so HTTP Basic Auth credentials are encrypted in transit (or add OAuth/SSO at the reverse proxy for multi-user teams).

---

## Related Portfolio Projects

Part of **[AI Automation & Agent Engineering — Portfolio Demos](https://github.com/wruistar/ai-automation-agent-portfolio)**:
- **A. [Inquiry Triage & Approval Agent (n8n)](https://github.com/wruistar/inquiry-triage-n8n)** — Multi-channel lead/support triage with mandatory Slack human approval gate
- **B. Support & Booking Agent** *(this repo)*
- **C. [Invoice & Receipt Extraction Pipeline](https://github.com/wruistar/invoice-extraction)** — Vision LLM extraction with deterministic financial audit checks & HTML review dashboard
