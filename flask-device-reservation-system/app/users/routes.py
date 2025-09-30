from flask import render_template, url_for, flash, redirect, request, Blueprint
from flask_login import login_required, current_user
from app import db, bcrypt
from app.models import User
from app.users.forms import UserForm, ChangePasswordForm
from app.models.reservation import Reservation
bp = Blueprint('users', __name__)

@bp.route("/users")
@login_required
def list_users():
    if not current_user.is_admin():
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    users = User.query.all()
    return render_template('users/list_users.html', title='User Management', users=users)

@bp.route("/users/new", methods=['GET', 'POST'])
@login_required
def new_user():
    if not current_user.is_admin():
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    form = UserForm()
    if form.validate_on_submit():
        # 生成随机密码
        import random
        import string
        password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        
        user = User(username=form.username.data,
                   email=form.email.data,
                   password_hash=hashed_password,
                   role=form.role.data,
                   first_name=form.first_name.data,
                   last_name=form.last_name.data,
                   is_active=form.is_active.data)
        
        db.session.add(user)
        db.session.commit()
        
        # 在实际应用中，这里应该发送邮件给新用户告知密码
        flash(f'User {form.username.data} created successfully. Temporary password: {password}', 'success')
        return redirect(url_for('users.list_users'))
    
    return render_template('users/form.html', title='Create User', form=form, legend='Create User')

@bp.route("/users/<int:user_id>/edit", methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if not current_user.is_admin() and current_user.id != user_id:
        flash('You do not have permission to access this page', 'danger')
        return redirect(url_for('main.home'))
    
    user = User.query.get_or_404(user_id)
    form = UserForm()
    
    if form.validate_on_submit():
        # 管理员可以修改所有信息，普通用户只能修改个人信息
        if current_user.is_admin():
            user.role = form.role.data
            user.is_active = form.is_active.data
            user.username = form.username.data
            user.email = form.email.data
        
        user.first_name = form.first_name.data
        user.last_name = form.last_name.data
        
        db.session.commit()
        flash('User updated successfully', 'success')
        return redirect(url_for('users.list_users') if current_user.is_admin() else url_for('main.profile'))
    
    elif request.method == 'GET':
        form.username.data = user.username
        form.email.data = user.email
        form.role.data = user.role
        form.first_name.data = user.first_name
        form.last_name.data = user.last_name
        form.is_active.data = user.is_active
    
    return render_template('users/form.html', title='Edit User', form=form, legend='Edit User')

@bp.route("/users/<int:user_id>/delete", methods=['POST'])
@login_required
def delete_user(user_id):
    if not current_user.is_admin():
        flash('You do not have permission to perform this action', 'danger')
        return redirect(url_for('main.home'))
    
    if user_id == current_user.id:
        flash('You cannot delete your own account', 'danger')
        return redirect(url_for('users.list_users'))
    
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully', 'success')
    return redirect(url_for('users.list_users'))

@bp.route("/users/change-password", methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not bcrypt.check_password_hash(current_user.password_hash, form.current_password.data):
            flash('Current password is incorrect', 'danger')
            return redirect(url_for('users.change_password'))
        
        hashed_password = bcrypt.generate_password_hash(form.new_password.data).decode('utf-8')
        current_user.password_hash = hashed_password
        db.session.commit()
        flash('Your password has been updated', 'success')
        return redirect(url_for('main.profile'))
    
    return render_template('users/change_password.html', title='Change Password', form=form)


# 在 app/users/routes.py 中添加以下代码（可放在其他路由下方）
@bp.route("/users/<int:user_id>")
@login_required
def profile(user_id):
    # 获取用户信息
    user = User.query.get_or_404(user_id)
    # 获取该用户的近期预约（示例：未来7天的预约）
    from datetime import datetime, timedelta
    future_date = datetime.now() + timedelta(days=7)
    reservations = user.reservations.filter(
        Reservation.start_time >= datetime.now(),
        Reservation.start_time <= future_date,
        Reservation.status != 'cancelled'
    ).order_by(Reservation.start_time).all()
    
    return render_template(
        'users/profile.html', 
        title=f"{user.username}的资料",
        user=user,
        reservations=reservations
    )