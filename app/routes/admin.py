from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import Item, Claim, User, OperationLog, Notification
from app import db
from datetime import datetime

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin')
@login_required
def admin_index():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    pending_items = Item.query.filter_by(status='pending').count()
    pending_claims = Claim.query.filter_by(status='pending').count()
    total_items = Item.query.count()
    total_claims = Claim.query.count()
    
    return render_template('admin/index.html', 
                           pending_items=pending_items,
                           pending_claims=pending_claims,
                           total_items=total_items,
                           total_claims=total_claims)

@admin_bp.route('/admin/items')
@login_required
def manage_items():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    status = request.args.get('status', 'all')
    if status == 'all':
        items = Item.query.order_by(Item.created_at.desc()).all()
    else:
        items = Item.query.filter_by(status=status).order_by(Item.created_at.desc()).all()
    
    return render_template('admin/manage_items.html', items=items, status=status)

@admin_bp.route('/admin/item/<int:item_id>/approve', methods=['POST'])
@login_required
def approve_item(item_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    item = Item.query.get_or_404(item_id)
    item.status = 'found'
    item.updated_at = datetime.utcnow()
    
    log = OperationLog(
        item_id=item_id,
        user_id=current_user.id,
        operation_type='approve_item',
        description=f'管理员{current_user.name}审核通过拾物登记'
    )
    db.session.add(log)
    db.session.commit()
    
    flash('物品审核通过', 'success')
    return redirect(url_for('admin.manage_items'))

@admin_bp.route('/admin/item/<int:item_id>/reject', methods=['POST'])
@login_required
def reject_item(item_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    item = Item.query.get_or_404(item_id)
    item.status = 'rejected'
    item.updated_at = datetime.utcnow()
    
    log = OperationLog(
        item_id=item_id,
        user_id=current_user.id,
        operation_type='reject_item',
        description=f'管理员{current_user.name}拒绝拾物登记'
    )
    db.session.add(log)
    db.session.commit()
    
    flash('物品已拒绝', 'warning')
    return redirect(url_for('admin.manage_items'))

@admin_bp.route('/admin/pending_claims')
@login_required
def pending_claims():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    claims = Claim.query.filter_by(status='pending').order_by(Claim.claim_time.desc()).all()
    return render_template('admin/pending_claims.html', claims=claims)

@admin_bp.route('/admin/claim_history')
@login_required
def claim_history():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    status = request.args.get('status', 'all')
    if status == 'all':
        claims = Claim.query.order_by(Claim.claim_time.desc()).all()
    else:
        claims = Claim.query.filter_by(status=status).order_by(Claim.claim_time.desc()).all()
    
    return render_template('admin/claim_history.html', claims=claims, status=status)

@admin_bp.route('/admin/users')
@login_required
def manage_users():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    role = request.args.get('role', 'all')
    if role == 'all':
        users = User.query.order_by(User.created_at.desc()).all()
    else:
        users = User.query.filter_by(role=role).order_by(User.created_at.desc()).all()
    
    return render_template('admin/manage_users.html', users=users, role=role)

@admin_bp.route('/admin/user/<int:user_id>/toggle', methods=['POST'])
@login_required
def toggle_user_status(user_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    
    flash(f'用户{user.name}已{"启用" if user.is_active else "禁用"}', 'success')
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/admin/logs')
@login_required
def view_logs():
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    logs = OperationLog.query.order_by(OperationLog.created_at.desc()).limit(100).all()
    return render_template('admin/logs.html', logs=logs)
