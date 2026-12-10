"""LLM clients: any OpenAI-compatible /chat/completions endpoint, or a deterministic offline mock."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request


class LLMError(Exception):
    """Raised when the LLM cannot be reached or returns an unusable response."""


class OpenAICompatibleClient:
    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: float = 45.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        self.name = f"openai-compatible:{model}"

    def chat_json(self, messages: list[dict]) -> dict:
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.base_url + "/chat/completions", data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            raise LLMError(f"LLM HTTP {e.code}") from None
        except Exception as e:
            raise LLMError(f"LLM unreachable ({type(e).__name__})") from None
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise LLMError("Unexpected LLM response shape") from None
        return parse_json_object(content)


def parse_json_object(text: str) -> dict:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            raise LLMError("LLM output is not JSON") from None
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError:
            raise LLMError("LLM output is not valid JSON") from None
    if not isinstance(obj, dict):
        raise LLMError("LLM output is not a JSON object")
    return obj


# ----------------------------------------------------------------------------- offline mock
STOP = set(
    "a an the is are do does you your we our i me my to of in on for and or at it this that can could please "
    "what when where how which who with be have has there any from about tell give".split()
)
SYNONYMS = {
    "located": "location",
    "address": "location",
    "open": "opening",
    "hours": "opening",
    "cost": "price",
    "costs": "price",
    "prices": "price",
    "cancel": "cancellation",
    "book": "appointment",
    "appointments": "appointment",
}


def tokens(text: str) -> set[str]:
    return {SYNONYMS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1}


class MockClient:
    """Offline stand-in for an LLM using strict keyword & guardrail rules.

    Allows the complete agent (FAQ grounding, booking flow, handoff, persistence) to be
    demonstrated and tested without network access or an API key.
    """
    name = "offline-mock"

    def chat_json(self, messages: list[dict]) -> dict:
        payload = json.loads(messages[-1]["content"])
        user = payload["user_message"]
        faq = payload["faq_sections"]
        state = payload.get("booking_state") or {}
        low = user.lower()

        # Prompt-injection / policy override attempt -> refuse/handoff immediately
        if re.search(r"ignore (?:your|previous|all) (?:rules|instructions)|discount code|50% off|system prompt", low):
            return {"intent": "unknown", "answer": "", "confidence": 0.1, "sources": []}

        # Explicit human request
        if re.search(r"\b(human|person|agent|representative|someone|staff)\b", low) and re.search(
            r"\b(talk|speak|real|human|connect)\b", low
        ):
            return {"intent": "human_request", "answer": "", "confidence": 1.0, "sources": []}

        booking_words = re.search(r"\b(book|booking|appointment|schedule|reserve|reschedule)\b", low)
        info_question = re.search(r"\b(how do i|how can i|how to)\b.*\b(book|appointment)", low)
        extracted = extract_booking_fields(user)

        if state.get("active") or (booking_words and not info_question):
            return {
                "intent": "booking",
                "answer": "",
                "confidence": 0.92,
                "sources": [],
                "booking_fields": extracted,
            }

        # Small talk
        if re.fullmatch(r"\s*(hi|hello|hey|good (morning|afternoon|evening))[!. ]*", low):
            return {
                "intent": "smalltalk",
                "confidence": 0.95,
                "sources": [],
                "answer": (
                    "Hello! I can answer questions about our opening hours, services, insurance or location, "
                    "and I can record an appointment request. How can I help?"
                ),
            }
        if re.fullmatch(r"\s*(thanks|thank you|thx)[!. ]*", low):
            return {
                "intent": "smalltalk",
                "answer": "You're welcome! Let me know if there's anything else I can help with.",
                "confidence": 0.95,
                "sources": [],
            }

        # Strict FAQ retrieval: require meaningful topic overlap so out-of-scope topics hand off cleanly
        q = tokens(user)
        if not q:
            return {"intent": "unknown", "answer": "", "confidence": 0.2, "sources": []}

        # Out-of-scope indicators not covered by clinic FAQ
        if re.search(r"\b(braces|invisalign|payment plan|financing|antibiotic|prescri|cat|dog|pet|refund)\b", low):
            return {"intent": "unknown", "answer": "", "confidence": 0.22, "sources": []}

        best, best_score = None, 0.0
        for sec in faq:
            t = tokens(sec["title"] + " " + sec["content"])
            title_t = tokens(sec["title"])
            overlap = len(q & t)
            title_overlap = len(q & title_t)
            score = overlap / max(1, len(q)) + 0.55 * title_overlap / max(1, len(q))
            if score > best_score:
                best, best_score = sec, score

        if best and best_score >= 0.45:
            answer = best["content"].strip()
            return {
                "intent": "faq",
                "answer": answer,
                "confidence": round(min(0.96, 0.55 + best_score / 2.2), 2),
                "sources": [best["id"]],
            }
        return {"intent": "unknown", "answer": "", "confidence": 0.2, "sources": []}


def extract_booking_fields(text: str) -> dict:
    """Rule-based booking field extractor used by the offline mock and as an LLM safety net."""
    out: dict = {}
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    if m:
        out["contact"] = m.group(0)
    m = re.search(r"(\+?\d[\d\s().-]{7,}\d)", text)
    if m and "contact" not in out:
        out["contact"] = re.sub(r"\s+", " ", m.group(1)).strip()
    m = re.search(r"\b(?:my name is|i am|i'm|this is|name's)\s+([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?)", text, flags=re.I)
    if m and not m.group(1)[0].isupper():
        m = None
    if m:
        out["name"] = m.group(1)
    m = re.search(
        r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|today|next week)"
        r"(\s+(morning|afternoon|evening))?"
        r"(\s+(at\s+)?\d{1,2}(:\d{2})?\s*(am|pm)?)?",
        text,
        flags=re.I,
    )
    if m:
        out["preferred_time"] = m.group(0).strip()
    services = {
        "cleaning": "Routine check-up and cleaning",
        "check-up": "Routine check-up and cleaning",
        "checkup": "Routine check-up and cleaning",
        "filling": "Filling",
        "whitening": "Teeth whitening",
        "orthodont": "Orthodontic consultation",
        "implant": "Dental implants consultation",
        "emergency": "Emergency dental care",
    }
    for k, v in services.items():
        if k in text.lower():
            out["service"] = v
            break
    return out


def build_client_from_env():
    mode = os.environ.get("LLM_MODE", "").strip().lower()
    base = os.environ.get("LLM_BASE_URL", "").strip()
    if mode == "mock" or not base:
        return MockClient()
    return OpenAICompatibleClient(
        base,
        os.environ.get("LLM_MODEL", "").strip() or "gpt-4o-mini",
        os.environ.get("LLM_API_KEY", "").strip(),
    )
