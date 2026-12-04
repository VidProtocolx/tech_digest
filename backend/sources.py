"""Where the news comes from. Add or remove feeds here - nothing else needs to change.

category is only used as a hint for the AI (and for grouping when no AI key is set).
"""

FEEDS = [
    # General tech
    {"name": "TechCrunch", "url": "https://techcrunch.com/feed/", "category": "Tech & Startups"},
    {"name": "The Verge", "url": "https://www.theverge.com/rss/index.xml", "category": "Tech & Startups"},
    {"name": "Ars Technica", "url": "https://feeds.arstechnica.com/arstechnica/index", "category": "Tech & Startups"},
    {"name": "Hacker News", "url": "https://hnrss.org/frontpage?points=150", "category": "Tech & Startups"},
    # AI
    {"name": "MIT Technology Review", "url": "https://www.technologyreview.com/feed/", "category": "AI"},
    {"name": "OpenAI", "url": "https://openai.com/news/rss.xml", "category": "AI"},
    {"name": "Google AI", "url": "https://blog.google/technology/ai/rss/", "category": "AI"},
    {"name": "Google DeepMind", "url": "https://deepmind.google/blog/rss.xml", "category": "AI"},
    # Anthropic has no official RSS feed; its big launches show up on Hacker News and TechCrunch.
    # India
    {"name": "Inc42", "url": "https://inc42.com/feed/", "category": "India"},
    {"name": "YourStory", "url": "https://yourstory.com/feed", "category": "India"},
]

# Free remote-jobs API (they ask for a link back, which the page shows).
JOBS_URL = "https://remoteok.com/api"
JOB_KEYWORDS = {"ai", "ml", "machine learning", "llm", "python", "react", "javascript",
                "typescript", "frontend", "backend", "full stack", "fullstack", "dev", "engineer"}

HOURS_BACK = 30          # only keep stories from the last ~day
MAX_PER_FEED = 15        # don't let one busy site flood the digest
MAX_JOBS = 10
