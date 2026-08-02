from flask import render_template, abort, request, send_file
from flask_login import login_required, current_user

from customer import customer_bp
from extensions import db
from models import JewelleryItem, Notification
from utils import customer_required
from engine.notifications import unread_count, check_anniversary_reminders, maybe_create_care_reminder
from engine.recommendations import generate_recommendations
from engine.insurance import calculate_insurance_score
from engine.pdf_report import build_insurance_pdf


@customer_bp.route('/dashboard')
@login_required
@customer_required
def dashboard():
    # Lightweight demo-time reminder sweep — safe to run on every dashboard load.
    check_anniversary_reminders()

    items = current_user.jewellery_items.order_by(JewelleryItem.created_at.desc()).all()
    recent_items = items[:3]

    context = {
        'total_pieces': len(items),
        'total_purchase_value': current_user.portfolio_purchase_value,
        'total_current_value': current_user.portfolio_current_value,
        'portfolio_change': current_user.portfolio_change,
        'unread_notifications': unread_count(current_user.id),
        'recent_items': recent_items,
    }
    return render_template('customer/dashboard.html', **context)


@customer_bp.route('/locker')
@login_required
@customer_required
def my_locker():
    category = request.args.get('category', 'All')
    sort_by = request.args.get('sort', 'recent')

    query = current_user.jewellery_items

    if category != 'All':
        query = query.filter_by(category=category)

    items = query.all()

    if sort_by == 'value':
        items.sort(key=lambda i: i.current_value, reverse=True)
    elif sort_by == 'appreciation':
        items.sort(key=lambda i: i.value_change, reverse=True)
    else:
        items.sort(key=lambda i: i.created_at, reverse=True)

    categories = ['All', 'Necklace', 'Ring', 'Earrings', 'Bangle', 'Bracelet', 'Other']
    insurance_scores = {item.id: calculate_insurance_score(item) for item in items}

    return render_template(
        'customer/my_locker.html',
        items=items,
        categories=categories,
        active_category=category,
        active_sort=sort_by,
        insurance_scores=insurance_scores,
    )


@customer_bp.route('/locker/<int:item_id>')
@login_required
@customer_required
def item_detail(item_id):
    item = JewelleryItem.query.get_or_404(item_id)

    # Ownership validation — a customer can never view another customer's item
    if item.customer_id != current_user.id:
        abort(403)

    maybe_create_care_reminder(item)

    # value_history relationship is already ordered ascending by recorded_at
    history = item.value_history.all()
    related_notifications = item.notifications.order_by(Notification.created_at.desc()).limit(5).all()

    chart_labels = [h.recorded_at.strftime('%d %b %Y') for h in history]
    chart_values = [h.estimated_value for h in history]
    insurance_report = calculate_insurance_score(item)

    return render_template(
        'customer/item_detail.html',
        item=item,
        chart_labels=chart_labels,
        chart_values=chart_values,
        related_notifications=related_notifications,
        insurance_report=insurance_report,
    )


@customer_bp.route('/locker/<int:item_id>/insurance-report.pdf')
@login_required
@customer_required
def insurance_report_pdf(item_id):
    item = JewelleryItem.query.get_or_404(item_id)

    # Ownership validation — same rule as item_detail
    if item.customer_id != current_user.id:
        abort(403)

    report = calculate_insurance_score(item)
    buffer = build_insurance_pdf(item, report)

    safe_name = item.name.replace(' ', '_').lower()
    filename = f"caratlens_insurance_report_{safe_name}_{item.order_id}.pdf"

    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )


@customer_bp.route('/notifications')
@login_required
@customer_required
def notifications():
    notifs = current_user.notifications.order_by(Notification.created_at.desc()).all()

    unread = [n for n in notifs if not n.is_read]
    for n in unread:
        n.is_read = True
    if unread:
        db.session.commit()

    return render_template('customer/notifications.html', notifications=notifs)


@customer_bp.route('/recommendations')
@login_required
@customer_required
def recommendations():
    recs = generate_recommendations(current_user)
    return render_template('customer/recommendations.html', recommendations=recs)


@customer_bp.route('/profile')
@login_required
@customer_required
def profile():
    return render_template('customer/profile.html')
