"""Yelp scraper for immigration lawyer reviews."""

import re

from scraper.config import MAX_PAGES_PER_PLATFORM, MAX_REVIEWS_PER_FIRM, TARGET_RATINGS
from scraper.platforms.base import BaseScraper


class YelpScraper(BaseScraper):
    PLATFORM_NAME = "yelp"

    SEARCH_URL = "https://www.yelp.com/search?find_desc=immigration+lawyer"

    def search_firms(self):
        firms = []
        for page in range(0, MAX_PAGES_PER_PLATFORM):
            start = page * 10
            url = f"{self.SEARCH_URL}&start={start}"
            soup = self._fetch_page(url)
            if not soup:
                break

            # Yelp search result links to /biz/ pages
            biz_links = soup.find_all("a", href=re.compile(r"/biz/[^?]+"))
            seen = set()
            for link in biz_links:
                href = link.get("href", "").split("?")[0]
                if href in seen or not href.startswith("/biz/"):
                    continue
                seen.add(href)
                name = link.get_text(strip=True)
                if not name or len(name) < 3:
                    continue

                # Try to find associated rating
                parent = link.find_parent("div")
                rating = "N/A"
                if parent:
                    rating_el = parent.select_one(
                        'div[aria-label*="star rating"],'
                        'span[class*="star"]'
                    )
                    if rating_el:
                        label = rating_el.get("aria-label", "")
                        match = re.search(r"([\d.]+)\s*star", label)
                        if match:
                            rating = match.group(1)

                firms.append({
                    "name": name,
                    "url": f"https://www.yelp.com{href}",
                    "overall_rating": rating,
                })

            if len(firms) >= 20:
                break

        return firms[:20]

    def scrape_reviews(self, firm_url, firm_name):
        reviews = []
        for page in range(0, MAX_PAGES_PER_PLATFORM):
            start = page * 10
            # Yelp allows filtering by star rating via sort_by param
            url = f"{firm_url}?start={start}&sort_by=rating_asc"
            soup = self._fetch_page(url)
            if not soup:
                break

            review_containers = soup.select(
                'div[class*="review"],'
                'li[class*="review"]'
            )
            if not review_containers:
                break

            found_any = False
            for container in review_containers:
                # Extract star rating
                rating_el = container.select_one(
                    'div[aria-label*="star rating"],'
                    'span[class*="star"]'
                )
                if not rating_el:
                    continue

                label = rating_el.get("aria-label", "")
                match = re.search(r"([\d.]+)\s*star", label)
                if not match:
                    continue

                rating = float(match.group(1))
                if rating > max(TARGET_RATINGS):
                    continue

                # Extract review text
                text_el = container.select_one(
                    'p[class*="comment"],'
                    'span[class*="raw"],'
                    'p[lang]'
                )
                date_el = container.select_one(
                    'span[class*="date"],'
                    'span[class*="css-"]'
                )
                author_el = container.select_one(
                    'a[class*="user-name"],'
                    'a[href*="/user_details"]'
                )

                body = text_el.get_text(strip=True) if text_el else ""
                date = date_el.get_text(strip=True) if date_el else ""
                author = author_el.get_text(strip=True) if author_el else "Anonymous"

                if body:
                    found_any = True
                    reviews.append({
                        "rating": int(rating),
                        "title": "",
                        "body": body,
                        "date": date,
                        "author": author,
                    })

            if not found_any:
                break
            if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                break

        return reviews[:MAX_REVIEWS_PER_FIRM]
