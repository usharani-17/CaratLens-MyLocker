"""
Demo data seeder for CaratLens MyLocker.

Run with:  python seed.py

Populates the demo customer (customer@caratlens.com) with a realistic
jewellery collection so MyLocker looks impressive out of the box.
Safe to re-run — skips items that already exist for that order_id.
"""
from datetime import date

from app import app
from extensions import db
from models import User, JewelleryItem
from engine.valuation import create_initial_value_record
from engine.notifications import notify_purchase_added
from engine.tracking import initialize_status_trail, mark_verified

DEMO_ITEMS = [
    dict(order_id='CL10001', name='Gold Necklace', category='Necklace',
         weight_grams=20.0, purity='22K', purchase_price=120000,
         purchase_date=date(2025, 8, 12)),
    dict(order_id='CL10002', name='Gold Bangle', category='Bangle',
         weight_grams=15.0, purity='22K', purchase_price=90000,
         purchase_date=date(2025, 11, 3)),
    dict(order_id='CL10003', name='Diamond Ring', category='Ring',
         weight_grams=5.0, purity='18K', purchase_price=75000,
         purchase_date=date(2026, 3, 21)),
]

with app.app_context():
    admin = User.query.filter_by(email='admin@caratlens.com').first()
    customer = User.query.filter_by(email='customer@caratlens.com').first()

    if not admin or not customer:
        print('Demo admin/customer accounts not found. Run app.py first to auto-create them.')
    else:
        created_count = 0
        for data in DEMO_ITEMS:
            exists = JewelleryItem.query.filter_by(order_id=data['order_id']).first()
            if exists:
                continue
            item = JewelleryItem(
                customer_id=customer.id,
                added_by_admin_id=admin.id,
                **data
            )
            db.session.add(item)
            db.session.commit()

            create_initial_value_record(item)
            notify_purchase_added(item)
            initialize_status_trail(item, admin.id)

            # Demo touch: fully verify the necklace so the tracker shows all 3 stages
            if item.order_id == 'CL10001':
                mark_verified(item, admin.id, note='Verified during onboarding quality check.')

            created_count += 1
            print(f"Added {item.name} to {customer.name}'s MyLocker. Status: {item.status}")

        print(f'\nDone. {created_count} new item(s) added.')
