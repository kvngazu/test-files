"""Google Maps scraper for immigration lawyer reviews.

Note: Google Maps is heavily JS-rendered. This scraper attempts to extract
data from the initial HTML response, but results may be limited without
a headless browser. For production use, consider using the Google Places API
or a headless browser like Playwright.
"""

import json
import re

from scraper.config import MAX_REVIEWS_PER_FIRM, TARGET_RATINGS
from scraper.platforms.base import BaseScraper


class GoogleMapsScraper(BaseScraper):
    PLATFORM_NAME = "google_maps"

    SEARCH_URL = (
        "https://www.google.com/search?q=immigration+lawyer+reviews"
        "&tbm=lcl&rflfq=1"
    )

    def search_firms(self):
        """Google local search results for immigration lawyers."""
        firms = []
        soup = self._fetch_page(self.SEARCH_URL)
        if not soup:
            return firms

        # Google local results can appear in div.rlfl__tls or similar
        result_blocks = soup.select(
            'div[class*="rlfl"],'
            'div[data-cid],'
            'div[class*="VkpGBb"]'
        )
        for block in result_blocks:
            name_el = block.select_one(
                'div[class*="dbg0pd"],'
                'span[class*="OSrXXb"],'
                'a[class*=""]'
            )
            if not name_el:
                continue
            name = name_el.get_text(strip=True)
            if not name:
                continue

            # Extract link
            link = block.find("a", href=True)
            href = link.get("href", "") if link else ""

            rating_el = block.select_one('span[class*="BTtC6e"], span[class*="yi40Hd"]')
            rating = rating_el.get_text(strip=True) if rating_el else "N/A"

            firms.append({
                "name": name,
                "url": href,
                "overall_rating": rating,
            })

        # Fallback: try to parse embedded JSON-LD
        if not firms:
            scripts = soup.find_all("script", type="application/ld+json")
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, list):
                        for item in data:
                            if item.get("@type") in ("LegalService", "Attorney", "LocalBusiness"):
                                firms.append({
                                    "name": item.get("name", "Unknown"),
                                    "url": item.get("url", ""),
                                    "overall_rating": str(item.get("aggregateRating", {}).get("ratingValue", "N/A")),
                                })
                except (json.JSONDecodeError, TypeError):
                    continue

        return firms[:20]

    def scrape_reviews(self, firm_url, firm_name):
        """Attempt to scrape Google reviews.
        Note: Google reviews are JS-rendered; this has limited success without
        a headless browser. We try to extract from page source and JSON-LD.
        """
        reviews = []
        if not firm_url:
            return reviews

        soup = self._fetch_page(firm_url)
        if not soup:
            return reviews

        # Try JSON-LD reviews
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and "review" in data:
                    for review in data["review"]:
                        rating = int(review.get("reviewRating", {}).get("ratingValue", 0))
                        if rating in TARGET_RATINGS:
                            reviews.append({
                                "rating": rating,
                                "title": "",
                                "body": review.get("reviewBody", ""),
                                "date": review.get("datePublished", ""),
                                "author": review.get("author", {}).get("name", "Anonymous"),
                            })
            except (json.JSONDecodeError, TypeError, ValueError):
                continue

        # Try to extract from visible review elements
        review_blocks = soup.select(
            'div[class*="review"],'
            'div[data-review-id]'
        )
        for block in review_blocks:
            star_el = block.select_one('span[aria-label*="star"]')
            if not star_el:
                continue
            match = re.search(r"(\d)", star_el.get("aria-label", ""))
            if not match:
                continue
            rating = int(match.group(1))
            if rating not in TARGET_RATINGS:
                continue

            text_el = block.select_one('span[class*="review-text"], div[class*="review-text"]')
            if not text_el:
                continue

            reviews.append({
                "rating": rating,
                "title": "",
                "body": text_el.get_text(strip=True),
                "date": "",
                "author": "Anonymous",
            })

            if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                break

        return reviews[:MAX_REVIEWS_PER_FIRM]
