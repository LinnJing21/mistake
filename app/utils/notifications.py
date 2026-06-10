from app.models import Notification, User
from app import db

def send_notification(user_id, title, content, related_item_id=None, related_claim_id=None):
    notification = Notification(
        user_id=user_id,
        title=title,
        content=content,
        related_item_id=related_item_id,
        related_claim_id=related_claim_id
    )
    db.session.add(notification)
    db.session.commit()

def send_broadcast_notification(title, content, user_ids=None):
    if user_ids:
        users = User.query.filter(User.id.in_(user_ids)).all()
    else:
        users = User.query.all()
    
    for user in users:
        notification = Notification(
            user_id=user.id,
            title=title,
            content=content
        )
        db.session.add(notification)
    
    db.session.commit()

def get_unread_count(user_id):
    return Notification.query.filter_by(user_id=user_id, is_read=False).count()

def mark_all_read(user_id):
    Notification.query.filter_by(user_id=user_id, is_read=False).update({'is_read': True})
    db.session.commit()

def get_recent_notifications(user_id, limit=10):
    return Notification.query.filter_by(user_id=user_id)\
        .order_by(Notification.created_at.desc())\
        .limit(limit)\
        .all()
