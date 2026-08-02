import os
from datetime import datetime

from flask import Flask, render_template
from werkzeug.security import generate_password_hash

from config import Config
from extensions import db, login_manager
from models import User, GoldRate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from auth import auth_bp
    from customer import customer_bp
    from admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route('/')
    def index():
        return render_template('auth/login.html')

    @app.errorhandler(401)
    def unauthorized(e):
        return render_template('errors/error.html', code=401,
                                message="Please sign in to continue."), 401

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/error.html', code=403,
                                message="You don't have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/error.html', code=404,
                                message="This page could not be found."), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template('errors/error.html', code=500,
                                message="Something went wrong on our end. Please try again."), 500

    @app.context_processor
    def inject_globals():
        return {'current_year': datetime.utcnow().year}

    with app.app_context():
        db.create_all()
        _seed_essentials()

    return app


def _seed_essentials():
    """Ensure a gold rate and demo accounts exist so the app is usable immediately."""
    if not GoldRate.query.first():
        db.session.add(GoldRate(rate_per_gram=Config.DEFAULT_GOLD_RATE))
        db.session.commit()

    if not User.query.filter_by(email='admin@caratlens.com').first():
        admin = User(
            name='CaratLens Admin',
            email='admin@caratlens.com',
            role='admin',
            password_hash=generate_password_hash('admin123')
        )
        db.session.add(admin)

    if not User.query.filter_by(email='customer@caratlens.com').first():
        customer = User(
            name='Usha Rani',
            email='customer@caratlens.com',
            role='customer',
            password_hash=generate_password_hash('customer123')
        )
        db.session.add(customer)

    db.session.commit()


app = create_app()


if __name__ == '__main__':
    app.run(debug=True)
