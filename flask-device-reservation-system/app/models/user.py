from datetime import datetime
from flask_login import UserMixin
from app import db, login_manager

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='general')  # admin, supervisor, engineer, general
    first_name = db.Column(db.String(64))
    last_name = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # 关系
    reservations = db.relationship('Reservation', backref='user', lazy='dynamic', foreign_keys='Reservation.user_id')
    assigned_reservations = db.relationship('Reservation', backref='engineer', lazy='dynamic', foreign_keys='Reservation.engineer_id')
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_supervisor(self):
        return self.role == 'supervisor'
    
    def is_engineer(self):
        return self.role == 'engineer'
    
    def is_general(self):
        return self.role == 'general'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
