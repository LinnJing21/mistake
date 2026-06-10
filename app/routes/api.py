from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.models import Item, Claim, User, Notification
from app import db
from datetime import datetime

api_bp = Blueprint('api', __name__)

@api_bp.route('/api/items', methods=['GET'])
@login_required
def get_items():
    status = request.args.get('status')
    if status:
        items = Item.query.filter_by(status=status).all()
    else:
        items = Item.query.all()
    
    return jsonify([{
        'id': item.id,
        'item_code': item.item_code,
        'item_type': item.item_type,
        'description': item.description,
        'location': item.location,
        'found_time': item.found_time.isoformat(),
        'status': item.status,
        'photo_path': item.photo_path
    } for item in items])

@api_bp.route('/api/item/<int:item_id>', methods=['GET'])
@login_required
def get_item(item_id):
    item = Item.query.get_or_404(item_id)
    return jsonify({
        'id': item.id,
        'item_code': item.item_code,
        'item_type': item.item_type,
        'description': item.description,
        'location': item.location,
        'found_time': item.found_time.isoformat(),
        'status': item.status,
        'photo_path': item.photo_path,
        'rfid_tag': item.rfid_tag
    })

@api_bp.route('/api/item/scan', methods=['POST'])
@login_required
def scan_item_api():
    data = request.get_json()
    item_code = data.get('item_code')
    rfid_tag = data.get('rfid_tag')
    
    item = None
    if item_code:
        item = Item.query.filter_by(item_code=item_code).first()
    elif rfid_tag:
        item = Item.query.filter_by(rfid_tag=rfid_tag).first()
    
    if item:
        return jsonify({
            'success': True,
            'item': {
                'id': item.id,
                'item_code': item.item_code,
                'item_type': item.item_type,
                'description': item.description,
                'location': item.location,
                'status': item.status
            }
        })
    else:
        return jsonify({'success': False, 'message': '未找到相关物品'})

@api_bp.route('/api/claim', methods=['POST'])
@login_required
def create_claim_api():
    data = request.get_json()
    item_id = data.get('item_id')
    verification_info = data.get('verification_info')
    
    item = Item.query.get(item_id)
    if not item:
        return jsonify({'success': False, 'message': '物品不存在'})
    
    existing_claim = Claim.query.filter_by(item_id=item_id, claimant_id=current_user.id, status='pending').first()
    if existing_claim:
        return jsonify({'success': False, 'message': '您已提交过认领申请'})
    
    claim = Claim(
        item_id=item_id,
        claimant_id=current_user.id,
        verification_info=verification_info
    )
    db.session.add(claim)
    db.session.commit()
    
    return jsonify({'success': True, 'message': '认领申请已提交'})

@api_bp.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return jsonify([{
        'id': n.id,
        'title': n.title,
        'content': n.content,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat()
    } for n in notifications])

@api_bp.route('/api/notifications/mark_read', methods=['POST'])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'success': True})

@api_bp.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': '无权限访问'})
    
    stats = {
        'total_items': Item.query.count(),
        'found_items': Item.query.filter_by(status='found').count(),
        'lost_items': Item.query.filter_by(status='lost').count(),
        'returned_items': Item.query.filter_by(status='returned').count(),
        'total_claims': Claim.query.count(),
        'completed_claims': Claim.query.filter_by(status='completed').count(),
        'total_users': User.query.count()
    }
    
    return jsonify(stats)

@api_bp.route('/api/user/profile', methods=['GET', 'PUT'])
@login_required
def user_profile():
    if request.method == 'GET':
        return jsonify({
            'id': current_user.id,
            'user_id': current_user.user_id,
            'name': current_user.name,
            'email': current_user.email,
            'role': current_user.role,
            'department': current_user.department,
            'phone': current_user.phone
        })
    elif request.method == 'PUT':
        data = request.get_json()
        current_user.name = data.get('name', current_user.name)
        current_user.email = data.get('email', current_user.email)
        current_user.department = data.get('department', current_user.department)
        current_user.phone = data.get('phone', current_user.phone)
        db.session.commit()
        return jsonify({'success': True, 'message': '信息更新成功'})
