"""Trustpilot scraper for immigration lawyer reviews."""

import re

from scraper.config import MAX_PAGES_PER_PLATFORM, MAX_REVIEWS_PER_FIRM, TARGET_RATINGS
from scraper.platforms.base import BaseScraper


class TrustpilotScraper(BaseScraper):
    PLATFORM_NAME = "trustpilot"

    SEARCH_URL = "https://www.trustpilot.com/search?query=immigration+lawyer"

    def search_firms(self):
        firms = []
        for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
            url = f"{self.SEARCH_URL}&page={page}"
            soup = self._fetch_page(url)
            if not soup:
                break

            # Trustpilot search results use data-business-unit-card or similar wrappers
            cards = soup.select(
                'a[name="business-unit-card"],'
                'div[class*="businessUnitResult"],'
                'div[data-business-unit-card],'
                'section[class*="result"]'
            )
            if not cards:
                # Fallback: look for links to /review/ pages
                links = soup.find_all("a", href=re.compile(r"/review/"))
                seen = set()
                for link in links:
                    href = link.get("href", "")
                    if href in seen:
                        continue
                    seen.add(href)
                    name = link.get_text(strip=True) or href.split("/review/")[-1]
                    full_url = f"https://www.trustpilot.com{href}" if href.startswith("/") else href
                    firms.append({
                        "name": name,
                        "url": full_url,
                        "overall_rating": "N/A",
                    })
            else:
                for card in cards:
                    link = card.find("a", href=re.compile(r"/review/"))
                    if not link:
                        continue
                    href = link.get("href", "")
                    name = link.get_text(strip=True)
                    rating_el = card.select_one(
                        'span[class*="ratingText"],'
                        'div[class*="star-rating"],'
                        'p[class*="ratingText"]'
                    )
                    rating = rating_el.get_text(strip=True) if rating_el else "N/A"
                    full_url = f"https://www.trustpilot.com{href}" if href.startswith("/") else href
                    firms.append({
                        "name": name,
                        "url": full_url,
                        "overall_rating": rating,
                    })

            if len(firms) >= 20:
                break

        return firms[:20]

    def scrape_reviews(self, firm_url, firm_name):
        reviews = []
        for star in TARGET_RATINGS:
            for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
                url = f"{firm_url}?stars={star}&page={page}"
                soup = self._fetch_page(url)
                if not soup:
                    break

                review_cards = soup.select(
                    'article[class*="review"],'
                    'div[class*="review-card"],'
                    'section[class*="review"]'
                )
                if not review_cards:
                    break

                for card in review_cards:
                    title_el = card.select_one(
                        'h2[class*="title"],'
                        'a[class*="title"],'
                        'h2[data-service-review-title]'
                    )
                    body_el = card.select_one(
                        'p[class*="text"],'
                        'div[class*="reviewContent"],'
                        'p[data-service-review-text]'
                    )
                    date_el = card.select_one(
                        'time,'
                        'span[class*="date"]'
                    )
                    author_el = card.select_one(
                        'span[class*="consumer"],'
                        'a[class*="consumer"],'
                        'span[class*="displayName"]'
                    )

                    title = title_el.get_text(strip=True) if title_el else ""
                    body = body_el.get_text(strip=True) if body_el else ""
                    date = date_el.get("datetime", date_el.get_text(strip=True)) if date_el else ""
                    author = author_el.get_text(strip=True) if author_el else "Anonymous"

                    if body or title:
                        reviews.append({
                            "rating": star,
                            "title": title,
                            "body": body,
                            "date": date,
                            "author": author,
                        })

                if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                    break
            if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                break

        return reviews[:MAX_REVIEWS_PER_FIRM]
