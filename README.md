# Rayeva — AI-Powered Sustainable Commerce Platform

> Applied AI modules for reducing manual catalog effort, automating B2B proposals,
> generating impact reports, and providing WhatsApp-based customer support.

---

## Project Structure

```
rayeva/
├── main.py                          # FastAPI application entry point
├── config/
│   └── settings.py                  # Centralised env-based configuration
├── database/
│   ├── connection.py                # Engine, session factory, init_db()
│   └── models.py                    # SQLAlchemy ORM models
├── ai/
│   ├── client.py                    # OpenAI wrapper (JSON mode, metrics)
│   ├── logger.py                    # Prompt + response logging to DB
│   └── prompts/
│       ├── category_prompts.py      # Module 1 prompt templates
│       └── proposal_prompts.py      # Module 2 prompt templates
├── modules/
│   ├── category_tagger/             # ✅ Module 1 — fully implemented
│   │   ├── constants.py             #    Predefined categories & filters
│   │   ├── schemas.py               #    Pydantic request/response models
│   │   ├── service.py               #    Business logic + AI orchestration
│   │   └── router.py                #    FastAPI endpoint
│   └── proposal_generator/          # ✅ Module 2 — fully implemented
│       ├── schemas.py               #    Pydantic request/response models
│       ├── service.py               #    Business logic + AI orchestration
│       └── router.py                #    FastAPI endpoint
├── architecture/
│   ├── module3_impact_reporting.md   # 📐 Module 3 — architecture outline
│   └── module4_whatsapp_bot.md       # 📐 Module 4 — architecture outline
├── tests/
│   ├── test_category_tagger.py      # Unit tests for Module 1
│   └── test_proposal_generator.py   # Unit tests for Module 2
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Quick Start

### 1. Clone & install

```bash
git clone <repo-url> rayeva
cd rayeva
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Configure environment

```bash
copy .env.example .env
# Edit .env → set your OPENAI_API_KEY
```

### 3. Run the server

```bash
python main.py
```

The API is live at **http://localhost:8000** with interactive docs at **/docs**.

### 4. Run tests

```bash
pytest tests/ -v
```

Tests mock the OpenAI API — no API key needed.

---

## Implemented Modules

### Module 1 — AI Auto-Category & Tag Generator

**Endpoint:** `POST /api/v1/category/classify`

**Input:**
```json
{
  "name": "Bamboo Toothbrush",
  "description": "A biodegradable bamboo toothbrush with charcoal-infused bristles.",
  "material": "Moso bamboo, nylon-4 bristles"
}
```

**Output:**
```json
{
  "product_id": "a1b2c3d4-...",
  "product_name": "Bamboo Toothbrush",
  "ai_result": {
    "primary_category": "Personal Care",
    "sub_category": "Oral Care",
    "seo_tags": ["bamboo-toothbrush", "eco-toothbrush", "sustainable-oral-care", ...],
    "sustainability_filters": ["plastic-free", "biodegradable", "vegan", "compostable"]
  },
  "model_used": "gpt-4o-mini",
  "latency_ms": 420
}
```

**Key features:**
- Primary category validated against a predefined list of 15 categories
- Fuzzy-matching fallback if AI returns an unapproved category
- Sustainability filters restricted to 15 approved labels
- SEO tags capped at 10
- Product + AI result persisted to database

---

### Module 2 — AI B2B Proposal Generator

**Endpoint:** `POST /api/v1/proposal/generate`

**Input:**
```json
{
  "client_name": "GreenGrocer Co.",
  "client_industry": "Hospitality",
  "budget_limit": 5000.00,
  "requirements": "Must include compostable cutlery and biodegradable bags."
}
```

**Output:**
```json
{
  "proposal_id": "e5f6g7h8-...",
  "client_name": "GreenGrocer Co.",
  "budget_limit": 5000.0,
  "ai_result": {
    "product_mix": [ ... ],
    "budget_allocation": { "Kitchen & Dining": 55, "Cleaning": 30, ... },
    "cost_breakdown": {
      "subtotal": 690.00,
      "estimated_tax_pct": 10,
      "estimated_tax": 69.00,
      "grand_total": 759.00
    },
    "impact_summary": "This proposal replaces single-use plastics ..."
  },
  "model_used": "gpt-4o-mini",
  "latency_ms": 1200
}
```

**Key features:**
- Line-item totals recalculated server-side (qty × unit_price)
- Budget cap enforced — proportional scale-down if AI exceeds limit
- Budget allocation percentages normalised to sum to 100%
- Proposal + individual line items persisted to separate tables

---

## Architecture Outlines (Modules 3 & 4)

Detailed architecture documents with data models, flow diagrams, API contracts,
and design decisions are in the `architecture/` folder:

| Module | Document |
|--------|----------|
| Module 3 — Impact Reporting | [`architecture/module3_impact_reporting.md`](architecture/module3_impact_reporting.md) |
| Module 4 — WhatsApp Bot     | [`architecture/module4_whatsapp_bot.md`](architecture/module4_whatsapp_bot.md) |

---

## Design Principles

| Principle | How it's applied |
|-----------|-----------------|
| **Separation of concerns** | Router (HTTP) → Service (business logic) → AI Client (LLM) → Database |
| **Structured AI outputs** | OpenAI JSON mode + Pydantic validation on every response |
| **Business-rule enforcement** | AI output is *never* trusted blindly — validated and corrected |
| **Prompt isolation** | All prompts in `ai/prompts/` — easy to version, audit, A/B test |
| **Full logging** | Every AI call logged with prompt, response, model, tokens, latency |
| **Environment-based config** | Single `Settings` class reads `.env`; no hardcoded keys |
| **Testability** | AI calls mocked — tests run fast, deterministically, without API keys |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI |
| Validation | Pydantic v2 |
| Database | SQLite + SQLAlchemy 2.0 |
| AI | OpenAI GPT-4o-mini (JSON mode) |
| Testing | pytest + httpx |
| Config | pydantic-settings + .env |
