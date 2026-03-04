# Module 3 — AI Impact Reporting Generator
## Architecture Outline

---

### Purpose
Automatically calculate and present environmental impact metrics for each order
(plastic saved, carbon avoided, local sourcing impact) and generate a human-readable
impact statement stored alongside the order.

---

### Architecture Diagram

```
┌─────────────────┐       ┌──────────────────────┐       ┌─────────────────┐
│   POST /api/v1  │       │  ImpactReportService  │       │    OpenAI API   │
│ /impact/report  │──────▶│                       │──────▶│  (narrative)    │
│   { order_id }  │       │  1. Load order items  │       └────────┬────────┘
└─────────────────┘       │  2. Rule-based calc   │                │
                          │  3. AI narrative gen  │◀───────────────┘
                          │  4. Store report      │
                          │  5. Log AI call       │
                          └──────────┬───────────┘
                                     │
                          ┌──────────▼───────────┐
                          │     Database          │
                          │  • orders             │
                          │  • order_items        │
                          │  • impact_reports     │
                          │  • ai_logs            │
                          └───────────────────────┘
```

---

### Data Models

```python
class Order(Base):
    __tablename__ = "orders"
    id            = Column(String, primary_key=True, default=_uuid)
    customer_name = Column(String(256))
    total_amount  = Column(Float)
    created_at    = Column(DateTime, default=_now)
    items         = relationship("OrderItem", back_populates="order")

class OrderItem(Base):
    __tablename__ = "order_items"
    id            = Column(Integer, primary_key=True)
    order_id      = Column(String, ForeignKey("orders.id"))
    product_name  = Column(String(256))
    category      = Column(String(128))
    quantity      = Column(Integer)
    weight_grams  = Column(Float)         # used for impact calc
    material_type = Column(String(64))    # e.g. "bamboo", "recycled-plastic"
    order         = relationship("Order", back_populates="items")

class ImpactReport(Base):
    __tablename__ = "impact_reports"
    id                   = Column(Integer, primary_key=True)
    order_id             = Column(String, ForeignKey("orders.id"), unique=True)
    plastic_saved_grams  = Column(Float)
    carbon_avoided_kg    = Column(Float)
    local_sourcing_pct   = Column(Float)
    impact_statement     = Column(Text)   # AI-generated human-readable summary
    created_at           = Column(DateTime, default=_now)
```

---

### Calculation Logic (Rule-Based — No AI Needed)

| Metric               | Formula / Logic                                                   |
|-----------------------|-------------------------------------------------------------------|
| **Plastic saved**     | `SUM(weight_grams)` for items where `material_type ∉ plastics`    |
|                       | compared to conventional plastic equivalent weight.               |
| **Carbon avoided**    | Lookup table: material → kg CO₂/kg. Sum across items.             |
|                       | E.g. bamboo = 0.5 kg CO₂/kg vs plastic = 3.5 kg CO₂/kg.         |
| **Local sourcing %**  | `COUNT(items with is_local=True) / COUNT(all items) × 100`        |

Carbon coefficients (configurable constants):

```python
CARBON_COEFFICIENTS = {
    "plastic":          3.5,   # kg CO₂ per kg material
    "bamboo":           0.5,
    "recycled-paper":   0.8,
    "organic-cotton":   1.2,
    "jute":             0.3,
    "stainless-steel":  2.1,
}
```

---

### AI Usage (Narrative Only)

The **numbers** are calculated deterministically.  AI is used **only** to generate
the human-readable `impact_statement` paragraph:

```
System prompt: "You are Rayeva's sustainability writer.  Given numeric impact
data, produce a 3–5 sentence impact statement suitable for customer-facing
reports.  Be specific with numbers. Output plain text, no JSON."

User prompt:   "Order {id}: {plastic_saved_g}g plastic saved,
                {carbon_avoided_kg}kg CO₂ avoided, {local_pct}% locally sourced."
```

---

### API Endpoint

```
POST /api/v1/impact/report

Request:   { "order_id": "abc-123" }
Response:  {
    "order_id": "abc-123",
    "plastic_saved_grams": 340.0,
    "carbon_avoided_kg": 1.45,
    "local_sourcing_pct": 60.0,
    "impact_statement": "By choosing eco-alternatives in this order, you saved 340 g of single-use plastic …",
    "model_used": "gpt-4o-mini",
    "latency_ms": 820
}
```

---

### Key Design Decisions

| Decision                          | Rationale                                                        |
|-----------------------------------|------------------------------------------------------------------|
| Rule-based numbers + AI narrative | Numbers must be auditable; AI adds readability.                  |
| Coefficients in constants file    | Easy to update without redeploying.                              |
| Report stored per order           | Can be regenerated if coefficients change (idempotent endpoint). |
| Same `ai_logs` table              | Unified logging across all modules.                              |

---

### File Structure

```
modules/
└── impact_reporter/
    ├── __init__.py
    ├── router.py          # POST /api/v1/impact/report
    ├── service.py          # Calculation + AI narrative orchestration
    ├── schemas.py          # ImpactInput, ImpactResponse
    ├── constants.py        # CARBON_COEFFICIENTS, PLASTIC_TYPES
    └── calculator.py       # Pure functions: plastic_saved(), carbon_avoided()
```
