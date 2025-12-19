from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy. dialects.sqlite import JSON

db = SQLAlchemy()

class Article(db.Model):
    """Store articles from RSS feeds"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False, index=True)
    link = db.Column(db.String(1000), unique=True, nullable=False)
    summary = db.Column(db.Text)
    content = db.Column(db.Text)
    published = db.Column(db.DateTime, index=True)
    source = db.Column(db.String(100), nullable=False, index=True)
    category = db.Column(db.String(100), index=True)
    image_url = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<Article {self.title}>'

class RSSFeed(db.Model):
    """Store RSS feed sources"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, unique=True)
    url = db.Column(db.String(1000), nullable=False, unique=True)
    category = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    last_updated = db.Column(db.DateTime)
    error_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<RSSFeed {self.name}>'

class Subscriber(db.Model):
    """Store email subscribers"""
    id = db. Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True)
    categories = db.Column(JSON, default=['All'])
    frequency = db.Column(db.String(20), default='daily')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_sent = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<Subscriber {self.email}>'

class CacheEntry(db.Model):
    """Cache RSS feed data"""
    id = db.Column(db.Integer, primary_key=True)
    feed_id = db.Column(db.Integer, db.ForeignKey('rss_feed.id'), nullable=False)
    data = db.Column(JSON)
    created_at = db. Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    
    def is_valid(self):
        return datetime.utcnow() < self.expires_at if self.expires_at else False