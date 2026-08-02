"""
Insurance Readiness Engine
----------------------------
A simple, transparent rule-based score (0-100) showing how ready a piece
of jewellery is to be insured, built entirely from data already captured
in MyLocker — no new admin input required.

Checklist:
  1. Purchase Proof on File      -> product/bill image was uploaded
  2. Order Details Recorded      -> order ID + purchase date present
  3. Weight & Purity Specified   -> required by most insurers
  4. Authenticity Verified       -> CaratLane has verified the piece
  5. Appraisal Current           -> a valuation was recorded in the last 6 months
"""

from datetime import datetime

APPRAISAL_FRESHNESS_DAYS = 180


def calculate_insurance_score(item):
    criteria = []

    # 1. Purchase proof (bill / product image) on file
    has_image = bool(item.image_path)
    criteria.append({
        'label': 'Purchase Proof on File',
        'met': has_image,
        'hint': 'Product/bill image uploaded at the time of purchase.'
                if has_image else
                'No purchase image on file — ask CaratLane to attach the bill photo.'
    })

    # 2. Order metadata recorded
    has_order_meta = bool(item.order_id) and item.purchase_date is not None
    criteria.append({
        'label': 'Order Details Recorded',
        'met': has_order_meta,
        'hint': 'Order ID and purchase date are on record.'
                if has_order_meta else
                'Order ID or purchase date is missing from this record.'
    })

    # 3. Weight & purity specified
    has_specs = bool(item.weight_grams) and item.weight_grams > 0 and bool(item.purity)
    criteria.append({
        'label': 'Weight & Purity Specified',
        'met': has_specs,
        'hint': 'Weight and purity are documented — required by most insurers.'
                if has_specs else
                'Weight or purity is missing for this piece.'
    })

    # 4. Authenticity verified by CaratLane
    is_verified = item.status == 'Verified'
    criteria.append({
        'label': 'Authenticity Verified by CaratLane',
        'met': is_verified,
        'hint': 'CaratLane has completed authenticity verification.'
                if is_verified else
                'Awaiting CaratLane verification — visible under Order Tracking.'
    })

    # 5. Appraisal recency
    latest = item.latest_value_record
    appraisal_current = False
    if latest:
        age_days = (datetime.utcnow() - latest.recorded_at).days
        appraisal_current = age_days <= APPRAISAL_FRESHNESS_DAYS
    criteria.append({
        'label': 'Appraisal Current (within 6 months)',
        'met': appraisal_current,
        'hint': 'Valuation was refreshed recently.'
                if appraisal_current else
                'Appraisal is outdated — it will refresh with the next gold-rate update.'
    })

    met_count = sum(1 for c in criteria if c['met'])
    total = len(criteria)
    score = round((met_count / total) * 100) if total else 0

    if score >= 80:
        tier, tier_label = 'ready', 'Insurance Ready'
    elif score >= 50:
        tier, tier_label = 'nearly', 'Nearly Ready'
    else:
        tier, tier_label = 'needs-work', 'Documentation Needed'

    return {
        'criteria': criteria,
        'score': score,
        'met_count': met_count,
        'total': total,
        'tier': tier,
        'tier_label': tier_label,
    }
