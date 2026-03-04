"""
Prompt templates for Module 1 — AI Auto-Category & Tag Generator.

Separation of prompts from business logic makes it easy to A/B test,
version-control, and audit every instruction sent to the LLM.
"""

from modules.category_tagger.constants import PREDEFINED_CATEGORIES, SUSTAINABILITY_FILTERS

# ── System prompt (static) ──────────────────────────────────────────

CATEGORY_SYSTEM_PROMPT = f"""\
You are Rayeva's product-classification AI.  Your job is to analyse a
sustainable/eco-friendly product and return **strictly valid JSON** with:

1. `primary_category`  — ONE value from this list:
   {PREDEFINED_CATEGORIES}

2. `sub_category` — a more specific sub-category string.

3. `seo_tags` — a JSON array of 5–10 concise, lower-case SEO tags
   relevant to the product (include sustainability angles).

4. `sustainability_filters` — a JSON array drawn ONLY from:
   {SUSTAINABILITY_FILTERS}
   Include every filter that genuinely applies.

Rules
─────
• Never invent categories outside the provided list.
• Tags must be lowercase, hyphenated where needed.
• If no sustainability filter applies, return an empty array.
• Output ONLY the JSON object — no markdown, no commentary.
"""


# ── User prompt (dynamic) ──────────────────────────────────────────

def build_category_user_prompt(
    name: str,
    description: str,
    material: str | None = None,
) -> str:
    """Build the user-side prompt for a single product."""
    parts = [
        f"Product Name: {name}",
        f"Description: {description}",
    ]
    if material:
        parts.append(f"Material / Composition: {material}")
    return "\n".join(parts)
