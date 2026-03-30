"""Base scraper class with shared functionality."""

import random
import time
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from scraper.config import REQUEST_DELAY_MAX, REQUEST_DELAY_MIN, REQUEST_TIMEOUT


class BaseScraper(ABC):
    """Base class for all review platform scrapers."""

    PLATFORM_NAME = "base"

    def __init__(self):
        self.session = requests.Session()
        try:
            self.ua = UserAgent()
        except Exception:
            self.ua = None
        self.reviews = []

    def _get_headers(self):
        ua_string = self.ua.random if self.ua else (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        return {
            "User-Agent": ua_string,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }

    def _fetch_page(self, url):
        """Fetch a page with rate limiting and error handling."""
        time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))
        try:
            response = self.session.get(
                url, headers=self._get_headers(), timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return BeautifulSoup(response.text, "lxml")
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 403:
                print(f"  [!] Access blocked on {self.PLATFORM_NAME} (403). "
                      "Platform may require browser/JS rendering.")
            elif e.response is not None and e.response.status_code == 429:
                print(f"  [!] Rate limited on {self.PLATFORM_NAME} (429). "
                      "Backing off...")
                time.sleep(30)
            else:
                print(f"  [!] HTTP error on {self.PLATFORM_NAME}: {e}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"  [!] Request failed on {self.PLATFORM_NAME}: {e}")
            return None

    @abstractmethod
    def search_firms(self):
        """Search for immigration lawyer firms on this platform.
        Returns list of dicts: [{"name": ..., "url": ..., "overall_rating": ...}]
        """

    @abstractmethod
    def scrape_reviews(self, firm_url, firm_name):
        """Scrape low-star reviews for a specific firm.
        Returns list of dicts with review data.
        """

    def run(self):
        """Execute the full scraping pipeline for this platform."""
        print(f"\n{'='*60}")
        print(f"Scraping {self.PLATFORM_NAME.upper()}")
        print(f"{'='*60}")

        firms = self.search_firms()
        print(f"  Found {len(firms)} firms on {self.PLATFORM_NAME}")

        all_reviews = []
        for firm in firms:
            print(f"  Scraping reviews for: {firm['name']}")
            reviews = self.scrape_reviews(firm["url"], firm["name"])
            for review in reviews:
                review["platform"] = self.PLATFORM_NAME
                review["firm_name"] = firm["name"]
                review["firm_url"] = firm["url"]
                review["firm_overall_rating"] = firm.get("overall_rating", "N/A")
            all_reviews.extend(reviews)
            print(f"    -> Collected {len(reviews)} low-star reviews")

        self.reviews = all_reviews
        return all_reviews
