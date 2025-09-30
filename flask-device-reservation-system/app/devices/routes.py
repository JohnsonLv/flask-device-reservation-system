from flask import render_template, url_for, flash, redirect, request, Blueprint
from flask_login import login_required, current_user
from app import db
from app.models import Device
from app.devices.forms import DeviceForm

bp = Blueprint('devices', __name__)

@bp.route("/devices")
@login_required
def list_devices():
    # 获取分页参数（默认第1页）
    page = request.args.get('page', 1, type=int)
    
    # 获取筛选参数
    search_query = request.args.get('search', '')
    selected_category = request.args.get('category', '')
    selected_status = request.args.get('status', '')
    
    # 基础查询
    query = Device.query
    
    # 应用搜索筛选（设备名称或型号）
    if search_query:
        query = query.filter(
            (Device.name.ilike(f'%{search_query}%')) | 
            (Device.model.ilike(f'%{search_query}%'))
        )
    
    # 应用分类筛选
    if selected_category:
        query = query.filter(Device.category == selected_category)
    
    # 应用状态筛选
    if selected_status:
        query = query.filter(Device.status == selected_status)
    
    # 执行分页查询（每页10条）
    pagination = query.paginate(page=page, per_page=10)
    devices = pagination.items  # 当前页的设备列表
    
    # 获取所有唯一的分类（用于筛选下拉框）
    categories = [d[0] for d in db.session.query(Device.category).distinct().all() if d[0]]
    
    # 传递参数到模板（包括分页对象和筛选参数）
    return render_template(
        'devices/list_devices.html', 
        title='Device Management', 
        devices=devices,
        pagination=pagination,  # 分页对象
        search_query=search_query,  # 搜索关键词（回显）
        categories=categories,  # 所有分类（下拉框选项）
        selected_category=selected_category,  # 选中的分类（回显）
        selected_status=selected_status  # 选中的状态（回显）
    )

@bp.route("/devices/new", methods=['GET', 'POST'])
@login_required
def new_device():
    # 只有管理员和主管可以添加设备
    if not (current_user.is_admin() or current_user.is_supervisor()):
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    form = DeviceForm()
    if form.validate_on_submit():
        device = Device(name=form.name.data,
                       model=form.model.data,
                       status=form.status.data,
                       location=form.location.data,
                       category=form.category.data,
                       description=form.description.data)
        
        db.session.add(device)
        db.session.commit()
        flash('Device added successfully', 'success')
        return redirect(url_for('devices.list_devices'))
    
    return render_template('devices/form.html', title='Add Device', form=form, legend='Add New Device')

@bp.route("/devices/<int:device_id>")
@login_required
def device_detail(device_id):  # 函数名为 device_detail
    device = Device.query.get_or_404(device_id)
    return render_template('devices/detail.html', title=device.name, device=device)

@bp.route("/devices/<int:device_id>/edit", methods=['GET', 'POST'])
@login_required
def edit_device(device_id):
    # 只有管理员和主管可以编辑设备
    if not (current_user.is_admin() or current_user.is_supervisor()):
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    device = Device.query.get_or_404(device_id)
    form = DeviceForm()
    
    if form.validate_on_submit():
        device.name = form.name.data
        device.model = form.model.data
        device.status = form.status.data
        device.location = form.location.data
        device.category = form.category.data
        device.description = form.description.data
        
        db.session.commit()
        flash('Device updated successfully', 'success')
        return redirect(url_for('devices.device_detail', device_id=device.id))
    
    elif request.method == 'GET':
        form.name.data = device.name
        form.model.data = device.model
        form.status.data = device.status
        form.location.data = device.location
        form.category.data = device.category
        form.description.data = device.description
    
    return render_template('devices/form.html', title='Edit Device', form=form, legend='Edit Device')

@bp.route("/devices/<int:device_id>/delete", methods=['POST'])
@login_required
def delete_device(device_id):
    # 只有管理员可以删除设备
    if not current_user.is_admin():
        flash('You do not have permission to perform this action', 'danger')
        return redirect(url_for('main.home'))
    
    device = Device.query.get_or_404(device_id)
    db.session.delete(device)
    db.session.commit()
    flash('Device deleted successfully', 'success')
    return redirect(url_for('devices.list_devices'))
