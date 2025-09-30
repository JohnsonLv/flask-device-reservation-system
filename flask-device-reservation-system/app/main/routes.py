from flask import render_template, Blueprint
from flask_login import login_required, current_user
from app.models import Device, Reservation  # 添加这行导入

bp = Blueprint('main', __name__)

@bp.route("/")
@bp.route("/home")
def home():
    if current_user.is_authenticated:
        # 计算统计数据
        stats = {
            # 可用设备数量
            'available_devices': Device.query.filter_by(status='available').count(),
            # 总设备数量
            'total_devices': Device.query.count(),
            # 待审批预约数量
            'pending_reservations': Reservation.query.filter_by(status='pending').count(),
            # 我的待处理预约（当前用户）
            'my_pending': Reservation.query.filter_by(
                user_id=current_user.id, 
                status='pending'
            ).count(),
            # 已批准预约数量
            'approved_reservations': Reservation.query.filter_by(status='approved').count()
        }
        # 传递 stats 变量到模板
        return render_template('main/dashboard.html', title='Dashboard', stats=stats)
    return render_template('main/home.html', title='Home')

@bp.route("/profile")
@login_required
def profile():
    return render_template('main/profile.html', title='Profile')

@bp.route("/about")
def about():
    return render_template('main/about.html', title='About')
