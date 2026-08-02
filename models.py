from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='customer')  # 'customer' | 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    jewellery_items = db.relationship(
        'JewelleryItem',
        foreign_keys='JewelleryItem.customer_id',
        backref='customer',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )
    notifications = db.relationship(
        'Notification',
        backref='customer',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    @property
    def portfolio_purchase_value(self):
        return sum(item.purchase_price for item in self.jewellery_items) or 0

    @property
    def portfolio_current_value(self):
        return sum(item.current_value for item in self.jewellery_items) or 0

    @property
    def portfolio_change(self):
        return self.portfolio_current_value - self.portfolio_purchase_value

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class JewelleryItem(db.Model):
    __tablename__ = 'jewellery_item'

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    order_id = db.Column(db.String(50), nullable=False)

    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False, default='Other')
    weight_grams = db.Column(db.Float, nullable=False)
    purity = db.Column(db.String(10), nullable=False, default='22K')

    purchase_price = db.Column(db.Float, nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)

    image_path = db.Column(db.String(255), nullable=True)

    added_by_admin_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Order/purchase tracking — current stage in the tracing pipeline
    status = db.Column(db.String(20), nullable=False, default='Confirmed')

    STATUS_STAGES = ['Confirmed', 'In Locker', 'Verified']
    STATUS_ICONS = {
        'Confirmed': 'bi-receipt',
        'In Locker': 'bi-lock',
        'Verified': 'bi-patch-check-fill',
    }

    value_history = db.relationship(
        'ValueHistory',
        backref='item',
        lazy='dynamic',
        order_by='ValueHistory.recorded_at',
        cascade='all, delete-orphan'
    )
    notifications = db.relationship(
        'Notification',
        backref='item',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )
    status_events = db.relationship(
        'PurchaseStatusEvent',
        backref='item',
        lazy='dynamic',
        order_by='PurchaseStatusEvent.created_at',
        cascade='all, delete-orphan'
    )

    added_by = db.relationship('User', foreign_keys=[added_by_admin_id])

    @property
    def status_index(self):
        try:
            return self.STATUS_STAGES.index(self.status)
        except ValueError:
            return 0

    @property
    def status_history(self):
        return self.status_events.order_by(PurchaseStatusEvent.created_at).all()

    @property
    def is_verified(self):
        return self.status == 'Verified'

    @property
    def latest_value_record(self):
        return self.value_history.order_by(ValueHistory.recorded_at.desc()).first()

    @property
    def current_value(self):
        record = self.latest_value_record
        if record:
            return record.estimated_value
        return self.purchase_price

    @property
    def value_change(self):
        return self.current_value - self.purchase_price

    @property
    def value_change_percent(self):
        if self.purchase_price:
            return (self.value_change / self.purchase_price) * 100
        return 0

    @property
    def image_url(self):
        if self.image_path:
            return self.image_path
        return None

    def __repr__(self):
        return f'<JewelleryItem {self.name} for customer {self.customer_id}>'


class ValueHistory(db.Model):
    __tablename__ = 'value_history'

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('jewellery_item.id'), nullable=False, index=True)
    estimated_value = db.Column(db.Float, nullable=False)
    gold_rate_used = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ValueHistory item={self.item_id} value={self.estimated_value}>'


class PurchaseStatusEvent(db.Model):
    """The tracing log — every status transition an item passes through,
    who triggered it (admin), and when. This is what makes order status
    genuinely traceable rather than just a single mutable field."""
    __tablename__ = 'purchase_status_event'

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('jewellery_item.id'), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)
    note = db.Column(db.String(200), nullable=True)
    updated_by_admin_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    updated_by = db.relationship('User', foreign_keys=[updated_by_admin_id])

    def __repr__(self):
        return f'<PurchaseStatusEvent item={self.item_id} status={self.status}>'


class GoldRate(db.Model):
    __tablename__ = 'gold_rate'

    id = db.Column(db.Integer, primary_key=True)
    rate_per_gram = db.Column(db.Float, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<GoldRate {self.rate_per_gram}/g>'


class Notification(db.Model):
    __tablename__ = 'notification'

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    item_id = db.Column(db.Integer, db.ForeignKey('jewellery_item.id'), nullable=True)

    type = db.Column(db.String(30), nullable=False)  # purchase, value_change, anniversary, care, recommendation
    message = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ICONS = {
        'purchase': 'bi-bag-check',
        'value_change': 'bi-graph-up-arrow',
        'anniversary': 'bi-gift',
        'care': 'bi-shield-check',
        'recommendation': 'bi-stars',
        'status_update': 'bi-truck',
        'verified': 'bi-patch-check-fill',
    }

    @property
    def icon(self):
        return self.ICONS.get(self.type, 'bi-bell')

    def __repr__(self):
        return f'<Notification {self.type} for {self.customer_id}>'
