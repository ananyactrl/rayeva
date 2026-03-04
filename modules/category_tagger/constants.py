"""
Business constants for Module 1 — Category & Tag Generator.

These lists are the *single source of truth* for every valid category
and sustainability filter.  The AI prompt references them so the model
can only pick from approved values.
"""

# ── Predefined product categories ─────────────────────────────────
PREDEFINED_CATEGORIES: list[str] = [
    "Personal Care",
    "Kitchen & Dining",
    "Home & Living",
    "Packaging & Wrapping",
    "Fashion & Accessories",
    "Stationery & Office",
    "Baby & Kids",
    "Pet Care",
    "Health & Wellness",
    "Travel & Outdoor",
    "Cleaning & Laundry",
    "Food & Beverages",
    "Garden & Agriculture",
    "Electronics & Gadgets",
    "Gifts & Hampers",
]

# ── Sustainability filter labels ──────────────────────────────────
SUSTAINABILITY_FILTERS: list[str] = [
    "plastic-free",
    "compostable",
    "biodegradable",
    "vegan",
    "cruelty-free",
    "recycled",
    "upcycled",
    "organic",
    "fair-trade",
    "zero-waste",
    "carbon-neutral",
    "locally-sourced",
    "reusable",
    "non-toxic",
    "water-saving",
]
