import feedparser
from models import Article, RSSFeed, CacheEntry, db
from datetime import datetime, timedelta
import os

DEFAULT_FEEDS = [
    {'name': 'ABA Journal', 'url': 'https://www.abajournal.com/rss/', 'category': 'General'},
    {'name': 'Law. com', 'url': 'https://www.law.com/rss/', 'category': 'Corporate'},
    {'name': 'SCOTUSblog', 'url': 'https://www.scotusblog.com/feed/', 'category': 'Constitutional'},
    {'name': 'Harvard Law Today', 'url': 'https://today.law.harvard.edu/feed/', 'category': 'General'},
    {'name': 'Reuters Legal News', 'url': 'https://www.reuters.com/rssFeed/legalNews', 'category': 'Corporate'},
    {'name': 'Jurist Legal News', 'url': 'https://www.jurist.org/feed/', 'category': 'Criminal'},
]

def categorize_article(title, summary, feed_name):
    """Categorize article based on keywords"""
    content = f"{title} {summary}".lower()
    
    keywords = {
        'Corporate': ['merger', 'acquisition', 'sec', 'shareholders', 'stock', 'ipo'],
        'Criminal': ['criminal', 'conviction', 'sentence', 'crime', 'defendant'],
        'IP Law': ['patent', 'trademark', 'copyright', 'intellectual property'],
        'Constitutional': ['constitutional', 'supreme court', 'rights'],
        'Employment': ['employment', 'labor', 'discrimination', 'wage'],
    }
    
    for category, words in keywords.items():
        if any(word in content for word in words):
            return category
    
    return 'General'

def fetch_rss_feed(feed):
    """Fetch articles from RSS feed"""
    try: 
        print(f"Fetching {feed. name}...")
        parsed_feed = feedparser.parse(feed.url)
        
        entries = []
        for entry in parsed_feed.entries[: 20]: 
            article_data = {
                'title':  entry.get('title', 'No title'),
                'link': entry.get('link', ''),
                'summary': entry. get('summary', ''),
                'published': entry.get('published', ''),
                'source': feed.name,
                'category':  categorize_article(
                    entry.get('title', ''),
                    entry.get('summary', ''),
                    feed. name
                )
            }
            entries.append(article_data)
        
        feed. last_updated = datetime.utcnow()
        feed.error_count = 0
        db.session.commit()
        
        return entries
    
    except Exception as e:
        print(f"Error fetching {feed.name}: {str(e)}")
        feed.error_count += 1
        db.session.commit()
        return []

def update_all_feeds():
    """Update all active RSS feeds"""
    feeds = RSSFeed.query. filter_by(is_active=True).all()
    
    for feed in feeds:
        entries = fetch_rss_feed(feed)
        
        for entry_data in entries:
            existing = Article.query.filter_by(link=entry_data['link']).first()
            if existing: 
                continue
            
            try:
                published = datetime(*feedparser._parse_date(entry_data['published'])[:6])
            except:
                published = datetime. utcnow()
            
            article = Article(
                title=entry_data['title'],
                link=entry_data['link'],
                summary=entry_data['summary'][: 500] if entry_data['summary'] else '',
                source=entry_data['source'],
                category=entry_data['category'],
                published=published
            )
            db.session.add(article)
        
        db.session.commit()
    
    print("✅ All feeds updated")

def initialize_feeds():
    """Initialize default RSS feeds"""
    for feed_data in DEFAULT_FEEDS: 
        existing = RSSFeed.query. filter_by(name=feed_data['name']).first()
        if not existing:
            feed = RSSFeed(
                name=feed_data['name'],
                url=feed_data['url'],
                category=feed_data['category']
            )
            db.session.add(feed)
    db.session.commit()