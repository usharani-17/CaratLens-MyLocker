"""
Valuation Engine
----------------
Calculates estimated current value of a jewellery item using:

    estimated_value = weight_grams x current_gold_rate x purity_factor

This is a simplified market-style estimate for demonstration purposes only
and is NOT a guaranteed resale or buy-back price.
"""

from datetime import datetime
from flask import current_app
from extensions import db
from models import GoldRate, ValueHistory


def get_current_gold_rate():
    """Return the latest GoldRate record, creating a default one if none exists."""
    rate = GoldRate.query.order_by(GoldRate.updated_at.desc()).first()
    if not rate:
        rate = GoldRate(rate_per_gram=current_app.config.get('DEFAULT_GOLD_RATE', 6450))
        db.session.add(rate)
        db.session.commit()
    return rate


def get_purity_factor(purity):
    factors = current_app.config.get('PURITY_FACTORS', {})
    return factors.get(purity, 0.916)


def calculate_estimated_value(weight_grams, purity, gold_rate=None):
    """Pure calculation helper — does not touch the database."""
    if gold_rate is None:
        gold_rate = get_current_gold_rate().rate_per_gram
    factor = get_purity_factor(purity)
    return round(weight_grams * gold_rate * factor, 2)


def create_initial_value_record(item):
    """Create the first ValueHistory record for a newly added JewelleryItem."""
    rate = get_current_gold_rate()
    estimated_value = calculate_estimated_value(item.weight_grams, item.purity, rate.rate_per_gram)

    record = ValueHistory(
        item_id=item.id,
        estimated_value=estimated_value,
        gold_rate_used=rate.rate_per_gram,
        recorded_at=datetime.utcnow()
    )
    db.session.add(record)
    db.session.commit()
    return record


def revalue_item(item, gold_rate=None):
    """Recalculate and store a fresh valuation snapshot for an existing item."""
    if gold_rate is None:
        gold_rate = get_current_gold_rate().rate_per_gram

    estimated_value = calculate_estimated_value(item.weight_grams, item.purity, gold_rate)

    record = ValueHistory(
        item_id=item.id,
        estimated_value=estimated_value,
        gold_rate_used=gold_rate,
        recorded_at=datetime.utcnow()
    )
    db.session.add(record)
    db.session.commit()
    return record


def revalue_all_items(gold_rate):
    """Called whenever the admin updates the gold rate — refreshes every item's valuation."""
    from models import JewelleryItem
    items = JewelleryItem.query.all()
    updated = []
    for item in items:
        record = revalue_item(item, gold_rate)
        updated.append((item, record))
    return updated
