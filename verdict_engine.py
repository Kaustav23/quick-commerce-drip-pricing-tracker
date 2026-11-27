"""Deterministic Mathematical & Legal Verdict Engine.

Computes exact drip-pricing inflation metrics, isolates 18% GST on checkout
surcharges, evaluates 5 deterministic CCPA / E-Commerce Rules (2026) breach
flags, and calculates the 0–100 Platform Transparency Index.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

import pandas as pd

GST_RATE_ON_SURCHARGES: float = 0.18


@dataclass(frozen=True)
class ReceiptAuditInput:
    """Structured checkout receipt inputs for a single audited order."""

    base_item_subtotal: float
    handling_fee: float = 0.0
    platform_fee: float = 0.0
    rain_surge_fee: float = 0.0
    small_cart_fee: float = 0.0
    packaging_fee: float = 0.0
    unconsented_addon_fee: float = 0.0
    fee_revealed_at_checkout: bool = False
    pre_ticked_addon_or_pass: bool = False
    opaque_fee_bundling: bool = False
    discount_lacks_30d_prior_price: bool = False
    false_urgency_or_interference: bool = False
    submitted_ccpa_self_declaration: bool = False


@dataclass(frozen=True)
class ReceiptVerdict:
    """Deterministic mathematical and statutory audit output for an order."""

    base_item_subtotal: float
    late_surcharge_total: float
    gst_on_surcharges: float
    total_hidden_cost: float
    final_payable_amount: float
    drip_inflation_pct: float
    hidden_burden_pct: float
    # 5 Deterministic CCPA Legal Flags
    flag_drip_pricing: bool
    flag_basket_sneaking: bool
    flag_unrelated_bundled_fee: bool
    flag_prior_price_discount: bool
    flag_self_audit_contradiction: bool
    active_breach_count: int
    # Transparency Index & Penalties
    penalty_upfront_disclosure: float
    penalty_drip_magnitude: float
    penalty_basket_sneaking: float
    penalty_opaque_bundling: float
    penalty_false_urgency: float
    transparency_index: float
    rating_badge: str
    rating_color: str
    plain_english_summary: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def get_transparency_badge(score: float) -> Tuple[str, str]:
    """Map a 0–100 Transparency Index score to a layman badge and hex color."""
    if score >= 85.0:
        return ("Transparent", "#15803D")
    if score >= 60.0:
        return ("Moderate Fee Friction", "#B45309")
    if score >= 35.0:
        return ("High Drip-Pricing Risk", "#C2410C")
    return ("Severe CCPA Non-Compliance", "#B91C1C")


def evaluate_receipt(inp: ReceiptAuditInput) -> ReceiptVerdict:
    """Run deterministic drip-pricing math, CCPA breach flags, and 0–100 scoring."""
    base = max(0.0, float(inp.base_item_subtotal))
    handling = max(0.0, float(inp.handling_fee))
    platform = max(0.0, float(inp.platform_fee))
    rain_surge = max(0.0, float(inp.rain_surge_fee))
    small_cart = max(0.0, float(inp.small_cart_fee))
    packaging = max(0.0, float(inp.packaging_fee))
    addon = max(0.0, float(inp.unconsented_addon_fee))

    # 1. Late-Revealed Surcharge Total (S)
    surcharge_total = round(
        handling + platform + rain_surge + small_cart + packaging + addon, 2
    )

    # 2. Incremental 18% GST on Surcharges (G_S)
    gst_on_surcharges = round(surcharge_total * GST_RATE_ON_SURCHARGES, 2)

    # 3. Total Hidden Cost & Final Payable Amount
    total_hidden_cost = round(surcharge_total + gst_on_surcharges, 2)
    final_payable = round(base + total_hidden_cost, 2)

    # 4. Drip Inflation Rate (%) & Hidden Fee Share of Final Bill (%)
    drip_inflation_pct = (
        round((total_hidden_cost / base) * 100.0, 2) if base > 0.0 else 0.0
    )
    hidden_burden_pct = (
        round((total_hidden_cost / final_payable) * 100.0, 2)
        if final_payable > 0.0
        else 0.0
    )

    # 5. CCPA Rule Breach Classifier (5 Deterministic Legal Flags)
    flag_drip_pricing = bool(inp.fee_revealed_at_checkout and total_hidden_cost > 0.0)
    flag_basket_sneaking = bool(inp.pre_ticked_addon_or_pass or addon > 0.0)
    flag_unrelated_bundled_fee = bool(
        inp.opaque_fee_bundling and (handling + platform) > 0.0
    )
    flag_prior_price_discount = bool(inp.discount_lacks_30d_prior_price)

    core_breach_count = sum(
        [
            int(flag_drip_pricing),
            int(flag_basket_sneaking),
            int(flag_unrelated_bundled_fee),
            int(flag_prior_price_discount),
        ]
    )
    flag_self_audit_contradiction = bool(
        inp.submitted_ccpa_self_declaration and core_breach_count >= 1
    )
    active_breach_count = core_breach_count + int(flag_self_audit_contradiction)

    # 6. Platform Transparency Index (0 to 100, clamped)
    penalty_upfront = 30.0 if flag_drip_pricing else 0.0
    penalty_magnitude = round(min(25.0, drip_inflation_pct * 1.0), 2)
    penalty_sneaking = 25.0 if flag_basket_sneaking else 0.0
    penalty_bundling = 10.0 if inp.opaque_fee_bundling else 0.0
    penalty_urgency = 10.0 if inp.false_urgency_or_interference else 0.0

    raw_score = 100.0 - (
        penalty_upfront
        + penalty_magnitude
        + penalty_sneaking
        + penalty_bundling
        + penalty_urgency
    )
    transparency_index = round(max(0.0, min(100.0, raw_score)), 2)
    badge, color = get_transparency_badge(transparency_index)

    # Plain-English verdict summary
    if total_hidden_cost == 0.0 and active_breach_count == 0:
        summary = (
            f"Clean checkout: ₹{base:,.2f} advertised equals ₹{final_payable:,.2f} paid, "
            "with zero hidden surcharges and no CCPA rule breaches detected."
        )
    else:
        summary = (
            f"Checkout jumped by ₹{total_hidden_cost:,.2f} (+{drip_inflation_pct:.1f}% above cart price, "
            f"including ₹{gst_on_surcharges:,.2f} in 18% GST on fees), triggering "
            f"{active_breach_count} CCPA/E-Commerce Rule flag(s) and a Transparency Score of "
            f"{transparency_index:.0f}/100 ({badge})."
        )

    return ReceiptVerdict(
        base_item_subtotal=round(base, 2),
        late_surcharge_total=surcharge_total,
        gst_on_surcharges=gst_on_surcharges,
        total_hidden_cost=total_hidden_cost,
        final_payable_amount=final_payable,
        drip_inflation_pct=drip_inflation_pct,
        hidden_burden_pct=hidden_burden_pct,
        flag_drip_pricing=flag_drip_pricing,
        flag_basket_sneaking=flag_basket_sneaking,
        flag_unrelated_bundled_fee=flag_unrelated_bundled_fee,
        flag_prior_price_discount=flag_prior_price_discount,
        flag_self_audit_contradiction=flag_self_audit_contradiction,
        active_breach_count=active_breach_count,
        penalty_upfront_disclosure=penalty_upfront,
        penalty_drip_magnitude=penalty_magnitude,
        penalty_basket_sneaking=penalty_sneaking,
        penalty_opaque_bundling=penalty_bundling,
        penalty_false_urgency=penalty_urgency,
        transparency_index=transparency_index,
        rating_badge=badge,
        rating_color=color,
        plain_english_summary=summary,
    )


def classify_basket_size(base_item_subtotal: float) -> str:
    """Categorize cart subtotal into standard layman basket size tiers."""
    if base_item_subtotal < 200.0:
        return "Small (< ₹200)"
    if base_item_subtotal <= 500.0:
        return "Medium (₹200–₹500)"
    return "Large (> ₹500)"


def evaluate_cart_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Vector-style row evaluation of a cart audit DataFrame.

    Safely returns an empty DataFrame with expected verdict columns if `df` is empty.
    """
    verdict_cols = [
        "late_surcharge_total",
        "gst_on_surcharges",
        "total_hidden_cost",
        "final_payable_amount",
        "drip_inflation_pct",
        "hidden_burden_pct",
        "flag_drip_pricing",
        "flag_basket_sneaking",
        "flag_unrelated_bundled_fee",
        "flag_prior_price_discount",
        "flag_self_audit_contradiction",
        "active_breach_count",
        "transparency_index",
        "rating_badge",
        "rating_color",
        "basket_size_tier",
    ]
    if df.empty:
        out = df.copy()
        for col in verdict_cols:
            out[col] = pd.Series(dtype="object")
        return out

    records: List[Dict[str, object]] = []
    for _, row in df.iterrows():
        inp = ReceiptAuditInput(
            base_item_subtotal=float(row.get("base_item_subtotal", 0.0) or 0.0),
            handling_fee=float(row.get("handling_fee", 0.0) or 0.0),
            platform_fee=float(row.get("platform_fee", 0.0) or 0.0),
            rain_surge_fee=float(row.get("rain_surge_fee", 0.0) or 0.0),
            small_cart_fee=float(row.get("small_cart_fee", 0.0) or 0.0),
            packaging_fee=float(row.get("packaging_fee", 0.0) or 0.0),
            unconsented_addon_fee=float(row.get("unconsented_addon_fee", 0.0) or 0.0),
            fee_revealed_at_checkout=bool(row.get("fee_revealed_at_checkout", False)),
            pre_ticked_addon_or_pass=bool(row.get("pre_ticked_addon_or_pass", False)),
            opaque_fee_bundling=bool(row.get("opaque_fee_bundling", False)),
            discount_lacks_30d_prior_price=bool(
                row.get("discount_lacks_30d_prior_price", False)
            ),
            false_urgency_or_interference=bool(
                row.get("false_urgency_or_interference", False)
            ),
            submitted_ccpa_self_declaration=bool(
                row.get("submitted_ccpa_self_declaration", False)
            ),
        )
        v = evaluate_receipt(inp)
        rec = v.to_dict()
        rec["basket_size_tier"] = classify_basket_size(inp.base_item_subtotal)
        records.append(rec)

    verdict_df = pd.DataFrame(records, index=df.index)
    # Keep original columns and append computed verdict metrics without duplicating base_item_subtotal
    new_cols = [c for c in verdict_df.columns if c not in df.columns]
    return pd.concat([df, verdict_df[new_cols]], axis=1)


def build_platform_leaderboard(evaluated_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate evaluated orders into a Platform Compliance Leaderboard."""
    if evaluated_df.empty:
        return pd.DataFrame(
            columns=[
                "platform_name",
                "platform_category",
                "orders_audited",
                "avg_transparency_index",
                "rating_badge",
                "avg_drip_inflation_pct",
                "avg_hidden_cost_inr",
                "self_declared_ccpa",
                "drip_pricing_breaches",
                "basket_sneaking_breaches",
                "bundled_fee_breaches",
                "prior_price_breaches",
                "self_audit_contradictions",
            ]
        )

    grouped = (
        evaluated_df.groupby(["platform_name", "platform_category"], as_index=False)
        .agg(
            orders_audited=("order_id", "count"),
            avg_transparency_index=("transparency_index", "mean"),
            avg_drip_inflation_pct=("drip_inflation_pct", "mean"),
            avg_hidden_cost_inr=("total_hidden_cost", "mean"),
            self_declared_ccpa=("submitted_ccpa_self_declaration", "any"),
            drip_pricing_breaches=("flag_drip_pricing", "sum"),
            basket_sneaking_breaches=("flag_basket_sneaking", "sum"),
            bundled_fee_breaches=("flag_unrelated_bundled_fee", "sum"),
            prior_price_breaches=("flag_prior_price_discount", "sum"),
            self_audit_contradictions=("flag_self_audit_contradiction", "sum"),
        )
        .sort_values("avg_transparency_index", ascending=False)
        .reset_index(drop=True)
    )
    grouped["avg_transparency_index"] = grouped["avg_transparency_index"].round(1)
    grouped["avg_drip_inflation_pct"] = grouped["avg_drip_inflation_pct"].round(1)
    grouped["avg_hidden_cost_inr"] = grouped["avg_hidden_cost_inr"].round(2)
    grouped["rating_badge"] = grouped["avg_transparency_index"].apply(
        lambda s: get_transparency_badge(float(s))[0]
    )
    return grouped


def build_legal_clause_matrix(verdict: ReceiptVerdict) -> List[Dict[str, str]]:
    """Map an individual or aggregate verdict to plain-English statutory clauses."""
    return [
        {
            "Rule / Clause": "CCPA 2023 Guidelines — Annexure 1, Clause 2 (Drip Pricing)",
            "Status": "Breach Flagged" if verdict.flag_drip_pricing else "Compliant",
            "Plain-English Meaning": (
                "Mandatory handling, platform, surge, or packaging fees were hidden until checkout."
                if verdict.flag_drip_pricing
                else "No late-revealed mandatory checkout surcharges detected."
            ),
        },
        {
            "Rule / Clause": "CCPA 2023 Guidelines — Annexure 1, Clause 3 (Basket Sneaking)",
            "Status": "Breach Flagged" if verdict.flag_basket_sneaking else "Compliant",
            "Plain-English Meaning": (
                "A paid membership pass, add-on, or donation was pre-selected without your explicit click."
                if verdict.flag_basket_sneaking
                else "No pre-ticked add-ons or auto-included memberships detected."
            ),
        },
        {
            "Rule / Clause": "E-Commerce (Amendment) Rules, 2026 — Rule 4 (Unrelated Bundled Fees)",
            "Status": "Breach Flagged" if verdict.flag_unrelated_bundled_fee else "Compliant",
            "Plain-English Meaning": (
                "Mandatory handling/platform fees were bundled under vague labels without clear itemization."
                if verdict.flag_unrelated_bundled_fee
                else "No opaque unrelated bundled fee structure detected."
            ),
        },
        {
            "Rule / Clause": "E-Commerce (Amendment) Rules, 2026 — Rule 4 (30-Day Prior-Price Rule)",
            "Status": "Breach Flagged" if verdict.flag_prior_price_discount else "Compliant",
            "Plain-English Meaning": (
                "Advertised discount did not show the 30-day lowest prior price reference."
                if verdict.flag_prior_price_discount
                else "No missing 30-day prior-price discount disclosure flagged."
            ),
        },
        {
            "Rule / Clause": "CCPA Self-Audit Credibility Check (Nov 2025 / 2026 Declarations)",
            "Status": (
                "Contradiction Flagged"
                if verdict.flag_self_audit_contradiction
                else "No Contradiction"
            ),
            "Plain-English Meaning": (
                "Platform declared itself 'dark-pattern-free' to CCPA yet triggered an active breach flag."
                if verdict.flag_self_audit_contradiction
                else "No contradiction against CCPA self-declaration observed in this order."
            ),
        },
    ]
