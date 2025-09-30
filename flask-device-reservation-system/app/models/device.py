from datetime import datetime
from app import db

class Device(db.Model):
    __tablename__ = 'devices'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='available')  # available, maintenance, reserved
    location = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    reservations = db.relationship('Reservation', backref='device', lazy='dynamic')
    
    def __repr__(self):
        return f'<Device {self.name} ({self.model})>'
