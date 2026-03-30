"""Analyze scraped reviews to identify best/worst firms and key feature gaps."""

import os
import re
from collections import Counter, defaultdict

import pandas as pd

from scraper.config import FEATURE_CATEGORIES, OUTPUT_DIR


def classify_review(text):
    """Classify a review into feature categories based on keyword matching."""
    text_lower = text.lower()
    matched = {}
    for category, keywords in FEATURE_CATEGORIES.items():
        score = 0
        matched_keywords = []
        for keyword in keywords:
            if keyword in text_lower:
                score += 1
                matched_keywords.append(keyword)
        if score > 0:
            matched[category] = {
                "score": score,
                "keywords": matched_keywords,
            }
    return matched


def extract_sentiment_phrases(text, max_phrases=3):
    """Extract key complaint phrases from review text."""
    # Common complaint patterns
    patterns = [
        r"(?:never|didn'?t|don'?t|wouldn'?t|couldn'?t|won'?t)\s+\w+(?:\s+\w+){0,3}",
        r"(?:worst|terrible|horrible|awful|disgusting|pathetic)\s+\w+(?:\s+\w+){0,2}",
        r"(?:waste of)\s+\w+",
        r"(?:no|zero|lack of)\s+\w+(?:\s+\w+){0,2}",
        r"(?:charged|overcharged|scammed|ripped)\s+\w+(?:\s+\w+){0,3}",
    ]
    phrases = []
    for pattern in patterns:
        matches = re.findall(pattern, text.lower())
        phrases.extend(matches)
    return phrases[:max_phrases]


def analyze_reviews(reviews_df):
    """Run full analysis on the reviews DataFrame.

    Returns:
        dict with keys: firm_rankings, category_analysis, worst_firms,
              best_in_category, most_needed_features, summary_stats
    """
    if reviews_df.empty:
        return {
            "firm_rankings": pd.DataFrame(),
            "category_analysis": {},
            "worst_firms": [],
            "best_in_category": {},
            "most_needed_features": [],
            "summary_stats": {},
        }

    # --- Classify every review ---
    reviews_df = reviews_df.copy()
    classifications = reviews_df["body"].apply(classify_review)
    reviews_df["categories"] = classifications

    # Flatten: for each review, list which categories were mentioned
    category_columns = list(FEATURE_CATEGORIES.keys())
    for cat in category_columns:
        reviews_df[f"cat_{cat}"] = classifications.apply(
            lambda c, cat=cat: c.get(cat, {}).get("score", 0)
        )

    # --- Firm-level aggregation ---
    firm_stats = reviews_df.groupby("firm_name").agg(
        total_low_reviews=("rating", "count"),
        avg_rating=("rating", "mean"),
        platforms=("platform", lambda x: ", ".join(sorted(set(x)))),
    ).reset_index()

    # Add per-category complaint counts per firm
    for cat in category_columns:
        col = f"cat_{cat}"
        cat_counts = reviews_df.groupby("firm_name")[col].sum().reset_index()
        cat_counts.columns = ["firm_name", f"complaints_{cat}"]
        firm_stats = firm_stats.merge(cat_counts, on="firm_name", how="left")

    # Total complaint mentions
    complaint_cols = [f"complaints_{cat}" for cat in category_columns]
    firm_stats["total_complaint_mentions"] = firm_stats[complaint_cols].sum(axis=1)

    # Rank: worst firms = most low-star reviews + most complaint density
    firm_stats = firm_stats.sort_values(
        ["total_low_reviews", "total_complaint_mentions"],
        ascending=[False, False],
    )

    # --- Category-level analysis (across all firms) ---
    category_analysis = {}
    for cat in category_columns:
        col = f"cat_{cat}"
        total_mentions = int(reviews_df[col].sum())
        affected_firms = int((reviews_df.groupby("firm_name")[col].sum() > 0).sum())
        # Get sample review excerpts for this category
        cat_reviews = reviews_df[reviews_df[col] > 0]["body"].tolist()
        sample_excerpts = cat_reviews[:5]

        category_analysis[cat] = {
            "total_mentions": total_mentions,
            "affected_firms": affected_firms,
            "pct_of_reviews": round(
                len(cat_reviews) / len(reviews_df) * 100, 1
            ) if len(reviews_df) > 0 else 0,
            "sample_excerpts": sample_excerpts,
        }

    # Sort categories by mention frequency to determine most-needed features
    most_needed = sorted(
        category_analysis.items(),
        key=lambda x: x[1]["total_mentions"],
        reverse=True,
    )

    # --- Worst firms ---
    worst_firms = firm_stats.head(10).to_dict("records")

    # --- Best-in-category: firms with FEWEST complaints per category ---
    best_in_category = {}
    for cat in category_columns:
        col = f"complaints_{cat}"
        if col in firm_stats.columns:
            # Among firms with enough reviews, find lowest complaint rate
            eligible = firm_stats[firm_stats["total_low_reviews"] >= 2]
            if not eligible.empty:
                best = eligible.sort_values(col).head(3)
                best_in_category[cat] = best[["firm_name", col, "total_low_reviews"]].to_dict("records")

    # --- Summary stats ---
    summary_stats = {
        "total_reviews_collected": len(reviews_df),
        "total_firms": reviews_df["firm_name"].nunique(),
        "platforms_covered": reviews_df["platform"].nunique(),
        "platform_breakdown": reviews_df["platform"].value_counts().to_dict(),
        "rating_breakdown": reviews_df["rating"].value_counts().to_dict(),
        "avg_rating": round(reviews_df["rating"].mean(), 2),
    }

    return {
        "firm_rankings": firm_stats,
        "category_analysis": category_analysis,
        "worst_firms": worst_firms,
        "best_in_category": best_in_category,
        "most_needed_features": most_needed,
        "summary_stats": summary_stats,
    }


def generate_report(analysis, output_dir=None):
    """Generate text and CSV reports from analysis results."""
    output_dir = output_dir or OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    # Save firm rankings CSV
    if not analysis["firm_rankings"].empty:
        analysis["firm_rankings"].to_csv(
            os.path.join(output_dir, "firm_rankings.csv"), index=False
        )

    # Generate summary text report
    lines = []
    lines.append("=" * 70)
    lines.append("IMMIGRATION LAWYER REVIEW ANALYSIS REPORT")
    lines.append("Low-Star (1-2) Review Analysis from Major Platforms")
    lines.append("=" * 70)
    lines.append("")

    stats = analysis["summary_stats"]
    lines.append("OVERVIEW")
    lines.append("-" * 40)
    lines.append(f"  Total reviews collected:  {stats.get('total_reviews_collected', 0)}")
    lines.append(f"  Total firms analyzed:     {stats.get('total_firms', 0)}")
    lines.append(f"  Platforms covered:        {stats.get('platforms_covered', 0)}")
    lines.append(f"  Average rating:           {stats.get('avg_rating', 'N/A')}")
    lines.append("")

    if stats.get("platform_breakdown"):
        lines.append("  Reviews by platform:")
        for platform, count in stats["platform_breakdown"].items():
            lines.append(f"    - {platform}: {count}")
        lines.append("")

    if stats.get("rating_breakdown"):
        lines.append("  Reviews by rating:")
        for rating, count in sorted(stats["rating_breakdown"].items()):
            lines.append(f"    - {rating} star: {count}")
        lines.append("")

    # Most needed features / biggest complaint areas
    lines.append("")
    lines.append("MOST NEEDED FEATURES (Biggest Complaint Areas)")
    lines.append("-" * 40)
    for rank, (cat, info) in enumerate(analysis["most_needed_features"], 1):
        if info["total_mentions"] == 0:
            continue
        lines.append(
            f"  {rank}. {cat.upper().replace('_', ' ')}"
        )
        lines.append(f"     Mentions: {info['total_mentions']} "
                      f"({info['pct_of_reviews']}% of reviews)")
        lines.append(f"     Affected firms: {info['affected_firms']}")
        if info["sample_excerpts"]:
            lines.append("     Sample complaints:")
            for excerpt in info["sample_excerpts"][:2]:
                truncated = excerpt[:150] + "..." if len(excerpt) > 150 else excerpt
                lines.append(f"       - \"{truncated}\"")
        lines.append("")

    # Worst firms
    lines.append("")
    lines.append("WORST RATED FIRMS (Most Low-Star Reviews)")
    lines.append("-" * 40)
    for rank, firm in enumerate(analysis["worst_firms"], 1):
        lines.append(f"  {rank}. {firm['firm_name']}")
        lines.append(f"     Low-star reviews: {firm['total_low_reviews']}")
        lines.append(f"     Avg rating: {firm['avg_rating']:.1f}")
        lines.append(f"     Platforms: {firm['platforms']}")
        # Show top complaint categories for this firm
        complaint_cats = [
            (cat, firm.get(f"complaints_{cat}", 0))
            for cat in FEATURE_CATEGORIES
        ]
        complaint_cats.sort(key=lambda x: x[1], reverse=True)
        top_complaints = [
            f"{cat.replace('_', ' ')} ({count})"
            for cat, count in complaint_cats if count > 0
        ][:3]
        if top_complaints:
            lines.append(f"     Top complaints: {', '.join(top_complaints)}")
        lines.append("")

    # Best in category (least complained about per area)
    lines.append("")
    lines.append("BEST IN CATEGORY (Fewest Complaints Per Area)")
    lines.append("-" * 40)
    for cat, firms in analysis["best_in_category"].items():
        lines.append(f"  {cat.upper().replace('_', ' ')}:")
        for firm in firms:
            col_key = f"complaints_{cat}"
            lines.append(
                f"    - {firm['firm_name']} "
                f"(complaints: {firm.get(col_key, 0)}, "
                f"total reviews: {firm['total_low_reviews']})"
            )
        lines.append("")

    # Key insights
    lines.append("")
    lines.append("KEY INSIGHTS")
    lines.append("-" * 40)
    if analysis["most_needed_features"]:
        top3 = [cat.replace("_", " ") for cat, _ in analysis["most_needed_features"][:3]
                if _["total_mentions"] > 0]
        if top3:
            lines.append(f"  - Top 3 complaint areas: {', '.join(top3)}")
            lines.append("  - These represent the biggest opportunities for improvement")
            lines.append("    and differentiation for immigration law firms.")
    lines.append("")
    lines.append("=" * 70)
    lines.append("END OF REPORT")
    lines.append("=" * 70)

    report_text = "\n".join(lines)
    report_path = os.path.join(output_dir, "summary_report.txt")
    with open(report_path, "w") as f:
        f.write(report_text)

    return report_text
