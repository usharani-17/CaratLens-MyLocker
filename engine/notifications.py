"""
Notification Engine
--------------------
Generates rule-based notifications and reminders for customers based on
real jewellery data: purchase events, value changes, ownership anniversaries,
and care check-ins.
"""

from datetime import datetime, date
from extensions import db
from models import Notification, JewelleryItem


def notify_customer(customer_id, notif_type, message, item_id=None):
    notification = Notification(
        customer_id=customer_id,
        item_id=item_id,
        type=notif_type,
        message=message
    )
    db.session.add(notification)
    db.session.commit()
    return notification


def notify_purchase_added(item):
    """Fired the moment an admin adds a purchase to a customer's MyLocker."""
    message = f"Your {item.name} has been added to MyLocker. Welcome to your digital jewellery portfolio."
    return notify_customer(item.customer_id, 'purchase', message, item.id)


def notify_value_change(item, previous_value):
    change = item.current_value - previous_value
    if abs(change) < 1:
        return None
    if change > 0:
        message = f"Your {item.name}'s estimated value increased by ₹{change:,.0f}."
    else:
        message = f"Your {item.name}'s estimated value changed by ₹{change:,.0f}."
    return notify_customer(item.customer_id, 'value_change', message, item.id)


def check_anniversary_reminders():
    """Scan all items and create anniversary notifications for whole-year milestones.
    Intended to be run periodically (e.g. on dashboard load for demo purposes)."""
    today = date.today()
    created = []
    items = JewelleryItem.query.all()
    for item in items:
        years = today.year - item.purchase_date.year
        if years <= 0:
            continue
        anniversary_this_year = item.purchase_date.replace(year=today.year)
        if anniversary_this_year == today:
            already_sent = Notification.query.filter_by(
                item_id=item.id, type='anniversary'
            ).filter(
                db.extract('year', Notification.created_at) == today.year
            ).first()
            if not already_sent:
                label = "year" if years == 1 else "years"
                message = f"It's been {years} {label} since your {item.name} joined your collection."
                created.append(notify_customer(item.customer_id, 'anniversary', message, item.id))
    return created


def maybe_create_care_reminder(item):
    """Simple rule: pieces owned for 180+ days without a prior care reminder get one."""
    age_days = (date.today() - item.purchase_date).days
    if age_days < 180:
        return None
    existing = Notification.query.filter_by(item_id=item.id, type='care').first()
    if existing:
        return None
    message = f"Your {item.name} may be due for a professional care check."
    return notify_customer(item.customer_id, 'care', message, item.id)


def unread_count(customer_id):
    return Notification.query.filter_by(customer_id=customer_id, is_read=False).count()
