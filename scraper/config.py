"""Configuration for the immigration lawyer review scraper."""

# Review platforms and their search URLs for immigration lawyers
PLATFORMS = {
    "trustpilot": {
        "base_url": "https://www.trustpilot.com",
        "search_url": "https://www.trustpilot.com/search?query=immigration+lawyer",
        "category_url": "https://www.trustpilot.com/categories/immigration_lawyer",
    },
    "yelp": {
        "base_url": "https://www.yelp.com",
        "search_url": "https://www.yelp.com/search?find_desc=immigration+lawyer&attrs=RestaurantsPriceRange2.1,RestaurantsPriceRange2.2",
    },
    "bbb": {
        "base_url": "https://www.bbb.org",
        "search_url": "https://www.bbb.org/search?find_country=US&find_text=immigration+lawyer&page=1&sort=Rating",
    },
    "avvo": {
        "base_url": "https://www.avvo.com",
        "search_url": "https://www.avvo.com/immigration-lawyer",
    },
    "google_maps": {
        "base_url": "https://www.google.com",
        "search_url": "https://www.google.com/maps/search/immigration+lawyer",
    },
}

# Only collect 1-star and 2-star reviews
TARGET_RATINGS = [1, 2]

# Categories to classify review sentiment
FEATURE_CATEGORIES = {
    "communication": [
        "communication", "respond", "response", "call", "email", "phone",
        "contact", "reach", "reply", "update", "inform", "notify", "message",
        "available", "availability", "return call", "never called", "ghosted",
        "ignored", "unresponsive", "responsive",
    ],
    "outcomes": [
        "outcome", "result", "case", "denied", "approved", "won", "lost",
        "deported", "visa", "green card", "citizenship", "status", "petition",
        "application", "appeal", "hearing", "court", "judge", "decision",
        "success", "failure", "rejected", "granted",
    ],
    "customer_service": [
        "customer service", "rude", "polite", "professional", "unprofessional",
        "friendly", "helpful", "attitude", "behavior", "treat", "treatment",
        "respect", "disrespect", "care", "caring", "empathy", "compassion",
        "dismissive", "condescending", "arrogant",
    ],
    "pricing_fees": [
        "price", "fee", "cost", "expensive", "cheap", "money", "charge",
        "billing", "payment", "refund", "overcharge", "affordable", "worth",
        "rip off", "scam", "fraud", "hidden fee", "consultation fee",
        "retainer", "deposit",
    ],
    "competence": [
        "competent", "incompetent", "knowledge", "experience", "expert",
        "mistake", "error", "wrong", "incorrect", "negligent", "negligence",
        "careless", "qualified", "unqualified", "skilled", "unskilled",
        "missed deadline", "paperwork", "documents", "filing",
    ],
    "timeliness": [
        "time", "delay", "slow", "fast", "quick", "wait", "waiting",
        "deadline", "late", "on time", "prompt", "dragged", "rushed",
        "months", "years", "took forever", "prolonged", "expedite",
    ],
    "transparency": [
        "transparent", "honest", "dishonest", "lie", "lied", "mislead",
        "misleading", "promise", "guarantee", "false", "truth", "trust",
        "trustworthy", "shady", "sketchy", "upfront", "straightforward",
        "hidden", "deceive", "deceptive",
    ],
    "support": [
        "support", "help", "assist", "guidance", "guide", "advise",
        "advice", "counsel", "counseling", "consultation", "follow up",
        "follow-up", "abandoned", "left hanging", "on my own", "no help",
        "supportive", "unsupportive",
    ],
    "leads_intake": [
        "consultation", "intake", "initial", "first meeting", "first call",
        "free consultation", "appointment", "scheduling", "onboarding",
        "sign up", "contract", "agreement", "retainer agreement",
    ],
}

# Request configuration
REQUEST_TIMEOUT = 15
REQUEST_DELAY_MIN = 2
REQUEST_DELAY_MAX = 5
MAX_PAGES_PER_PLATFORM = 5
MAX_REVIEWS_PER_FIRM = 50

# Output files
OUTPUT_DIR = "output"
RAW_REVIEWS_FILE = "raw_reviews.csv"
ANALYSIS_FILE = "analysis_report.csv"
SUMMARY_FILE = "summary_report.txt"
