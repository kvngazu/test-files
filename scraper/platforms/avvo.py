"""Avvo scraper for immigration lawyer reviews (legal-specific platform)."""

import re

from scraper.config import MAX_PAGES_PER_PLATFORM, MAX_REVIEWS_PER_FIRM, TARGET_RATINGS
from scraper.platforms.base import BaseScraper


class AvvoScraper(BaseScraper):
    PLATFORM_NAME = "avvo"

    SEARCH_URL = "https://www.avvo.com/search/lawyer_search?q=immigration+lawyer&loc=United+States"

    def search_firms(self):
        firms = []
        for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
            url = f"{self.SEARCH_URL}&page={page}"
            soup = self._fetch_page(url)
            if not soup:
                break

            lawyer_cards = soup.select(
                'div[class*="lawyer-search-result"],'
                'a[class*="lawyer-link"],'
                'div[class*="serp-result"],'
                'a[href*="/attorneys/"]'
            )
            seen = set()
            for card in lawyer_cards:
                if card.name == "a":
                    link = card
                else:
                    link = card.find("a", href=re.compile(r"/attorneys/"))
                if not link:
                    continue

                href = link.get("href", "")
                if href in seen:
                    continue
                seen.add(href)

                name = link.get_text(strip=True)
                if not name or len(name) < 3:
                    continue

                full_url = href if href.startswith("http") else f"https://www.avvo.com{href}"

                rating_el = card.select_one(
                    'span[class*="rating"],'
                    'span[class*="avvo-rating"]'
                ) if card.name != "a" else None
                rating = rating_el.get_text(strip=True) if rating_el else "N/A"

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
        # Avvo uses /reviews path
        reviews_url = firm_url.rstrip("/") + "/reviews"
        for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
            url = f"{reviews_url}?page={page}"
            soup = self._fetch_page(url)
            if not soup:
                break

            review_blocks = soup.select(
                'div[class*="review"],'
                'article[class*="review"]'
            )
            if not review_blocks:
                break

            for block in review_blocks:
                star_el = block.select_one(
                    'span[class*="star"],'
                    'div[class*="rating"],'
                    'span[class*="rating"]'
                )
                rating = None
                if star_el:
                    label = star_el.get("aria-label", star_el.get("title", star_el.get_text(strip=True)))
                    match = re.search(r"(\d)", str(label))
                    if match:
                        rating = int(match.group(1))

                if rating is None or rating not in TARGET_RATINGS:
                    continue

                title_el = block.select_one('h3, h4, span[class*="title"]')
                text_el = block.select_one(
                    'p[class*="review-text"],'
                    'div[class*="review-body"],'
                    'p[class*="body"]'
                )
                date_el = block.select_one('time, span[class*="date"]')
                author_el = block.select_one(
                    'span[class*="author"],'
                    'span[class*="name"]'
                )

                title = title_el.get_text(strip=True) if title_el else ""
                body = text_el.get_text(strip=True) if text_el else ""
                date = date_el.get_text(strip=True) if date_el else ""
                author = author_el.get_text(strip=True) if author_el else "Anonymous"

                if body:
                    reviews.append({
                        "rating": rating,
                        "title": title,
                        "body": body,
                        "date": date,
                        "author": author,
                    })

            if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                break

        return reviews[:MAX_REVIEWS_PER_FIRM]
