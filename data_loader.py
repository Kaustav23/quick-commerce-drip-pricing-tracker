"""Tier B (Live CSV Upload Pipeline) & Tier C (Explicitly Tagged Calibration Fixtures).

Strict Zero-Hallucination Contract:
- Zero fabricated live scraped app prices or fake social-media personas.
- Provides blank downloadable CSV templates (`cart_audit_template.csv` and
  `grievance_text_template.csv`) with strict schema validation.
- Provides 12 deterministic checkout calibration fixtures and 15 canonical
  regulatory test utterances, all explicitly tagged `is_calibration_fixture = True`.
"""

from __future__ import annotations

import io
from typing import Dict, List, Tuple, Union

import pandas as pd


# ---------------------------------------------------------------------------
# Strict CSV Schemas
# ---------------------------------------------------------------------------
CART_AUDIT_REQUIRED_COLUMNS: List[str] = [
    "order_id",
    "scenario_label",
    "platform_name",
    "platform_category",
    "order_time_slot",
    "base_item_subtotal",
    "handling_fee",
    "platform_fee",
    "rain_surge_fee",
    "small_cart_fee",
    "packaging_fee",
    "unconsented_addon_fee",
    "fee_revealed_at_checkout",
    "pre_ticked_addon_or_pass",
    "opaque_fee_bundling",
    "discount_lacks_30d_prior_price",
    "false_urgency_or_interference",
    "submitted_ccpa_self_declaration",
]

CART_NUMERIC_COLUMNS: List[str] = [
    "base_item_subtotal",
    "handling_fee",
    "platform_fee",
    "rain_surge_fee",
    "small_cart_fee",
    "packaging_fee",
    "unconsented_addon_fee",
]

CART_BOOL_COLUMNS: List[str] = [
    "fee_revealed_at_checkout",
    "pre_ticked_addon_or_pass",
    "opaque_fee_bundling",
    "discount_lacks_30d_prior_price",
    "false_urgency_or_interference",
    "submitted_ccpa_self_declaration",
]

GRIEVANCE_REQUIRED_COLUMNS: List[str] = [
    "utterance_id",
    "source_channel",
    "platform_category",
    "grievance_text",
]


# ---------------------------------------------------------------------------
# Tier B: Blank Downloadable CSV Templates
# ---------------------------------------------------------------------------
def get_cart_audit_template_csv() -> str:
    """Return a clean blank CSV template with exact required headers."""
    df_blank = pd.DataFrame(columns=CART_AUDIT_REQUIRED_COLUMNS)
    return df_blank.to_csv(index=False)


def get_grievance_template_csv() -> str:
    """Return a clean blank CSV template for user-collected consumer grievances."""
    df_blank = pd.DataFrame(columns=GRIEVANCE_REQUIRED_COLUMNS)
    return df_blank.to_csv(index=False)


def _parse_bool_series(series: pd.Series) -> pd.Series:
    """Parse common CSV boolean representations safely."""
    truthy = {"true", "1", "yes", "y", "t"}
    return series.astype(str).str.strip().str.lower().isin(truthy)


def validate_and_load_cart_csv(
    file_obj: Union[io.BytesIO, io.StringIO, str],
) -> Tuple[pd.DataFrame, List[str]]:
    """Validate and normalize a user-uploaded cart audit CSV."""
    errors: List[str] = []
    try:
        df = pd.read_csv(file_obj)
    except Exception as exc:
        return pd.DataFrame(), [f"Could not read CSV file: {exc}"]

    if df.empty:
        return pd.DataFrame(), [
            "Uploaded CSV has headers but zero data rows. Add at least one audited receipt row."
        ]

    missing = [c for c in CART_AUDIT_REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return pd.DataFrame(), [
            f"Missing required column(s): {', '.join(missing)}. "
            "Download `cart_audit_template.csv` from Tab 5 to match the exact schema."
        ]

    clean_df = df.copy()
    for col in CART_NUMERIC_COLUMNS:
        coerced = pd.to_numeric(clean_df[col], errors="coerce")
        if coerced.isna().any():
            errors.append(
                f"Column '{col}' contains non-numeric or blank values. Enter numbers (use 0 for no fee)."
            )
        elif (coerced < 0).any():
            errors.append(f"Column '{col}' contains negative values. Fees and subtotals must be >= 0.")
        clean_df[col] = coerced.fillna(0.0)

    if (clean_df["base_item_subtotal"] <= 0).any():
        errors.append("Column 'base_item_subtotal' must be greater than 0 for every audited order.")

    if errors:
        return pd.DataFrame(), errors

    for col in CART_BOOL_COLUMNS:
        clean_df[col] = _parse_bool_series(clean_df[col])

    clean_df["is_calibration_fixture"] = False
    return clean_df, []


def validate_and_load_grievance_csv(
    file_obj: Union[io.BytesIO, io.StringIO, str],
) -> Tuple[pd.DataFrame, List[str]]:
    """Validate and normalize a user-uploaded consumer grievance CSV."""
    try:
        df = pd.read_csv(file_obj)
    except Exception as exc:
        return pd.DataFrame(), [f"Could not read CSV file: {exc}"]

    if df.empty:
        return pd.DataFrame(), [
            "Uploaded grievance CSV has zero rows. Add at least one complaint/review text row."
        ]

    missing = [c for c in GRIEVANCE_REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return pd.DataFrame(), [
            f"Missing required column(s): {', '.join(missing)}. "
            "Download `grievance_text_template.csv` from Tab 5 to match the exact schema."
        ]

    clean_df = df.copy()
    clean_df["grievance_text"] = clean_df["grievance_text"].fillna("").astype(str).str.strip()
    clean_df = clean_df[clean_df["grievance_text"] != ""].reset_index(drop=True)
    if clean_df.empty:
        return pd.DataFrame(), ["All rows in 'grievance_text' were blank."]

    clean_df["is_calibration_fixture"] = False
    return clean_df, []


# ---------------------------------------------------------------------------
# Tier C: Explicitly Tagged Calibration Fixtures (12 Carts + 15 Utterances)
# ---------------------------------------------------------------------------
def get_calibration_cart_fixtures() -> pd.DataFrame:
    """Return 12 deterministic checkout rule-testing scenarios (`is_calibration_fixture = True`).

    Covers Standard Day, Peak Evening Surge, Monsoon/Rain Surge, Small-Basket Penalty,
    Auto-Added Loyalty/Membership Pass, and Transparent Baseline across all 3 platform
    categories and all 3 basket size tiers.
    """
    rows: List[Dict[str, object]] = [
        # 1. Small-Basket Penalty (Quick Commerce, < ₹200)
        {
            "order_id": "CAL-01",
            "scenario_label": "Small-Basket Penalty (Quick Commerce)",
            "platform_name": "Archetype A — Express Q-Com (Self-Declared)",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 140.0,
            "handling_fee": 12.0,
            "platform_fee": 6.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 20.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": True,
            "submitted_ccpa_self_declaration": True,
        },
        # 2. Monsoon/Rain Surge (Quick Commerce, Medium)
        {
            "order_id": "CAL-02",
            "scenario_label": "Monsoon/Rain Surge (Quick Commerce)",
            "platform_name": "Archetype A — Express Q-Com (Self-Declared)",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Rain/Surge",
            "base_item_subtotal": 320.0,
            "handling_fee": 15.0,
            "platform_fee": 8.0,
            "rain_surge_fee": 35.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 5.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": True,
            "false_urgency_or_interference": True,
            "submitted_ccpa_self_declaration": True,
        },
        # 3. Auto-Added Loyalty/Membership Pass (Quick Commerce, Medium)
        {
            "order_id": "CAL-03",
            "scenario_label": "Auto-Added Loyalty/Membership Pass",
            "platform_name": "Archetype B — Hyperlocal Q-Com (Self-Declared)",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Peak Evening",
            "base_item_subtotal": 350.0,
            "handling_fee": 14.0,
            "platform_fee": 6.0,
            "rain_surge_fee": 10.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 49.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": True,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": True,
            "submitted_ccpa_self_declaration": True,
        },
        # 4. Standard Day (Quick Commerce, Large > ₹500)
        {
            "order_id": "CAL-04",
            "scenario_label": "Standard Day Large Basket (Quick Commerce)",
            "platform_name": "Archetype B — Hyperlocal Q-Com (Self-Declared)",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 780.0,
            "handling_fee": 15.0,
            "platform_fee": 7.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
        # 5. Peak Evening Surge (Food & Grocery, Small < ₹200)
        {
            "order_id": "CAL-05",
            "scenario_label": "Small-Basket + Peak Evening Surge (Food & Grocery)",
            "platform_name": "Archetype C — Food & Grocery App (Self-Declared)",
            "platform_category": "Food & Grocery",
            "order_time_slot": "Peak Evening",
            "base_item_subtotal": 175.0,
            "handling_fee": 10.0,
            "platform_fee": 10.0,
            "rain_surge_fee": 15.0,
            "small_cart_fee": 15.0,
            "packaging_fee": 12.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": True,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
        # 6. Monsoon/Rain Surge (Food & Grocery, Medium)
        {
            "order_id": "CAL-06",
            "scenario_label": "Monsoon/Rain Surge + Pre-Ticked Donation (Food & Grocery)",
            "platform_name": "Archetype C — Food & Grocery App (Self-Declared)",
            "platform_category": "Food & Grocery",
            "order_time_slot": "Rain/Surge",
            "base_item_subtotal": 420.0,
            "handling_fee": 0.0,
            "platform_fee": 10.0,
            "rain_surge_fee": 30.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 18.0,
            "unconsented_addon_fee": 5.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": True,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": True,
            "submitted_ccpa_self_declaration": True,
        },
        # 7. Standard Day (Food & Grocery, Large > ₹500)
        {
            "order_id": "CAL-07",
            "scenario_label": "Standard Day Family Order (Food & Grocery)",
            "platform_name": "Archetype C — Food & Grocery App (Self-Declared)",
            "platform_category": "Food & Grocery",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 860.0,
            "handling_fee": 0.0,
            "platform_fee": 10.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 20.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
        # 8. Standard Day (E-Commerce Marketplace, Medium)
        {
            "order_id": "CAL-08",
            "scenario_label": "Standard Day Marketplace Drip (E-Commerce)",
            "platform_name": "Archetype D — National Marketplace (Self-Declared)",
            "platform_category": "E-Commerce Marketplace",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 499.0,
            "handling_fee": 0.0,
            "platform_fee": 9.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 19.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": True,
            "discount_lacks_30d_prior_price": True,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
        # 9. Auto-Added Protection / Pass (E-Commerce Marketplace, Large)
        {
            "order_id": "CAL-09",
            "scenario_label": "Auto-Added Protection Plan (E-Commerce)",
            "platform_name": "Archetype D — National Marketplace (Self-Declared)",
            "platform_category": "E-Commerce Marketplace",
            "order_time_slot": "Peak Evening",
            "base_item_subtotal": 1250.0,
            "handling_fee": 0.0,
            "platform_fee": 9.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 29.0,
            "unconsented_addon_fee": 79.0,
            "fee_revealed_at_checkout": True,
            "pre_ticked_addon_or_pass": True,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": True,
            "false_urgency_or_interference": True,
            "submitted_ccpa_self_declaration": True,
        },
        # 10. Small-Basket Upfront Disclosed Fee (Moderate Friction Baseline)
        {
            "order_id": "CAL-10",
            "scenario_label": "Upfront-Disclosed Small-Cart Fee (Moderate Friction)",
            "platform_name": "Archetype E — Upfront-Disclosed Grocer",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 180.0,
            "handling_fee": 0.0,
            "platform_fee": 0.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 15.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": False,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": False,
        },
        # 11. Transparent Baseline (Medium Basket, Zero Hidden Fees)
        {
            "order_id": "CAL-11",
            "scenario_label": "Transparent Baseline — Medium Cart",
            "platform_name": "Archetype F — Transparent Benchmark Store",
            "platform_category": "E-Commerce Marketplace",
            "order_time_slot": "Off-Peak",
            "base_item_subtotal": 350.0,
            "handling_fee": 0.0,
            "platform_fee": 0.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": False,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
        # 12. Transparent Baseline (Large Basket, Zero Hidden Fees)
        {
            "order_id": "CAL-12",
            "scenario_label": "Transparent Baseline — Large Cart",
            "platform_name": "Archetype F — Transparent Benchmark Store",
            "platform_category": "Quick Commerce",
            "order_time_slot": "Peak Evening",
            "base_item_subtotal": 650.0,
            "handling_fee": 0.0,
            "platform_fee": 0.0,
            "rain_surge_fee": 0.0,
            "small_cart_fee": 0.0,
            "packaging_fee": 0.0,
            "unconsented_addon_fee": 0.0,
            "fee_revealed_at_checkout": False,
            "pre_ticked_addon_or_pass": False,
            "opaque_fee_bundling": False,
            "discount_lacks_30d_prior_price": False,
            "false_urgency_or_interference": False,
            "submitted_ccpa_self_declaration": True,
        },
    ]

    df = pd.DataFrame(rows)
    df["is_calibration_fixture"] = True
    return df


def get_calibration_grievance_fixtures() -> pd.DataFrame:
    """Return 15 canonical regulatory test utterances (`is_calibration_fixture = True`).

    Explicitly labeled rule-testing utterances (NOT scraped social-media posts)
    used to calibrate and demonstrate the offline CCPA dark-pattern NLP classifier.
    """
    utterances: List[Dict[str, str]] = [
        {
            "utterance_id": "TEST-01",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "My ₹160 grocery cart suddenly jumped to ₹205 on the final payment screen because of a hidden handling fee, platform fee, and 18% GST on handling.",
        },
        {
            "utterance_id": "TEST-02",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Why is a ₹49 monthly membership pass pre-ticked and auto-added to my cart without my consent? Classic basket sneaking.",
        },
        {
            "utterance_id": "TEST-03",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "They charged a ₹35 rain surge fee on a completely sunny day when it is not even raining outside.",
        },
        {
            "utterance_id": "TEST-04",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "E-Commerce Marketplace",
            "grievance_text": "The banner promised free delivery and 40% off, but it was pure bait and switch — inflated MRP with no prior price history and extra charges at checkout.",
        },
        {
            "utterance_id": "TEST-05",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Food & Grocery",
            "grievance_text": "Stuck in a useless chatbot loop for days after an overcharged bill; customer support closed my ticket with no refund.",
        },
        {
            "utterance_id": "TEST-06",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Small cart fee plus handling charge plus packaging fee collapsed under 'Taxes and Charges' is blatant drip pricing.",
        },
        {
            "utterance_id": "TEST-07",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Food & Grocery",
            "grievance_text": "A ₹5 charity donation added automatically without asking and a loyalty pass snuck into checkout without consent.",
        },
        {
            "utterance_id": "TEST-08",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Peak hour fee and high demand fee keep popping up at the last step along with a fake countdown timer creating false urgency.",
        },
        {
            "utterance_id": "TEST-09",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "E-Commerce Marketplace",
            "grievance_text": "Fake discounts everywhere — the crossed out price was raised yesterday and the coupon vanished right before payment.",
        },
        {
            "utterance_id": "TEST-10",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Food & Grocery",
            "grievance_text": "Tried to cancel membership after a trial, got caught in a subscription trap, and support refused refund so I filed on the National Consumer Helpline.",
        },
        {
            "utterance_id": "TEST-11",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Monsoon surge charge of ₹40 plus convenience fee and GST on fees makes ordering everyday milk ridiculous.",
        },
        {
            "utterance_id": "TEST-12",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "E-Commerce Marketplace",
            "grievance_text": "Surprise fee labeled platform fee and packaging fee only shows up after selecting UPI on the final payment screen.",
        },
        {
            "utterance_id": "TEST-13",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Cannot cancel an auto-included pass renewal and grievance ticket received no response for two weeks.",
        },
        {
            "utterance_id": "TEST-14",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "E-Commerce Marketplace",
            "grievance_text": "Refreshingly transparent checkout: exact upfront price shown on the product card, zero hidden charges, and smooth order experience.",
        },
        {
            "utterance_id": "TEST-15",
            "source_channel": "Calibration Rule Fixture",
            "platform_category": "Quick Commerce",
            "grievance_text": "Clear all-in price from the start with no surprise add-ons and helpful customer experience. Appreciate the honest billing.",
        },
    ]

    df = pd.DataFrame(utterances)
    df["is_calibration_fixture"] = True
    return df
