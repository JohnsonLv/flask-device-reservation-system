from flask import render_template, url_for, flash, redirect, request, Blueprint, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Reservation, Device, User
from app.reservations.forms import ReservationForm, AssignEngineerForm, UpdateReservationStatusForm
from datetime import datetime, timedelta

bp = Blueprint('reservations', __name__)



@bp.route("/reservations/available-devices")
@login_required
def get_available_devices():
    """前端实时获取指定时间段内的可用设备"""
    # 从请求参数中获取用户选择的时间段
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    
    # 验证时间参数是否存在
    if not start_str or not end_str:
        return jsonify({'devices': []})
    
    # 解析时间字符串（注意与前端时间格式保持一致）
    try:
        start_time = datetime.strptime(start_str, '%Y-%m-%d %H:%M')
        end_time = datetime.strptime(end_str, '%Y-%m-%d %H:%M')
    except ValueError:
        # 时间格式错误时返回空列表
        return jsonify({'devices': []})
    
    # 筛选可用设备：非维护状态 + 无时间冲突
    # 1. 先排除维护中的设备
    candidate_devices = Device.query.filter(Device.status != 'maintenance').all()
    
    # 2. 排除有时间冲突的设备
    available_devices = []
    for device in candidate_devices:
        # 检查设备是否有未取消的、与目标时间段重叠的预约
        has_conflict = Reservation.query.filter(
            Reservation.device_id == device.id,
            Reservation.status != 'cancelled',  # 排除已取消的预约
            Reservation.start_time < end_time,  # 时间重叠条件1：现有预约开始时间 < 新预约结束时间
            Reservation.end_time > start_time   # 时间重叠条件2：现有预约结束时间 > 新预约开始时间
        ).first()  # 存在1条冲突即不可用
        
        if not has_conflict:
            available_devices.append({
                'id': device.id,
                'name': device.name,
                'model': device.model,
                'location': device.location
            })
    
    return jsonify({'devices': available_devices})


@bp.route("/reservations")
@login_required
def list_reservations():
    # 获取页码参数，默认为第1页
    page = request.args.get('page', 1, type=int)
    
    # 根据用户角色筛选预约，并添加分页
    if current_user.is_admin() or current_user.is_supervisor():
        # 管理员和主管可以看到所有预约（分页）
        pagination = Reservation.query.paginate(page=page, per_page=10)  # 每页10条
    elif current_user.is_engineer():
        # 工程师只能看到分配给自己的预约（分页）
        pagination = Reservation.query.filter_by(engineer_id=current_user.id).paginate(page=page, per_page=10)
    else:
        # 普通用户只能看到自己的预约（分页）
        pagination = Reservation.query.filter_by(user_id=current_user.id).paginate(page=page, per_page=10)
    
    # 从分页对象中获取当前页的预约列表
    reservations = pagination.items
    
    # 传递 pagination 对象到模板
    return render_template(
        'reservations/list.html', 
        title='Reservations', 
        reservations=reservations,
        pagination=pagination  # 新增：传递分页对象
    )

@bp.route("/reservations/new", methods=['GET', 'POST'])
@login_required
def new_reservation():
    # 从请求中获取时间段（GET时为None，POST时从表单获取）
    target_start = None
    target_end = None
    if request.method == 'POST':
        # 尝试解析表单提交的时间（用于动态筛选设备）
        try:
            target_start = datetime.strptime(request.form.get('start_time'), '%Y-%m-%d %H:%M')
            target_end = datetime.strptime(request.form.get('end_time'), '%Y-%m-%d %H:%M')
        except (ValueError, TypeError):
            pass  # 时间格式错误时不传递时间段，使用默认筛选
    
    # 实例化表单时传递目标时间段，用于动态筛选可用设备
    form = ReservationForm(target_start=target_start, target_end=target_end)
    
    if form.validate_on_submit():
        # 检查时间是否有效
        if form.start_time.data < datetime.now():
            flash('Start time cannot be in the past', 'danger')
            return redirect(url_for('reservations.new_reservation'))
        
        if form.end_time.data <= form.start_time.data:
            flash('End time must be after start time', 'danger')
            return redirect(url_for('reservations.new_reservation'))
        
        # 检查设备在所选日期范围内是否有冲突（新预约无ID，无需排除自身）
        new_start_date = form.start_time.data.date()
        new_end_date = form.end_time.data.date()

        conflicting_reservations = Reservation.query.filter(
            Reservation.device_id == form.device_id.data,
            Reservation.status != 'cancelled',
            # 核心条件：现有预约日期与新预约日期有重叠
            Reservation.start_time.date() <= new_end_date,
            Reservation.end_time.date() >= new_start_date
        ).all()
        
        if conflicting_reservations:
            flash('This device is already reserved for the selected date range', 'danger')
            return redirect(url_for('reservations.new_reservation'))
        
        # 创建新预约
        reservation = Reservation(
            user_id=current_user.id,
            device_id=form.device_id.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            purpose=form.purpose.data,
            status='pending'
        )
        
        # 移除设备状态强制设为'reserved'的逻辑（可用性由时间冲突决定）
        
        db.session.add(reservation)
        db.session.commit()
        flash('Reservation created successfully', 'success')
        return redirect(url_for('reservations.list_reservations'))
    
    return render_template('reservations/form.html', title='Create Reservation', form=form, legend='Create New Reservation')

@bp.route("/reservations/<int:reservation_id>")
@login_required
def reservation_detail(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # 检查权限
    if not (current_user.is_admin() or 
            current_user.is_supervisor() or 
            reservation.user_id == current_user.id or 
            (reservation.engineer_id and reservation.engineer_id == current_user.id)):
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    # 实例化分配工程师的表单（新增）
    form = AssignEngineerForm()
    # 获取所有工程师列表（用于下拉框选项，新增）
    engineers = User.query.filter_by(role='engineer').all()
    
    return render_template(
                            'reservations/detail.html', 
                            title='Reservation Details', 
                            reservation=reservation,
                            form=form,
                            engineers=engineers)

@bp.route("/reservations/<int:reservation_id>/edit", methods=['GET', 'POST'])
@login_required
def edit_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # 权限检查（保持不变）
    if not (current_user.is_admin() or current_user.is_supervisor() or reservation.user_id == current_user.id):
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    # 状态检查（保持不变）
    if reservation.status in ['approved', 'assigned', 'completed']:
        flash('You cannot edit an approved, assigned, or completed reservation', 'danger')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    # 从请求中获取时间段（GET时用原预约时间，POST时用表单提交的时间）
    if request.method == 'POST':
        target_start = form.start_time.data
        target_end = form.end_time.data
    else:
        target_start = reservation.start_time
        target_end = reservation.end_time
    
    # 实例化表单时传递时间段参数
    form = ReservationForm(target_start=target_start, target_end=target_end)
    
    if form.validate_on_submit():
        # 时间有效性检查（保持不变）
        if form.start_time.data < datetime.now():
            flash('Start time cannot be in the past', 'danger')
            return redirect(url_for('reservations.edit_reservation', reservation_id=reservation.id))
        
        if form.end_time.data <= form.start_time.data:
            flash('End time must be after start time', 'danger')
            return redirect(url_for('reservations.edit_reservation', reservation_id=reservation.id))
        
        # 设备冲突检查（可简化，因为表单已筛选，但仍需双重验证防绕过）
        conflicting_reservations = Reservation.query.filter(
            Reservation.device_id == form.device_id.data,
            Reservation.status != 'cancelled',
            Reservation.id != reservation.id,
            Reservation.start_time < form.end_time.data,
            Reservation.end_time > form.start_time.data
        ).all()
        
        if conflicting_reservations:
            flash('This device is already reserved for the selected time period', 'danger')
            return redirect(url_for('reservations.edit_reservation', reservation_id=reservation.id))
        
        # 更新预约信息（保持不变）
        reservation.device_id = form.device_id.data
        reservation.start_time = form.start_time.data
        reservation.end_time = form.end_time.data
        reservation.purpose = form.purpose.data
        
        db.session.commit()
        flash('Reservation updated successfully', 'success')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    elif request.method == 'GET':
        # 初始化表单数据（保持不变）
        form.device_id.data = reservation.device_id
        form.start_time.data = reservation.start_time
        form.end_time.data = reservation.end_time
        form.purpose.data = reservation.purpose
    
    return render_template('reservations/form.html', title='Edit Reservation', form=form, legend='Edit Reservation')

@bp.route("/reservations/<int:reservation_id>/delete", methods=['POST'])
@login_required
def delete_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # 只有预约创建者、管理员和主管可以删除
    if not (current_user.is_admin() or 
            current_user.is_supervisor() or 
            reservation.user_id == current_user.id):
        flash('You do not have permission to perform this action', 'danger')
        return redirect(url_for('main.home'))
    
    # 已完成的预约不能删除
    if reservation.status == 'completed':
        flash('You cannot delete a completed reservation', 'danger')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    device = Device.query.get(reservation.device_id)
    # 检查设备是否有其他预约
    other_reservations = Reservation.query.filter(
        Reservation.device_id == device.id,
        Reservation.status != 'cancelled',
        Reservation.id != reservation.id
    ).count()
    
    if other_reservations == 0:
        device.status = 'available'
    
    # 标记为取消而不是真正删除
    reservation.status = 'cancelled'
    db.session.commit()
    
    flash('Reservation cancelled successfully', 'success')
    return redirect(url_for('reservations.list_reservations'))

@bp.route("/reservations/<int:reservation_id>/assign", methods=['GET', 'POST'])
@login_required
def assign_engineer(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # 权限检查：仅管理员和主管可分配
    if not (current_user.is_admin() or current_user.is_supervisor()):
        flash('无权限分配工程师', 'danger')
        return redirect(url_for('main.home'))
    
    # 状态检查：仅已批准的预约可分配
    if reservation.status != 'approved':
        flash('仅已批准的预约可分配工程师', 'danger')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    form = AssignEngineerForm()
    # reservation.engineer_id = form.engineer_id.data
    # print(form.engineer_id.data)
    if form.validate_on_submit():
        # 记录工程师ID
        reservation.engineer_id = form.engineer_id.data
        #print(form.engineer_id.data)
        # 记录分配备注
        reservation.notes = form.notes.data  # 依赖模板中字段名改为 "notes"
        # 更新状态为"已分配"
        reservation.status = 'assigned'
        # 自动更新时间戳（模型中已设置 onupdate=datetime.utcnow）
        reservation.updated_at = datetime.utcnow()
        
        # 提交到数据库（关键步骤）
        db.session.commit()
        
        flash('工程师分配成功', 'success')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    # 表单验证失败时，返回详情页重新操作
    flash('分配失败，请检查输入', 'danger')
    return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))

@bp.route("/reservations/<int:reservation_id>/status", methods=['GET', 'POST'])
@login_required
def update_status(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    
    # 检查权限
    if not (current_user.is_admin() or 
            current_user.is_supervisor() or 
            reservation.user_id == current_user.id or 
            (reservation.engineer_id and reservation.engineer_id == current_user.id)):
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    # 普通用户只能取消自己的预约
    if current_user.is_general() and reservation.user_id == current_user.id and reservation.status != 'cancelled':
        allowed_statuses = [('cancelled', 'Cancelled')]
    else:
        allowed_statuses = [
            ('pending', 'Pending'), 
            ('approved', 'Approved'), 
            ('assigned', 'Assigned'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled')
        ]
    
    form = UpdateReservationStatusForm()
    form.status.choices = allowed_statuses
    
    if form.validate_on_submit():
        # 如果状态变为已完成或已取消，检查设备是否需要恢复可用状态
        if form.status.data in ['completed', 'cancelled']:
            device = Device.query.get(reservation.device_id)
            # 检查设备是否有其他有效预约
            other_reservations = Reservation.query.filter(
                Reservation.device_id == device.id,
                Reservation.status not in ['completed', 'cancelled'],
                Reservation.id != reservation.id
            ).count()
            
            if other_reservations == 0:
                device.status = 'available'
        
        reservation.status = form.status.data
        reservation.notes = form.notes.data
        reservation.updated_at = datetime.now()
        
        db.session.commit()
        flash('Reservation status updated successfully', 'success')
        return redirect(url_for('reservations.reservation_detail', reservation_id=reservation.id))
    
    elif request.method == 'GET':
        form.status.data = reservation.status
        form.notes.data = reservation.notes
    
    return render_template('reservations/status.html', title='Update Status', form=form, reservation=reservation)

@bp.route("/calendar")
@login_required
def calendar():
    view = request.args.get('view', 'dayGridMonth')
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    return render_template('reservations/calendar.html', title='Reservation Calendar', view=view, date=date)

@bp.route("/api_reservations")
@login_required
def api_reservations():
    from datetime import datetime
    import json

    # 获取前端传递的参数
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    device_id = request.args.get('device_id')
    user_id = request.args.get('user_id')

    # 解析时间参数
    start = datetime.fromisoformat(start_str) if start_str else None
    end = datetime.fromisoformat(end_str) if end_str else None

    # 基础查询：排除已取消的预约（根据需求调整）
    query = Reservation.query.filter(Reservation.status != 'cancelled')

    # 时间范围筛选
    if start:
        query = query.filter(Reservation.start_time >= start)
    if end:
        query = query.filter(Reservation.end_time <= end)

    # 设备筛选
    if device_id and device_id.isdigit():
        query = query.filter(Reservation.device_id == int(device_id))

    # 用户筛选（仅管理员/主管可筛选他人）
    if user_id and user_id.isdigit():
        if current_user.is_admin() or current_user.is_supervisor():
            query = query.filter(Reservation.user_id == int(user_id))
        else:
            # 普通用户只能查看自己的预约
            query = query.filter(Reservation.user_id == current_user.id)
    else:
        # 未筛选用户时，按角色权限过滤
        if not (current_user.is_admin() or current_user.is_supervisor()):
            query = query.filter(Reservation.user_id == current_user.id)

    # 执行查询
    reservations = query.all()

    # 格式化事件数据（适配 FullCalendar 要求）
    events = []
    for res in reservations:
        events.append({
            'id': res.id,
            'title': f"{res.device.name}（{res.user.username}）",
            'start': res.start_time.isoformat(),  # 必须是 ISO 格式
            'end': res.end_time.isoformat(),
            'url': url_for('reservations.reservation_detail', reservation_id=res.id),
            'extendedProps': {'status': res.status}  # 用于颜色判断
        })

    return jsonify(events)