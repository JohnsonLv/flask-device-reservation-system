from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from datetime import datetime  # 导入datetime模块
import os

# 初始化扩展
db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'  # 指定登录页面的端点


def create_app():
    app = Flask(__name__)
    
    # 配置应用（根据你的实际配置修改）
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'your-secret-key'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'  # 示例数据库URI
    
    # 初始化扩展
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    @app.context_processor
    def inject_now():
        return {'now': datetime.now()}  # 传递当前时间对象

    # 导入蓝图
    from app.main.routes import bp as main_bp
    from app.devices.routes import bp as devices_bp
    from app.reservations.routes import bp as reservations_bp
    from app.auth.routes import bp as auth_bp
    from app.users.routes import bp as users_bp
    
    # 注册蓝图
    app.register_blueprint(main_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(reservations_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    
    # 确保数据库表存在（可选）
    with app.app_context():
        db.create_all()
    
    return app