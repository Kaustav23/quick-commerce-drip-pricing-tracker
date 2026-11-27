"""Unit tests for Verdict Engine, Data Loader, Regulatory Benchmarks, and Offline NLP."""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path

import pandas as pd

# Ensure project root is importable when running pytest or python directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data_loader import (
    get_calibration_cart_fixtures,
    get_calibration_grievance_fixtures,
    get_cart_audit_template_csv,
    get_grievance_template_csv,
    validate_and_load_cart_csv,
    validate_and_load_grievance_csv,
)
from nlp_grievance_analyzer import (
    analyze_grievance_dataframe,
    analyze_grievance_text,
    compute_tfidf_top_terms,
)
from regulatory_benchmarks import (
    CCPA_13_DARK_PATTERNS,
    ECOMMERCE_RULES_2026,
    EMPIRICAL_BENCHMARKS,
)
from verdict_engine import (
    ReceiptAuditInput,
    build_platform_leaderboard,
    evaluate_cart_dataframe,
    evaluate_receipt,
)


def test_drip_inflation_and_gst_math() -> None:
    """Verify exact surcharge sum, 18% GST isolation, drip inflation %, and hidden burden %."""
    inp = ReceiptAuditInput(
        base_item_subtotal=200.0,
        handling_fee=15.0,
        platform_fee=5.0,
        rain_surge_fee=20.0,
        small_cart_fee=10.0,
        packaging_fee=0.0,
        unconsented_addon_fee=0.0,
        fee_revealed_at_checkout=True,
    )
    verdict = evaluate_receipt(inp)

    # S = 50.0, G_S = 18% of 50 = 9.0, Total Hidden = 59.0, Final = 259.0
    assert math.isclose(verdict.late_surcharge_total, 50.0, rel_tol=1e-6)
    assert math.isclose(verdict.gst_on_surcharges, 9.0, rel_tol=1e-6)
    assert math.isclose(verdict.total_hidden_cost, 59.0, rel_tol=1e-6)
    assert math.isclose(verdict.final_payable_amount, 259.0, rel_tol=1e-6)
    # Drip Inflation % = (59 / 200) * 100 = 29.5%
    assert math.isclose(verdict.drip_inflation_pct, 29.5, rel_tol=1e-6)
    # Hidden Burden % = (59 / 259) * 100 = 22.78%
    assert math.isclose(verdict.hidden_burden_pct, round((59.0 / 259.0) * 100.0, 2), rel_tol=1e-6)


def test_transparency_index_bounds_clean_and_worst_case() -> None:
    """Verify Transparency Index stays strictly within [0, 100] at both extremes."""
    clean = evaluate_receipt(ReceiptAuditInput(base_item_subtotal=400.0))
    assert clean.transparency_index == 100.0
    assert clean.rating_badge == "Transparent"
    assert clean.active_breach_count == 0

    worst = evaluate_receipt(
        ReceiptAuditInput(
            base_item_subtotal=100.0,
            handling_fee=20.0,
            platform_fee=15.0,
            rain_surge_fee=40.0,
            small_cart_fee=25.0,
            unconsented_addon_fee=49.0,
            fee_revealed_at_checkout=True,
            pre_ticked_addon_or_pass=True,
            opaque_fee_bundling=True,
            discount_lacks_30d_prior_price=True,
            false_urgency_or_interference=True,
            submitted_ccpa_self_declaration=True,
        )
    )
    # Deductions: 30 + 25 (capped) + 25 + 10 + 10 = 100 -> score = 0.0
    assert 0.0 <= worst.transparency_index <= 100.0
    assert worst.transparency_index == 0.0
    assert worst.rating_badge == "Severe CCPA Non-Compliance"


def test_zero_base_does_not_crash() -> None:
    """Ensure zero base subtotal never raises ZeroDivisionError or produces NaN."""
    v = evaluate_receipt(ReceiptAuditInput(base_item_subtotal=0.0, handling_fee=10.0))
    assert v.drip_inflation_pct == 0.0
    assert not math.isnan(v.drip_inflation_pct)
    assert not math.isnan(v.hidden_burden_pct)
    assert 0.0 <= v.transparency_index <= 100.0


def test_all_five_ccpa_legal_flags() -> None:
    """Verify each of the 5 deterministic CCPA / E-Commerce Rules (2026) flags triggers accurately."""
    v = evaluate_receipt(
        ReceiptAuditInput(
            base_item_subtotal=300.0,
            handling_fee=12.0,
            platform_fee=8.0,
            unconsented_addon_fee=49.0,
            fee_revealed_at_checkout=True,
            pre_ticked_addon_or_pass=True,
            opaque_fee_bundling=True,
            discount_lacks_30d_prior_price=True,
            submitted_ccpa_self_declaration=True,
        )
    )
    assert v.flag_drip_pricing is True
    assert v.flag_basket_sneaking is True
    assert v.flag_unrelated_bundled_fee is True
    assert v.flag_prior_price_discount is True
    assert v.flag_self_audit_contradiction is True
    assert v.active_breach_count == 5


def test_empty_dataframes_handled_gracefully() -> None:
    """Ensure empty DataFrames never crash verdict evaluation, leaderboard, or NLP."""
    empty_cart = pd.DataFrame()
    eval_empty = evaluate_cart_dataframe(empty_cart)
    assert eval_empty.empty
    lb_empty = build_platform_leaderboard(eval_empty)
    assert lb_empty.empty

    empty_griev = pd.DataFrame(columns=["utterance_id", "grievance_text"])
    nlp_empty = analyze_grievance_dataframe(empty_griev)
    assert nlp_empty.empty


def test_calibration_fixtures_and_csv_validation() -> None:
    """Verify Tier C fixture counts/tags and Tier B CSV validator behavior."""
    carts = get_calibration_cart_fixtures()
    assert len(carts) == 12
    assert bool(carts["is_calibration_fixture"].all())

    grievances = get_calibration_grievance_fixtures()
    assert len(grievances) == 15
    assert bool(grievances["is_calibration_fixture"].all())

    # Blank templates must return valid headers
    cart_tpl = get_cart_audit_template_csv()
    assert "base_item_subtotal" in cart_tpl and "unconsented_addon_fee" in cart_tpl
    griev_tpl = get_grievance_template_csv()
    assert "grievance_text" in griev_tpl

    # Missing column should fail cleanly
    bad_df, errs = validate_and_load_cart_csv(io.StringIO("order_id,base_item_subtotal\n1,200\n"))
    assert bad_df.empty and len(errs) >= 1

    # Valid round-trip upload of cart fixtures should pass with is_calibration_fixture=False
    csv_buf = io.StringIO(carts.drop(columns=["is_calibration_fixture"]).to_csv(index=False))
    ok_df, ok_errs = validate_and_load_cart_csv(csv_buf)
    assert ok_errs == [] and len(ok_df) == 12
    assert bool((~ok_df["is_calibration_fixture"]).all())

    # Valid grievance upload
    g_buf = io.StringIO(grievances.drop(columns=["is_calibration_fixture"]).to_csv(index=False))
    g_ok, g_errs = validate_and_load_grievance_csv(g_buf)
    assert g_errs == [] and len(g_ok) == 15


def test_nlp_dark_pattern_classification_and_negation_guard() -> None:
    """Verify multi-label CCPA NLP detection and transparent negation guard."""
    complaint = (
        "My cart jumped on the final payment screen due to a hidden handling fee, "
        "a ₹35 rain surge fee on a sunny day, and an auto-added membership pass without my consent!"
    )
    res = analyze_grievance_text(complaint)
    assert res.sentiment_label == "Negative"
    assert res.sentiment_compound < 0.0
    assert "Drip Pricing / Handling Fees" in res.detected_categories
    assert "Basket Sneaking / Auto-Passes" in res.detected_categories
    assert "Rain/Surge Fee Frustration" in res.detected_categories
    assert len(res.triggered_keywords) >= 3

    # Transparent testimonial with 'zero hidden charges' must NOT false-positive
    positive = "Transparent upfront pricing with zero hidden charges and smooth honest billing!"
    pos_res = analyze_grievance_text(positive)
    assert pos_res.sentiment_label == "Positive"
    assert pos_res.detected_categories == []
    assert pos_res.primary_category == "No Dark Pattern Detected / Transparent"

    # TF-IDF top terms should work on fixture corpus
    g_df = get_calibration_grievance_fixtures()
    tfidf_df = compute_tfidf_top_terms(g_df["grievance_text"].tolist(), top_n=8)
    assert not tfidf_df.empty and len(tfidf_df) <= 8


def test_verified_regulatory_benchmarks_integrity() -> None:
    """Ensure exact statutory and empirical constants match verified baseline."""
    assert len(CCPA_13_DARK_PATTERNS) == 13
    assert ECOMMERCE_RULES_2026["effective_date"] == "January 1, 2027"
    assert EMPIRICAL_BENCHMARKS["lc_nov2026_self_declared_fail_pct"].value == 74.0
    assert EMPIRICAL_BENCHMARKS["datum_jun2026_annual_loss_cr"].value == 28000.0


if __name__ == "__main__":
    # Allow running directly even if pytest is not installed in a minimal environment
    test_funcs = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in test_funcs:
        fn()
        print(f"PASS: {fn.__name__}")
    print(f"\nAll {len(test_funcs)} tests passed successfully.")
