#!/usr/bin/env python3
"""
Immigration Lawyer Review Scraper & Analyzer

Scrapes 1-star and 2-star reviews from major review platforms:
  - Trustpilot
  - Yelp
  - BBB (Better Business Bureau)
  - Avvo (legal-specific)
  - Google Maps / Local

Analyzes reviews to identify:
  - Worst-rated immigration lawyers
  - Best-in-category firms (fewest complaints per area)
  - Most-needed features / biggest complaint areas
  - Key themes: Communication, Outcomes, Customer Service, Pricing,
    Competence, Timeliness, Transparency, Support, Leads/Intake

Usage:
    python main.py [--platforms PLATFORM1,PLATFORM2] [--output-dir DIR]
"""

import argparse
import os
import sys

import pandas as pd

from scraper.analyzer import analyze_reviews, generate_report
from scraper.platforms.avvo import AvvoScraper
from scraper.platforms.bbb import BBBScraper
from scraper.platforms.google_maps import GoogleMapsScraper
from scraper.platforms.trustpilot import TrustpilotScraper
from scraper.platforms.yelp import YelpScraper

AVAILABLE_SCRAPERS = {
    "trustpilot": TrustpilotScraper,
    "yelp": YelpScraper,
    "bbb": BBBScraper,
    "avvo": AvvoScraper,
    "google_maps": GoogleMapsScraper,
}


def main():
    parser = argparse.ArgumentParser(
        description="Scrape and analyze low-star immigration lawyer reviews"
    )
    parser.add_argument(
        "--platforms",
        type=str,
        default=",".join(AVAILABLE_SCRAPERS.keys()),
        help="Comma-separated list of platforms to scrape (default: all)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="Directory for output files (default: output)",
    )
    args = parser.parse_args()

    selected_platforms = [p.strip() for p in args.platforms.split(",")]
    invalid = [p for p in selected_platforms if p not in AVAILABLE_SCRAPERS]
    if invalid:
        print(f"Error: Unknown platforms: {', '.join(invalid)}")
        print(f"Available: {', '.join(AVAILABLE_SCRAPERS.keys())}")
        sys.exit(1)

    os.makedirs(args.output_dir, exist_ok=True)

    print("=" * 60)
    print("IMMIGRATION LAWYER REVIEW SCRAPER")
    print(f"Platforms: {', '.join(selected_platforms)}")
    print(f"Target ratings: 1-star, 2-star")
    print("=" * 60)

    all_reviews = []

    for platform_name in selected_platforms:
        scraper_class = AVAILABLE_SCRAPERS[platform_name]
        scraper = scraper_class()
        try:
            reviews = scraper.run()
            all_reviews.extend(reviews)
        except Exception as e:
            print(f"\n  [ERROR] {platform_name} scraper failed: {e}")
            continue

    if not all_reviews:
        print("\nNo reviews were collected. This can happen if:")
        print("  - Platforms blocked the requests (anti-bot protection)")
        print("  - No immigration lawyer listings were found")
        print("  - Network issues occurred")
        print("\nTips:")
        print("  - Try running with a VPN")
        print("  - Try individual platforms: --platforms trustpilot")
        print("  - Check your internet connection")

        # Save empty report
        empty_df = pd.DataFrame()
        analysis = analyze_reviews(empty_df)
        generate_report(analysis, args.output_dir)
        print(f"\nEmpty report saved to {args.output_dir}/")
        return

    # Convert to DataFrame
    reviews_df = pd.DataFrame(all_reviews)
    raw_path = os.path.join(args.output_dir, "raw_reviews.csv")
    reviews_df.to_csv(raw_path, index=False)
    print(f"\nSaved {len(reviews_df)} raw reviews to {raw_path}")

    # Run analysis
    print("\nAnalyzing reviews...")
    analysis = analyze_reviews(reviews_df)

    # Generate report
    report = generate_report(analysis, args.output_dir)
    print(f"\nReport saved to {args.output_dir}/summary_report.txt")
    print(f"Firm rankings saved to {args.output_dir}/firm_rankings.csv")

    # Print summary to console
    print("\n" + report)


if __name__ == "__main__":
    main()
