"""Better Business Bureau scraper for immigration lawyer reviews."""

import re

from scraper.config import MAX_PAGES_PER_PLATFORM, MAX_REVIEWS_PER_FIRM, TARGET_RATINGS
from scraper.platforms.base import BaseScraper


class BBBScraper(BaseScraper):
    PLATFORM_NAME = "bbb"

    SEARCH_URL = (
        "https://www.bbb.org/search?find_country=US"
        "&find_text=immigration+lawyer&page={page}&sort=Rating"
    )

    def search_firms(self):
        firms = []
        for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
            url = self.SEARCH_URL.format(page=page)
            soup = self._fetch_page(url)
            if not soup:
                break

            # BBB search result cards
            results = soup.select(
                'a[class*="business-card"],'
                'div[class*="search-result"],'
                'a[href*="/profile/"]'
            )
            seen = set()
            for result in results:
                if result.name == "a":
                    link = result
                else:
                    link = result.find("a", href=re.compile(r"/profile/"))
                if not link:
                    continue

                href = link.get("href", "")
                if href in seen:
                    continue
                seen.add(href)

                name = link.get_text(strip=True)
                if not name or len(name) < 3:
                    continue

                full_url = href if href.startswith("http") else f"https://www.bbb.org{href}"
                rating_el = (result if result.name != "a" else result.parent)
                rating = "N/A"
                if rating_el:
                    grade = rating_el.select_one(
                        'span[class*="rating"],'
                        'span[class*="grade"],'
                        'div[class*="rating"]'
                    )
                    if grade:
                        rating = grade.get_text(strip=True)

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
        # BBB has reviews and complaints sections
        for section in ["/customer-reviews", "/complaints"]:
            for page in range(1, MAX_PAGES_PER_PLATFORM + 1):
                url = f"{firm_url}{section}?page={page}"
                soup = self._fetch_page(url)
                if not soup:
                    break

                review_blocks = soup.select(
                    'div[class*="customer-review"],'
                    'div[class*="complaint"],'
                    'div[class*="review-item"]'
                )
                if not review_blocks:
                    break

                for block in review_blocks:
                    # Extract star rating
                    star_el = block.select_one(
                        'span[class*="star"],'
                        'div[class*="rating"],'
                        'span[class*="rating"]'
                    )
                    rating = None
                    if star_el:
                        label = star_el.get("aria-label", star_el.get_text(strip=True))
                        match = re.search(r"(\d)", label)
                        if match:
                            rating = int(match.group(1))

                    # For complaints, treat them as 1-star
                    if rating is None and "complaint" in section:
                        rating = 1
                    elif rating is None:
                        continue

                    if rating not in TARGET_RATINGS:
                        continue

                    text_el = block.select_one(
                        'p[class*="text"],'
                        'div[class*="body"],'
                        'p[class*="content"]'
                    )
                    date_el = block.select_one(
                        'span[class*="date"],'
                        'time'
                    )

                    body = text_el.get_text(strip=True) if text_el else ""
                    date = date_el.get_text(strip=True) if date_el else ""

                    if body:
                        reviews.append({
                            "rating": rating,
                            "title": "BBB Complaint" if "complaint" in section else "",
                            "body": body,
                            "date": date,
                            "author": "Anonymous",
                        })

                if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                    break
            if len(reviews) >= MAX_REVIEWS_PER_FIRM:
                break

        return reviews[:MAX_REVIEWS_PER_FIRM]
