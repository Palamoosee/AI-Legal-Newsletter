from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from apscheduler.schedulers.background import BackgroundScheduler
from models import db, Article, RSSFeed, Subscriber
from email_service import mail, send_bulk_newsletter, send_test_email
from utils import update_all_feeds, initialize_feeds
from config import config
import os
from functools import wraps
from datetime import datetime, timedelta

app = Flask(__name__)

# Configuration
env = os.environ.get('FLASK_ENV', 'production')
app.config. from_object(config[env])

# CORS for frontend
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize extensions
db.init_app(app)
mail.init_app(app)

# Create tables
with app.app_context():
    db.create_all()
    initialize_feeds()

# Scheduler for automatic updates
scheduler = BackgroundScheduler()

def scheduled_feed_update():
    """Update feeds every 2 hours"""
    with app.app_context():
        update_all_feeds()
        print("✅ Feeds updated")

def scheduled_newsletter():
    """Send newsletter daily at 9 AM"""
    with app.app_context():
        send_bulk_newsletter()
        print("✅ Newsletter sent")

scheduler.add_job(scheduled_feed_update, 'interval', hours=2, id='feed_update')
scheduler.add_job(scheduled_newsletter, 'cron', hour=9, minute=0, id='daily_newsletter')
scheduler.start()

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth = request.headers.get('Authorization')
        if not auth or not verify_token(auth):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

def verify_token(token):
    """Verify admin token"""
    return token == f"Bearer {os.environ.get('ADMIN_TOKEN', 'secret-token')}"

# ============= API ROUTES =============

@app.route('/api/articles', methods=['GET'])
def api_articles():
    """Get articles with filters"""
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', 'All')
    limit = request.args.get('limit', 10, type=int)
    
    query = Article.query. order_by(Article.published. desc())
    
    if category != 'All':
        query = query.filter_by(category=category)
    
    paginated = query.paginate(page=page, per_page=limit)
    
    return jsonify({
        'articles':  [{
            'id': a.id,
            'title':  a.title,
            'link': a.link,
            'summary': a.summary,
            'source': a.source,
            'category': a.category,
            'published': a.published.isoformat() if a.published else None
        } for a in paginated. items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': page
    })

@app.route('/api/categories', methods=['GET'])
def api_categories():
    """Get all categories"""
    categories = db.session.query(Article.category).distinct().all()
    return jsonify({
        'categories': [c[0] for c in categories if c[0]]
    })

@app.route('/api/search', methods=['GET'])
def api_search():
    """Search articles"""
    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    limit = request.args. get('limit', 10, type=int)
    
    if not query:
        return jsonify({'error': 'Query required'}), 400
    
    paginated = Article.query.filter(
        (Article.title.ilike(f'%{query}%')) |
        (Article.summary.ilike(f'%{query}%'))
    ).order_by(Article.published.desc()).paginate(page=page, per_page=limit)
    
    return jsonify({
        'articles': [{
            'id': a.id,
            'title': a.title,
            'link': a. link,
            'summary': a.summary,
            'source':  a.source,
            'category': a.category,
            'published': a.published.isoformat() if a.published else None
        } for a in paginated.items],
        'total':  paginated.total,
        'pages': paginated.pages
    })

@app.route('/api/subscribe', methods=['POST'])
def api_subscribe():
    """Subscribe to newsletter"""
    data = request. json
    email = data.get('email')
    categories = data.get('categories', ['All'])
    
    if not email:
        return jsonify({'error': 'Email required'}), 400
    
    existing = Subscriber.query.filter_by(email=email).first()
    if existing:
        return jsonify({'error': 'Already subscribed'}), 400
    
    subscriber = Subscriber(email=email, categories=categories)
    db.session.add(subscriber)
    db.session.commit()
    
    return jsonify({'message': 'Successfully subscribed! '}), 201

@app.route('/api/admin/feeds', methods=['GET', 'POST', 'DELETE'])
@login_required
def api_manage_feeds():
    """Manage RSS feeds"""
    if request.method == 'POST':
        data = request.json
        feed = RSSFeed(
            name=data.get('name'),
            url=data.get('url'),
            category=data.get('category')
        )
        db.session.add(feed)
        db.session.commit()
        return jsonify({'message': 'Feed added', 'feed_id': feed.id}), 201
    
    elif request. method == 'DELETE':
        feed_id = request.json.get('feed_id')
        feed = RSSFeed.query. get(feed_id)
        if feed:
            db.session.delete(feed)
            db.session.commit()
            return jsonify({'message': 'Feed deleted'}), 200
    
    feeds = RSSFeed.query. all()
    return jsonify([{
        'id': f. id,
        'name': f.name,
        'url':  f.url,
        'category': f.category,
        'is_active': f.is_active,
        'last_updated': f.last_updated.isoformat() if f.last_updated else None
    } for f in feeds])

@app.route('/api/admin/feeds/<int:feed_id>/toggle', methods=['POST'])
@login_required
def api_toggle_feed(feed_id):
    """Toggle feed active status"""
    feed = RSSFeed.query.get(feed_id)
    if feed:
        feed.is_active = not feed.is_active
        db.session.commit()
        return jsonify({'message': 'Feed updated', 'is_active': feed.is_active})
    return jsonify({'error': 'Feed not found'}), 404

@app.route('/api/admin/update-feeds', methods=['POST'])
@login_required
def api_update_feeds():
    """Manually trigger feed update"""
    update_all_feeds()
    return jsonify({'message': 'Feeds updated successfully'})

@app.route('/api/admin/stats', methods=['GET'])
@login_required
def api_stats():
    """Get admin stats"""
    return jsonify({
        'total_articles': Article.query.count(),
        'total_feeds': RSSFeed.query. count(),
        'active_subscribers': Subscriber.query.filter_by(is_active=True).count(),
        'articles_today': Article.query.filter(
            Article.created_at >= datetime.utcnow() - timedelta(days=1)
        ).count()
    })

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok', 'timestamp': datetime.utcnow().isoformat()})

if __name__ == '__main__': 
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)