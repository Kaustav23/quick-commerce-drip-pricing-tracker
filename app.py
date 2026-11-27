"""Quick-Commerce Drip Pricing & Dark Pattern Tracker (Consumer Analytics + NLP).

Layman-friendly, production-grade Streamlit analytics dashboard built on a
strict three-tier zero-hallucination data architecture:
- Tier A: Verified statutory & empirical constants (`regulatory_benchmarks.py`)
- Tier B: Live user receipt calculator & CSV upload pipeline (`data_loader.py`)
- Tier C: Explicitly tagged calibration fixtures (`is_calibration_fixture = True`)
"""

from __future__ import annotations

from typing import List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_loader import (
    get_calibration_cart_fixtures,
    get_calibration_grievance_fixtures,
    get_cart_audit_template_csv,
    get_grievance_template_csv,
    validate_and_load_cart_csv,
    validate_and_load_grievance_csv,
)
from nlp_grievance_analyzer import (
    DARK_PATTERN_LEXICON,
    analyze_grievance_dataframe,
    analyze_grievance_text,
    compute_tfidf_top_terms,
)
from regulatory_benchmarks import (
    ACADEMIC_PAPERS,
    CCPA_13_DARK_PATTERNS,
    CCPA_2023_METADATA,
    CCPA_ENFORCEMENT_TIMELINE,
    ECOMMERCE_RULES_2026,
    EMPIRICAL_BENCHMARKS,
    ENFORCEMENT_PENALTIES_AUG_2026,
    SELF_DECLARED_PLATFORMS_NOV_2025,
)
from verdict_engine import (
    ReceiptAuditInput,
    build_legal_clause_matrix,
    build_platform_leaderboard,
    evaluate_cart_dataframe,
    evaluate_receipt,
)

# ---------------------------------------------------------------------------
# Page Configuration & Clean High-Contrast Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Quick-Commerce Drip Pricing & Dark Pattern Tracker",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

FIXTURE_BANNER_TEXT = (
    "Showing Calibrated Rule-Testing Scenarios — Upload your own "
    "`cart_audit_observations.csv` or use the Live Receipt Calculator below to audit real orders."
)

st.markdown(
    """
    <style>
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 16px 18px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
            min-height: 138px;
        }
        .kpi-title {
            font-size: 0.85rem;
            font-weight: 600;
            color: #475569;
            margin-bottom: 6px;
        }
        .kpi-value {
            font-size: 1.9rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.15;
            margin-bottom: 8px;
        }
        .kpi-subtitle {
            font-size: 0.78rem;
            color: #64748B;
            line-height: 1.35;
        }
        .fixture-banner {
            background: #FFFBEB;
            border-left: 4px solid #D97706;
            color: #78350F;
            padding: 10px 14px;
            border-radius: 6px;
            font-size: 0.88rem;
            margin-bottom: 14px;
        }
        .verdict-pill {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.85rem;
            color: #FFFFFF;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_fixture_banner(is_fixture: bool) -> None:
    """Render the mandatory transparency banner whenever fixture data is displayed."""
    if is_fixture:
        st.markdown(
            f'<div class="fixture-banner">ℹ️ <strong>Calibration Mode:</strong> {FIXTURE_BANNER_TEXT}</div>',
            unsafe_allow_html=True,
        )


def render_kpi_card(title: str, value: str, subtitle: str, accent: str = "#0F172A") -> None:
    """Render a clean layman-friendly KPI card with a plain-English subtitle."""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">{title}</div>
            <div class="kpi-value" style="color: {accent};">{value}</div>
            <div class="kpi-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_waterfall_chart(
    base: float,
    handling: float,
    platform: float,
    rain_surge: float,
    small_cart: float,
    packaging: float,
    unconsented_addon: float,
    gst_on_fees: float,
    title: str,
) -> go.Figure:
    """Build a high-contrast Plotly waterfall chart showing checkout price inflation."""
    labels = [
        "Base Item Price",
        "Handling Fee",
        "Platform Fee",
        "Rain / Surge Fee",
        "Small-Cart Fee",
        "Packaging Fee",
        "Unconsented Add-On",
        "18% GST on Fees",
        "Final Payable",
    ]
    values = [
        base,
        handling,
        platform,
        rain_surge,
        small_cart,
        packaging,
        unconsented_addon,
        gst_on_fees,
        0.0,
    ]
    measures = [
        "absolute",
        "relative",
        "relative",
        "relative",
        "relative",
        "relative",
        "relative",
        "relative",
        "total",
    ]
    final_total = base + handling + platform + rain_surge + small_cart + packaging + unconsented_addon + gst_on_fees
    text_labels = [
        f"₹{base:,.0f}",
        f"+₹{handling:,.0f}" if handling > 0 else "₹0",
        f"+₹{platform:,.0f}" if platform > 0 else "₹0",
        f"+₹{rain_surge:,.0f}" if rain_surge > 0 else "₹0",
        f"+₹{small_cart:,.0f}" if small_cart > 0 else "₹0",
        f"+₹{packaging:,.0f}" if packaging > 0 else "₹0",
        f"+₹{unconsented_addon:,.0f}" if unconsented_addon > 0 else "₹0",
        f"+₹{gst_on_fees:,.2f}" if gst_on_fees > 0 else "₹0",
        f"₹{final_total:,.2f}",
    ]

    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=measures,
            x=labels,
            y=values,
            text=text_labels,
            textposition="outside",
            connector={"line": {"color": "#94A3B8", "width": 1.2}},
            increasing={"marker": {"color": "#DC2626"}},
            totals={"marker": {"color": "#1E3A8A"}},
            hovertemplate="<b>%{x}</b><br>Amount: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=title,
        yaxis_title="Amount (₹)",
        xaxis_title="Checkout Step",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(t=60, b=50, l=50, r=20),
        height=430,
        yaxis=dict(tickprefix="₹", gridcolor="#E2E8F0"),
        showlegend=False,
    )
    return fig


# ---------------------------------------------------------------------------
# Sidebar Controls & Dataset Source Switcher
# ---------------------------------------------------------------------------
st.sidebar.title("Controls & Data Source")

data_mode = st.sidebar.radio(
    "Choose Audit Dataset",
    options=[
        "Calibrated Rule-Testing Scenarios",
        "Upload Your Own Audit CSV",
    ],
    index=0,
    help="Switch between built-in rule-testing scenarios and your own audited checkout receipts.",
)

is_cart_fixture = True
raw_cart_df = get_calibration_cart_fixtures()

if data_mode == "Upload Your Own Audit CSV":
    uploaded_cart = st.sidebar.file_uploader(
        "Upload `cart_audit_observations.csv`",
        type=["csv"],
        help="Download the blank template from Tab 5 to match the exact schema.",
    )
    if uploaded_cart is not None:
        parsed_df, errs = validate_and_load_cart_csv(uploaded_cart)
        if errs:
            for err in errs:
                st.sidebar.error(err)
            st.sidebar.warning("Falling back to Calibrated Rule-Testing Scenarios until CSV errors are fixed.")
        else:
            raw_cart_df = parsed_df
            is_cart_fixture = False
            st.sidebar.success(f"Loaded {len(raw_cart_df)} real audited receipt(s).")
    else:
        st.sidebar.info("No CSV uploaded yet — displaying Calibrated Rule-Testing Scenarios.")

evaluated_all_df = evaluate_cart_dataframe(raw_cart_df)

st.sidebar.subheader("Filter Audited Orders")
all_categories = sorted(evaluated_all_df["platform_category"].dropna().unique().tolist())
all_times = sorted(evaluated_all_df["order_time_slot"].dropna().unique().tolist())
all_baskets = ["Small (< ₹200)", "Medium (₹200–₹500)", "Large (> ₹500)"]

selected_categories = st.sidebar.multiselect(
    "Platform Category",
    options=all_categories,
    default=all_categories,
)
selected_times = st.sidebar.multiselect(
    "Order Time / Condition",
    options=all_times,
    default=all_times,
)
selected_baskets = st.sidebar.multiselect(
    "Cart Basket Size",
    options=all_baskets,
    default=all_baskets,
)

filtered_df = evaluated_all_df[
    evaluated_all_df["platform_category"].isin(selected_categories)
    & evaluated_all_df["order_time_slot"].isin(selected_times)
    & evaluated_all_df["basket_size_tier"].isin(selected_baskets)
].copy()

with st.sidebar.expander("How to Read This Dashboard", expanded=False):
    st.markdown(
        """
        - **Drip Pricing** means an app shows a low price in your cart, then quietly adds handling, platform, rain, or packaging fees on the final payment screen.
        - **18% GST on Fees** is extra tax charged *only* on those checkout fees (separate from item MRP GST).
        - **Transparency Score (0–100)**: Starts at 100 and deducts points for late fees, high bill inflation, pre-ticked passes, opaque bundling, and countdown timers.
        - **Real Audits**: Use Tab 1's Live Calculator for a single order, or upload your own CSV of screenshots/receipts anytime.
        """
    )

# ---------------------------------------------------------------------------
# Header & Global Top KPI Strip
# ---------------------------------------------------------------------------
st.title("Quick-Commerce Drip Pricing & Dark Pattern Tracker")
st.caption(
    "Consumer Analytics + Deterministic NLP • Grounded in India's CCPA Dark Patterns Guidelines (2023) "
    "& Consumer Protection (E-Commerce) (Amendment) Rules (2026)"
)

render_fixture_banner(is_cart_fixture)

if not filtered_df.empty:
    avg_drip_pct = float(filtered_df["drip_inflation_pct"].mean())
    avg_hidden_inr = float(filtered_df["total_hidden_cost"].mean())
    avg_score = float(filtered_df["transparency_index"].mean())
    kpi_jump_str = f"+{avg_drip_pct:.1f}%"
    kpi_hidden_str = f"₹{avg_hidden_inr:,.2f}"
    kpi_score_str = f"{avg_score:.1f} / 100"
    score_color = "#15803D" if avg_score >= 85 else ("#B45309" if avg_score >= 60 else "#B91C1C")
else:
    kpi_jump_str = "—"
    kpi_hidden_str = "—"
    kpi_score_str = "—"
    score_color = "#64748B"

credibility_gap_val = EMPIRICAL_BENCHMARKS["lc_nov2026_self_declared_fail_pct"].value

col1, col2, col3, col4 = st.columns(4)
with col1:
    render_kpi_card(
        "Average Checkout Price Jump (%)",
        kpi_jump_str,
        "How much higher the final payment screen is compared to the item prices you saw in your cart.",
        accent="#C2410C",
    )
with col2:
    render_kpi_card(
        "Extra Hidden Cost per Order (₹)",
        kpi_hidden_str,
        "Rupees added at checkout via handling, platform, rain/surge fees, and 18% GST on those fees.",
        accent="#B91C1C",
    )
with col3:
    render_kpi_card(
        "Platform Transparency Score (0–100)",
        kpi_score_str,
        "100 means zero hidden fees; below 60 means the app relies heavily on late checkout charges.",
        accent=score_color,
    )
with col4:
    render_kpi_card(
        "Self-Audit Credibility Gap (%)",
        f"{credibility_gap_val:.0f}%",
        "Share of platforms that claimed to be 'dark-pattern-free' to regulators yet still failed independent audits (74% in Nov 2026).",
        accent="#1E3A8A",
    )

st.write("")

# ---------------------------------------------------------------------------
# 5 Comprehensive Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "1. Receipt & Drip Price Breakdown",
        "2. CCPA Verdict Engine & Scorecard",
        "3. Consumer Grievance NLP Tracker",
        "4. National Research & Evidence Hub",
        "5. Methodology, Citations & Templates",
    ]
)

# ===========================================================================
# TAB 1: Receipt & Drip Price Breakdown (Visual Anatomy)
# ===========================================================================
with tab1:
    st.subheader("Visual Anatomy of a Checkout Price Jump")
    render_fixture_banner(is_cart_fixture)

    if filtered_df.empty:
        st.info(
            "No audited orders match your current sidebar filters. Select at least one Platform Category, "
            "Order Time, and Basket Size in the sidebar to view charts."
        )
    else:
        c_left, c_right = st.columns([1.2, 1.0])

        with c_left:
            scenario_options = filtered_df["order_id"] + " — " + filtered_df["scenario_label"]
            selected_label = st.selectbox(
                "Select an Audited Scenario to Inspect Step-by-Step",
                options=scenario_options.tolist(),
                index=0,
            )
            chosen_id = selected_label.split(" — ")[0]
            row = filtered_df[filtered_df["order_id"] == chosen_id].iloc[0]

            wf_fig = build_waterfall_chart(
                base=float(row["base_item_subtotal"]),
                handling=float(row["handling_fee"]),
                platform=float(row["platform_fee"]),
                rain_surge=float(row["rain_surge_fee"]),
                small_cart=float(row["small_cart_fee"]),
                packaging=float(row["packaging_fee"]),
                unconsented_addon=float(row["unconsented_addon_fee"]),
                gst_on_fees=float(row["gst_on_surcharges"]),
                title=f"Checkout Waterfall: {row['scenario_label']}",
            )
            st.plotly_chart(wf_fig, use_container_width=True)

            st.caption(
                f"**Plain-English Verdict:** Base cart ₹{row['base_item_subtotal']:,.2f} → "
                f"Final bill ₹{row['final_payable_amount']:,.2f} "
                f"(+{row['drip_inflation_pct']:.1f}% jump; {row['hidden_burden_pct']:.1f}% of final bill is hidden fees & GST). "
                f"Transparency Score: **{row['transparency_index']:.0f}/100 ({row['rating_badge']})**."
            )

        with c_right:
            curve_df = filtered_df.sort_values("base_item_subtotal")
            fig_curve = px.scatter(
                curve_df,
                x="base_item_subtotal",
                y="drip_inflation_pct",
                size="total_hidden_cost",
                color="platform_category",
                hover_name="scenario_label",
                hover_data={
                    "base_item_subtotal": ":,.0f",
                    "total_hidden_cost": ":,.2f",
                    "drip_inflation_pct": ":.1f",
                    "transparency_index": ":.0f",
                },
                labels={
                    "base_item_subtotal": "Base Item Cart Price (₹)",
                    "drip_inflation_pct": "Drip Inflation Jump (%)",
                    "platform_category": "Category",
                },
                title="Small-Basket Penalty Curve: Why Smaller Carts Pay the Highest % Jump",
                color_discrete_sequence=["#DC2626", "#2563EB", "#D97706"],
            )
            fig_curve.update_traces(marker=dict(opacity=0.88, line=dict(width=1, color="#0F172A")))
            fig_curve.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                height=430,
                xaxis=dict(tickprefix="₹", gridcolor="#E2E8F0"),
                yaxis=dict(ticksuffix="%", gridcolor="#E2E8F0"),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
            )
            st.plotly_chart(fig_curve, use_container_width=True)
            st.caption(
                "Fixed rupee charges (₹15–₹40 handling, small-cart, and rain fees) hit small baskets (< ₹200) "
                "with 18–35% bill inflation compared to 4–8% on larger baskets."
            )

    st.subheader("Audit Your Own Receipt (Live Calculator)")
    st.markdown(
        "Enter the numbers from any real checkout screen below to instantly compute your **Drip Inflation %**, "
        "**18% GST on Fees**, **Transparency Score (0–100)**, and **CCPA Legal Violations**."
    )

    calc_c1, calc_c2, calc_c3 = st.columns(3)
    with calc_c1:
        u_base = st.number_input("Base Item Subtotal (₹)", min_value=1.0, value=280.0, step=10.0)
        u_handling = st.number_input("Handling Fee (₹)", min_value=0.0, value=14.0, step=1.0)
        u_platform = st.number_input("Platform / Convenience Fee (₹)", min_value=0.0, value=6.0, step=1.0)
    with calc_c2:
        u_rain = st.number_input("Rain / High-Demand Surge Fee (₹)", min_value=0.0, value=25.0, step=5.0)
        u_small = st.number_input("Small-Cart Fee (₹)", min_value=0.0, value=0.0, step=5.0)
        u_pack = st.number_input("Packaging Fee (₹)", min_value=0.0, value=5.0, step=1.0)
    with calc_c3:
        u_addon = st.number_input("Auto-Added Pass / Donation (₹)", min_value=0.0, value=0.0, step=5.0)
        u_late = st.checkbox("Fees revealed only at checkout?", value=True)
        u_preticket = st.checkbox("Pass / add-on was pre-ticked?", value=(u_addon > 0))
        u_opaque = st.checkbox("Fees bundled under vague 'Taxes & Charges'?", value=True)
        u_prior = st.checkbox("Discount lacked 30-day lowest prior price?", value=False)
        u_urgency = st.checkbox("Countdown timer / dark-pattern nudge shown?", value=False)
        u_self_decl = st.checkbox("Platform submitted CCPA self-declaration?", value=True)

    live_verdict = evaluate_receipt(
        ReceiptAuditInput(
            base_item_subtotal=u_base,
            handling_fee=u_handling,
            platform_fee=u_platform,
            rain_surge_fee=u_rain,
            small_cart_fee=u_small,
            packaging_fee=u_pack,
            unconsented_addon_fee=u_addon,
            fee_revealed_at_checkout=u_late,
            pre_ticked_addon_or_pass=u_preticket,
            opaque_fee_bundling=u_opaque,
            discount_lacks_30d_prior_price=u_prior,
            false_urgency_or_interference=u_urgency,
            submitted_ccpa_self_declaration=u_self_decl,
        )
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Final Payable", f"₹{live_verdict.final_payable_amount:,.2f}", f"+₹{live_verdict.total_hidden_cost:,.2f}")
    m2.metric("Drip Inflation %", f"+{live_verdict.drip_inflation_pct:.1f}%", f"{live_verdict.hidden_burden_pct:.1f}% of bill")
    m3.metric("18% GST on Fees", f"₹{live_verdict.gst_on_surcharges:,.2f}", f"On ₹{live_verdict.late_surcharge_total:,.2f} fees")
    m4.metric("Transparency Score", f"{live_verdict.transparency_index:.0f} / 100", live_verdict.rating_badge)

    st.markdown(
        f'<span class="verdict-pill" style="background:{live_verdict.rating_color};">'
        f"{live_verdict.rating_badge} ({live_verdict.transparency_index:.0f}/100)</span> &nbsp; "
        f"{live_verdict.plain_english_summary}",
        unsafe_allow_html=True,
    )

    live_wf = build_waterfall_chart(
        base=u_base,
        handling=u_handling,
        platform=u_platform,
        rain_surge=u_rain,
        small_cart=u_small,
        packaging=u_pack,
        unconsented_addon=u_addon,
        gst_on_fees=live_verdict.gst_on_surcharges,
        title="Your Audited Receipt: Step-by-Step Price Jump",
    )
    st.plotly_chart(live_wf, use_container_width=True)
    st.dataframe(pd.DataFrame(build_legal_clause_matrix(live_verdict)), use_container_width=True, hide_index=True)

# ===========================================================================
# TAB 2: CCPA Verdict Engine & Compliance Scorecard
# ===========================================================================
with tab2:
    st.subheader("Platform Transparency Leaderboard & CCPA Breach Matrix")
    render_fixture_banner(is_cart_fixture)

    if filtered_df.empty:
        st.info("No audited orders match your current filters. Adjust sidebar selections to view the scorecard.")
    else:
        leaderboard = build_platform_leaderboard(filtered_df)

        fig_lb = px.bar(
            leaderboard.sort_values("avg_transparency_index", ascending=True),
            x="avg_transparency_index",
            y="platform_name",
            color="rating_badge",
            orientation="h",
            text="avg_transparency_index",
            color_discrete_map={
                "Transparent": "#15803D",
                "Moderate Fee Friction": "#B45309",
                "High Drip-Pricing Risk": "#C2410C",
                "Severe CCPA Non-Compliance": "#B91C1C",
            },
            labels={
                "avg_transparency_index": "Platform Transparency Index (0–100)",
                "platform_name": "Platform / Archetype",
                "rating_badge": "Rating",
            },
            title="Platform Transparency Index Leaderboard (Higher = More Transparent)",
        )
        fig_lb.update_traces(texttemplate="%{text:.1f}", textposition="outside")
        fig_lb.update_layout(
            xaxis=dict(range=[0, 110], gridcolor="#E2E8F0"),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=380,
        )
        st.plotly_chart(fig_lb, use_container_width=True)

        display_lb = leaderboard.rename(
            columns={
                "platform_name": "Platform / Archetype",
                "platform_category": "Category",
                "orders_audited": "Orders",
                "avg_transparency_index": "Score (0–100)",
                "rating_badge": "Rating Badge",
                "avg_drip_inflation_pct": "Avg Jump (%)",
                "avg_hidden_cost_inr": "Avg Hidden Cost (₹)",
                "self_declared_ccpa": "CCPA Self-Declared?",
                "drip_pricing_breaches": "Drip Flags",
                "basket_sneaking_breaches": "Sneaking Flags",
                "bundled_fee_breaches": "Bundled Fee Flags",
                "prior_price_breaches": "Prior-Price Flags",
                "self_audit_contradictions": "Self-Audit Contradictions",
            }
        )
        st.dataframe(display_lb, use_container_width=True, hide_index=True)

    st.subheader("Statutory Mapping: CCPA 2023 Guidelines & E-Commerce (Amendment) Rules, 2026")
    st.markdown(
        f"**Effective Date Alert:** The **{ECOMMERCE_RULES_2026['title']}** "
        f"(notified {ECOMMERCE_RULES_2026['notification_date']}) amends {ECOMMERCE_RULES_2026['amends']} "
        f"and enters into force on **{ECOMMERCE_RULES_2026['effective_date']}**."
    )
    rules_df = pd.DataFrame(ECOMMERCE_RULES_2026["provisions"]).rename(
        columns={
            "clause": "Statutory Provision",
            "requirement": "Legal Mandate",
            "layman_meaning": "What It Means for Everyday Shoppers",
        }
    )
    st.dataframe(rules_df, use_container_width=True, hide_index=True)

    with st.expander("View All 13 Prohibited Dark Patterns (CCPA Guidelines, Nov 30, 2023)", expanded=False):
        dp_df = pd.DataFrame(
            [
                {
                    "#": dp.number,
                    "Dark Pattern": dp.name,
                    "Clause": dp.annexure_clause,
                    "Plain-English Meaning": dp.layman_explanation,
                    "Checkout Example": dp.checkout_example,
                }
                for dp in CCPA_13_DARK_PATTERNS
            ]
        )
        st.dataframe(dp_df, use_container_width=True, hide_index=True)

# ===========================================================================
# TAB 3: Consumer Grievance NLP & Complaint Tracker
# ===========================================================================
with tab3:
    st.subheader("Offline Consumer Grievance NLP & Dark Pattern Classifier")

    griev_upload = st.file_uploader(
        "Optional: Upload your own `grievance_text_template.csv` (Reddit/Play Store/NCH exports)",
        type=["csv"],
        key="grievance_csv_uploader",
    )

    is_griev_fixture = True
    raw_griev_df = get_calibration_grievance_fixtures()
    if griev_upload is not None:
        parsed_g, g_errs = validate_and_load_grievance_csv(griev_upload)
        if g_errs:
            for err in g_errs:
                st.error(err)
        else:
            raw_griev_df = parsed_g
            is_griev_fixture = False
            st.success(f"Loaded {len(raw_griev_df)} user-supplied consumer grievance records.")

    render_fixture_banner(is_griev_fixture)
    nlp_df = analyze_grievance_dataframe(raw_griev_df)

    if nlp_df.empty:
        st.info("No grievance text available to analyze.")
    else:
        # Multi-label category frequency counts
        cat_counts: List[dict] = []
        for cat_name in DARK_PATTERN_LEXICON.keys():
            count = int(nlp_df["detected_categories_str"].str.contains(cat_name, regex=False).sum())
            cat_counts.append({"Category": cat_name, "Mentions": count})
        cat_df = pd.DataFrame(cat_counts).sort_values("Mentions", ascending=True)

        g1, g2 = st.columns(2)
        with g1:
            fig_topics = px.bar(
                cat_df,
                x="Mentions",
                y="Category",
                orientation="h",
                text="Mentions",
                title="Multi-Label CCPA Dark Pattern Topic Breakdown",
                color_discrete_sequence=["#1D4ED8"],
            )
            fig_topics.update_traces(textposition="outside")
            fig_topics.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                xaxis=dict(gridcolor="#E2E8F0"),
                height=380,
            )
            st.plotly_chart(fig_topics, use_container_width=True)

        with g2:
            fig_sent = px.scatter(
                nlp_df,
                x="sentiment_compound",
                y="lexicon_severity_score",
                color="primary_category",
                hover_name="utterance_id",
                hover_data={"grievance_text": True, "triggered_keywords_str": True},
                labels={
                    "sentiment_compound": "VADER Sentiment Score (-1 = Most Negative, +1 = Most Positive)",
                    "lexicon_severity_score": "Dark-Pattern Keyword Severity",
                    "primary_category": "Primary Category",
                },
                title="Sentiment vs. Financial Pain (Complaint Negativity vs. Pattern Severity)",
            )
            fig_sent.add_vline(x=0.0, line_dash="dash", line_color="#94A3B8")
            fig_sent.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                xaxis=dict(range=[-1.05, 1.05], gridcolor="#E2E8F0"),
                yaxis=dict(gridcolor="#E2E8F0"),
                height=380,
                legend=dict(orientation="h", yanchor="bottom", y=-0.35, xanchor="center", x=0.5),
            )
            st.plotly_chart(fig_sent, use_container_width=True)

        with st.expander("View Classified Utterances & Top TF-IDF Terms", expanded=False):
            st.dataframe(
                nlp_df[
                    [
                        "utterance_id",
                        "platform_category",
                        "sentiment_compound",
                        "sentiment_label",
                        "primary_category",
                        "triggered_keywords_str",
                        "grievance_text",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
            tfidf_df = compute_tfidf_top_terms(nlp_df["grievance_text"].tolist(), top_n=10)
            if not tfidf_df.empty:
                st.markdown("**Top TF-IDF Salient Terms Across Corpus**")
                st.dataframe(tfidf_df, use_container_width=True, hide_index=True)

    st.subheader("Test Any Complaint or Review (Live Offline NLP Box)")
    sample_text = (
        "My ₹220 order jumped to ₹285 on the final payment screen after adding a hidden handling fee, "
        "₹30 rain surge fee on a sunny day, and a pre-ticked ₹49 membership pass without my consent!"
    )
    user_complaint = st.text_area(
        "Paste any Reddit comment, Play Store review, or consumer complaint:",
        value=sample_text,
        height=105,
    )
    if user_complaint.strip():
        res = analyze_grievance_text(user_complaint)
        r1, r2, r3 = st.columns(3)
        r1.metric("Sentiment Score", f"{res.sentiment_compound:+.3f}", res.sentiment_label)
        r2.metric("Primary Dark Pattern", res.primary_category)
        r3.metric("Keywords Triggered", str(len(res.triggered_keywords)), f"Severity: {res.lexicon_severity_score:.1f}")

        st.markdown(
            f"**All Detected Categories:** {', '.join(res.detected_categories) if res.detected_categories else 'None (Transparent / Neutral)'}"
        )
        st.markdown(
            f"**Triggered Keywords:** `{', '.join(res.triggered_keywords) if res.triggered_keywords else 'None'}`"
        )
        if res.mapped_ccpa_clauses:
            st.markdown("**Mapped Statutory Clauses:** " + " • ".join(res.mapped_ccpa_clauses))

# ===========================================================================
# TAB 4: National Research & Regulatory Evidence Hub
# ===========================================================================
with tab4:
    st.subheader("Verified National Audits & Regulatory Evidence (2025–2026)")
    st.caption(
        "Tier A verified figures only — exact citations, sample sizes, and dates from LocalCircles, "
        "Datum Intelligence, CCPA/PIB disclosures, and peer-reviewed academic literature."
    )

    e1, e2 = st.columns(2)

    with e1:
        lc_chart_df = pd.DataFrame(
            [
                {"Metric": "Listed Platforms with Dark Patterns (102/108)", "Rate (%)": 94.0, "Group": "Prevalence"},
                {"Metric": "Self-Declared Firms Still Non-Compliant (23/31)", "Rate (%)": 74.0, "Group": "Credibility Gap"},
                {"Metric": "Platforms Using Forced Action (237)", "Rate (%)": 67.0, "Group": "Prevalence"},
                {"Metric": "Platforms Using Drip Pricing (222)", "Rate (%)": 63.0, "Group": "Prevalence"},
                {"Metric": "E-Commerce Sector Compliance", "Rate (%)": 17.0, "Group": "Compliance"},
                {"Metric": "Quick-Commerce Sector Compliance", "Rate (%)": 14.0, "Group": "Compliance"},
            ]
        )
        fig_lc = px.bar(
            lc_chart_df.sort_values("Rate (%)", ascending=True),
            x="Rate (%)",
            y="Metric",
            color="Group",
            orientation="h",
            text="Rate (%)",
            title="LocalCircles National Audit (Nov 2026): Dark Patterns vs. Compliance",
            color_discrete_map={
                "Prevalence": "#DC2626",
                "Credibility Gap": "#C2410C",
                "Compliance": "#15803D",
            },
        )
        fig_lc.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
        fig_lc.update_layout(
            xaxis=dict(range=[0, 108], ticksuffix="%", gridcolor="#E2E8F0"),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=400,
        )
        st.plotly_chart(fig_lc, use_container_width=True)

    with e2:
        datum_df = pd.DataFrame(
            [
                {"Indicator": "Buyers Losing ₹78–₹87/Month", "Percent": 88.0},
                {"Indicator": "Shoppers Still Misled (Awareness Paradox)", "Percent": 85.0},
                {"Indicator": "Shoppers Aware of Dark Patterns", "Percent": 81.0},
                {"Indicator": "Willing to Pay More for Transparent Apps", "Percent": 74.0},
                {"Indicator": "Platforms Revealing Fees Only at Final Step", "Percent": 69.0},
                {"Indicator": "Online Payment Users Facing Drip Pricing (2026)", "Percent": 63.0},
                {"Indicator": "Online Payment Users Facing Drip Pricing (2024)", "Percent": 52.0},
            ]
        )
        fig_datum = px.bar(
            datum_df.sort_values("Percent", ascending=True),
            x="Percent",
            y="Indicator",
            orientation="h",
            text="Percent",
            title="Datum Intelligence (June 2026; n=2,590+ across 50 Cities)",
            color_discrete_sequence=["#1E40AF"],
        )
        fig_datum.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
        fig_datum.update_layout(
            xaxis=dict(range=[0, 102], ticksuffix="%", gridcolor="#E2E8F0"),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=400,
        )
        st.plotly_chart(fig_datum, use_container_width=True)

    d1, d2, d3 = st.columns(3)
    d1.metric("Annual Consumer Loss (India)", "₹28,000 Cr", "Datum Intelligence (June 2026)")
    d2.metric("E-Commerce GMV at Risk", "₹55,000+ Cr", "Datum Intelligence (June 2026)")
    d3.metric("CCPA Enforcement Penalties", "~₹20 Lakh", "Incl. ₹7L on Zepto (Aug 2026)")

    st.subheader("CCPA Enforcement Timeline & Self-Declaration Record (2023–2026)")
    st.dataframe(pd.DataFrame(CCPA_ENFORCEMENT_TIMELINE), use_container_width=True, hide_index=True)

    st.markdown(
        "**Leading Platforms That Submitted Nov 20, 2025 Self-Audit Declarations (PIB Delhi, 26 total):** "
        + ", ".join(SELF_DECLARED_PLATFORMS_NOV_2025)
    )
    st.dataframe(pd.DataFrame(ENFORCEMENT_PENALTIES_AUG_2026), use_container_width=True, hide_index=True)

    st.subheader("Behavioral Economics Foundation (Peer-Reviewed Research)")
    for paper in ACADEMIC_PAPERS:
        st.markdown(
            f"- **{paper['citation']}** (`{paper['doi']}`) — {paper['key_finding']} *{paper['relevance']}*"
        )

# ===========================================================================
# TAB 5: Audit Methodology, Legal Citations & CSV Templates
# ===========================================================================
with tab5:
    st.subheader("Download Blank CSV Templates (Tier B Live Audit Pipeline)")
    st.markdown(
        "Collect your own checkout receipts (from screenshots/PDF invoices) or consumer complaints "
        "(e.g., PRAW Reddit exports or Play Store reviews), fill in these blank templates, and upload "
        "them in the sidebar or Tab 3."
    )

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="Download `cart_audit_template.csv`",
            data=get_cart_audit_template_csv(),
            file_name="cart_audit_template.csv",
            mime="text/csv",
        )
        st.caption(
            "Log one row per audited checkout: base item subtotal, each fee component (₹), "
            "and TRUE/FALSE flags for checkout disclosure, pre-ticked passes, and bundling."
        )
    with dl2:
        st.download_button(
            label="Download `grievance_text_template.csv`",
            data=get_grievance_template_csv(),
            file_name="grievance_text_template.csv",
            mime="text/csv",
        )
        st.caption(
            "Log one row per complaint or review (`utterance_id`, `source_channel`, "
            "`platform_category`, `grievance_text`) for offline VADER + CCPA NLP scoring."
        )

    st.subheader("Exact Mathematical Formulas (Transparent & Auditable)")
    st.latex(r"S = F_{\text{handling}} + F_{\text{platform}} + F_{\text{rain/surge}} + F_{\text{small\_cart}} + F_{\text{packaging}} + F_{\text{unconsented\_addon}}")
    st.latex(r"G_S = 0.18 \times S \quad (\text{18\% GST on non-exempt checkout surcharges})")
    st.latex(r"\text{Drip Inflation (\%)} = \frac{S + G_S}{B} \times 100 \qquad \text{Hidden Burden (\%)} = \frac{S + G_S}{B + S + G_S} \times 100")

    st.subheader("Statutory & Empirical Reference Summary")
    st.markdown(
        f"""
        1. **{CCPA_2023_METADATA['title']}** — {CCPA_2023_METADATA['authority']}, notified {CCPA_2023_METADATA['notification_date']} under {CCPA_2023_METADATA['statutory_basis']}.
        2. **{ECOMMERCE_RULES_2026['title']}** — Amends {ECOMMERCE_RULES_2026['amends']}; notified {ECOMMERCE_RULES_2026['notification_date']}; enters into force {ECOMMERCE_RULES_2026['effective_date']}.
        3. **CCPA Self-Audit Advisory & PIB Disclosures (2025–2026)** — Advisory dated June 5, 2025; PIB Delhi release dated Nov 20, 2025 (26 platforms); Ministry of Consumer Affairs Rajya Sabha disclosure (Aug 2026: ₹7 lakh fine on Zepto Marketplace; ~₹20 lakh total penalties).
        4. **LocalCircles Audits (Oct 2025, Nov 2025, Nov 2026)** — Oct 2025 (77,000+ responses, 334 districts), Nov 2025 (250,000+ inputs, 392 districts; 21/26 self-declared non-compliant), Nov 2026 (23/31 self-declared non-compliant = 74%; 102/108 platforms = 94%; 14% Quick Commerce compliance; 63% drip pricing).
        5. **Datum Intelligence Report (June 2026)** — Q1 2026 survey of 2,590+ consumers across 50 cities & 12 platforms (₹28,000 crore annual loss; ₹55,000+ crore GMV at risk; 81% aware vs. 85% misled).
        6. **Blake, T., Moshary, S., Sweeney, K., & Tadelis, S. (2021).** *Price Salience and Product Choice.* *Marketing Science*, 40(4), 619–636 (`doi:10.1287/mksc.2020.1261`).
        7. **Mathur, A., Acar, G., Friedman, M. J., Lucherini, E., Mayer, J., Chetty, M., & Narayanan, A. (2019).** *Dark Patterns at Scale: Findings from a Crawl of 11K Shopping Websites.* *Proceedings of the ACM on Human-Computer Interaction (CSCW)*, 3, Article 81.
        """
    )
    st.caption(
        "Informational Notice: This dashboard is an educational and consumer-analytics audit tool. "
        "It does not constitute formal legal advice."
    )
