import os
import uuid
from datetime import datetime

from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from admin import admin_bp
from extensions import db
from models import User, JewelleryItem, GoldRate, Notification
from utils import admin_required, allowed_file
from engine.valuation import (
    get_current_gold_rate, create_initial_value_record, revalue_all_items
)
from engine.notifications import notify_purchase_added
from engine.tracking import initialize_status_trail, mark_verified, next_stage_label


CATEGORIES = ['Necklace', 'Ring', 'Earrings', 'Bangle', 'Bracelet', 'Other']
PURITIES = ['24K', '22K', '18K', '14K', '9K']


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_customers = User.query.filter_by(role='customer').count()
    total_records = JewelleryItem.query.count()
    total_purchase_value = db.session.query(db.func.sum(JewelleryItem.purchase_price)).scalar() or 0

    recent_purchases = JewelleryItem.query.order_by(JewelleryItem.created_at.desc()).limit(5).all()
    recent_notifications = Notification.query.order_by(Notification.created_at.desc()).limit(5).all()

    active_customer_ids = db.session.query(JewelleryItem.customer_id).distinct().count()

    gold_rate = get_current_gold_rate()

    return render_template(
        'admin/dashboard.html',
        total_customers=total_customers,
        total_records=total_records,
        total_purchase_value=total_purchase_value,
        recent_purchases=recent_purchases,
        recent_notifications=recent_notifications,
        active_customers=active_customer_ids,
        gold_rate=gold_rate,
    )


@admin_bp.route('/purchases/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_purchase():
    customers = User.query.filter_by(role='customer').order_by(User.name).all()

    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        order_id = request.form.get('order_id', '').strip()
        name = request.form.get('name', '').strip()
        category = request.form.get('category', 'Other')
        weight_grams = request.form.get('weight_grams')
        purity = request.form.get('purity', '22K')
        purchase_price = request.form.get('purchase_price')
        purchase_date_raw = request.form.get('purchase_date')

        errors = []
        customer = User.query.filter_by(id=customer_id, role='customer').first()
        if not customer:
            errors.append('Please select a valid customer.')
        if not order_id:
            errors.append('Order ID is required.')
        if not name:
            errors.append('Jewellery name is required.')
        try:
            weight_grams = float(weight_grams)
            if weight_grams <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors.append('Please enter a valid weight in grams.')
            weight_grams = None
        try:
            purchase_price = float(purchase_price)
            if purchase_price <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors.append('Please enter a valid purchase price.')
            purchase_price = None
        try:
            purchase_date = datetime.strptime(purchase_date_raw, '%Y-%m-%d').date()
        except (TypeError, ValueError):
            errors.append('Please enter a valid purchase date.')
            purchase_date = None

        image_path = None
        image_file = request.files.get('image')
        if image_file and image_file.filename:
            if allowed_file(image_file.filename):
                ext = image_file.filename.rsplit('.', 1)[1].lower()
                filename = secure_filename(f"{uuid.uuid4().hex}.{ext}")
                upload_folder = current_app.config['UPLOAD_FOLDER']
                os.makedirs(upload_folder, exist_ok=True)
                image_file.save(os.path.join(upload_folder, filename))
                image_path = f"uploads/{filename}"
            else:
                errors.append('Product image must be a PNG, JPG, JPEG, WEBP, or GIF file.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template(
                'admin/new_purchase.html', customers=customers, categories=CATEGORIES,
                purities=PURITIES, form=request.form
            ), 400

        item = JewelleryItem(
            customer_id=customer.id,
            order_id=order_id,
            name=name,
            category=category,
            weight_grams=weight_grams,
            purity=purity,
            purchase_price=purchase_price,
            purchase_date=purchase_date,
            image_path=image_path,
            added_by_admin_id=current_user.id,
        )
        db.session.add(item)
        db.session.commit()

        # Auto-populate MyLocker + trigger engagement engine
        create_initial_value_record(item)
        notify_purchase_added(item)
        initialize_status_trail(item, current_user.id)

        flash(f'✓ {item.name} successfully added to {customer.name}\'s MyLocker.', 'success')
        return redirect(url_for('admin.locker_records'))

    return render_template(
        'admin/new_purchase.html', customers=customers, categories=CATEGORIES, purities=PURITIES, form={}
    )


@admin_bp.route('/purchases/<int:item_id>/verify', methods=['POST'])
@login_required
@admin_required
def verify_purchase(item_id):
    item = JewelleryItem.query.get_or_404(item_id)
    note = request.form.get('note', '').strip() or None

    result = mark_verified(item, current_user.id, note=note)
    if result:
        flash(f'✓ {item.name} marked as Verified. Customer has been notified.', 'success')
    else:
        flash(f'{item.name} is already verified.', 'info')

    return redirect(request.referrer or url_for('admin.locker_records'))


@admin_bp.route('/customers')
@login_required
@admin_required
def customers():
    search = request.args.get('q', '').strip()
    query = User.query.filter_by(role='customer')
    if search:
        query = query.filter(
            db.or_(User.name.ilike(f'%{search}%'), User.email.ilike(f'%{search}%'))
        )
    customer_list = query.order_by(User.created_at.desc()).all()
    return render_template('admin/customers.html', customers=customer_list, search=search)


@admin_bp.route('/customers/<int:customer_id>')
@login_required
@admin_required
def customer_portfolio(customer_id):
    customer = User.query.filter_by(id=customer_id, role='customer').first_or_404()
    items = customer.jewellery_items.order_by(JewelleryItem.created_at.desc()).all()
    return render_template('admin/locker_records.html', records=items, customer=customer, search='')


@admin_bp.route('/locker-records')
@login_required
@admin_required
def locker_records():
    search = request.args.get('q', '').strip()
    category = request.args.get('category', 'All')

    query = JewelleryItem.query.join(User, JewelleryItem.customer_id == User.id)

    if search:
        query = query.filter(
            db.or_(
                JewelleryItem.name.ilike(f'%{search}%'),
                JewelleryItem.order_id.ilike(f'%{search}%'),
                User.name.ilike(f'%{search}%'),
            )
        )
    if category != 'All':
        query = query.filter(JewelleryItem.category == category)

    records = query.order_by(JewelleryItem.created_at.desc()).all()
    categories = ['All'] + CATEGORIES

    return render_template(
        'admin/locker_records.html', records=records, search=search,
        categories=categories, active_category=category, customer=None
    )


@admin_bp.route('/gold-rate', methods=['GET', 'POST'])
@login_required
@admin_required
def gold_rate():
    current_rate = get_current_gold_rate()
    history = GoldRate.query.order_by(GoldRate.updated_at.desc()).limit(10).all()
    previous_rate = history[1] if len(history) > 1 else None

    if request.method == 'POST':
        rate_value = request.form.get('rate_per_gram')
        try:
            rate_value = float(rate_value)
            if rate_value <= 0:
                raise ValueError
        except (TypeError, ValueError):
            flash('Please enter a valid gold rate.', 'error')
            return redirect(url_for('admin.gold_rate'))

        new_rate = GoldRate(rate_per_gram=rate_value)
        db.session.add(new_rate)
        db.session.commit()

        revalue_all_items(rate_value)

        flash(f'Gold rate updated to ₹{rate_value:,.2f}/gram. All portfolios revalued.', 'success')
        return redirect(url_for('admin.gold_rate'))

    return render_template(
        'admin/gold_rate.html', current_rate=current_rate, previous_rate=previous_rate, history=history
    )


@admin_bp.route('/notifications')
@login_required
@admin_required
def notifications_manager():
    notifs = Notification.query.order_by(Notification.created_at.desc()).limit(100).all()
    return render_template('admin/notifications_manager.html', notifications=notifs)
