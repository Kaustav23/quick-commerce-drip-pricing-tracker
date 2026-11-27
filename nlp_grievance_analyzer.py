"""Offline Deterministic Consumer Grievance NLP Pipeline.

Combines VADER sentiment analysis (with a deterministic built-in fallback when
vaderSentiment is not installed) and TF-IDF / weighted CCPA dark-pattern lexicon
matching to classify consumer complaints without external LLM API keys.
"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

import pandas as pd

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer as _VaderAnalyzer

    _VADER_AVAILABLE = True
except ImportError:
    _VaderAnalyzer = None
    _VADER_AVAILABLE = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer as _TfidfVectorizer

    _SKLEARN_AVAILABLE = True
except ImportError:
    _TfidfVectorizer = None
    _SKLEARN_AVAILABLE = False


# ---------------------------------------------------------------------------
# CCPA Dark Pattern Weighted Lexicon (5 Consumer Grievance Categories)
# ---------------------------------------------------------------------------
DARK_PATTERN_LEXICON: Dict[str, Dict[str, object]] = {
    "Drip Pricing / Handling Fees": {
        "ccpa_clause": "CCPA 2023 Guidelines — Annexure 1, Clause 2 (Drip Pricing)",
        "keywords": {
            "handling fee": 3.0,
            "handling charge": 3.0,
            "handling charges": 3.0,
            "platform fee": 3.0,
            "convenience fee": 2.8,
            "hidden charge": 3.2,
            "hidden charges": 3.2,
            "hidden fee": 3.2,
            "hidden fees": 3.2,
            "drip pricing": 3.5,
            "checkout jump": 2.5,
            "final payment screen": 2.5,
            "small cart fee": 2.8,
            "packaging fee": 2.4,
            "gst on handling": 3.0,
            "gst on fees": 2.8,
            "extra charges": 2.2,
            "taxes and charges": 2.4,
            "bill jumped": 2.4,
            "surprise fee": 2.6,
        },
    },
    "Basket Sneaking / Auto-Passes": {
        "ccpa_clause": "CCPA 2023 Guidelines — Annexure 1, Clause 3 (Basket Sneaking)",
        "keywords": {
            "basket sneaking": 3.5,
            "auto-added": 3.2,
            "auto added": 3.2,
            "pre-ticked": 3.2,
            "pre ticked": 3.2,
            "without consent": 3.0,
            "without my consent": 3.2,
            "membership pass": 2.8,
            "loyalty pass": 2.8,
            "automatically added": 3.0,
            "donation added": 2.6,
            "auto-included": 3.2,
            "auto included": 3.2,
            "sneaked": 2.8,
            "snuck into": 2.8,
            "subscription trap": 3.0,
            "cancel membership": 2.5,
            "pass renewal": 2.5,
        },
    },
    "Fake Discounts / Bait & Switch": {
        "ccpa_clause": "CCPA 2023 Annexure 1, Clause 8 & E-Commerce Rules 2026 Rule 4",
        "keywords": {
            "bait and switch": 3.5,
            "fake discount": 3.2,
            "fake discounts": 3.2,
            "inflated mrp": 3.0,
            "free delivery": 2.2,
            "crossed out price": 2.8,
            "prior price": 2.6,
            "false urgency": 3.0,
            "countdown timer": 2.6,
            "only 1 left": 2.4,
            "misleading offer": 2.8,
            "coupon vanished": 2.8,
            "discount disappeared": 2.8,
            "promised free": 2.6,
        },
    },
    "Rain/Surge Fee Frustration": {
        "ccpa_clause": "CCPA 2023 Guidelines — Annexure 1, Clause 2 (Late Surge Drip)",
        "keywords": {
            "rain fee": 3.2,
            "rain surge": 3.2,
            "surge fee": 3.0,
            "high demand fee": 2.8,
            "peak hour fee": 2.8,
            "monsoon surge": 3.0,
            "weather fee": 2.8,
            "not even raining": 3.2,
            "sunny day": 2.2,
            "surge charge": 3.0,
            "delivery surge": 2.8,
        },
    },
    "Customer Support / Refund Friction": {
        "ccpa_clause": "E-Commerce (Amendment) Rules 2026 — Rule 4 (48h Ack / 1-Month SLA / NCH)",
        "keywords": {
            "no refund": 3.0,
            "refund denied": 3.2,
            "customer support": 2.4,
            "chatbot loop": 3.0,
            "bot loop": 2.8,
            "grievance": 2.6,
            "ticket closed": 2.8,
            "no response": 2.6,
            "national consumer helpline": 3.0,
            "nch": 2.5,
            "cannot cancel": 2.8,
            "cancellation fee": 2.6,
            "refused refund": 3.2,
            "support ignored": 2.8,
        },
    },
}

# Negation prefixes that invert dark-pattern mentions (e.g., "zero hidden charges")
_ABSENCE_PREFIX_RE = re.compile(r"\b(?:zero|no|without|free of|free from)\s+$")

# Deterministic fallback VADER-style lexicon (used only if vaderSentiment is unavailable)
_FALLBACK_LEXICON: Dict[str, float] = {
    "scam": -3.2,
    "cheat": -3.0,
    "cheating": -3.0,
    "fraud": -3.4,
    "hidden": -1.8,
    "sneaked": -2.4,
    "sneaky": -2.4,
    "snuck": -2.2,
    "unfair": -2.2,
    "ridiculous": -2.4,
    "outrageous": -2.8,
    "frustrating": -2.4,
    "frustrated": -2.2,
    "angry": -2.5,
    "annoying": -2.0,
    "terrible": -2.8,
    "worst": -3.0,
    "horrible": -2.8,
    "misleading": -2.5,
    "deceptive": -2.7,
    "loot": -2.6,
    "looting": -2.8,
    "ripoff": -2.9,
    "fake": -2.4,
    "inflated": -1.8,
    "refused": -2.0,
    "denied": -2.1,
    "ignored": -2.0,
    "trap": -2.5,
    "forced": -1.9,
    "useless": -2.3,
    "pathetic": -2.7,
    "disappointed": -2.1,
    "annoyed": -2.0,
    "shocked": -1.8,
    "surprise": -0.8,
    "jumped": -1.0,
    "extra": -0.6,
    "penalty": -1.9,
    "vanished": -1.8,
    "disappeared": -1.7,
    "overcharged": -2.6,
    "unconsented": -2.5,
    "consent": -0.4,
    "loop": -1.1,
    "surge": -1.2,
    "cancel": -1.0,
    "transparent": 2.6,
    "honest": 2.6,
    "clear": 1.8,
    "upfront": 2.0,
    "fair": 2.0,
    "great": 2.6,
    "good": 1.9,
    "clean": 1.7,
    "exact": 1.4,
    "smooth": 1.8,
    "helpful": 2.2,
    "resolved": 1.9,
    "refunded": 1.6,
    "appreciate": 2.1,
    "trust": 2.2,
    "happy": 2.5,
    "zero": 0.4,
}
_NEGATIONS = {"no", "not", "never", "without", "cannot", "cant", "don't", "dont", "didn't", "didnt", "zero"}
_INTENSIFIERS = {"very": 1.3, "extremely": 1.5, "totally": 1.3, "completely": 1.4, "really": 1.25}


@dataclass(frozen=True)
class GrievanceNLPResult:
    """Structured NLP output for a single consumer complaint or review."""

    text: str
    sentiment_compound: float
    sentiment_label: str
    detected_categories: List[str]
    primary_category: str
    triggered_keywords: List[str]
    mapped_ccpa_clauses: List[str]
    lexicon_severity_score: float
    sentiment_engine: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _compute_fallback_vader(text: str) -> float:
    """Deterministic VADER-style compound score in [-1.0, 1.0]."""
    tokens = re.findall(r"[a-zA-Z']+", text.lower())
    if not tokens:
        return 0.0

    score_sum = 0.0
    for idx, tok in enumerate(tokens):
        val = _FALLBACK_LEXICON.get(tok, 0.0)
        if val == 0.0:
            continue
        prev_window = tokens[max(0, idx - 2) : idx]
        if any(w in _NEGATIONS for w in prev_window):
            if tok in {"hidden", "surprise", "extra", "sneaky"}:
                val = abs(val) * 0.6
            elif val > 0:
                val = -abs(val) * 0.85
            else:
                val = val * 1.15
        for w in prev_window:
            if w in _INTENSIFIERS:
                val *= _INTENSIFIERS[w]
        score_sum += val

    excl_count = min(text.count("!"), 4)
    if score_sum != 0.0 and excl_count > 0:
        score_sum += math.copysign(0.25 * excl_count, score_sum)

    compound = score_sum / math.sqrt(score_sum * score_sum + 15.0)
    return round(max(-1.0, min(1.0, compound)), 4)


def compute_sentiment(text: str) -> Tuple[float, str, str]:
    """Compute VADER compound sentiment score, label, and engine name."""
    cleaned = (text or "").strip()
    if not cleaned:
        return (0.0, "Neutral", "vaderSentiment" if _VADER_AVAILABLE else "deterministic-vader-lexicon")

    if _VADER_AVAILABLE and _VaderAnalyzer is not None:
        analyzer = _VaderAnalyzer()
        compound = round(float(analyzer.polarity_scores(cleaned)["compound"]), 4)
        engine = "vaderSentiment"
    else:
        compound = _compute_fallback_vader(cleaned)
        engine = "deterministic-vader-lexicon"

    if compound <= -0.05:
        label = "Negative"
    elif compound >= 0.05:
        label = "Positive"
    else:
        label = "Neutral"
    return (compound, label, engine)


def _phrase_matches_affirmatively(phrase: str, lower_text: str) -> bool:
    """Check if phrase matches without an immediate absence prefix like 'zero ' or 'no '."""
    # Phrases that inherently begin with 'no ' or 'without ' are themselves negative signals
    skip_negation_guard = phrase.startswith(("no ", "without ", "not ", "cannot "))
    pattern = re.compile(r"\b" + re.escape(phrase) + r"\b")
    for match in pattern.finditer(lower_text):
        if skip_negation_guard:
            return True
        prefix = lower_text[max(0, match.start() - 18) : match.start()]
        if not _ABSENCE_PREFIX_RE.search(prefix):
            return True
    return False


def analyze_grievance_text(text: str) -> GrievanceNLPResult:
    """Analyze a single consumer complaint for sentiment and CCPA dark patterns."""
    cleaned = (text or "").strip()
    lower_text = cleaned.lower()

    compound, sentiment_label, engine = compute_sentiment(cleaned)

    category_scores: Dict[str, float] = {}
    triggered_keywords: List[str] = []
    mapped_clauses: List[str] = []

    for category, config in DARK_PATTERN_LEXICON.items():
        kw_map: Dict[str, float] = config["keywords"]  # type: ignore[assignment]
        cat_score = 0.0
        for phrase, weight in kw_map.items():
            if _phrase_matches_affirmatively(phrase, lower_text):
                cat_score += weight
                if phrase not in triggered_keywords:
                    triggered_keywords.append(phrase)
        if cat_score > 0.0:
            category_scores[category] = round(cat_score, 2)
            clause = str(config["ccpa_clause"])
            if clause not in mapped_clauses:
                mapped_clauses.append(clause)

    sorted_cats = sorted(category_scores.items(), key=lambda kv: kv[1], reverse=True)
    detected_categories = [c for c, _ in sorted_cats]
    primary_category = (
        detected_categories[0]
        if detected_categories
        else "No Dark Pattern Detected / Transparent"
    )
    total_severity = round(sum(category_scores.values()), 2)

    return GrievanceNLPResult(
        text=cleaned,
        sentiment_compound=compound,
        sentiment_label=sentiment_label,
        detected_categories=detected_categories,
        primary_category=primary_category,
        triggered_keywords=triggered_keywords,
        mapped_ccpa_clauses=mapped_clauses,
        lexicon_severity_score=total_severity,
        sentiment_engine=engine,
    )


def compute_tfidf_top_terms(texts: List[str], top_n: int = 12) -> pd.DataFrame:
    """Extract top TF-IDF weighted terms across a corpus of consumer complaints."""
    clean_texts = [t.strip() for t in texts if isinstance(t, str) and t.strip()]
    if not clean_texts:
        return pd.DataFrame(columns=["term", "tfidf_score"])

    if _SKLEARN_AVAILABLE and _TfidfVectorizer is not None:
        vec = _TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), max_features=100
        )
        try:
            matrix = vec.fit_transform(clean_texts)
            scores = matrix.mean(axis=0).A1
            terms = vec.get_feature_names_out()
            df_terms = (
                pd.DataFrame({"term": terms, "tfidf_score": scores})
                .sort_values("tfidf_score", ascending=False)
                .head(top_n)
                .reset_index(drop=True)
            )
            df_terms["tfidf_score"] = df_terms["tfidf_score"].round(4)
            return df_terms
        except ValueError:
            return pd.DataFrame(columns=["term", "tfidf_score"])

    stopwords = {
        "the", "and", "for", "that", "this", "with", "was", "were", "are", "is",
        "it", "to", "of", "in", "on", "at", "my", "me", "i", "a", "an", "be",
        "but", "they", "them", "you", "your", "from", "had", "has", "have",
        "only", "just", "when", "even", "after", "before", "still", "app",
    }
    doc_tokens: List[List[str]] = []
    df_counts: Dict[str, int] = {}
    for doc in clean_texts:
        toks = [
            w for w in re.findall(r"[a-z]{3,}", doc.lower()) if w not in stopwords
        ]
        doc_tokens.append(toks)
        for unique_w in set(toks):
            df_counts[unique_w] = df_counts.get(unique_w, 0) + 1

    n_docs = len(doc_tokens)
    tfidf_totals: Dict[str, float] = {}
    for toks in doc_tokens:
        if not toks:
            continue
        tf_counts: Dict[str, int] = {}
        for w in toks:
            tf_counts[w] = tf_counts.get(w, 0) + 1
        doc_len = float(len(toks))
        for w, cnt in tf_counts.items():
            tf = cnt / doc_len
            idf = math.log((1.0 + n_docs) / (1.0 + df_counts[w])) + 1.0
            tfidf_totals[w] = tfidf_totals.get(w, 0.0) + (tf * idf)

    rows = [
        {"term": w, "tfidf_score": round(score / n_docs, 4)}
        for w, score in tfidf_totals.items()
    ]
    if not rows:
        return pd.DataFrame(columns=["term", "tfidf_score"])
    return (
        pd.DataFrame(rows)
        .sort_values("tfidf_score", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )


def analyze_grievance_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Run batch NLP analysis on a grievance DataFrame with 'grievance_text'."""
    nlp_cols = [
        "sentiment_compound",
        "sentiment_label",
        "primary_category",
        "detected_categories_str",
        "triggered_keywords_str",
        "mapped_ccpa_clauses_str",
        "lexicon_severity_score",
    ]
    if df.empty:
        out = df.copy()
        for col in nlp_cols:
            out[col] = pd.Series(dtype="object")
        return out

    rows: List[Dict[str, object]] = []
    for _, row in df.iterrows():
        res = analyze_grievance_text(str(row.get("grievance_text", "")))
        rows.append(
            {
                "sentiment_compound": res.sentiment_compound,
                "sentiment_label": res.sentiment_label,
                "primary_category": res.primary_category,
                "detected_categories_str": (
                    ", ".join(res.detected_categories)
                    if res.detected_categories
                    else "None"
                ),
                "triggered_keywords_str": (
                    ", ".join(res.triggered_keywords)
                    if res.triggered_keywords
                    else "None"
                ),
                "mapped_ccpa_clauses_str": (
                    " | ".join(res.mapped_ccpa_clauses)
                    if res.mapped_ccpa_clauses
                    else "None"
                ),
                "lexicon_severity_score": res.lexicon_severity_score,
            }
        )

    nlp_df = pd.DataFrame(rows, index=df.index)
    new_cols = [c for c in nlp_df.columns if c not in df.columns]
    return pd.concat([df, nlp_df[new_cols]], axis=1)
