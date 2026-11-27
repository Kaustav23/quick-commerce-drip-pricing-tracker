# Methodology, Mathematical Formulas & Verified Citations

## 1. Three-Tier Zero-Hallucination Data Architecture

To prevent fabricated scraped prices or synthetic social-media personas from masquerading as live data, this application strictly separates all inputs into three auditable tiers:

1. **Tier A — Verified Regulatory & Empirical Literature Constants (`regulatory_benchmarks.py`):** Hard-coded, immutable statutory rules, official enforcement records, national consumer audit statistics, and peer-reviewed academic citations.
2. **Tier B — Live User Input & CSV Upload Pipeline (`data_loader.py`):** Blank downloadable templates (`cart_audit_template.csv` and `grievance_text_template.csv`) with strict schema validation and an interactive live receipt calculator so consumers and researchers can audit real checkout screenshots and complaint exports.
3. **Tier C — Explicitly Tagged Calibration Fixtures (`is_calibration_fixture = True`):** 12 deterministic rule-testing checkout scenarios and 15 canonical regulatory test utterances. Every fixture-backed view displays a prominent banner stating that calibrated scenarios are shown.

---

## 2. Exact Mathematical Formulas (`verdict_engine.py`)

For each audited checkout order:

1. **Base Item Subtotal ($B$):** Sum of advertised item prices on the product/cart screen prior to checkout surcharges.
2. **Late-Revealed Surcharge Total ($S$):**
   $$S = F_{\text{handling}} + F_{\text{platform}} + F_{\text{rain/surge}} + F_{\text{small\_cart}} + F_{\text{packaging}} + F_{\text{unconsented\_addon}}$$
3. **Incremental GST on Surcharges ($G_S$):**
   $$G_S = 0.18 \times S$$
   *(Explicitly isolates 18% GST levied on non-exempt checkout fees from item MRP GST.)*
4. **Drip Inflation Rate (%):**
   $$\text{Drip Inflation (\%)} = \frac{S + G_S}{B} \times 100$$
5. **Hidden Fee Share of Final Bill (%):**
   $$\text{Hidden Burden (\%)} = \frac{S + G_S}{B + S + G_S} \times 100$$

---

## 3. Deterministic CCPA Rule Breach Classifier

| Flag | Statutory Reference | Deterministic Trigger Condition |
| :--- | :--- | :--- |
| **Flag 1: Drip Pricing Breach** | CCPA Dark Patterns Guidelines (2023), Annexure 1, Clause 2 | `fee_revealed_at_checkout == True` AND $(S + G_S) > 0$ |
| **Flag 2: Basket Sneaking Breach** | CCPA Dark Patterns Guidelines (2023), Annexure 1, Clause 3 | `pre_ticked_addon_or_pass == True` OR $F_{\text{unconsented\_addon}} > 0$ |
| **Flag 3: Unrelated Bundled Fee Breach** | Consumer Protection (E-Commerce) (Amendment) Rules, 2026, Rule 4 | `opaque_fee_bundling == True` AND $(F_{\text{handling}} + F_{\text{platform}}) > 0$ |
| **Flag 4: Prior-Price Discount Violation** | Consumer Protection (E-Commerce) (Amendment) Rules, 2026, Rule 4 | `discount_lacks_30d_prior_price == True` |
| **Flag 5: Self-Audit Credibility Contradiction** | CCPA Advisory (June 5, 2025) & PIB Self-Declarations (Nov 20, 2025) | `submitted_ccpa_self_declaration == True` AND $\ge 1$ active breach flag above |

---

## 4. Platform Transparency Index (0–100)

Every order starts at **100 points** (clamped to `[0, 100]`) with explicit, auditable deductions:

- **Upfront Fee Disclosure Penalty:** `-30` pts if `flag_drip_pricing` is `True`.
- **Drip Inflation Magnitude Penalty:** `-min(25, Drip_Inflation_% * 1.0)` pts.
- **Basket Sneaking / Auto-Opt-In Penalty:** `-25` pts if `flag_basket_sneaking` is `True`.
- **Opaque Fee Bundling Penalty:** `-10` pts if `opaque_fee_bundling` is `True`.
- **False Urgency / Interface Interference Penalty:** `-10` pts if `false_urgency_or_interference` is `True`.

**Layman Rating Bands:**
- **85–100:** Transparent (Green)
- **60–84:** Moderate Fee Friction (Amber)
- **35–59:** High Drip-Pricing Risk (Orange)
- **0–34:** Severe CCPA Non-Compliance (Red)

---

## 5. Offline Consumer Grievance NLP Pipeline (`nlp_grievance_analyzer.py`)

- **Sentiment Scoring:** Uses `vaderSentiment.SentimentIntensityAnalyzer` (compound score in `[-1.0, +1.0]`, with a deterministic VADER-calibrated fallback lexicon if run in minimal environments).
- **Multi-Label Dark Pattern Classification:** Weighted phrase matching with negation guards (`zero`, `no`, `without`) across 5 consumer grievance categories mapped directly to CCPA 2023 and E-Commerce Rules 2026 clauses, paired with TF-IDF term salience (`scikit-learn` `TfidfVectorizer`).

---

## 6. Full Statutory, Empirical & Academic Bibliography

1. **Central Consumer Protection Authority (CCPA).** *Guidelines for Prevention and Regulation of Dark Patterns, 2023.* Notified November 30, 2023 under Section 18 of the Consumer Protection Act, 2019 (13 prohibited dark patterns; Annexure 1, Clause 2 — Drip Pricing; Annexure 1, Clause 3 — Basket Sneaking).
2. **Ministry of Consumer Affairs, Food & Public Distribution (India).** *Consumer Protection (E-Commerce) (Amendment) Rules, 2026.* Notified September 9, 2026; enters into force January 1, 2027 (amends Rule 4 of the Consumer Protection (E-Commerce) Rules, 2020; mandates annual dark-pattern self-audits, public compliance certificate, ban on unrelated bundled fees, 30-day lowest prior-price disclosure, 48-hour grievance acknowledgment, 1-month resolution SLA, and NCH convergence).
3. **CCPA Self-Audit Advisory & Enforcement Disclosures (2025–2026):**
   - CCPA Advisory dated June 5, 2025 directing e-commerce platforms to conduct dark-pattern self-audits.
   - Press Information Bureau (PIB Delhi), November 20, 2025: 26 leading platforms (including Zepto Marketplace Pvt. Ltd., Blinkit, Flipkart Internet Pvt. Ltd., Myntra Designs Pvt. Ltd., BigBasket, Swiggy Ltd., Zomato, JioMart, and Meesho Ltd.) submitted self-audit declarations.
   - Ministry of Consumer Affairs Rajya Sabha Disclosure (August 2026): CCPA fined Zepto Marketplace ₹7 lakh for drip pricing and basket sneaking, alongside penalties on BookMyShow, IndiGo, FirstCry, and Physics Wallah (~₹20 lakh total penalties reported).
4. **LocalCircles National Dark Pattern Audits (2025–2026):**
   - *October 2025 Survey* (77,000+ responses across 334 districts): 48% frequently faced bait-and-switch and widespread last-step drip pricing.
   - *November 2025 Audit* (250,000+ inputs across 392 districts): 21 of 26 self-declared platforms still exhibited dark patterns (11 of 26 showed drip pricing).
   - *November 2026 Self-Declaration & Sectoral Audit*: 23 of 31 self-declared companies (74%) still exhibited dark patterns; 102 of 108 listed platforms (94%) had dark patterns; sector compliance was 14% for Quick Commerce and 17% for E-Commerce; Forced Action appeared on 67% (237 platforms) and Drip Pricing on 63% (222 platforms).
5. **Datum Intelligence Report (June 2026):** Q1 2026 survey of 2,590+ consumers across 50 cities & 12 platforms — up to ₹28,000 crore annual consumer loss; ₹55,000+ crore GMV at risk; 88% lose ₹78–₹87/month; 63% experienced drip pricing (up from 52% in 2024); 69% of platforms reveal extra charges only at final checkout; Awareness Paradox: 81% aware vs. 85% still misled, while 74% willing to pay more for transparent platforms.
6. **Blake, T., Moshary, S., Sweeney, K., & Tadelis, S. (2021).** *Price Salience and Product Choice.* *Marketing Science*, 40(4), 619–636. `doi:10.1287/mksc.2020.1261`.
7. **Mathur, A., Acar, G., Friedman, M. J., Lucherini, E., Mayer, J., Chetty, M., & Narayanan, A. (2019).** *Dark Patterns at Scale: Findings from a Crawl of 11K Shopping Websites.* *Proceedings of the ACM on Human-Computer Interaction (CSCW)*, 3, Article 81.
