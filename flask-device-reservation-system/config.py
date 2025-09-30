import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hard-to-guess-string'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    # 工业风主题配置
    THEME_COLORS = {
        'primary': '#e67e22',
        'secondary': '#34495e',
        'dark': '#2c3e50',
        'light': '#ecf0f1',
        'danger': '#e74c3c'
    }
