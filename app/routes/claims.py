from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from app.models import Claim, Item, Notification, OperationLog
from app import db
from app.utils.claim_verification import calculate_claim_risk
from datetime import datetime
import os
import uuid

claims_bp = Blueprint('claims', __name__)

@claims_bp.route('/claim/<int:item_id>', methods=['GET', 'POST'])
@login_required
def claim_item(item_id):
    item = Item.query.get_or_404(item_id)
    
    if item.status != 'found':
        flash('该物品暂不接受认领', 'warning')
        return redirect(url_for('items.item_detail', item_id=item_id))
    
    existing_claim = Claim.query.filter_by(item_id=item_id, claimant_id=current_user.id, status='pending').first()
    if existing_claim:
        flash('您已提交过认领申请', 'warning')
        return redirect(url_for('items.item_detail', item_id=item_id))
    
    # 检查认领频率限制
    from datetime import timedelta
    recent_claims = Claim.query.filter(
        Claim.claimant_id == current_user.id,
        Claim.claim_time >= datetime.utcnow() - timedelta(hours=24)
    ).count()
    if recent_claims >= 5:
        flash('您今日认领申请次数已达上限，请明天再试', 'warning')
        return redirect(url_for('items.item_detail', item_id=item_id))
    
    if request.method == 'POST':
        item_color = request.form.get('item_color', '').strip()
        item_brand = request.form.get('item_brand', '').strip()
        item_features = request.form.get('item_features', '').strip()
        verification_info = request.form.get('verification_info', '').strip()
        
        # 处理凭证上传
        proof_path = None
        if 'proof_photo' in request.files and request.files['proof_photo'].filename:
            proof_file = request.files['proof_photo']
            proof_filename = f"proof_{uuid.uuid4().hex}_{proof_file.filename}"
            proof_path = os.path.join('uploads', 'proofs', proof_filename)
            os.makedirs(os.path.join('app', 'uploads', 'proofs'), exist_ok=True)
            proof_file.save(os.path.join('app', proof_path))
        
        claim = Claim(
            item_id=item_id,
            claimant_id=current_user.id,
            verification_info=verification_info,
            item_color=item_color,
            item_brand=item_brand,
            item_features=item_features,
            proof_path=proof_path
        )
        db.session.add(claim)
        db.session.commit()
        
        # 计算风险评分
        risk_result = calculate_claim_risk(claim, item)
        claim.risk_score = risk_result['risk_score']
        claim.risk_level = risk_result['risk_level']
        db.session.commit()
        
        log = OperationLog(
            item_id=item_id,
            user_id=current_user.id,
            operation_type='claim',
            description=f'用户{current_user.name}申请认领物品，风险评分:{risk_result["risk_score"]}'
        )
        db.session.add(log)
        db.session.commit()
        
        flash('认领申请已提交，等待审核', 'success')
        return redirect(url_for('items.item_detail', item_id=item_id))
    
    return render_template('claims/claim_item.html', item=item)

@claims_bp.route('/claims')
@login_required
def my_claims():
    claims = Claim.query.filter_by(claimant_id=current_user.id).order_by(Claim.claim_time.desc()).all()
    return render_template('claims/my_claims.html', claims=claims)

@claims_bp.route('/admin/claim/<int:claim_id>/verify', methods=['GET', 'POST'])
@login_required
def verify_claim(claim_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    claim = Claim.query.get_or_404(claim_id)
    
    # 计算风险评估
    claim_verification = calculate_claim_risk(claim, claim.item)
    
    if request.method == 'POST':
        action = request.form['action']
        admin_note = request.form.get('admin_note', '')
        
        if action == 'approve':
            claim.status = 'approved'
            claim.admin_note = admin_note
            claim.verified_at = datetime.utcnow()
            claim.item.status = 'claimed'
            
            notify_user(claim.claimant_id, '认领申请已通过', f'您的认领申请已通过，请前往领取物品')
            
            flash('认领申请已通过', 'success')
        elif action == 'reject':
            claim.status = 'rejected'
            claim.admin_note = admin_note
            claim.verified_at = datetime.utcnow()
            
            notify_user(claim.claimant_id, '认领申请已拒绝', f'您的认领申请未通过，原因：{admin_note}')
            
            flash('认领申请已拒绝', 'warning')
        
        log = OperationLog(
            item_id=claim.item_id,
            user_id=current_user.id,
            operation_type='verify_claim',
            description=f'管理员{current_user.name}{"通过" if action == "approve" else "拒绝"}了认领申请'
        )
        db.session.add(log)
        db.session.commit()
        
        return redirect(url_for('admin.pending_claims'))
    
    return render_template('claims/verify_claim.html', claim=claim, claim_verification=claim_verification)

@claims_bp.route('/admin/claim/<int:claim_id>/complete', methods=['POST'])
@login_required
def complete_claim(claim_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    claim = Claim.query.get_or_404(claim_id)
    
    # RFID验证（如果物品有RFID标签）
    rfid_verified = False
    if claim.item.rfid_tag:
        scan_type = request.form.get('scan_type', '')
        if scan_type == 'rfid':
            scanned_rfid = request.form.get('scanned_rfid', '')
            if scanned_rfid == claim.item.rfid_tag:
                rfid_verified = True
                claim.pickup_rfid_verified = True
            else:
                flash('RFID验证失败，物品不匹配！', 'danger')
                return redirect(url_for('claims.verify_claim', claim_id=claim_id))
        else:
            # 如果没有RFID扫描，提示管理员
            flash('该物品有RFID标签，请扫描验证', 'warning')
            return redirect(url_for('claims.verify_claim', claim_id=claim_id))
    
    claim.status = 'completed'
    claim.item.status = 'returned'
    claim.verified_at = datetime.utcnow()
    claim.pickup_time = datetime.utcnow()
    
    notify_user(claim.claimant_id, '物品已归还', '您认领的物品已成功归还')
    
    log = OperationLog(
        item_id=claim.item_id,
        user_id=current_user.id,
        operation_type='complete_claim',
        description=f'管理员{current_user.name}完成物品归还，RFID验证:{"是" if rfid_verified else "否"}'
    )
    db.session.add(log)
    db.session.commit()
    
    flash('物品已成功归还', 'success')
    return redirect(url_for('admin.claim_history'))

@claims_bp.route('/admin/claim/<int:claim_id>/pickup', methods=['GET'])
@login_required
def pickup_item(claim_id):
    if not current_user.is_admin():
        flash('无权限访问', 'danger')
        return redirect(url_for('items.index'))
    
    claim = Claim.query.get_or_404(claim_id)
    
    if claim.status != 'approved':
        flash('该认领申请尚未通过审核', 'warning')
        return redirect(url_for('admin.claim_history'))
    
    return render_template('claims/pickup_item.html', claim=claim)

def notify_user(user_id, title, content):
    notification = Notification(
        user_id=user_id,
        title=title,
        content=content
    )
    db.session.add(notification)
    db.session.commit()
