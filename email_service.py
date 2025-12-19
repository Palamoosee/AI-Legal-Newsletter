from flask_mail import Mail, Message
from datetime import datetime

mail = Mail()

def send_newsletter_email(subscriber, articles):
    """Send personalized newsletter to subscriber"""
    try:
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <h1>⚖️ Legal Newsletter</h1>
                <p>Hello {subscriber.email},</p>
                <p>Here are your latest legal news updates:</p>
        """
        
        for article in articles:
            html_content += f"""
            <div style="border-left: 4px solid #3b82f6; padding: 15px; margin: 15px 0; background:  #f9fafb;">
                <h3><a href="{article.link}">{article.title}</a></h3>
                <p><strong>Source:</strong> {article.source} | <strong>Category:</strong> {article.category}</p>
                <p>{article.summary[: 200]}...</p>
            </div>
            """
        
        html_content += """
                <hr>
                <p>&copy; 2025 Legal Newsletter</p>
            </body>
        </html>
        """
        
        msg = Message(
            subject=f"Legal Newsletter - {datetime.now().strftime('%B %d, %Y')}",
            recipients=[subscriber.email],
            html=html_content
        )
        mail.send(msg)
        return True
    except Exception as e: 
        print(f"Email error: {str(e)}")
        return False

def send_bulk_newsletter():
    """Send newsletter to all active subscribers"""
    from models import Subscriber, Article
    
    subscribers = Subscriber.query.filter_by(is_active=True).all()
    
    for subscriber in subscribers:
        if 'All' in subscriber.categories:
            articles = Article.query.order_by(Article.published.desc()).limit(10).all()
        else:
            articles = Article. query.filter(
                Article. category.in_(subscriber.categories)
            ).order_by(Article.published.desc()).limit(10).all()
        
        if articles:
            send_newsletter_email(subscriber, articles)
            subscriber.last_sent = datetime.utcnow()
    
    from models import db
    db.session.commit()

def send_test_email(email):
    """Send test email"""
    try:
        msg = Message(
            subject="Legal Newsletter - Test Email",
            recipients=[email],
            html="<h1>Test Email</h1><p>If you received this, the email system is working! </p>"
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Test email error: {str(e)}")
        return False