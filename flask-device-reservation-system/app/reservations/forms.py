from flask_wtf import FlaskForm
from wtforms import SelectField, DateTimeField, TextAreaField, SubmitField
from wtforms.validators import DataRequired
from app.models import Device, User, Reservation
from datetime import datetime, timedelta

class ReservationForm(FlaskForm):
    device_id = SelectField('Device', coerce=int, validators=[DataRequired()])
    start_time = DateTimeField('Start Time', format='%Y-%m-%d %H:%M', validators=[DataRequired()])
    end_time = DateTimeField('End Time', format='%Y-%m-%d %H:%M', validators=[DataRequired()])
    purpose = TextAreaField('Purpose')
    submit = SubmitField('Create Reservation')
    
    def __init__(self, *args, **kwargs):
        # 接收外部传入的时间段参数（用于动态筛选）
        self.target_start = kwargs.pop('target_start', None)
        self.target_end = kwargs.pop('target_end', None)
        super().__init__(*args, **kwargs)
        
        # 基础筛选：排除维护中的设备
        candidate_devices = Device.query.filter(Device.status != 'maintenance').all()
        
        # 如果有目标时间段，进一步筛选无时间冲突的设备
        if self.target_start and self.target_end:
            available_devices = []
            for device in candidate_devices:
                # 检查设备是否有与目标时间段冲突的未取消预约
                has_conflict = Reservation.query.filter(
                    Reservation.device_id == device.id,
                    Reservation.status != 'cancelled',  # 排除已取消的预约
                    Reservation.start_time < self.target_end,  # 时间重叠条件1
                    Reservation.end_time > self.target_start   # 时间重叠条件2
                ).first()  # 存在1条冲突即不可用
                if not has_conflict:
                    available_devices.append(device)
            candidate_devices = available_devices
        
        # 生成设备选项
        self.device_id.choices = [
            (d.id, f"{d.name} ({d.model}) - {d.location}") 
            for d in candidate_devices
        ]

class AssignEngineerForm(FlaskForm):
    engineer_id = SelectField('Engineer', coerce=int, validators=[DataRequired()])
    notes = TextAreaField('Notes')
    submit = SubmitField('Assign Engineer')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 只显示工程师角色的用户
        self.engineer_id.choices = [(e.id, f"{e.first_name} {e.last_name} ({e.username})") 
                                  for e in User.query.filter_by(role='engineer').all()]

class UpdateReservationStatusForm(FlaskForm):
    status = SelectField('Status',
                        choices=[('pending', 'Pending'), 
                                 ('approved', 'Approved'), 
                                 ('assigned', 'Assigned'),
                                 ('completed', 'Completed'),
                                 ('cancelled', 'Cancelled')],
                        validators=[DataRequired()])
    notes = TextAreaField('Notes')
    submit = SubmitField('Update Status')
