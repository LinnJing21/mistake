from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app import db, bcrypt
import re

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('items.index'))
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']
        
        user = User.query.filter_by(user_id=user_id).first()
        
        if user and user.check_password(password):
            if not user.is_active:
                flash('账号已被禁用', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user)
            flash('登录成功', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('items.index'))
        else:
            flash('学号/工号或密码错误', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已成功退出登录', 'success')
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('items.index'))
    
    if request.method == 'POST':
        user_id = request.form['user_id']
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        department = request.form.get('department', '')
        phone = request.form.get('phone', '')
        
        if password != confirm_password:
            flash('两次输入的密码不一致', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(user_id=user_id).first():
            flash('该学号/工号已被注册', 'danger')
            return redirect(url_for('auth.register'))
        
        if User.query.filter_by(email=email).first():
            flash('该邮箱已被注册', 'danger')
            return redirect(url_for('auth.register'))
        
        role = determine_role(user_id)
        if role is None:
            flash('无效的学号/工号格式', 'danger')
            return redirect(url_for('auth.register'))
        
        user = User(
            user_id=user_id,
            name=name,
            email=email,
            role=role,
            department=department,
            phone=phone
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('注册成功，请登录', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

def determine_role(user_id):
    if re.match(r'^202\d{6,8}$', user_id):
        return 'student'
    elif re.match(r'^100\d{4,6}$', user_id):
        return 'staff'
    elif re.match(r'^admin\d{3,4}$', user_id):
        return 'admin'
    return None

@auth_bp.route('/profile')
@login_required
def profile():
    return render_template('auth/profile.html', user=current_user)

@auth_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.name = request.form['name']
        current_user.email = request.form['email']
        current_user.department = request.form.get('department', '')
        current_user.phone = request.form.get('phone', '')
        
        if request.form.get('password'):
            current_user.set_password(request.form['password'])
        
        db.session.commit()
        flash('个人信息更新成功', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/edit_profile.html', user=current_user)
