"""
Tracking / Tracing Engine
--------------------------
Manages the purchase-to-locker status pipeline:

    Confirmed  ->  In Locker  ->  Verified

Every transition is written to PurchaseStatusEvent, so a customer or admin
can trace exactly when a piece moved through each stage and who (which
admin) actioned it. This is the audit trail behind the visual status
tracker shown on both the admin and customer sides.
"""

from datetime import datetime
from extensions import db
from models import JewelleryItem, PurchaseStatusEvent
from engine.notifications import notify_customer


def log_status_event(item, status, admin_id=None, note=None):
    event = PurchaseStatusEvent(
        item_id=item.id,
        status=status,
        note=note,
        updated_by_admin_id=admin_id,
        created_at=datetime.utcnow()
    )
    db.session.add(event)
    item.status = status
    db.session.commit()
    return event


def initialize_status_trail(item, admin_id):
    """Called the moment a purchase is added — the item is immediately
    Confirmed and, since the admin action links it to the customer
    right away, also immediately enters the locker."""
    log_status_event(item, 'Confirmed', admin_id=admin_id, note='Purchase confirmed by CaratLane admin.')
    log_status_event(item, 'In Locker', admin_id=admin_id, note='Automatically added to customer MyLocker.')
    return item.status_history


def mark_verified(item, admin_id, note=None):
    """Admin marks a piece as verified (e.g. authenticity/quality check
    completed). Advances the trace and notifies the customer."""
    if item.status == 'Verified':
        return None

    event = log_status_event(
        item, 'Verified', admin_id=admin_id,
        note=note or 'Authenticity and quality verification completed.'
    )
    notify_customer(
        item.customer_id,
        'verified',
        f"Your {item.name} has been verified by the CaratLane authentication team.",
        item_id=item.id
    )
    return event


def next_stage_label(item):
    """What the admin's next action button should say, or None if already
    at the final stage."""
    idx = item.status_index
    stages = JewelleryItem.STATUS_STAGES
    if idx >= len(stages) - 1:
        return None
    return stages[idx + 1]
