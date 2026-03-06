# Rayeva — AI-Powered Sustainable Commerce Platform

> Applied AI modules for reducing manual catalog effort, automating B2B proposals,
> generating impact reports, and providing WhatsApp-based customer support.

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Quick Start](#quick-start)
3. [System Architecture](#system-architecture)
4. [AI Prompt Design](#ai-prompt-design)
5. [Module 1 — Category & Tag Generator](#module-1--ai-auto-category--tag-generator)
6. [Module 2 — B2B Proposal Generator](#module-2--ai-b2b-proposal-generator)
7. [Module 3 — Impact Reporting (Architecture)](#module-3--impact-reporting-architecture-outline)
8. [Module 4 — WhatsApp Support Bot (Architecture)](#module-4--whatsapp-support-bot-architecture-outline)
9. [Design Principles](#design-principles)
10. [Tech Stack](#tech-stack)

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
│   ├── client.py                    # Gemini AI wrapper (JSON mode, latency metrics)
│   ├── logger.py                    # Prompt + response logging to DB
│   └── prompts/
│       ├── category_prompts.py      # Module 1 prompt templates
│       └── proposal_prompts.py      # Module 2 prompt templates
├── modules/
│   ├── category_tagger/             # ✅ Module 1 — fully implemented
│   │   ├── constants.py             #    Predefined categories & sustainability filters
│   │   ├── schemas.py               #    Pydantic request/response models
│   │   ├── service.py               #    Business logic + AI orchestration
│   │   └── router.py                #    FastAPI endpoints (classify, batch, list)
│   └── proposal_generator/          # ✅ Module 2 — fully implemented
│       ├── schemas.py               #    Pydantic request/response models
│       ├── service.py               #    Business logic + AI orchestration
│       └── router.py                #    FastAPI endpoints (generate, list, get)
├── architecture/
│   ├── module3_impact_reporting.md  # 📐 Module 3 — architecture outline
│   └── module4_whatsapp_bot.md      # 📐 Module 4 — architecture outline
├── tests/
│   ├── conftest.py                  # Shared test DB fixture
│   ├── test_category_tagger.py      # Unit tests for Module 1
│   └── test_proposal_generator.py   # Unit tests for Module 2
├── static/
│   └── index.html                   # Interactive testing dashboard (/)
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
# Edit .env and set GEMINI_API_KEY
```

### 3. Run the server

```bash
python main.py
```

The API is live at **http://localhost:8000** — interactive docs at **/docs**, testing dashboard at **/**

### 4. Run tests

```bash
pytest tests/ -v
```

Tests mock the AI API — no API key needed.

---

## System Architecture

### Request Flow

```
Client Request
     │
     ▼
┌─────────────┐
│   Router    │  ← HTTP layer only: validate input, call service, return response
│  (FastAPI)  │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│    Service      │  ← All business logic lives here:
│                 │    1. Build prompt from validated input
│  ┌───────────┐  │    2. Call AI client
│  │  Prompts  │  │    3. Post-validate AI output against business rules
│  └───────────┘  │    4. Compute derived metrics (scores, ROI, etc.)
│                 │    5. Persist to database
│  ┌───────────┐  │    6. Log AI call
│  │ AI Client │  │    7. Return structured dict
│  └───────────┘  │
└──────┬──────────┘
       │
       ▼
┌──────────────┐       ┌──────────────┐
│  SQLite DB   │       │  Gemini API  │
│ (SQLAlchemy) │       │  (JSON mode) │
└──────────────┘       └──────────────┘
```

### Database Schema

```
products                    proposals                  proposal_items
─────────────────────       ────────────────────────   ────────────────────
id (PK, UUID)               id (PK, UUID)              id (PK, int)
name                        client_name                proposal_id (FK)
description                 client_industry            product_name
material                    budget_limit               category
primary_category            requirements               quantity
sub_category                product_mix (JSON)         unit_price
seo_tags (JSON)             budget_allocation (JSON)   total_price
sustainability_filters      cost_breakdown (JSON)      sustainability_note
sustainability_score        impact_summary
confidence_score            created_at
reasoning
created_at / updated_at     ai_logs
                            ────────────────
                            id (PK, int)
                            module
                            prompt (Text)
                            response (Text)
                            model
                            tokens_used
                            latency_ms
                            created_at
```

### Key Contracts

| Layer | Responsibility | Does NOT do |
|-------|---------------|-------------|
| Router | Parse HTTP, validate via Pydantic, delegate | Business logic, AI calls |
| Service | Build prompts, call AI, validate output, persist | HTTP concerns |
| AI Client | Single Gemini call, return `{data, raw, tokens, latency_ms}` | Any business logic |
| Prompts | Static/dynamic text templates | Execution |

---

## AI Prompt Design

Prompts are isolated in `ai/prompts/` — completely separate from business logic. This enables A/B testing, version control, and auditing of every instruction sent to the model.

### Design Principles

**1. Structured JSON contract, not freeform text**

Every prompt ends with a firm instruction to return *only* a JSON object with a precisely defined schema. The Gemini client is called with `response_mime_type="application/json"` and the result is always parsed and validated before use — the AI output is never trusted blindly.

**2. Grounded enumeration**

Category and filter values are injected directly from Python constants into the system prompt at runtime:

```python
# constants.py is the single source of truth
CATEGORY_SYSTEM_PROMPT = f"""
  primary_category — ONE value from this list:
  {PREDEFINED_CATEGORIES}           ← injected at import time

  sustainability_filters — drawn ONLY from:
  {SUSTAINABILITY_FILTERS}           ← injected at import time
"""
```

This means the allowed values in the prompt and the validation logic in the service are always in sync — there is no drift.

**3. Scoring rubric embedded in the prompt (Category)**

Rather than ask for a vague quality score, the prompt instructs the model with a weighted rubric:

```
sustainability_score — integer 0–100:
  • Material sourcing (renewable, recycled, organic)      → up to 30 pts
  • End-of-life (compostable, biodegradable, recyclable)  → up to 30 pts
  • Supply-chain (fair-trade, locally-sourced)            → up to 20 pts
  • Harmful-substance avoidance (non-toxic, vegan)        → up to 20 pts
```

The service then blends the AI score (65%) with a deterministic label-based score (35%) computed from the validated sustainability filters, so business rules always have measurable influence.

**4. Chain-of-thought via `reasoning`**

Both prompts request a one-sentence `reasoning` field. This forces the model to justify its output and provides a human-readable audit trail stored alongside every result in the database.

**5. Strict output discipline**

```
Rules
─────
• Never invent categories outside the provided list.
• Tags must be lowercase, hyphenated where needed.
• Output ONLY the JSON object — no markdown, no commentary.
```

A fallback `_strip_markdown_fences()` method in the AI client handles the rare case where the model wraps output in code blocks despite the instruction.

**6. Business-grounded proposal fields**

The proposal prompt requests fields that are directly actionable for a sales team:

| Field | Business Purpose |
|-------|-----------------|
| `conventional_alternative_price` | Enables ROI comparison per line item |
| `roi_estimate` | Ready-to-paste savings analysis for the sales email |
| `carbon_savings_kg` | Quantified environmental impact for the pitch |
| `market_positioning` | Industry-specific one-liner for the proposal header |
| `ai_reasoning` | Explains strategic choices; builds client trust |

**7. System prompt vs user prompt split**

```python
# System prompt — static, role + rules + output contract
CATEGORY_SYSTEM_PROMPT = "You are Rayeva's classification AI ..."

# User prompt — dynamic, built per request
def build_category_user_prompt(name, description, material):
    return f"Product Name: {name}\nDescription: {description}..."
```

The system prompt is constant and cacheable; the user prompt carries only the variable input. This makes token usage efficient and makes adding new fields (e.g. `brand`, `price_range`) to the user prompt trivial without touching the rules.

---

## Module 1 — AI Auto-Category & Tag Generator

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/category/classify` | Classify a single product |
| `POST` | `/api/v1/category/classify-batch` | Classify 1–20 products in one request |
| `GET`  | `/api/v1/category/products` | Paginated list of classified products |

### Classify — Input

```json
{
  "name": "Bamboo Toothbrush",
  "description": "A biodegradable bamboo toothbrush with charcoal-infused bristles.",
  "material": "Moso bamboo, nylon-4 bristles"
}
```

### Classify — Output

```json
{
  "product_id": "a1b2c3d4-...",
  "product_name": "Bamboo Toothbrush",
  "ai_result": {
    "primary_category": "Personal Care",
    "sub_category": "Oral Care",
    "seo_tags": ["bamboo-toothbrush", "eco-toothbrush", "plastic-free-toothbrush", ...],
    "sustainability_filters": ["plastic-free", "biodegradable", "vegan", "compostable"],
    "confidence_score": 0.97,
    "sustainability_score": 88,
    "reasoning": "Bamboo is rapidly renewable and the product is fully compostable, earning high marks across material sourcing and end-of-life categories."
  },
  "model_used": "gemini-2.0-flash",
  "latency_ms": 420
}
```

### Business Rules Applied

- `primary_category` validated against 15 predefined categories; fuzzy-matched if AI deviates
- `sustainability_filters` restricted to 15 approved labels; unapproved values silently dropped
- SEO tags capped at 10, de-duplicated, normalised to lowercase-hyphenated
- `sustainability_score` is a weighted blend: 65% AI score + 35% deterministic label-based score
- All fields persisted to the `products` table including score, confidence, and reasoning

---

## Module 2 — AI B2B Proposal Generator

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/proposal/generate` | Generate a new B2B proposal |
| `GET`  | `/api/v1/proposal/proposals` | Paginated list of all proposals |
| `GET`  | `/api/v1/proposal/{proposal_id}` | Retrieve a stored proposal by ID |

### Generate — Input

```json
{
  "client_name": "GreenGrocer Co.",
  "client_industry": "Hospitality",
  "budget_limit": 5000.00,
  "requirements": "Must include compostable cutlery and biodegradable bags."
}
```

### Generate — Output

```json
{
  "proposal_id": "e5f6g7h8-...",
  "client_name": "GreenGrocer Co.",
  "budget_limit": 5000.0,
  "ai_result": {
    "product_mix": [
      {
        "product_name": "Compostable Cutlery Set (100 pcs)",
        "category": "Kitchen & Dining",
        "unit_price": 12.50,
        "quantity": 20,
        "total_price": 250.00,
        "sustainability_note": "Made from cornstarch, fully compostable within 90 days.",
        "conventional_alternative_price": 9.00
      }
    ],
    "budget_allocation": { "Kitchen & Dining": 55, "Cleaning & Laundry": 30, "Packaging": 15 },
    "cost_breakdown": {
      "subtotal": 690.00,
      "estimated_tax_pct": 10,
      "estimated_tax": 69.00,
      "grand_total": 759.00
    },
    "impact_summary": "This proposal replaces single-use plastics with compostable alternatives...",
    "roi_estimate": {
      "conventional_total_cost": 582.00,
      "sustainable_total_cost": 759.00,
      "savings": -177.00,
      "payback_months": 3
    },
    "carbon_savings_kg": 42.5,
    "market_positioning": "Ideal for hospitality chains pursuing Green Key or LEED certification.",
    "ai_reasoning": "The product mix targets the highest-volume consumable categories...",
    "budget_utilization_pct": 15.2
  },
  "model_used": "gemini-2.0-flash",
  "latency_ms": 1200
}
```

### Business Rules Applied

- Line-item totals recalculated server-side (`qty × unit_price`) — AI values are not trusted
- Budget cap strictly enforced — proportional scale-down applied if AI exceeds limit
- Budget allocation percentages normalised to always sum to 100%
- ROI estimate computed from AI-provided data; falls back to item-level `conventional_alternative_price`; final fallback assumes a 15% conventional cost discount
- `budget_utilization_pct` computed server-side and returned on every response
- Proposal header + individual line items persisted to separate normalised tables

---

## Module 3 — Impact Reporting (Architecture Outline)

> Full spec: [`architecture/module3_impact_reporting.md`](architecture/module3_impact_reporting.md)

**Purpose:** Automatically calculate environmental impact metrics per order (plastic diverted, carbon avoided, local sourcing fraction) and generate a human-readable impact narrative using AI.

**Planned endpoint:** `POST /api/v1/impact/report`

**Approach:** Rule-based metrics calculation (deterministic, auditable) combined with AI-generated narrative text. The AI is used only for storytelling — all numbers come from business logic.

---

## Module 4 — WhatsApp Support Bot (Architecture Outline)

> Full spec: [`architecture/module4_whatsapp_bot.md`](architecture/module4_whatsapp_bot.md)

**Purpose:** Automated customer support via WhatsApp — order status queries, return-policy questions, refund escalation, and full conversation logging.

**Planned webhook:** `POST /webhook/whatsapp`

**Approach:** AI classifies message intent (`order_status | return_policy | refund | general`), fetches relevant data from the database, generates a contextual reply, and escalates to a human agent when confidence is low or the issue is flagged as high-priority.

---

## Design Principles

| Principle | How it's applied |
|-----------|-----------------|
| **Separation of concerns** | Router (HTTP) → Service (business logic) → AI Client (LLM) → Database — each layer has one job |
| **Structured AI outputs** | Gemini called in JSON mode; every response parsed and validated via Pydantic before use |
| **Business-rule enforcement** | AI output is *never* used raw — validated, corrected, and recalculated server-side |
| **Prompt isolation** | All prompts in `ai/prompts/` — versioned, auditable, easy to A/B test without touching logic |
| **Grounded enumeration** | Allowed category/filter values injected from Python constants into prompts at runtime — no drift |
| **Hybrid scoring** | AI-generated scores blended with deterministic rule-based scores for reproducible business metrics |
| **Chain-of-thought logging** | `reasoning` field stored on every AI call — complete audit trail of model decisions |
| **Full observability** | Every AI call logged with prompt, response, model name, token count, and latency |
| **Environment-based config** | Single `Settings` class (pydantic-settings) reads `.env`; no hardcoded keys anywhere |
| **Testability** | AI client fully mockable — 11 tests run in under 2 seconds with no API key |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI |
| Validation | Pydantic v2 |
| Database | SQLite + SQLAlchemy 2.0 |
| AI | Google Gemini 2.0 Flash (JSON mode) |
| Testing | pytest + httpx |
| Config | pydantic-settings + .env |
| Frontend | Vanilla HTML/JS testing dashboard |
