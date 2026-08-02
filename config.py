import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'caratlens-mylocker-dev-secret')

    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'instance', 'mylocker.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB

    DEFAULT_GOLD_RATE = float(os.environ.get('DEFAULT_GOLD_RATE', 6450))

    # Purity factor used in valuation (relative purity of gold, out of 24K)
    PURITY_FACTORS = {
        '24K': 1.0,
        '22K': 0.916,
        '18K': 0.75,
        '14K': 0.585,
        '9K': 0.375,
        'N/A': 1.0,
    }
