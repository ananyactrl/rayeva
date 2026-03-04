# Module 4 — AI WhatsApp Support Bot
## Architecture Outline

---

### Purpose
Provide automated customer support via WhatsApp — answering order-status queries,
handling return-policy questions, escalating refund/high-priority issues, and logging
every AI conversation for audit.

---

### Architecture Diagram

```
┌────────────┐     Webhook      ┌──────────────────────┐      ┌─────────────────┐
│  WhatsApp   │────────────────▶│  WhatsApp Webhook     │      │    OpenAI API   │
│  (Twilio /  │                 │  Controller           │─────▶│  (intent +      │
│  Meta API)  │◀────────────────│                       │      │   response gen) │
└────────────┘   Send reply     │  1. Parse message     │      └────────┬────────┘
                                │  2. Detect intent     │               │
                                │  3. Fetch data (DB)   │◀──────────────┘
                                │  4. Generate reply    │
                                │  5. Log conversation  │
                                │  6. Escalate if needed│
                                └──────────┬───────────┘
                                           │
                                ┌──────────▼───────────┐
                                │      Database         │
                                │  • orders             │
                                │  • customers          │
                                │  • conversations      │
                                │  • ai_logs            │
                                └───────────────────────┘
```

---

### Data Models

```python
class Customer(Base):
    __tablename__ = "customers"
    id            = Column(String, primary_key=True, default=_uuid)
    phone         = Column(String(20), unique=True, index=True)
    name          = Column(String(256))
    created_at    = Column(DateTime, default=_now)

class Conversation(Base):
    __tablename__ = "conversations"
    id            = Column(Integer, primary_key=True)
    customer_id   = Column(String, ForeignKey("customers.id"))
    channel       = Column(String(32), default="whatsapp")
    intent        = Column(String(64))        # order_status | return_policy | refund | general
    user_message  = Column(Text)
    ai_response   = Column(Text)
    escalated     = Column(Boolean, default=False)
    resolved      = Column(Boolean, default=False)
    created_at    = Column(DateTime, default=_now)
```

---

### Intent Detection Strategy

Two-stage approach:

#### Stage 1 — Keyword / Rule-Based Pre-filter (fast, no API cost)

```python
INTENT_KEYWORDS = {
    "order_status":  ["where is my order", "order status", "track", "delivery", "shipping"],
    "return_policy": ["return", "exchange", "return policy", "how to return"],
    "refund":        ["refund", "money back", "cancel order", "chargeback"],
    "general":       []  # fallback
}
```

If confidence is low (no keyword match), fall through to Stage 2.

#### Stage 2 — AI Intent Classification

```
System: "Classify this customer message into exactly one intent:
         order_status, return_policy, refund, general.
         Return JSON: { \"intent\": \"...\", \"confidence\": 0.0-1.0 }"
User:   "{customer_message}"
```

---

### Response Generation by Intent

| Intent          | Data Source       | AI Role                                      | Escalate? |
|-----------------|-------------------|----------------------------------------------|-----------|
| `order_status`  | `orders` table    | Format order data into friendly message       | No        |
| `return_policy` | Static policy doc | Summarise relevant section for the question   | No        |
| `refund`        | `orders` table    | Acknowledge, log → escalate to human agent    | **Yes**   |
| `general`       | —                 | Friendly general response                     | If unsure |

**Escalation logic:**
- All `refund` intents → escalate immediately
- Any message with sentiment ≤ -0.5 (negative) → escalate
- If AI confidence < 0.6 → escalate

---

### Webhook Endpoint (Twilio / Meta Cloud API)

```
POST /api/v1/whatsapp/webhook

Incoming payload (Twilio format):
{
    "From": "whatsapp:+1234567890",
    "Body": "Where is my order #ORD-5521?"
}

Response: 200 OK  (reply sent asynchronously via Twilio API)
```

Internal API for testing without WhatsApp:
```
POST /api/v1/whatsapp/simulate

Request:
{
    "phone": "+1234567890",
    "message": "Where is my order #ORD-5521?"
}

Response:
{
    "intent": "order_status",
    "reply": "Hi! Your order #ORD-5521 is currently **in transit** …",
    "escalated": false,
    "conversation_id": 42
}
```

---

### Conversation Logging

Every interaction is logged in the `conversations` table:
- `user_message` — raw customer input
- `ai_response` — full AI-generated reply
- `intent` — classified intent
- `escalated` — whether it was sent to a human agent

Additionally, the raw AI prompt/response is logged in the shared `ai_logs` table
(same as all other modules) for token tracking and cost auditing.

---

### Key Design Decisions

| Decision                          | Rationale                                                        |
|-----------------------------------|------------------------------------------------------------------|
| Two-stage intent detection        | Saves API cost on obvious intents; AI handles ambiguous ones.    |
| Immediate escalation for refunds  | Financial decisions require human approval.                      |
| Simulate endpoint                 | Enables testing without Twilio/Meta setup.                       |
| Stateless per-message             | No session memory — each message is self-contained (v1).         |
| Shared `ai_logs` table            | Unified cost/audit tracking across all modules.                  |

---

### File Structure

```
modules/
└── whatsapp_bot/
    ├── __init__.py
    ├── router.py              # Webhook + simulate endpoints
    ├── service.py             # Orchestration: intent → data fetch → AI → reply
    ├── schemas.py             # WebhookPayload, SimulateInput, BotResponse
    ├── intent_detector.py     # Keyword pre-filter + AI classification
    ├── response_builder.py    # Intent-specific response generators
    ├── escalation.py          # Escalation rules and notification logic
    └── constants.py           # INTENT_KEYWORDS, RETURN_POLICY_TEXT
```

---

### Future Enhancements (v2)

- **Conversation memory** — multi-turn context via session store (Redis)
- **Rich media** — send product images, tracking maps
- **Multi-language** — auto-detect language, respond accordingly
- **Analytics dashboard** — intent distribution, resolution rate, avg response time
