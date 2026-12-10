# Demo conversation transcript (real LLM, web chat, 2026-12-09)

Fictional demo clinic and visitor.

**Visitor:** What are your opening hours?

**Agent:** We are open Monday to Friday from 8:00 AM to 6:00 PM, and Saturday from 9:00 AM to 1:00 PM. We are closed on Sundays and public holidays.  _(intent=faq, sources=['faq-1'])_

**Visitor:** I'd like to book an appointment

**Agent:** Sure, I can help with a booking request. Could you tell me your full name?  _(intent=booking)_

**Visitor:** My name is Laura Gomez

**Agent:** Thanks! Could you tell me a phone number or email where we can reach you?  _(intent=booking)_

**Visitor:** laura@example.com

**Agent:** Thanks! Could you tell me the service you need (e.g. cleaning, filling, whitening)?  _(intent=booking)_

**Visitor:** whitening

**Agent:** Thanks! Could you tell me your preferred day and time?  _(intent=booking)_

**Visitor:** Saturday morning

**Agent:** Thank you, Laura! I've recorded your booking request #1:  
- Service: whitening  
- Preferred time: Saturday morning  
- Contact: laura@example.com  
Our front desk will contact you to confirm the appointment. This is a request, not a confirmed booking yet.  _(intent=booking_complete)_

**Visitor:** Do you do braces for adults with payment plans?

**Agent:** I'm not completely sure about that, so I've passed your message to a team member. They will get back to you as soon as possible. If it's urgent, please call (555) 010-2030.  _(intent=handoff, handoff=True)_
